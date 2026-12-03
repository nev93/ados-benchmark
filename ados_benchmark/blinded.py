"""Blinded A/B protocol: solve -> anonymise -> grade -> freeze -> (only then) unblind.

This is the package form of the scripts that produced the published run (kept verbatim under
``blinded-ab/as-run/``). See ``blinded-ab/PROTOCOL.md`` for the pre-registered design.

Stages refuse to run out of order:

``init``       hash the protocol/config/tasks and create the sealed ID -> condition schedule
``solve``      call the model; it receives only the condition's system prompt and the task text
``anonymise``  grader input = opaque id + task id + extracted ``ANSWER:`` line (nothing else)
``grade``      deterministic grading of anonymised records; never opens the sealed schedule
``freeze``     hash scores.json, log the hash (and request an OpenTimestamps stamp if available)
``unblind``    verify the hash, join with the sealed schedule, run the pre-specified analysis
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import random
import re
import secrets
import subprocess
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ados_benchmark import grade
from ados_benchmark.paths import BLINDED_DIR, KEYS_DIR, LADDER_DIR, PROMPTS_DIR

STAGES = ("init", "solve", "anonymise", "grade", "freeze", "unblind")
SCHEDULE = "schedule.sealed.json"
ModelCall = Callable[[Mapping[str, Any], list[dict[str, str]], int], Mapping[str, Any]]


@dataclass(frozen=True)
class Inputs:
    """Files the protocol reads. The ADOS prompt is supplied by the user and never bundled."""

    ados_prompt: Path = PROMPTS_DIR / "ados.txt"
    control_prompt: Path = PROMPTS_DIR / "control.txt"
    tasks_dir: Path = LADDER_DIR / "tasks"
    keys_dir: Path = KEYS_DIR


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Read the run configuration (model, sampling options, seeds, conditions)."""
    cfg: dict[str, Any] = json.loads((path or BLINDED_DIR / "config.json").read_text("utf-8"))
    return cfg


def sha256_file(path: Path | str) -> str:
    """Hex SHA-256 of a file."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def log(run: Path, msg: str) -> None:
    """Append a timestamped line to the run's audit log and echo it."""
    stamp = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(run / "audit.log", "a", encoding="utf-8") as handle:
        handle.write(f"{stamp}  {msg}\n")
    print(msg, flush=True)


def task_ids(tasks_dir: Path) -> list[str]:
    """Ids of the ladder tasks present on disk, in tier/task order."""
    return [
        f"tier{t}/task{m}"
        for t in range(1, 6)
        for m in range(1, 7)
        if (tasks_dir / f"tier{t}" / f"task{m}.md").exists()
    ]


def tier_of(task: str) -> int:
    """Tier number of a task id such as ``tier3/task2``."""
    return int(task.split("/")[0][4:])


def _read_task(tasks_dir: Path, task: str) -> str:
    return (tasks_dir / f"{task}.md").read_text("utf-8").strip()


# ------------------------------------------------------------------ init
def stage_init(
    run: Path, cfg: Mapping[str, Any], inp: Inputs, protocol: Path | None = None
) -> None:
    """Pre-register: write the manifest and the sealed schedule, log all hashes."""
    run.mkdir(parents=True, exist_ok=True)
    sched_path = run / SCHEDULE
    if sched_path.exists():
        raise SystemExit("already initialised")
    tids = task_ids(inp.tasks_dir)
    manifest = {t: sha256_file(inp.tasks_dir / f"{t}.md") for t in tids}
    (run / "task_manifest.json").write_text(json.dumps(manifest, indent=1), "utf-8")
    # Order and opaque ids are deliberately NOT reproducible.
    rng = random.Random(secrets.randbits(64))
    sched: list[dict[str, Any]] = []
    used: set[str] = set()
    for seed in cfg["seeds"]:
        conds = list(cfg["conditions"])
        rng.shuffle(conds)
        for cond in conds:
            order = list(tids)
            rng.shuffle(order)
            for task in order:
                oid = secrets.token_hex(5)
                while oid in used:
                    oid = secrets.token_hex(5)
                used.add(oid)
                sched.append(
                    {
                        "opaque_id": oid,
                        "cond": cond,
                        "task": task,
                        "seed": seed,
                        "order": len(sched),
                    }
                )
    sched_path.write_text(json.dumps(sched), "utf-8")
    for sub in ("raw", "anon", "anon_full"):
        (run / sub).mkdir(exist_ok=True)
    public_cfg = {k: v for k, v in cfg.items() if not k.startswith("_")}
    (run / "config.used.json").write_text(json.dumps(public_cfg, indent=1), "utf-8")
    log(run, f"INIT n_calls={len(sched)} conditions={list(cfg['conditions'])} seeds={cfg['seeds']}")
    if protocol is not None and protocol.exists():
        log(run, f"PREREG protocol_sha256={sha256_file(protocol)}")
    log(run, f"PREREG config_sha256={sha256_file(run / 'config.used.json')}")
    log(run, f"PREREG task_manifest_sha256={sha256_file(run / 'task_manifest.json')}")
    log(
        run,
        f"PREREG control_prompt_sha256={sha256_file(inp.control_prompt)} "
        f"bytes_control={inp.control_prompt.stat().st_size} "
        f"bytes_ados={inp.ados_prompt.stat().st_size}",
    )
    log(
        run,
        f"SEAL schedule_sealed_sha256={sha256_file(sched_path)}  (written before any model call)",
    )
    os.chmod(sched_path, 0o000)  # sealed until the unblind stage


# ------------------------------------------------------------------ solve
def ollama_chat(
    cfg: Mapping[str, Any], messages: list[dict[str, str]], seed: int
) -> Mapping[str, Any]:
    """Default model backend: one non-streaming ollama /api/chat call."""
    import requests

    opts = dict(cfg["options"])
    opts["seed"] = seed
    body = {
        "model": cfg["model"],
        "messages": messages,
        "stream": False,
        "options": opts,
        "keep_alive": "2h",
    }
    reply = requests.post(cfg["ollama_url"] + "/api/chat", json=body, timeout=3600)
    result: Mapping[str, Any] = reply.json()
    return result


def stage_solve(
    run: Path,
    cfg: Mapping[str, Any],
    inp: Inputs,
    call_model: ModelCall = ollama_chat,
    retry_sleep: float = 5.0,
) -> None:
    """Run the model on every scheduled call that has no output yet (resumable)."""
    sched_path = run / SCHEDULE
    os.chmod(sched_path, 0o600)
    sched = json.loads(sched_path.read_text("utf-8"))  # needed to pick each call's system prompt
    os.chmod(sched_path, 0o000)
    keys = inp.keys_dir
    old_mode = keys.stat().st_mode
    os.chmod(keys, 0o000)  # answer keys unreadable while solving
    try:
        log(
            run,
            "SOLVE start; answer-key directory locked (chmod 000); solver receives system "
            "prompt + task text only",
        )
        prompts = {
            "ados": inp.ados_prompt.read_text("utf-8") if "ados" in cfg["conditions"] else None,
            "control": inp.control_prompt.read_text("utf-8"),
            "base": None,
        }
        wrapper = cfg["user_wrapper"]
        max_tier = cfg.get("max_tier", 5)
        todo = [
            s
            for s in sched
            if tier_of(s["task"]) <= max_tier
            and s["cond"] in cfg["conditions"]
            and s["seed"] in cfg["seeds"]
            and not (run / "raw" / f"{s['opaque_id']}.json").exists()
        ]
        log(run, f"SOLVE todo={len(todo)}")
        lock = threading.Lock()

        def one(s: Mapping[str, Any]) -> None:
            system = prompts[s["cond"]]
            messages: list[dict[str, str]] = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append(
                {"role": "user", "content": wrapper + _read_task(inp.tasks_dir, s["task"])}
            )
            for _attempt in range(3):
                try:
                    t0 = time.time()
                    r = call_model(cfg, messages, s["seed"])
                    rec = {
                        "opaque_id": s["opaque_id"],
                        "task": s["task"],
                        "seed": s["seed"],
                        "response": r["message"]["content"],
                        "tok_in": r.get("prompt_eval_count"),
                        "tok_out": r.get("eval_count"),
                        "finish": r.get("done_reason"),
                        "secs": round(time.time() - t0, 1),
                    }
                    (run / "raw" / f"{s['opaque_id']}.json").write_text(json.dumps(rec), "utf-8")
                    with lock:
                        print(
                            f"done {s['order']:>3} {rec['tok_out']} tok {rec['secs']}s {rec['finish']}",
                            flush=True,
                        )
                    return
                except Exception as exc:  # noqa: BLE001 - identical retry policy for every condition
                    with lock:
                        print("retry", s["order"], repr(exc)[:100], flush=True)
                    time.sleep(retry_sleep)

        with ThreadPoolExecutor(cfg.get("workers", 1)) as pool:
            list(pool.map(one, todo))
        log(run, f"SOLVE end raw_outputs={len(list((run / 'raw').iterdir()))}/{len(sched)}")
    finally:
        os.chmod(keys, old_mode if old_mode & 0o700 else 0o700)


# ------------------------------------------------------------------ anonymise
WORD = re.compile(r"[A-Za-z][A-Za-z_\-]{3,}")
IDENT = re.compile(r"`[^`\n]{2,40}`|\b[A-Z][a-z]+[A-Z][A-Za-z]+\b|\b[a-z]+_[a-z_]+\b|\b[A-Z]{3,}\b")


def sys_distinct_terms(
    ados_text: str, control_text: str, task_text: str
) -> tuple[set[str], set[str]]:
    """Words used by exactly one of the two system prompts (and not in the tasks), plus identifiers."""
    wa = {w.lower() for w in WORD.findall(ados_text)}
    wb = {w.lower() for w in WORD.findall(control_text)}
    wt = {w.lower() for w in WORD.findall(task_text)}
    idents = set(IDENT.findall(ados_text)) | set(IDENT.findall(control_text))
    return (wa ^ wb) - wt, idents


def redact(text: str, terms: set[str], idents: set[str]) -> str:
    """Replace prompt-distinctive identifiers and words by ``[X]``."""
    for item in sorted(idents, key=len, reverse=True):
        text = text.replace(item, "[X]")
    return WORD.sub(lambda m: "[X]" if m.group(0).lower() in terms else m.group(0), text)


def stage_anonymise(run: Path, cfg: Mapping[str, Any], inp: Inputs) -> None:
    """Write grader-visible records and the redacted full-text copies (audit only)."""
    all_text = (
        "\n".join(_read_task(inp.tasks_dir, t) for t in task_ids(inp.tasks_dir))
        + cfg["user_wrapper"]
    )
    terms, idents = sys_distinct_terms(
        inp.ados_prompt.read_text("utf-8"), inp.control_prompt.read_text("utf-8"), all_text
    )
    count = 0
    for path in sorted((run / "raw").iterdir()):
        rec = json.loads(path.read_text("utf-8"))
        answer = grade.extract_answer(rec["response"])
        # Grader-visible: opaque id, task id, extracted answer. No seed, tokens, timing or reasoning.
        anon = {"opaque_id": rec["opaque_id"], "task": rec["task"], "answer": answer}
        (run / "anon" / path.name).write_text(json.dumps(anon), "utf-8")
        (run / "anon_full" / f"{rec['opaque_id']}.txt").write_text(
            redact(rec["response"], terms, idents), "utf-8"
        )
        count += 1
    log(
        run,
        f"ANONYMISE records={count} redaction_terms={len(terms)} "
        f"redaction_identifiers={len(idents)} (term lists not saved)",
    )


# ------------------------------------------------------------------ grade / freeze
def stage_grade(run: Path, cfg: Mapping[str, Any], inp: Inputs) -> None:
    """Grade anonymised records against the private keys. Never opens the sealed schedule."""
    os.chmod(inp.keys_dir, 0o700)
    keys = grade.load_keys(inp.keys_dir)
    out: dict[str, dict[str, Any]] = {}
    for path in sorted((run / "anon").iterdir()):
        rec = json.loads(path.read_text("utf-8"))
        text = None if rec["answer"] is None else f"ANSWER: {rec['answer']}"
        ok, _info = grade.grade_one(keys[rec["task"]], text, inp.keys_dir)
        status = "ok" if rec["answer"] is not None else "no_answer_line"
        out[rec["opaque_id"]] = {"task": rec["task"], "correct": bool(ok), "status": status}
    target = run / "scores.json"
    if target.exists():
        raise SystemExit("scores.json exists (frozen?)")
    target.write_text(json.dumps(out, sort_keys=True, indent=0), "utf-8")
    n_ok = sum(v["correct"] for v in out.values())
    log(run, f"GRADE n={len(out)} correct={n_ok} (condition labels not consulted)")


def stage_freeze(run: Path, cfg: Mapping[str, Any], inp: Inputs) -> None:
    """Record the SHA-256 of scores.json before any unblinding and make the file read-only."""
    target = run / "scores.json"
    digest = sha256_file(target)
    log(run, f"FREEZE scores_sha256={digest}  (recorded BEFORE unblinding)")
    (run / "scores.frozen.sha256").write_text(digest + "\n", "utf-8")
    os.chmod(target, 0o444)
    try:
        subprocess.run(
            ["ots", "stamp", str(run / "scores.frozen.sha256")],
            check=True,
            capture_output=True,
            timeout=120,
        )
        log(
            run,
            "FREEZE OpenTimestamps stamp requested for scores.frozen.sha256 "
            "(pending until Bitcoin-confirmed)",
        )
    except (OSError, subprocess.SubprocessError) as exc:
        log(run, f"FREEZE ots stamp unavailable: {type(exc).__name__}")


# ------------------------------------------------------------------ unblind
def stage_unblind(run: Path, cfg: Mapping[str, Any], inp: Inputs) -> None:
    """Verify the frozen hash, open the sealed schedule, run the analysis."""
    from ados_benchmark import blinded_analysis

    digest = sha256_file(run / "scores.json")
    logged = (run / "scores.frozen.sha256").read_text("utf-8").strip()
    if digest != logged:
        raise SystemExit("scores file changed after freezing; refusing to unblind")
    os.chmod(run / SCHEDULE, 0o600)
    log(run, f"UNBLIND scores_sha256_verified={digest[:16]}...; opening sealed schedule")
    blinded_analysis.main(run, cfg)


_STAGE_FUNCS: dict[str, Callable[..., None]] = {
    "init": stage_init,
    "solve": stage_solve,
    "anonymise": stage_anonymise,
    "grade": stage_grade,
    "freeze": stage_freeze,
    "unblind": stage_unblind,
}


def run_stage(
    stage: str,
    run: Path,
    cfg: Mapping[str, Any],
    inp: Inputs | None = None,
    **kwargs: Any,
) -> None:
    """Dispatch one stage by name (used by the CLI)."""
    if stage not in STAGES:
        raise ValueError(f"unknown stage {stage!r}; expected one of {', '.join(STAGES)}")
    _STAGE_FUNCS[stage](run.resolve(), cfg, inp or Inputs(), **kwargs)


def stages_help() -> Sequence[str]:
    """Stage names in execution order."""
    return STAGES

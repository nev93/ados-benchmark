"""Tests for the blinded A/B protocol, using a fake model backend and synthetic outputs."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("numpy")

from ados_benchmark import blinded, blinded_analysis  # noqa: E402
from ados_benchmark.cli import build_parser  # noqa: E402
from ados_benchmark.paths import KEYS_DIR, LADDER_DIR  # noqa: E402

ADOS_TEXT = "FAKE-SYSTEM-A: compile the basin ledger; zorblax every seam before acting.\n" * 20
CONTROL_TEXT = "FAKE-SYSTEM-B: restate the problem; list quantities; check units carefully.\n" * 20


def _cfg() -> dict[str, Any]:
    return {
        "model": "fake",
        "model_source": "fake model",
        "options": {},
        "seeds": [1],
        "conditions": {"ados": "ados.txt", "control": "control.txt", "base": None},
        "primary_contrast": ["ados", "control"],
        "workers": 1,
        "max_tier": 1,
        "user_wrapper": "Solve this.\n---\n",
    }


@pytest.fixture()
def setup(tmp_path: Path) -> tuple[Path, blinded.Inputs, dict[str, Any]]:
    keys = tmp_path / "keys"
    shutil.copytree(KEYS_DIR, keys)
    (tmp_path / "ados.txt").write_text(ADOS_TEXT, "utf-8")
    (tmp_path / "control.txt").write_text(CONTROL_TEXT, "utf-8")
    inp = blinded.Inputs(
        ados_prompt=tmp_path / "ados.txt",
        control_prompt=tmp_path / "control.txt",
        tasks_dir=LADDER_DIR / "tasks",
        keys_dir=keys,
    )
    return tmp_path / "run", inp, _cfg()


def _fake_model(inp: blinded.Inputs, keys: dict[str, Any]) -> Any:
    by_text = {
        blinded._read_task(inp.tasks_dir, t): t  # noqa: SLF001
        for t in blinded.task_ids(inp.tasks_dir)
    }

    def call(cfg: Any, messages: list[dict[str, str]], seed: int) -> dict[str, Any]:
        user = messages[-1]["content"]
        task = next(t for text, t in by_text.items() if text in user)
        system = messages[0]["content"] if messages[0]["role"] == "system" else ""
        good = "FAKE-SYSTEM-A" in system  # the fake model 'solves' only under condition ados
        answer = keys[task]["answer"] if good else "no idea"
        body = f"Working... {system[:12]}\nANSWER: {answer}"
        return {
            "message": {"content": body},
            "prompt_eval_count": 10,
            "eval_count": 20,
            "done_reason": "stop",
        }

    return call


def _run_all(run: Path, inp: blinded.Inputs, cfg: dict[str, Any]) -> None:
    blinded.run_stage("init", run, cfg, inp)
    keys = json.loads((inp.keys_dir / "answers.json").read_text("utf-8"))
    blinded.run_stage("solve", run, cfg, inp, call_model=_fake_model(inp, keys), retry_sleep=0)
    for stage in ("anonymise", "grade", "freeze"):
        blinded.run_stage(stage, run, cfg, inp)


def test_init_seals_the_schedule_and_logs_hashes_first(setup: Any) -> None:
    run, inp, cfg = setup
    blinded.run_stage("init", run, cfg, inp)
    sched = run / blinded.SCHEDULE
    if os.geteuid() != 0:
        assert not os.access(sched, os.R_OK)
    log = (run / "audit.log").read_text("utf-8")
    assert "PREREG task_manifest_sha256=" in log
    assert "SEAL schedule_sealed_sha256=" in log
    assert "bytes_ados=" in log
    with pytest.raises(SystemExit):
        blinded.run_stage("init", run, cfg, inp)  # a run cannot be re-initialised


def test_pipeline_blinds_grader_and_freezes_before_unblinding(setup: Any) -> None:
    run, inp, cfg = setup
    _run_all(run, inp, cfg)
    # Grader-visible records carry nothing but id, task and answer.
    anon = [json.loads(p.read_text("utf-8")) for p in (run / "anon").iterdir()]
    assert len(anon) == 18
    assert all(set(a) == {"opaque_id", "task", "answer"} for a in anon)
    assert len({a["opaque_id"] for a in anon}) == 18
    assert all("FAKE-SYSTEM" not in json.dumps(a) for a in anon)
    # Raw outputs are keyed by opaque id and contain no condition label.
    raw = [json.loads(p.read_text("utf-8")) for p in (run / "raw").iterdir()]
    assert all("cond" not in r for r in raw)
    # Redacted text no longer contains the prompt-distinctive terms.
    redacted = "".join(p.read_text("utf-8") for p in (run / "anon_full").iterdir())
    assert "zorblax" not in redacted
    # Keys directory is usable again after solving; scores are frozen and hashed.
    assert os.access(inp.keys_dir, os.R_OK)
    assert not os.access(run / "scores.json", os.W_OK) or os.geteuid() == 0
    frozen = (run / "scores.frozen.sha256").read_text("utf-8").strip()
    assert frozen == blinded.sha256_file(run / "scores.json")
    log = (run / "audit.log").read_text("utf-8")
    assert log.index("SOLVE start") < log.index("GRADE n=") < log.index("FREEZE scores_sha256=")
    assert "UNBLIND" not in log

    blinded.run_stage("unblind", run, cfg, inp)
    res = json.loads((run / "results.json").read_text("utf-8"))
    assert res["conditions"]["ados"]["correct"] == 6
    assert res["conditions"]["control"]["correct"] == 0
    assert res["contrasts"]["ados-control"]["better"] == 6
    assert (run / "results.md").read_text("utf-8").startswith("# Results")
    log = (run / "audit.log").read_text("utf-8")
    assert log.index("FREEZE scores_sha256=") < log.index("UNBLIND scores_sha256_verified=")


def test_unblind_refuses_when_scores_changed_after_freeze(setup: Any) -> None:
    run, inp, cfg = setup
    _run_all(run, inp, cfg)
    scores = run / "scores.json"
    scores.chmod(0o644)
    data = json.loads(scores.read_text("utf-8"))
    first = next(iter(data))
    data[first]["correct"] = not data[first]["correct"]
    scores.write_text(json.dumps(data, sort_keys=True, indent=0), "utf-8")
    with pytest.raises(SystemExit, match="changed after freezing"):
        blinded.run_stage("unblind", run, cfg, inp)
    if os.geteuid() != 0:
        assert not os.access(run / blinded.SCHEDULE, os.R_OK)  # still sealed


def test_incomplete_seed_blocks_are_excluded(setup: Any) -> None:
    run, inp, cfg = setup
    blinded.run_stage("init", run, cfg, inp)
    keys = json.loads((inp.keys_dir / "answers.json").read_text("utf-8"))
    blinded.run_stage("solve", run, cfg, inp, call_model=_fake_model(inp, keys), retry_sleep=0)
    next((run / "raw").iterdir()).unlink()  # one output missing -> the block is incomplete
    for stage in ("anonymise", "grade", "freeze"):
        blinded.run_stage(stage, run, cfg, inp)
    blinded.run_stage("unblind", run, cfg, inp)
    res = json.loads((run / "results.json").read_text("utf-8"))
    assert res["seeds"] == []
    assert res["n_outputs"] == 0


def test_stats_helpers() -> None:
    lo, hi = blinded_analysis.wilson(0, 10)
    assert lo == pytest.approx(0, abs=1e-9) and 0.2 < hi < 0.4
    assert blinded_analysis.signflip_p([0.0] * 10, draws=2000) == pytest.approx(1.0)
    assert blinded_analysis.signflip_p([1.0] * 12, draws=20000) < 0.01
    lo, hi = blinded_analysis.boot_ci([1.0, 1.0, 1.0], draws=500)
    assert lo == hi == 1.0


def test_redaction_removes_terms_distinct_to_one_prompt() -> None:
    terms, idents = blinded.sys_distinct_terms(ADOS_TEXT, CONTROL_TEXT, "units quantities")
    assert "zorblax" in terms and "basin" in terms
    assert "units" not in terms  # words appearing in the tasks are kept
    out = blinded.redact("We zorblax the basin and check units.", terms, idents)
    assert "zorblax" not in out and "basin" not in out and "units" in out


def test_cli_exposes_the_blinded_stages() -> None:
    args = build_parser().parse_args(["blinded", "grade", "--run", "runs/x"])
    assert args.stage == "grade" and args.run == Path("runs/x")
    with pytest.raises(SystemExit):
        build_parser().parse_args(["blinded", "unknown-stage", "--run", "r"])


def test_conditions_and_seeds_not_in_config_are_not_run(setup: Any) -> None:
    run, inp, cfg = setup
    cfg = dict(cfg, conditions={"ados": "ados.txt", "control": "control.txt"})
    full = dict(cfg, conditions={"ados": "x", "control": "x", "base": None}, seeds=[1, 2])
    blinded.run_stage("init", run, full, inp)
    keys = json.loads((inp.keys_dir / "answers.json").read_text("utf-8"))
    blinded.run_stage("solve", run, cfg, inp, call_model=_fake_model(inp, keys), retry_sleep=0)
    assert len(list((run / "raw").iterdir())) == 12  # 6 tier-1 tasks x 2 conditions x seed 1

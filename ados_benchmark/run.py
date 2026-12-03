"""Run models against the Phase 0 suite under matched conditions.

Supported model prefixes: `ollama:`, `openai:`, `xai:`, `openrouter:`,
`together:`, `anthropic:`. API keys are read from the environment, never
from files in this repository.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import requests

from ados_benchmark.paths import PROMPTS_DIR, REPO_ROOT, SUITE_PATH
from ados_benchmark.tasks import last_answer, verify

# Condition name -> prompt file relative to the prompts directory (None = no system prompt).
CONDITIONS: dict[str, str | None] = {
    "base": None,
    "cot": "cot.txt",
    "discovery": "discovery.txt",
    "control": "control.txt",
    "ados": "ados.txt",
}

# USD per 1M tokens (input, output). Local Ollama is free; fill in API models as needed.
PRICE: dict[str, tuple[float, float]] = {"ollama": (0.0, 0.0)}

_OPENAI_COMPAT = {
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    "xai": ("https://api.x.ai/v1", "XAI_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "together": ("https://api.together.xyz/v1", "TOGETHER_API_KEY"),
}


def load_prompt(cond: str) -> str | None:
    """Return the system prompt for `cond`, or None for `base`.

    Raises:
        FileNotFoundError: A required prompt file is missing (e.g. `ados.txt`,
            which is not bundled). See `prompts/README.md`.
        KeyError: Unknown condition name.
    """
    rel = CONDITIONS[cond]
    if rel is None:
        return None
    path = PROMPTS_DIR / rel
    if not path.is_file():
        raise FileNotFoundError(
            f"prompt file missing for condition {cond!r}: {path}. "
            "For the ADOS condition, place the prompt at prompts/ados.txt "
            "(see prompts/README.md)."
        )
    return path.read_text(encoding="utf-8")


def call(
    model: str,
    system: str | None,
    user: str,
    max_tokens: int,
    seed: int,
    temp: float,
) -> tuple[str, int, int, float, str | None]:
    """Call `model` and return (text, prompt_tokens, completion_tokens, seconds, finish)."""
    messages: list[dict[str, str]] = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": user}
    ]
    provider, name = model.split(":", 1)
    t0 = time.time()
    if provider == "ollama":
        payload = {
            "model": name,
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": max_tokens,
                "seed": seed,
                "temperature": temp,
                "num_ctx": 4096,
                "num_thread": 8,
            },
        }
        response = requests.post(
            "http://localhost:11434/api/chat", json=payload, timeout=900
        ).json()
        return (
            response["message"]["content"],
            int(response.get("prompt_eval_count", 0)),
            int(response.get("eval_count", 0)),
            time.time() - t0,
            response.get("done_reason"),
        )
    if provider in _OPENAI_COMPAT:
        base, key_name = _OPENAI_COMPAT[provider]
        key = os.environ[key_name]
        response = requests.post(
            base + "/chat/completions",
            headers={"Authorization": "Bearer " + key},
            json={
                "model": name,
                "messages": messages,
                "max_tokens": max_tokens,
                "seed": seed,
                "temperature": temp,
            },
            timeout=900,
        ).json()
        choice = response["choices"][0]
        usage = response.get("usage", {})
        return (
            choice["message"]["content"],
            int(usage.get("prompt_tokens", 0)),
            int(usage.get("completion_tokens", 0)),
            time.time() - t0,
            choice.get("finish_reason"),
        )
    if provider == "anthropic":
        body: dict[str, Any] = {
            "model": name,
            "max_tokens": max_tokens,
            "temperature": temp,
            "messages": messages[-1:],
        }
        if system:
            body["system"] = system
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": os.environ["ANTHROPIC_API_KEY"],
                "anthropic-version": "2023-06-01",
            },
            json=body,
            timeout=900,
        ).json()
        text = "".join(block.get("text", "") for block in response["content"])
        usage = response["usage"]
        return (
            text,
            int(usage["input_tokens"]),
            int(usage["output_tokens"]),
            time.time() - t0,
            response.get("stop_reason"),
        )
    raise ValueError(f"unknown model prefix {provider!r}")


def run_eval(
    models: Sequence[str],
    conds: Sequence[str],
    seeds: Sequence[int],
    *,
    max_tokens: int = 1024,
    temp: float = 0.6,
    limit: int = 0,
    families: Sequence[str] | None = None,
    out: Path = Path("results.jsonl"),
    suite_path: Path = SUITE_PATH,
) -> Path:
    """Run every model × condition × seed × task and append JSONL records to `out`."""
    for cond in conds:
        if cond not in CONDITIONS:
            raise SystemExit(f"unknown condition {cond!r}; known: {list(CONDITIONS)}")
        load_prompt(cond)  # fail early if a prompt file is missing

    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    if families:
        suite = [task for task in suite if task["family"] in families]
    if limit:
        order = list(dict.fromkeys(task["family"] for task in suite))
        suite = [
            task
            for family in order
            for task in [row for row in suite if row["family"] == family][:limit]
        ]

    done: set[tuple[Any, ...]] = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            done.add((rec["model"], rec["cond"], rec["seed"], rec["task"]))

    prompts = {cond: load_prompt(cond) for cond in conds}
    with out.open("a", encoding="utf-8") as handle:
        for model in models:
            for cond in conds:
                system = prompts[cond]
                for seed in seeds:
                    for task in suite:
                        key = (model, cond, seed, task["id"])
                        if key in done:
                            continue
                        try:
                            text, tok_in, tok_out, secs, finish = call(
                                model, system, task["prompt"], max_tokens, seed, temp
                            )
                        except Exception as exc:  # noqa: BLE001 — log and continue a long run
                            print("ERR", model, cond, seed, task["id"], exc, flush=True)
                            continue
                        ok = verify(task, text)
                        rec = {
                            "model": model,
                            "cond": cond,
                            "seed": seed,
                            "task": task["id"],
                            "family": task["family"],
                            "ok": ok,
                            "answer": last_answer(text),
                            "tok_in": tok_in,
                            "tok_out": tok_out,
                            "secs": round(secs, 1),
                            "finish": finish,
                            "max_tokens": max_tokens,
                            "temp": temp,
                            "response": text,
                        }
                        handle.write(json.dumps(rec) + "\n")
                        handle.flush()
                        print(
                            model,
                            cond,
                            seed,
                            task["id"],
                            "OK" if ok else "--",
                            tok_out,
                            f"{secs:.0f}s",
                            finish,
                            flush=True,
                        )
    return out


def build_run_parser(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """Add `run` flags to `parser` and return it."""
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--conds", nargs="+", default=list(CONDITIONS))
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    parser.add_argument("--max_tokens", type=int, default=1024)
    parser.add_argument("--temp", type=float, default=0.6)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--families", nargs="*")
    parser.add_argument("--out", default="results.jsonl")
    parser.add_argument("--suite", type=Path, default=SUITE_PATH)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI for `python -m ados_benchmark run` (also used by the top-level shim)."""
    parser = build_run_parser(argparse.ArgumentParser(description=__doc__))
    args = parser.parse_args(argv)
    os.chdir(REPO_ROOT)
    run_eval(
        args.models,
        args.conds,
        args.seeds,
        max_tokens=args.max_tokens,
        temp=args.temp,
        limit=args.limit,
        families=args.families,
        out=Path(args.out),
        suite_path=args.suite,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

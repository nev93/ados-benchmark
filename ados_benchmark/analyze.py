"""Summarise a results JSONL file: pass rates, bootstrap CIs, paired lifts."""

from __future__ import annotations

import argparse
import collections
import csv
import json
import random
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from ados_benchmark.run import PRICE

BOOTSTRAP_N = 2000
BASELINES = ("base", "cot", "discovery", "control")


def records_from_jsonl(path: Path) -> list[dict[str, Any]]:
    """Load one JSON object per line from `path`."""
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def by_task(rows: Iterable[dict[str, Any]]) -> dict[str, float]:
    """Mean pass rate per task id."""
    grouped: dict[str, list[bool]] = collections.defaultdict(list)
    for row in rows:
        grouped[row["task"]].append(bool(row["ok"]))
    return {task: sum(vals) / len(vals) for task, vals in grouped.items()}


def bootstrap_ci(
    vals: Sequence[float], rng: random.Random, draws: int = BOOTSTRAP_N
) -> tuple[float, float]:
    """Return a 95% percentile bootstrap CI of the mean of `vals`."""
    if not vals:
        return (0.0, 0.0)
    samples = sorted(sum(rng.choice(vals) for _ in vals) / len(vals) for _ in range(draws))
    return samples[int(0.025 * draws)], samples[int(0.975 * draws)]


def write_csv(rows: Sequence[dict[str, Any]], path: Path) -> None:
    """Write `rows` to `path`, dropping the raw `response` column."""
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = [key for key in rows[0] if key != "response"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in fields})


def summarise(rows: Sequence[dict[str, Any]], *, seed: int = 0) -> str:
    """Return a Markdown summary table of `rows`."""
    rng = random.Random(seed)
    lines = [
        "| model | cond | n | pass | 95% CI | truncated | mean tok in/out | out-tok per solve | $ per solve |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    groups: dict[tuple[str, str], list[dict[str, Any]]] = collections.defaultdict(list)
    for row in rows:
        groups[(row["model"], row["cond"])].append(row)
    for (model, cond), group in sorted(groups.items()):
        task_rates = by_task(group)
        rate = sum(row["ok"] for row in group) / len(group)
        lo, hi = bootstrap_ci(list(task_rates.values()), rng)
        truncated = sum(row["finish"] in ("length", "max_tokens") for row in group) / len(group)
        tok_in = sum(row["tok_in"] for row in group)
        tok_out = sum(row["tok_out"] for row in group)
        solved = sum(row["ok"] for row in group)
        pin, pout = PRICE.get(model.split(":")[0], PRICE.get(model, (0.0, 0.0)))
        cost = (tok_in * pin + tok_out * pout) / 1e6
        out_per = tok_out / solved if solved else float("inf")
        cost_per = cost / solved if solved else float("nan")
        lines.append(
            f"| {model} | {cond} | {len(group)} | {rate:.1%} | {lo:.0%}–{hi:.0%} | "
            f"{truncated:.0%} | {tok_in / len(group):.0f}/{tok_out / len(group):.0f} | "
            f"{out_per:.0f} | {cost_per:.4f} |"
        )

    lines += [
        "",
        "Paired lift (ADOS minus baseline), bootstrap over tasks:",
        "| model | vs | lift | 95% CI |",
        "|---|---|---|---|",
    ]
    models = sorted({row["model"] for row in rows})
    for model in models:
        ados = by_task(groups.get((model, "ados"), []))
        for cond in BASELINES:
            base = by_task(groups.get((model, cond), []))
            shared = sorted(set(ados) & set(base))
            if not shared:
                continue
            deltas = [ados[key] - base[key] for key in shared]
            lo, hi = bootstrap_ci(deltas, rng)
            lines.append(
                f"| {model} | {cond} | {sum(deltas) / len(deltas):+.1%} | {lo:+.0%} to {hi:+.0%} |"
            )

    lines += ["", "Per-family pass rate:"]
    family: dict[tuple[str, str, str], list[bool]] = collections.defaultdict(list)
    for row in rows:
        family[(row["model"], row["cond"], row["family"])].append(bool(row["ok"]))
    for key, vals in sorted(family.items()):
        lines.append(f"- {key[0]} {key[1]} {key[2]}: {sum(vals)}/{len(vals)}")

    lines += ["", "Failure examples (ADOS):"]
    failures = [row for row in rows if row["cond"] == "ados" and not row["ok"]][:5]
    if not failures:
        lines.append("(none in this file)")
    for row in failures:
        snippet = (row.get("response") or "")[-300:].replace("\n", " ⏎ ")
        answer = (row.get("answer") or "")[:80]
        lines.append(
            f"- {row['model']} {row['task']} seed{row['seed']} "
            f"finish={row['finish']} answer={answer!r} :: {snippet}"
        )
    return "\n".join(lines) + "\n"


def analyse_file(path: Path) -> str:
    """Write `<stem>.csv` and `<stem>_summary.md` next to `path` and return the summary."""
    rows = records_from_jsonl(path)
    write_csv(rows, path.with_suffix(".csv"))
    text = summarise(rows)
    path.with_name(path.stem + "_summary.md").write_text(text, encoding="utf-8")
    return text


def main(argv: Sequence[str] | None = None) -> int:
    """CLI for `python -m ados_benchmark analyze`."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="?", default="results.jsonl", type=Path)
    args = parser.parse_args(argv)
    print(analyse_file(args.results), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

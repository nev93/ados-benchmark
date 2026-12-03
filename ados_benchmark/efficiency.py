"""Inference-efficiency metrics: tokens, latency, cost, and accuracy per 1k tokens.

Reads the JSONL records written by ``ados_benchmark run`` and, after unblinding,
a ``blinded-ab`` run directory. Token counts and wall-clock latency are taken
from the logs when present (``tok_in``, ``tok_out``, ``secs``). If a record has
no counts, they are estimated and the report says so.

This module never opens a sealed blinding schedule. Condition labels are joined
only when a run has already been unblinded (``results.json`` is present).
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import statistics
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

BOOTSTRAP_N = 2000
SEALED_SCHEDULE = "schedule.sealed.json"
UNLABELLED = "unlabelled"

# USD per 1 million input/output tokens. Local Ollama is free. Other backends
# are unpriced unless the user passes --prices; cost is then reported as n/a.
DEFAULT_PRICES: dict[str, tuple[float, float]] = {
    "ollama": (0.0, 0.0),
}


@dataclass(frozen=True)
class CallRecord:
    """One model call, with logged or estimated token/latency fields."""

    model: str
    cond: str
    task: str
    seed: Any
    ok: bool | None
    tok_in: int | None
    tok_out: int | None
    secs: float | None
    finish: str | None = None
    family: str | None = None
    token_source: str = "logged"  # "logged" | "estimated" | "missing"
    opaque_id: str | None = None

    @property
    def tok_total(self) -> int | None:
        if self.tok_in is None or self.tok_out is None:
            return None
        return int(self.tok_in) + int(self.tok_out)


@dataclass
class ConditionStats:
    """Aggregated efficiency metrics for one (model, condition) group."""

    model: str
    cond: str
    n: int
    n_solved: int
    accuracy: float
    accuracy_ci: tuple[float | None, float | None]
    mean_tok_in: float | None
    mean_tok_out: float | None
    mean_tok_total: float | None
    mean_secs: float | None
    tokens_per_solved: float | None
    tokens_per_solved_ci: tuple[float | None, float | None]
    latency_per_solved: float | None
    latency_per_solved_ci: tuple[float | None, float | None]
    cost_usd: float | None
    cost_per_correct: float | None
    cost_per_correct_ci: tuple[float | None, float | None]
    accuracy_per_1k_tokens: float | None
    accuracy_per_1k_tokens_ci: tuple[float | None, float | None]
    token_source: str
    n_token_estimated: int
    n_token_missing: int
    priced: bool
    hypothetical_cost_usd: float | None = None
    hypothetical_cost_per_correct: float | None = None
    hypothetical_cost_per_correct_ci: tuple[float | None, float | None] = (None, None)
    hypothetical_rate: tuple[float, float] | None = None
    notes: list[str] = field(default_factory=list)


def estimate_tokens(text: str, *, encoding_name: str = "cl100k_base") -> tuple[int, str]:
    """Return ``(count, method)`` for ``text``.

    Uses ``tiktoken``'s ``cl100k_base`` encoding when that package is installed;
    otherwise a 4-characters-per-token heuristic. The method string is meant to
    be shown in the report so estimated counts are never silent.
    """
    if not text:
        return 0, "estimated:empty"
    try:
        import tiktoken

        enc = tiktoken.get_encoding(encoding_name)
        return len(enc.encode(text)), f"estimated:tiktoken:{encoding_name}"
    except Exception:  # noqa: BLE001 — optional dep or encoding missing
        return max(1, (len(text) + 3) // 4), "estimated:chars/4"


def load_prices(path: Path | None = None) -> dict[str, tuple[float, float]]:
    """Load a price table. Values are USD per 1M (input, output) tokens."""
    prices = dict(DEFAULT_PRICES)
    if path is None:
        return prices
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"price table must be a JSON object: {path}")
    for key, value in raw.items():
        prices[str(key)] = _parse_price_value(value)
    return prices


def _parse_price_value(value: Any) -> tuple[float, float]:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return float(value[0]), float(value[1])
    if isinstance(value, dict):
        return float(value["input_per_mtok"]), float(value["output_per_mtok"])
    raise ValueError(
        f"price entry must be [in, out] or an object with input_per_mtok/output_per_mtok: {value!r}"
    )


def price_for(model: str, prices: Mapping[str, tuple[float, float]]) -> tuple[float, float] | None:
    """Return (input, output) USD/1M for ``model``, or None if unpriced."""
    if model in prices:
        return prices[model]
    provider = model.split(":", 1)[0] if ":" in model else model
    if provider in prices:
        return prices[provider]
    return None


def cost_usd(record: CallRecord, prices: Mapping[str, tuple[float, float]]) -> float | None:
    """Dollar cost of one call, or None if the model is unpriced or tokens are missing."""
    pair = price_for(record.model, prices)
    if pair is None or record.tok_in is None or record.tok_out is None:
        return None
    pin, pout = pair
    return (record.tok_in * pin + record.tok_out * pout) / 1e6


def records_from_jsonl(path: Path) -> list[CallRecord]:
    """Load ``ados_benchmark run`` JSONL records (one object per line)."""
    rows = [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    return [record_from_mapping(row) for row in rows]


def record_from_mapping(row: Mapping[str, Any]) -> CallRecord:
    """Build a ``CallRecord`` from a runner or blinded raw/joined dict."""
    tok_in = _maybe_int(row.get("tok_in", row.get("prompt_tokens", row.get("input_tokens"))))
    tok_out = _maybe_int(row.get("tok_out", row.get("completion_tokens", row.get("output_tokens"))))
    source = "logged"
    if tok_in is None or tok_out is None:
        prompt = _join_text(row, ("prompt", "user", "system", "input"))
        response = _join_text(row, ("response", "text", "content", "output", "completion"))
        if tok_in is None and prompt:
            tok_in, src_in = estimate_tokens(prompt)
            source = src_in
        if tok_out is None and response:
            tok_out, src_out = estimate_tokens(response)
            source = src_out if source == "logged" else source
        if source == "logged":
            source = "missing"

    ok = row.get("ok")
    if ok is None and "correct" in row:
        ok = bool(row["correct"])
    elif ok is not None:
        ok = bool(ok)

    cond = row.get("cond") or row.get("condition") or UNLABELLED
    model = str(row.get("model") or row.get("model_source") or "")
    return CallRecord(
        model=model,
        cond=str(cond),
        task=str(row.get("task") or row.get("task_id") or ""),
        seed=row.get("seed"),
        ok=ok,
        tok_in=tok_in,
        tok_out=tok_out,
        secs=_maybe_float(row.get("secs", row.get("latency", row.get("seconds")))),
        finish=row.get("finish") or row.get("finish_reason") or row.get("stop_reason"),
        family=row.get("family"),
        token_source=source,
        opaque_id=row.get("opaque_id"),
    )


def _maybe_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def _maybe_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _join_text(row: Mapping[str, Any], keys: Sequence[str]) -> str:
    parts = [str(row[key]) for key in keys if row.get(key)]
    return "\n".join(parts)


def load_blinded_run(run: Path) -> list[CallRecord]:
    """Load raw outputs from a blinded-ab run directory.

    Condition labels are joined only when ``results.json`` exists, which is
    written at the unblind stage. The sealed schedule is never opened before
    that, even if the file happens to be readable.
    """
    run = run.resolve()
    raw_dir = run / "raw"
    if not raw_dir.is_dir():
        raise FileNotFoundError(f"no raw/ directory in blinded run: {run}")

    raw: dict[str, dict[str, Any]] = {}
    for path in sorted(raw_dir.glob("*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        raw[str(rec.get("opaque_id") or path.stem)] = rec

    model = _model_from_run(run)
    unblinded = (run / "results.json").is_file()
    schedule = _read_unblinded_schedule(run) if unblinded else None
    scores = _read_scores(run)

    records: list[CallRecord] = []
    if schedule is not None:
        for entry in schedule:
            oid = str(entry["opaque_id"])
            if oid not in raw:
                continue
            row = dict(raw[oid])
            row.setdefault("model", model)
            row["cond"] = entry.get("cond") or entry.get("condition") or UNLABELLED
            row.setdefault("task", entry.get("task"))
            row.setdefault("seed", entry.get("seed"))
            if oid in scores:
                row["correct"] = scores[oid].get("correct")
                row.setdefault("ok", scores[oid].get("correct"))
            records.append(record_from_mapping(row))
        return records

    for oid, rec in raw.items():
        row = dict(rec)
        row.setdefault("model", model)
        row["cond"] = UNLABELLED
        if oid in scores:
            row["correct"] = scores[oid].get("correct")
        records.append(record_from_mapping(row))
    return records


def _model_from_run(run: Path) -> str:
    for name in ("config.used.json", "results.json"):
        path = run / name
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if isinstance(data, dict):
                value = (
                    data.get("model_source")
                    or data.get("model")
                    or data.get("cfg", {}).get("model")
                )
                if value:
                    return str(value)
    return ""


def _read_unblinded_schedule(run: Path) -> list[dict[str, Any]] | None:
    """Read the schedule only after unblinding (``results.json`` already present)."""
    path = run / SEALED_SCHEDULE
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, PermissionError, json.JSONDecodeError):
        return None
    if not isinstance(data, list):
        return None
    return data


def _read_scores(run: Path) -> dict[str, dict[str, Any]]:
    path = run / "scores.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, PermissionError, json.JSONDecodeError):
        return {}
    if isinstance(data, dict):
        return {str(key): value for key, value in data.items() if isinstance(value, dict)}
    return {}


def load_inputs(paths: Sequence[Path]) -> list[CallRecord]:
    """Load a mix of JSONL result files and blinded-ab run directories."""
    records: list[CallRecord] = []
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(path)
        if path.is_dir():
            records.extend(load_blinded_run(path))
        else:
            records.extend(records_from_jsonl(path))
    return records


def task_tier(task: str) -> int | None:
    """Return the ladder tier from a task id like ``tier2/task4``, or None."""
    match = re.match(r"tier(\d+)", task or "")
    return int(match.group(1)) if match else None


def filter_records(
    records: Sequence[CallRecord],
    *,
    conds: Sequence[str] | None = None,
    seeds: Sequence[Any] | None = None,
    max_tier: int | None = None,
    exclude_tasks: Sequence[str] | None = None,
) -> list[CallRecord]:
    """Keep records matching optional condition, seed, and tier filters."""
    cond_set = set(conds) if conds else None
    seed_set = {str(s) for s in seeds} if seeds is not None else None
    skip = set(exclude_tasks) if exclude_tasks else set()
    out: list[CallRecord] = []
    for rec in records:
        if rec.task in skip:
            continue
        if cond_set is not None and rec.cond not in cond_set:
            continue
        if seed_set is not None and str(rec.seed) not in seed_set:
            continue
        if max_tier is not None:
            tier = task_tier(rec.task)
            if tier is None or tier > max_tier:
                continue
        out.append(rec)
    return out


def summarise(
    records: Sequence[CallRecord],
    *,
    prices: Mapping[str, tuple[float, float]] | None = None,
    hypothetical_prices: Mapping[str, tuple[float, float]] | None = None,
    seed: int = 0,
    draws: int = BOOTSTRAP_N,
) -> list[ConditionStats]:
    """Aggregate per (model, condition) with task-level bootstrap CIs."""
    prices = dict(prices) if prices is not None else dict(DEFAULT_PRICES)
    groups: dict[tuple[str, str], list[CallRecord]] = defaultdict(list)
    for rec in records:
        groups[(rec.model, rec.cond)].append(rec)
    rng = random.Random(seed)
    return [
        _summarise_group(
            model, cond, group, prices, rng, draws, hypothetical_prices=hypothetical_prices
        )
        for (model, cond), group in sorted(groups.items())
    ]


def _summarise_group(
    model: str,
    cond: str,
    group: Sequence[CallRecord],
    prices: Mapping[str, tuple[float, float]],
    rng: random.Random,
    draws: int,
    *,
    hypothetical_prices: Mapping[str, tuple[float, float]] | None = None,
) -> ConditionStats:
    n = len(group)
    known_ok = [rec for rec in group if rec.ok is not None]
    n_solved = sum(1 for rec in known_ok if rec.ok)
    accuracy = (n_solved / len(known_ok)) if known_ok else float("nan")

    tok_in_vals = [rec.tok_in for rec in group if rec.tok_in is not None]
    tok_out_vals = [rec.tok_out for rec in group if rec.tok_out is not None]
    total_vals = [rec.tok_total for rec in group if rec.tok_total is not None]
    secs_vals = [rec.secs for rec in group if rec.secs is not None]
    costs = [cost_usd(rec, prices) for rec in group]
    priced = price_for(model, prices) is not None and all(c is not None for c in costs)
    cost_sum = sum(c for c in costs if c is not None) if priced else None

    total_tokens = sum(total_vals) if total_vals else None
    total_secs = sum(secs_vals) if secs_vals else None
    tokens_per_solved = (
        (total_tokens / n_solved) if (total_tokens is not None and n_solved) else None
    )
    latency_per_solved = (total_secs / n_solved) if (total_secs is not None and n_solved) else None
    cost_per_correct = (cost_sum / n_solved) if (cost_sum is not None and n_solved) else None
    acc_per_1k = (
        (n_solved * 1000.0 / total_tokens)
        if (total_tokens is not None and total_tokens > 0)
        else None
    )

    by_task: dict[str, list[CallRecord]] = defaultdict(list)
    for rec in group:
        by_task[rec.task or f"row-{id(rec)}"].append(rec)
    task_ids = list(by_task)

    def metric(task_sample: Sequence[str], fn: Any) -> float | None:
        rows = [rec for task in task_sample for rec in by_task[task]]
        return fn(rows)

    def acc_fn(rows: Sequence[CallRecord]) -> float | None:
        graded = [rec for rec in rows if rec.ok is not None]
        if not graded:
            return None
        return sum(1 for rec in graded if rec.ok) / len(graded)

    def tok_per_solved_fn(rows: Sequence[CallRecord]) -> float | None:
        solved = sum(1 for rec in rows if rec.ok)
        totals = [rec.tok_total for rec in rows if rec.tok_total is not None]
        if not solved or not totals:
            return None
        return sum(totals) / solved

    def lat_per_solved_fn(rows: Sequence[CallRecord]) -> float | None:
        solved = sum(1 for rec in rows if rec.ok)
        secs = [rec.secs for rec in rows if rec.secs is not None]
        if not solved or not secs:
            return None
        return sum(secs) / solved

    def cost_per_correct_fn(rows: Sequence[CallRecord]) -> float | None:
        if not priced:
            return None
        solved = sum(1 for rec in rows if rec.ok)
        vals = [cost_usd(rec, prices) for rec in rows]
        if not solved or any(v is None for v in vals):
            return None
        return sum(vals) / solved  # type: ignore[arg-type]

    def acc_per_1k_fn(rows: Sequence[CallRecord]) -> float | None:
        solved = sum(1 for rec in rows if rec.ok)
        totals = [rec.tok_total for rec in rows if rec.tok_total is not None]
        total = sum(totals) if totals else 0
        if total <= 0:
            return None
        return solved * 1000.0 / total

    sources = {rec.token_source for rec in group}
    n_est = sum(1 for rec in group if rec.token_source.startswith("estimated"))
    n_miss = sum(1 for rec in group if rec.token_source == "missing")
    if n_miss == n:
        token_source = "missing"
    elif n_est and n_est + n_miss < n:
        token_source = "mixed (logged + estimated)"
    elif n_est:
        token_source = sorted(s for s in sources if s.startswith("estimated"))[0]
    else:
        token_source = "logged"

    notes: list[str] = []
    if not known_ok:
        notes.append("no correctness labels in this group")
    if n_solved == 0 and known_ok:
        notes.append("no solved tasks, so tokens/latency/cost per correct answer are undefined")
    if not priced:
        notes.append("no price configured for this model; pass --prices to estimate cost")
    if n_est:
        notes.append(f"token counts estimated for {n_est}/{n} calls ({token_source})")
    if n_miss:
        notes.append(f"token counts missing for {n_miss}/{n} calls (no text to estimate from)")
    if cond == UNLABELLED:
        notes.append("condition labels unavailable (blinded schedule has not been unblinded)")

    hypo_rate = None
    hypo_priced = False
    hypo_cost_sum: float | None = None
    hypo_cost_per_correct: float | None = None
    if hypothetical_prices:
        hypo_rate = price_for(model, hypothetical_prices)
        hypo_vals = [cost_usd(rec, hypothetical_prices) for rec in group]
        hypo_priced = hypo_rate is not None and all(v is not None for v in hypo_vals)
        if hypo_priced:
            hypo_cost_sum = sum(hypo_vals)  # type: ignore[arg-type]
            hypo_cost_per_correct = (hypo_cost_sum / n_solved) if n_solved else None
            pin, pout = hypo_rate
            notes.append(
                f"hypothetical API cost uses ${pin:.2f}/${pout:.2f} per 1M input/output tokens "
                "and is not a bill; this run was local and actually cost $0"
                if price_for(model, prices) == (0.0, 0.0)
                else f"hypothetical API cost uses ${pin:.2f}/${pout:.2f} per 1M input/output tokens "
                "and is not a bill"
            )

    def hypo_cost_fn(rows: Sequence[CallRecord]) -> float | None:
        if not hypo_priced or not hypothetical_prices:
            return None
        solved = sum(1 for rec in rows if rec.ok)
        vals = [cost_usd(rec, hypothetical_prices) for rec in rows]
        if not solved or any(v is None for v in vals):
            return None
        return sum(vals) / solved  # type: ignore[arg-type]

    return ConditionStats(
        model=model or "(unknown model)",
        cond=cond,
        n=n,
        n_solved=n_solved,
        accuracy=accuracy,
        accuracy_ci=_bootstrap(task_ids, lambda s: metric(s, acc_fn), rng, draws),
        mean_tok_in=_mean(tok_in_vals),
        mean_tok_out=_mean(tok_out_vals),
        mean_tok_total=_mean(total_vals),
        mean_secs=_mean(secs_vals),
        tokens_per_solved=tokens_per_solved,
        tokens_per_solved_ci=_bootstrap(
            task_ids, lambda s: metric(s, tok_per_solved_fn), rng, draws
        ),
        latency_per_solved=latency_per_solved,
        latency_per_solved_ci=_bootstrap(
            task_ids, lambda s: metric(s, lat_per_solved_fn), rng, draws
        ),
        cost_usd=cost_sum if priced else None,
        cost_per_correct=cost_per_correct,
        cost_per_correct_ci=_bootstrap(
            task_ids, lambda s: metric(s, cost_per_correct_fn), rng, draws
        ),
        accuracy_per_1k_tokens=acc_per_1k,
        accuracy_per_1k_tokens_ci=_bootstrap(
            task_ids, lambda s: metric(s, acc_per_1k_fn), rng, draws
        ),
        token_source=token_source,
        n_token_estimated=n_est,
        n_token_missing=n_miss,
        priced=priced,
        hypothetical_cost_usd=hypo_cost_sum if hypo_priced else None,
        hypothetical_cost_per_correct=hypo_cost_per_correct,
        hypothetical_cost_per_correct_ci=_bootstrap(
            task_ids, lambda s: metric(s, hypo_cost_fn), rng, draws
        ),
        hypothetical_rate=hypo_rate,
        notes=notes,
    )


def _mean(vals: Sequence[int | float]) -> float | None:
    if not vals:
        return None
    return float(statistics.fmean(vals))


def _bootstrap(
    task_ids: Sequence[str],
    fn: Any,
    rng: random.Random,
    draws: int,
) -> tuple[float | None, float | None]:
    """Percentile 95% CI, resampling tasks with replacement."""
    if not task_ids:
        return (None, None)
    samples: list[float] = []
    n = len(task_ids)
    for _ in range(draws):
        sample = [rng.choice(task_ids) for _ in range(n)]
        value = fn(sample)
        if value is not None and math.isfinite(value):
            samples.append(float(value))
    if len(samples) < max(20, draws // 2):
        return (None, None)
    samples.sort()
    lo = samples[int(0.025 * (len(samples) - 1))]
    hi = samples[int(0.975 * (len(samples) - 1))]
    return (lo, hi)


def _fmt_pct(value: float | None) -> str:
    if value is None or not math.isfinite(value):
        return "n/a"
    return f"{value:.1%}"


def _fmt_ci_pct(ci: tuple[float | None, float | None]) -> str:
    lo, hi = ci
    if lo is None or hi is None:
        return "n/a"
    return f"{lo:.0%}–{hi:.0%}"


def _fmt_ci_num(ci: tuple[float | None, float | None], *, digits: int = 1) -> str:
    lo, hi = ci
    if lo is None or hi is None:
        return "n/a"
    return f"{lo:.{digits}f}–{hi:.{digits}f}"


def _fmt_num(value: float | None, *, digits: int = 1, integer: bool = False) -> str:
    if value is None or not math.isfinite(value):
        return "n/a"
    if integer:
        return f"{value:.0f}"
    return f"{value:.{digits}f}"


def render_markdown(
    stats: Sequence[ConditionStats],
    *,
    sources: Sequence[Path] | None = None,
    intro: str | None = None,
) -> str:
    """Return a Markdown report for ``stats``."""
    lines: list[str] = ["# Inference efficiency", ""]
    if intro:
        lines += [intro.rstrip(), ""]
    lines += [
        "Metrics are computed per condition over every recorded call. "
        "**Tokens per solved task**, **latency per solved task**, and **cost per correct answer** "
        "are totals for the condition (including failed calls) divided by the number of correct answers. "
        "**Accuracy per 1k tokens** is (number of correct answers) / (total tokens / 1000). "
        "95% CIs are percentile bootstrap intervals, resampling tasks with replacement "
        f"({BOOTSTRAP_N} draws unless noted).",
        "",
        "Token counts come from the runner logs (`tok_in`, `tok_out`) when present. "
        "If a record has no counts, they are estimated with `tiktoken` (`cl100k_base`) when installed, "
        "otherwise a 4-characters-per-token heuristic, and the Token source column says so. "
        "Cost uses a configurable USD-per-1M-token price table; local Ollama is priced at $0. When `--hypothetical-prices` is set, an extra column shows a hypothetical API cost at those rates; it is not a bill.",
        "",
    ]
    if sources:
        listed = ", ".join(f"`{path}`" for path in sources)
        lines += [f"Input: {listed}.", ""]

    show_hypo = any(row.hypothetical_rate is not None for row in stats)
    header = (
        "| model | cond | n | solved | accuracy | 95% CI | mean tok in/out | mean latency (s) | "
        "tokens / solved | latency / solved (s) | cost / correct (USD) | "
    )
    if show_hypo:
        header += "hyp. cost / correct (USD) | "
    header += "accuracy / 1k tokens | token source |"
    sep = "|---|" + "---|" * (header.count("|") - 2)
    lines += [header, sep]
    for row in stats:
        acc = _fmt_pct(row.accuracy) if math.isfinite(row.accuracy) else "n/a"
        tok = (
            f"{_fmt_num(row.mean_tok_in, integer=True)}/{_fmt_num(row.mean_tok_out, integer=True)}"
        )
        cost = _fmt_num(row.cost_per_correct, digits=4) if row.priced else "n/a"
        cells = [
            row.model,
            row.cond,
            str(row.n),
            str(row.n_solved),
            acc,
            _fmt_ci_pct(row.accuracy_ci),
            tok,
            _fmt_num(row.mean_secs, digits=1),
            _fmt_num(row.tokens_per_solved, integer=True),
            _fmt_num(row.latency_per_solved, digits=1),
            cost,
        ]
        if show_hypo:
            cells.append(_fmt_num(row.hypothetical_cost_per_correct, digits=4))
        cells += [_fmt_num(row.accuracy_per_1k_tokens, digits=3), row.token_source]
        lines.append("| " + " | ".join(cells) + " |")

    lines += ["", "Bootstrap 95% CIs (task resampling):"]
    for row in stats:
        lines.append(
            f"- {row.model} {row.cond}: accuracy {_fmt_ci_pct(row.accuracy_ci)}; "
            f"tokens/solved {_fmt_ci_num(row.tokens_per_solved_ci, digits=0)}; "
            f"latency/solved {_fmt_ci_num(row.latency_per_solved_ci, digits=1)} s; "
            f"cost/correct {_fmt_ci_num(row.cost_per_correct_ci, digits=4) if row.priced else 'n/a'}; "
            + (
                f"hyp. cost/correct {_fmt_ci_num(row.hypothetical_cost_per_correct_ci, digits=4)}; "
                if show_hypo
                else ""
            )
            + f"accuracy/1k tokens {_fmt_ci_num(row.accuracy_per_1k_tokens_ci, digits=3)}"
        )

    notes = [note for row in stats for note in row.notes]
    # de-dupe, keep order
    seen: set[str] = set()
    uniq: list[str] = []
    for note in notes:
        if note not in seen:
            seen.add(note)
            uniq.append(note)
    if uniq:
        lines += ["", "Notes:"]
        for note in uniq:
            lines.append(f"- {note}.")
    lines.append("")
    return "\n".join(lines)


def stats_to_json(stats: Sequence[ConditionStats]) -> list[dict[str, Any]]:
    """JSON-serialisable view of ``stats``."""

    def ci(pair: tuple[float | None, float | None]) -> list[float | None]:
        return [pair[0], pair[1]]

    out: list[dict[str, Any]] = []
    for row in stats:
        out.append(
            {
                "model": row.model,
                "cond": row.cond,
                "n": row.n,
                "n_solved": row.n_solved,
                "accuracy": row.accuracy,
                "accuracy_ci": ci(row.accuracy_ci),
                "mean_tok_in": row.mean_tok_in,
                "mean_tok_out": row.mean_tok_out,
                "mean_tok_total": row.mean_tok_total,
                "mean_secs": row.mean_secs,
                "tokens_per_solved": row.tokens_per_solved,
                "tokens_per_solved_ci": ci(row.tokens_per_solved_ci),
                "latency_per_solved": row.latency_per_solved,
                "latency_per_solved_ci": ci(row.latency_per_solved_ci),
                "cost_usd": row.cost_usd,
                "cost_per_correct": row.cost_per_correct,
                "cost_per_correct_ci": ci(row.cost_per_correct_ci),
                "accuracy_per_1k_tokens": row.accuracy_per_1k_tokens,
                "accuracy_per_1k_tokens_ci": ci(row.accuracy_per_1k_tokens_ci),
                "token_source": row.token_source,
                "n_token_estimated": row.n_token_estimated,
                "n_token_missing": row.n_token_missing,
                "priced": row.priced,
                "hypothetical_cost_usd": row.hypothetical_cost_usd,
                "hypothetical_cost_per_correct": row.hypothetical_cost_per_correct,
                "hypothetical_cost_per_correct_ci": ci(row.hypothetical_cost_per_correct_ci),
                "hypothetical_rate": list(row.hypothetical_rate) if row.hypothetical_rate else None,
                "notes": list(row.notes),
            }
        )
    return out


def add_arguments(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    """Add efficiency flags to ``parser`` and return it."""
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="results JSONL from `ados-benchmark run`, and/or an unblinded blinded-ab run directory",
    )
    parser.add_argument(
        "--prices",
        type=Path,
        help="JSON price table: {model_or_provider: [in_usd_per_mtok, out_usd_per_mtok]}",
    )
    parser.add_argument("-o", "--out", type=Path, help="write the Markdown report to this path")
    parser.add_argument(
        "--json", dest="json_out", type=Path, help="also write a JSON report to this path"
    )
    parser.add_argument("--seed", type=int, default=0, help="bootstrap RNG seed (default: 0)")
    parser.add_argument(
        "--draws", type=int, default=BOOTSTRAP_N, help=f"bootstrap draws (default: {BOOTSTRAP_N})"
    )
    parser.add_argument("--conds", nargs="+", help="keep only these condition names")
    parser.add_argument(
        "--seeds", nargs="+", type=int, dest="filter_seeds", help="keep only these seeds"
    )
    parser.add_argument(
        "--max-tier", type=int, dest="max_tier", help="keep ladder tasks with tier <= this"
    )
    parser.add_argument(
        "--exclude-tasks", nargs="+", dest="exclude_tasks", help="drop these task ids"
    )
    parser.add_argument(
        "--hypothetical-prices",
        type=Path,
        help="JSON price table used only for a labelled hypothetical API cost column",
    )
    return parser


def build_parser() -> argparse.ArgumentParser:
    """CLI for ``python -m ados_benchmark.efficiency``."""
    parser = argparse.ArgumentParser(
        description="Summarise inference efficiency (tokens, latency, cost, accuracy per 1k tokens).",
    )
    return add_arguments(parser)


def add_subcommand(sub: argparse._SubParsersAction) -> argparse.ArgumentParser:
    """Register the ``efficiency`` subcommand on the top-level ``ados-benchmark`` parser."""
    parser = sub.add_parser(
        "efficiency",
        help="Summarise inference efficiency (tokens, latency, cost, accuracy per 1k tokens)",
        description="Summarise inference efficiency (tokens, latency, cost, accuracy per 1k tokens).",
    )
    add_arguments(parser)
    parser.set_defaults(func=run_from_args)
    return parser


def run_from_args(args: argparse.Namespace) -> int:
    """Run the reporter from a parsed argparse namespace (used by the top-level CLI)."""
    records = load_inputs(args.inputs)
    records = filter_records(
        records,
        conds=args.conds,
        seeds=args.filter_seeds,
        max_tier=args.max_tier,
        exclude_tasks=args.exclude_tasks,
    )
    if not records:
        raise SystemExit("no records found in the given inputs")
    prices = load_prices(args.prices)
    hypo = load_prices(args.hypothetical_prices) if args.hypothetical_prices else None
    stats = summarise(
        records, prices=prices, hypothetical_prices=hypo, seed=args.seed, draws=args.draws
    )
    text = render_markdown(stats, sources=args.inputs)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(stats_to_json(stats), indent=2) + "\n", encoding="utf-8"
        )
    print(text, end="")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for ``python -m ados_benchmark.efficiency`` and the top-level shim."""
    return run_from_args(build_parser().parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())

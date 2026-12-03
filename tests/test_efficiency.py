"""Tests for inference-efficiency loading, aggregation, and the CLI."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from ados_benchmark.efficiency import (
    UNLABELLED,
    CallRecord,
    add_subcommand,
    cost_usd,
    estimate_tokens,
    filter_records,
    load_blinded_run,
    load_inputs,
    load_prices,
    main,
    price_for,
    record_from_mapping,
    records_from_jsonl,
    render_markdown,
    summarise,
)
from ados_benchmark.paths import REPO_ROOT

SEALED_MARKER = "SEALED_CONDITION_MUST_NOT_LEAK"


def _write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    return path


def test_records_from_jsonl_uses_logged_tokens(tmp_path: Path) -> None:
    path = _write_jsonl(
        tmp_path / "run.jsonl",
        [
            {
                "model": "ollama:demo",
                "cond": "base",
                "seed": 1,
                "task": "grid-00",
                "family": "grid",
                "ok": True,
                "tok_in": 100,
                "tok_out": 50,
                "secs": 1.5,
                "finish": "stop",
                "response": "ANSWER: 1",
            }
        ],
    )
    recs = records_from_jsonl(path)
    assert len(recs) == 1
    assert recs[0].tok_in == 100 and recs[0].tok_out == 50
    assert recs[0].token_source == "logged"
    assert recs[0].ok is True
    assert recs[0].secs == 1.5


def test_missing_tokens_are_estimated_and_flagged() -> None:
    rec = record_from_mapping(
        {
            "model": "openai:demo",
            "cond": "base",
            "task": "t1",
            "seed": 1,
            "ok": False,
            "prompt": "hello " * 20,
            "response": "world " * 10,
        }
    )
    assert rec.token_source.startswith("estimated")
    assert rec.tok_in is not None and rec.tok_in > 0
    assert rec.tok_out is not None and rec.tok_out > 0
    count, method = estimate_tokens("abcd" * 10)
    assert count > 0
    assert method.startswith("estimated")


def test_price_table_and_cost(tmp_path: Path) -> None:
    path = tmp_path / "prices.json"
    path.write_text(json.dumps({"openai:demo": [1.0, 2.0]}), encoding="utf-8")
    prices = load_prices(path)
    assert price_for("ollama:demo", prices) == (0.0, 0.0)
    assert price_for("openai:demo", prices) == (1.0, 2.0)
    rec = CallRecord(
        model="openai:demo",
        cond="base",
        task="t",
        seed=1,
        ok=True,
        tok_in=1_000_000,
        tok_out=1_000_000,
        secs=1.0,
    )
    assert cost_usd(rec, prices) == 3.0
    assert price_for("anthropic:claude", prices) is None


def test_summarise_known_values() -> None:
    records = [
        CallRecord("m", "base", "t1", 1, True, 100, 100, 2.0, token_source="logged"),
        CallRecord("m", "base", "t2", 1, False, 100, 100, 2.0, token_source="logged"),
        CallRecord("m", "ados", "t1", 1, True, 400, 100, 4.0, token_source="logged"),
        CallRecord("m", "ados", "t2", 1, True, 400, 100, 4.0, token_source="logged"),
    ]
    prices = {"m": (1.0, 1.0)}
    stats = {row.cond: row for row in summarise(records, prices=prices, seed=0, draws=200)}
    base, ados = stats["base"], stats["ados"]
    assert base.n == 2 and base.n_solved == 1
    assert base.accuracy == 0.5
    assert base.mean_tok_total == 200
    assert base.tokens_per_solved == 400  # 400 total tokens / 1 solve
    assert base.latency_per_solved == 4.0  # 4.0 s total / 1 solve
    assert ados.accuracy == 1.0
    assert ados.tokens_per_solved == 500  # 1000 / 2
    assert ados.accuracy_per_1k_tokens == 2.0  # 2 solves / 1k tokens
    assert base.accuracy_per_1k_tokens == 2.5  # 1 solve / 400 tokens * 1000
    # cost: base (200+200) * $1 / 1e6 / 1 solve
    assert base.priced and base.cost_usd is not None
    assert abs(base.cost_usd - 400 / 1e6) < 1e-15
    assert abs(base.cost_per_correct - 400 / 1e6) < 1e-15
    # CIs should be present and contain the point estimate for accuracy
    assert base.accuracy_ci[0] is not None and base.accuracy_ci[1] is not None
    assert base.accuracy_ci[0] <= base.accuracy <= base.accuracy_ci[1]
    assert ados.accuracy_ci[0] <= ados.accuracy <= ados.accuracy_ci[1]


def test_zero_solves_leave_per_correct_metrics_undefined() -> None:
    records = [
        CallRecord("ollama:x", "base", "t1", 1, False, 10, 20, 1.0, token_source="logged"),
        CallRecord("ollama:x", "base", "t2", 1, False, 10, 20, 1.0, token_source="logged"),
    ]
    row = summarise(records, seed=0, draws=50)[0]
    assert row.n_solved == 0
    assert row.accuracy == 0.0
    assert row.tokens_per_solved is None
    assert row.latency_per_solved is None
    assert row.cost_per_correct is None
    assert row.accuracy_per_1k_tokens == 0.0
    assert row.priced  # ollama defaults to $0
    text = render_markdown([row])
    assert "n/a" in text
    assert "logged" in text


def test_load_blinded_run_unblinded(tmp_path: Path) -> None:
    run = tmp_path / "run"
    (run / "raw").mkdir(parents=True)
    schedule = [
        {"opaque_id": "aaa", "cond": "base", "task": "tier1/task1", "seed": 1, "order": 1},
        {"opaque_id": "bbb", "cond": "ados", "task": "tier1/task1", "seed": 1, "order": 2},
    ]
    (run / "schedule.sealed.json").write_text(json.dumps(schedule), encoding="utf-8")
    (run / "scores.json").write_text(
        json.dumps(
            {"aaa": {"correct": False, "status": "ok"}, "bbb": {"correct": True, "status": "ok"}}
        ),
        encoding="utf-8",
    )
    (run / "results.json").write_text(
        json.dumps({"model": "ollama:demo", "n_outputs": 2}), encoding="utf-8"
    )
    (run / "config.used.json").write_text(json.dumps({"model": "ollama:demo"}), encoding="utf-8")
    (run / "raw" / "aaa.json").write_text(
        json.dumps(
            {
                "opaque_id": "aaa",
                "task": "tier1/task1",
                "seed": 1,
                "tok_in": 11,
                "tok_out": 22,
                "secs": 3.0,
                "finish": "stop",
                "response": "ANSWER: no",
            }
        ),
        encoding="utf-8",
    )
    (run / "raw" / "bbb.json").write_text(
        json.dumps(
            {
                "opaque_id": "bbb",
                "task": "tier1/task1",
                "seed": 1,
                "tok_in": 99,
                "tok_out": 40,
                "secs": 5.0,
                "finish": "stop",
                "response": "ANSWER: yes",
            }
        ),
        encoding="utf-8",
    )
    recs = load_blinded_run(run)
    by_cond = {rec.cond: rec for rec in recs}
    assert set(by_cond) == {"base", "ados"}
    assert by_cond["base"].ok is False and by_cond["ados"].ok is True
    assert by_cond["base"].tok_in == 11 and by_cond["ados"].tok_out == 40
    assert by_cond["ados"].model == "ollama:demo"
    assert all(rec.token_source == "logged" for rec in recs)


def test_does_not_read_schedule_before_unblind(tmp_path: Path) -> None:
    run = tmp_path / "run"
    (run / "raw").mkdir(parents=True)
    (run / "schedule.sealed.json").write_text(
        json.dumps([{"opaque_id": "aaa", "cond": SEALED_MARKER, "task": "tier1/task1", "seed": 1}]),
        encoding="utf-8",
    )
    (run / "raw" / "aaa.json").write_text(
        json.dumps(
            {
                "opaque_id": "aaa",
                "task": "tier1/task1",
                "seed": 1,
                "tok_in": 11,
                "tok_out": 22,
                "secs": 3.0,
                "finish": "stop",
                "response": "ANSWER: no",
            }
        ),
        encoding="utf-8",
    )
    recs = load_blinded_run(run)
    assert len(recs) == 1
    assert recs[0].cond == UNLABELLED
    assert recs[0].tok_in == 11
    # The sealed label must not appear on the record or in a rendered report.
    text = render_markdown(summarise(recs, draws=20))
    assert SEALED_MARKER not in text
    assert recs[0].cond != SEALED_MARKER


def test_cli_writes_markdown_and_json(tmp_path: Path) -> None:
    src = _write_jsonl(
        tmp_path / "run.jsonl",
        [
            {
                "model": "ollama:x",
                "cond": "base",
                "seed": 1,
                "task": "t1",
                "ok": True,
                "tok_in": 10,
                "tok_out": 20,
                "secs": 1.2,
                "finish": "stop",
            }
        ],
    )
    out = tmp_path / "efficiency.md"
    js = tmp_path / "efficiency.json"
    assert main([str(src), "-o", str(out), "--json", str(js), "--draws", "50"]) == 0
    text = out.read_text(encoding="utf-8")
    assert text.startswith("# Inference efficiency")
    assert "ollama:x" in text and "base" in text
    payload = json.loads(js.read_text(encoding="utf-8"))
    assert payload[0]["n"] == 1 and payload[0]["n_solved"] == 1
    assert payload[0]["token_source"] == "logged"


def test_module_cli_help() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "ados_benchmark.efficiency", "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "prices" in proc.stdout and "inputs" in proc.stdout


def test_shim_help() -> None:
    proc = subprocess.run(
        [sys.executable, "efficiency.py", "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "inference efficiency" in proc.stdout.lower()


def test_load_inputs_mixes_jsonl_and_run_dir(tmp_path: Path) -> None:
    jsonl = _write_jsonl(
        tmp_path / "a.jsonl",
        [
            {
                "model": "ollama:x",
                "cond": "base",
                "seed": 1,
                "task": "t1",
                "ok": False,
                "tok_in": 1,
                "tok_out": 2,
                "secs": 0.5,
            }
        ],
    )
    run = tmp_path / "run"
    (run / "raw").mkdir(parents=True)
    (run / "raw" / "z.json").write_text(
        json.dumps(
            {
                "opaque_id": "z",
                "task": "t2",
                "seed": 1,
                "tok_in": 3,
                "tok_out": 4,
                "secs": 0.5,
                "finish": "stop",
            }
        ),
        encoding="utf-8",
    )
    recs = load_inputs([jsonl, run])
    assert len(recs) == 2
    assert {rec.task for rec in recs} == {"t1", "t2"}


def test_add_subcommand_registers_and_runs(tmp_path: Path) -> None:
    import argparse

    src = tmp_path / "run.jsonl"
    src.write_text(
        json.dumps(
            {
                "model": "ollama:x",
                "cond": "base",
                "seed": 1,
                "task": "t1",
                "ok": True,
                "tok_in": 10,
                "tok_out": 20,
                "secs": 1.2,
                "finish": "stop",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    out = tmp_path / "out.md"
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    add_subcommand(sub)
    args = parser.parse_args(["efficiency", str(src), "-o", str(out), "--draws", "20"])
    assert args.command == "efficiency"
    assert args.func(args) == 0
    assert "ollama:x" in out.read_text(encoding="utf-8")


def test_filter_records_drops_higher_tiers() -> None:
    records = [
        CallRecord("m", "control", "tier5/task5", 1, False, 1, 1, 1.0),
        CallRecord("m", "control", "tier3/task3", 1, False, 1, 1, 1.0),
        CallRecord("m", "control", "tier1/task1", 1, True, 1, 1, 1.0),
        CallRecord("m", "ados", "tier1/task1", 1, True, 1, 1, 1.0),
        CallRecord("m", "base", "tier1/task1", 1, True, 1, 1, 1.0),
        CallRecord("m", "ados", "tier1/task1", 2, True, 1, 1, 1.0),
    ]
    kept = filter_records(records, conds=["ados", "control"], seeds=[1], max_tier=2)
    assert {(r.cond, r.task, r.seed) for r in kept} == {
        ("control", "tier1/task1", 1),
        ("ados", "tier1/task1", 1),
    }


def test_hypothetical_cost_column_is_labelled() -> None:
    records = [
        CallRecord("ollama:x", "ados", "t1", 1, True, 1_000_000, 0, 1.0, token_source="logged"),
        CallRecord("ollama:x", "ados", "t2", 1, False, 0, 1_000_000, 1.0, token_source="logged"),
    ]
    # actual ollama price is $0; illustrative API $1 / $2 per 1M
    stats = summarise(records, hypothetical_prices={"ollama": (1.0, 2.0)}, seed=0, draws=50)
    row = stats[0]
    assert row.priced and row.cost_per_correct == 0.0
    assert row.hypothetical_rate == (1.0, 2.0)
    # 1M in + 1M out at $1+$2, one solve -> $3 / 1 solve
    assert abs(row.hypothetical_cost_per_correct - 3.0) < 1e-12
    text = render_markdown(stats)
    assert "hyp. cost / correct" in text
    assert "not a bill" in text
    assert "3.0000" in text

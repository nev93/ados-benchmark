"""Command-line interface: `ados-benchmark` or `python -m ados_benchmark`."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from ados_benchmark import __version__
from ados_benchmark.paths import SUITE_PATH
from ados_benchmark.tasks import DEFAULT_SEED, reference_answer, verify, write_suite


def _cmd_generate(args: argparse.Namespace) -> int:
    suite = write_suite(args.out, seed=args.seed, per_family=args.per_family)
    failed: list[str] = []
    for task in suite:
        ref = reference_answer(task)
        if not verify(task, "ANSWER: " + ref):
            failed.append(f"{task['id']} (reference rejected)")
        if verify(task, "ANSWER: 0") or verify(task, "no answer"):
            failed.append(f"{task['id']} (accepted a wrong answer)")
    if failed:
        print("self-test failed:", ", ".join(failed), file=sys.stderr)
        return 1
    print(f"wrote {args.out} ({len(suite)} tasks); verifiers OK")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    from ados_benchmark.run import run_eval

    run_eval(
        args.models,
        args.conds,
        args.seeds,
        max_tokens=args.max_tokens,
        temp=args.temp,
        limit=args.limit,
        families=args.families,
        out=args.out if hasattr(args.out, "write_text") else __import__("pathlib").Path(args.out),
        suite_path=args.suite,
    )
    return 0


def _cmd_analyze(args: argparse.Namespace) -> int:
    from ados_benchmark.analyze import analyse_file

    print(analyse_file(args.results), end="")
    return 0


def _cmd_grade(args: argparse.Namespace) -> int:
    from ados_benchmark.grade import main as grade_main

    # Rebuild argv for the grade parser so `--self-test` and dirs keep working.
    forwarded: list[str] = list(args.rest)
    return grade_main(forwarded)


def _cmd_blinded(args: argparse.Namespace) -> int:
    from ados_benchmark.blinded import Inputs, load_config, run_stage
    from ados_benchmark.paths import BLINDED_DIR

    inp = Inputs(
        ados_prompt=args.ados_prompt,
        control_prompt=args.control_prompt,
        tasks_dir=args.tasks_dir,
        keys_dir=args.keys_dir,
    )
    kwargs = {"protocol": BLINDED_DIR / "PROTOCOL.md"} if args.stage == "init" else {}
    run_stage(args.stage, args.run, load_config(args.config), inp, **kwargs)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Return the top-level argparse parser."""
    parser = argparse.ArgumentParser(
        prog="ados-benchmark",
        description="Generate, run, analyse, and grade the ADOS evaluation suites.",
    )
    parser.add_argument("--version", action="version", version=f"ados-benchmark {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="Write suite.json and self-test the Phase 0 verifiers")
    gen.add_argument("--out", default=str(SUITE_PATH))
    gen.add_argument("--seed", type=int, default=DEFAULT_SEED)
    gen.add_argument("--per-family", type=int, default=6, dest="per_family")
    gen.set_defaults(func=_cmd_generate)

    from pathlib import Path

    from ados_benchmark.run import CONDITIONS, build_run_parser
    from ados_benchmark.run import SUITE_PATH as _SUITE

    run = sub.add_parser("run", help="Call models on the Phase 0 suite under matched conditions")
    build_run_parser(run)
    run.set_defaults(func=_cmd_run)

    ana = sub.add_parser("analyze", help="Summarise a results JSONL file")
    ana.add_argument("results", nargs="?", default="results.jsonl", type=Path)
    ana.set_defaults(func=_cmd_analyze)

    grade = sub.add_parser("grade", help="Grade A/B-ladder solver directories")
    grade.add_argument("rest", nargs=argparse.REMAINDER, help="arguments forwarded to the grader")
    grade.set_defaults(func=_cmd_grade)

    from ados_benchmark.efficiency import add_subcommand

    add_subcommand(sub)
    from ados_benchmark.blinded import STAGES, Inputs
    from ados_benchmark.paths import BLINDED_DIR

    defaults = Inputs()
    bl = sub.add_parser(
        "blinded", help="Run one stage of the blinded A/B protocol (see blinded-ab/PROTOCOL.md)"
    )
    bl.add_argument("stage", choices=STAGES)
    bl.add_argument("--run", required=True, type=Path, help="run directory")
    bl.add_argument("--config", type=Path, default=BLINDED_DIR / "config.json")
    bl.add_argument("--ados-prompt", type=Path, default=defaults.ados_prompt)
    bl.add_argument("--control-prompt", type=Path, default=defaults.control_prompt)
    bl.add_argument("--tasks-dir", type=Path, default=defaults.tasks_dir)
    bl.add_argument("--keys-dir", type=Path, default=defaults.keys_dir)
    bl.set_defaults(func=_cmd_blinded)
    # silence unused import of CONDITIONS in type-checkers; used only for default --conds
    _ = (CONDITIONS, _SUITE)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Parse `argv` (or sys.argv) and run the chosen subcommand."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

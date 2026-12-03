"""Grade solver outputs for the A/B ladder.

A solver directory contains `tier{N}/task{M}.txt`. The last line starting with
`ANSWER:` is parsed. Missing files or missing ANSWER lines count as wrong.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any

from ados_benchmark.paths import KEYS_DIR

TIERS = range(1, 6)
TASKS = range(1, 7)
ANS_RE = re.compile(r"^[\s>*_`#\-]*answer\s*[:：]\s*(.*)$", re.I)
GradeResult = tuple[bool, Any]

# Isolated runner for bug-fix tasks: load the patched source and check hidden tests.
_RUNNER = r"""
import json,sys,copy,signal
src=open(sys.argv[1]).read(); d=json.load(open(sys.argv[2]))
def h(*a): raise TimeoutError()
signal.signal(signal.SIGALRM,h)
g={}
try:
    exec(compile(src,'cand','exec'),g); fn=g['solve']
except BaseException as e:
    print('FAIL load',e); sys.exit(0)
for a,e in zip(d['tests'],d['expected']):
    signal.alarm(2)
    try:
        r=fn(*copy.deepcopy(a))
    except BaseException as ex:
        print('FAIL exc',type(ex).__name__); sys.exit(0)
    finally: signal.alarm(0)
    if r!=e: print('FAIL wrong'); sys.exit(0)
print('PASS')
"""


def extract_answer(text: str) -> str | None:
    """Return the last `ANSWER:` line in `text`, stripped of light markdown wrapping."""
    last: str | None = None
    for line in text.splitlines():
        match = ANS_RE.match(line)
        if match:
            last = match.group(1)
    if last is None:
        return None
    value = last.strip().strip("*_` \t")
    value = re.sub(r"^\$\s*\\boxed\{(.*)\}\s*\$?$", r"\1", value)
    value = value.strip("*_` \t")
    if len(value) > 1 and value[0] in "\"'" and value[-1] == value[0]:
        value = value[1:-1]
    return value.strip()


def norm_str(value: str) -> str:
    """Normalise a string answer (case, whitespace, optional `HH:MM` padding)."""
    text = value.strip().strip("*_`\"'").rstrip(".").strip()
    text = re.sub(r"\s+", "", text).lower()
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", text)
    if match:
        text = f"{int(match.group(1)):02d}:{match.group(2)}"
    return text


def parse_num(value: str) -> Fraction | None:
    """Parse an exact rational, accepting commas, spaces, and a leading `$`."""
    text = value.strip().rstrip(".").replace(",", "").replace("$", "").replace(" ", "")
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        return None


def grade_code(key: Mapping[str, Any], answer: str, keys_dir: Path) -> GradeResult:
    """Grade a bug-fix answer of the form `<line> | <replacement>` against hidden tests."""
    match = re.match(r"^\s*`?(\d+)\s*[|:]\s*(.*?)`?\s*$", answer, re.S)
    if not match:
        return False, "bad code answer format"
    line_no = int(match.group(1))
    replacement = match.group(2).strip().strip("`").strip()
    if "\n" in replacement or not replacement:
        return False, "replacement not a single line"
    data = json.loads(
        (keys_dir / "code" / Path(key["meta"]["file"]).name).read_text(encoding="utf-8")
    )
    lines = data["source"].split("\n")
    if not 1 <= line_no <= len(lines):
        return False, "line out of range"
    indent = re.match(r"\s*", lines[line_no - 1])
    prefix = indent.group(0) if indent else ""
    lines[line_no - 1] = prefix + replacement
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "cand.py").write_text("\n".join(lines), encoding="utf-8")
        (tmp_path / "t.json").write_text(json.dumps(data), encoding="utf-8")
        (tmp_path / "run.py").write_text(_RUNNER, encoding="utf-8")
        try:
            proc = subprocess.run(  # noqa: S603 — fixed argv, isolated `-I` interpreter
                [
                    sys.executable,
                    "-I",
                    str(tmp_path / "run.py"),
                    str(tmp_path / "cand.py"),
                    str(tmp_path / "t.json"),
                ],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=tmp,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return False, "timeout"
        out = proc.stdout.strip()
        return out.startswith("PASS"), out or proc.stderr.strip()[:80]


def grade_one(key: Mapping[str, Any], text: str | None, keys_dir: Path) -> GradeResult:
    """Grade one solver response against `key`."""
    if text is None:
        return False, "missing file"
    answer = extract_answer(text)
    if answer is None:
        return False, "no ANSWER line"
    kind = key["kind"]
    if kind == "code":
        return grade_code(key, answer, keys_dir)
    if kind == "str":
        return norm_str(answer) == norm_str(key["answer"]), answer
    parsed, expected = parse_num(answer), parse_num(key["answer"])
    if parsed is None:
        return False, answer
    if kind == "int":
        return parsed.denominator == 1 and parsed == expected, answer
    return parsed == expected, answer


def load_keys(keys_dir: Path) -> dict[str, Any]:
    """Load `answers.json` from `keys_dir`."""
    return json.loads((keys_dir / "answers.json").read_text(encoding="utf-8"))


def grade_dir(
    directory: Path,
    keys: Mapping[str, Any],
    keys_dir: Path,
    verbose: bool = False,
) -> dict[str, GradeResult]:
    """Grade every tier/task under `directory`."""
    results: dict[str, GradeResult] = {}
    for tier in TIERS:
        for task in TASKS:
            tid = f"tier{tier}/task{task}"
            path = directory / f"tier{tier}" / f"task{task}.txt"
            text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else None
            ok, info = grade_one(keys[tid], text, keys_dir)
            results[tid] = (ok, info)
            if verbose:
                flag = "OK " if ok else "BAD"
                print(f"  {directory} {tid}: {flag} {str(info)[:70]!r}")
    return results


def sign_p(wins: int, losses: int) -> float:
    """Two-sided exact sign-test p-value on discordant pairs."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2**n)


def _ids_for(tier: int | None) -> list[str]:
    tiers: Iterable[int] = TIERS if tier is None else [tier]
    return [f"tier{t}/task{m}" for t in tiers for m in TASKS]


def report(
    res_a: dict[str, GradeResult],
    res_b: dict[str, GradeResult] | None,
    name_a: str,
    name_b: str,
) -> dict[str, Any]:
    """Print a per-tier accuracy table (and a paired sign test if `res_b` is given)."""
    out: dict[str, Any] = {}

    def acc(res: dict[str, GradeResult], tier: int | None = None) -> tuple[int, int]:
        ids = _ids_for(tier)
        return sum(res[i][0] for i in ids), len(ids)

    header = f"\n{'tier':<10}{name_a:>12}"
    if res_b:
        header += (
            f"{name_b:>12}   {'B wins':>7}{'B loses':>8}{'ties':>6}  (both right / both wrong)"
        )
    print(header)
    for tier in list(TIERS) + [None]:
        a_ok, n = acc(res_a, tier)
        label = f"tier{tier}" if tier else "ALL"
        row = f"{label:<10}{a_ok}/{n} {100 * a_ok / n:3.0f}%".ljust(20)
        if res_b:
            b_ok, _ = acc(res_b, tier)
            ids = _ids_for(tier)
            wins = sum(1 for i in ids if res_b[i][0] and not res_a[i][0])
            losses = sum(1 for i in ids if res_a[i][0] and not res_b[i][0])
            both_right = sum(1 for i in ids if res_a[i][0] and res_b[i][0])
            both_wrong = sum(1 for i in ids if not res_a[i][0] and not res_b[i][0])
            row = (
                f"{label:<10}{f'{a_ok}/{n} {100 * a_ok / n:3.0f}%':>12}"
                f"{f'{b_ok}/{n} {100 * b_ok / n:3.0f}%':>12}   "
                f"{wins:>7}{losses:>8}{both_right + both_wrong:>6}  ({both_right} / {both_wrong})"
            )
            if tier is None:
                p_value = sign_p(wins, losses)
                row += (
                    f"\n\npaired sign test (two-sided, discordant pairs only): "
                    f"B wins={wins}, B loses={losses}, p={p_value:.3f}"
                )
                out["paired"] = {
                    "b_wins": wins,
                    "b_loses": losses,
                    "ties": both_right + both_wrong,
                    "both_right": both_right,
                    "both_wrong": both_wrong,
                    "sign_test_p": p_value,
                }
        print(row)
    for name, res in ((name_a, res_a), (name_b, res_b)):
        if res is None:
            continue
        missing = [
            i for i, (_ok, info) in res.items() if info in ("missing file", "no ANSWER line")
        ]
        if missing:
            print(
                f"WARNING {name}: {len(missing)} task(s) missing/unparsed "
                f"(scored wrong): {', '.join(missing)}"
            )
    return out


def self_test(keys_dir: Path, verbose: bool = True) -> tuple[int, int]:
    """Grade gold outputs (expect 30/30) and a junk directory (expect 0/30)."""
    keys = load_keys(keys_dir)
    gold = grade_dir(keys_dir / "gold", keys, keys_dir, verbose)
    gold_ok = sum(value[0] for value in gold.values())
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for tier in TIERS:
            (root / f"tier{tier}").mkdir()
            for task in TASKS:
                body = "ANSWER: 0\n" if task != 4 else "ANSWER: 1 | pass\n"
                (root / f"tier{tier}" / f"task{task}.txt").write_text(body, encoding="utf-8")
        junk = grade_dir(root, keys, keys_dir)
    junk_ok = sum(value[0] for value in junk.values())
    print(f"self-test: gold {gold_ok}/30 (expect 30), junk {junk_ok}/30 (expect 0)")
    return gold_ok, junk_ok


def main(argv: Sequence[str] | None = None) -> int:
    """CLI for `python -m ados_benchmark grade` and `ab-ladder/grade.py`."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dirs", nargs="*")
    parser.add_argument("--names", nargs=2, default=["A", "B"])
    parser.add_argument("--keys", default=str(KEYS_DIR))
    parser.add_argument("--json")
    parser.add_argument("--verbose", "-v", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    keys_dir = Path(args.keys)
    keys = load_keys(keys_dir)
    if args.self_test:
        gold_ok, junk_ok = self_test(keys_dir, verbose=True)
        return 0 if gold_ok == 30 and junk_ok == 0 else 1
    if not args.dirs or len(args.dirs) > 2:
        parser.error("give 1 or 2 solver dirs")
    res_a = grade_dir(Path(args.dirs[0]), keys, keys_dir, args.verbose)
    res_b = (
        grade_dir(Path(args.dirs[1]), keys, keys_dir, args.verbose) if len(args.dirs) == 2 else None
    )
    out = report(res_a, res_b, *args.names)
    if args.json:
        payload = {
            "A": {k: list(v) for k, v in res_a.items()},
            "B": {k: list(v) for k, v in (res_b or {}).items()},
            **out,
        }
        Path(args.json).write_text(
            json.dumps(payload, indent=1, default=str) + "\n", encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

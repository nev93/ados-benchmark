"""Regrade only the published tier 1–2 answer records, with no inference."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ados_benchmark import grade  # noqa: E402

LADDER = ROOT / "ab-ladder"
RUN = ROOT / "blinded-ab" / "results" / "gemini-neon-high"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def main():
    tasks = {f"tier{tier}/task{task}" for tier in (1, 2) for task in range(1, 7)}
    manifest = read(RUN / "task_manifest.json")
    for task in tasks:
        expected = manifest[task]
        digest = hashlib.sha256((LADDER / "tasks" / f"{task}.md").read_bytes()).hexdigest()
        require(digest == expected, f"Task content changed: {task}")

    keys_dir = LADDER / "keys"
    keys = grade.load_keys(keys_dir)
    scores = {}
    for path in sorted((RUN / "anon").glob("*.json")):
        record = read(path)
        key, task, answer = (record[k] for k in ("opaque_id", "task", "answer"))
        require(key == path.stem and key not in scores and task in tasks, f"Unexpected record: {path.name}")
        ok, _ = grade.grade_one(keys[task], None if answer is None else f"ANSWER: {answer}", keys_dir)
        scores[key] = {"task": task, "correct": bool(ok), "status": "ok" if answer is not None else "no_answer_line"}

    require(len(scores) == 24, "Incomplete published block")
    frozen = (RUN / "scores.frozen.sha256").read_text(encoding="utf-8").strip()
    rebuilt = json.dumps(scores, sort_keys=True, indent=0).encode()
    require(hashlib.sha256(rebuilt).hexdigest() == frozen and rebuilt == (RUN / "scores.json").read_bytes(),
            "Scores do not match the frozen bytes")

    schedule = read(RUN / "schedule.sealed.json")
    published = [r for r in schedule if r["task"] in tasks]
    require(len(published) == 24 and {r["opaque_id"] for r in published} == set(scores), "Schedule mismatch")
    conditions = ("ados", "control")
    require(Counter((r["cond"], r["task"]) for r in published) ==
            Counter((c, task) for c in conditions for task in tasks), "Incomplete task-by-condition match")
    totals = Counter()
    for r in published:
        row = scores[r["opaque_id"]]
        require(row["task"] == r["task"], "Task identity mismatch")
        totals[r["cond"]] += row["correct"]
    recorded = read(RUN / "results.json")["conditions"]
    require(all((totals[c], 12) == (recorded[c]["correct"], recorded[c]["n"]) for c in conditions),
            "Recorded arm totals differ from the regraded answers")
    print(f"Frozen scores match for 24 answers: ADOS {totals['ados']}/12, control {totals['control']}/12.")
    print("This verifies the saved scores, not the withheld full responses or a new model run.")


if __name__ == "__main__":
    main()

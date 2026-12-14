"""Offline, paired regrading of two sets of saved ladder responses."""

import argparse
import hashlib
import json
from pathlib import Path

from ados_benchmark.grade import grade_one, load_keys
from ados_benchmark.paths import KEYS_DIR, LADDER_DIR


def template(tier, labels):
    keys = load_keys(KEYS_DIR)
    rows = []
    for task, key in sorted(keys.items()):
        if task.startswith(f"tier{tier}/") and key["kind"] != "code":
            source = (LADDER_DIR / "tasks" / f"{task}.md").read_bytes()
            rows.append({"task": task, "sha256": hashlib.sha256(source).hexdigest(),
                         "responses": dict.fromkeys(labels)})
    if not rows:
        raise ValueError("No matching tasks")
    return rows


def compare(rows, tier, labels):
    expected = template(tier, labels)
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ValueError("Expected one pair per non-code task in the selected tier")
    keys = load_keys(KEYS_DIR)
    outcomes = []
    for row, item in zip(rows, expected, strict=True):
        task = item["task"]
        if not isinstance(row, dict) or any(row.get(k) != item[k] for k in ("task", "sha256")):
            raise ValueError(f"Expected {task} and its source hash in template order")
        responses = row.get("responses")
        if not isinstance(responses, dict) or set(responses) != set(labels):
            raise ValueError(f"{task}: response labels must match --labels")
        if any(not isinstance(s, str) or not s.strip() for s in responses.values()):
            raise ValueError(f"{task}: both saved responses are required")
        pair = tuple(grade_one(keys[task], responses[name], KEYS_DIR)[0] for name in labels)
        outcomes.append((task, pair))
    return outcomes


def report(outcomes, labels):
    left, right = labels
    names = {(True, True): "both correct", (False, False): "both wrong",
             (True, False): f"{left} only", (False, True): f"{right} only"}
    for task, pair in outcomes:
        print(f"{task}: {names[pair]}")
    n = len(outcomes)
    for i, label in enumerate(labels):
        print(f"{label}: {sum(pair[i] for _, pair in outcomes)}/{n}")
    if all(all(pair) for _, pair in outcomes):
        print("Ceiling: both solved every task. This does not establish equivalence.")
    elif all(a == b for _, (a, b) in outcomes):
        print("No switches. This does not establish equivalence.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", nargs=2, required=True)
    parser.add_argument("--tier", type=int, choices=range(1, 6), default=1)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--template", action="store_true")
    mode.add_argument("--input", type=Path)
    args = parser.parse_args()
    labels = args.labels
    if len(set(labels)) != 2 or not all(label.strip() for label in labels):
        parser.error("Choose two distinct, nonempty prompt labels")
    try:
        rows = template(args.tier, labels)
        if args.template:
            print(json.dumps(rows, indent=2))
            return
        if args.demo:
            print("Synthetic responses only. No model or ADOS prompt used.")
            keys = load_keys(KEYS_DIR)
            for i, row in enumerate(rows):
                gold = "ANSWER: " + keys[row["task"]]["answer"]
                for j, label in enumerate(labels):
                    row["responses"][label] = gold if i == j or i >= 3 else "ANSWER: unknown"
        else:
            rows = json.loads(args.input.read_text(encoding="utf-8"))
        report(compare(rows, args.tier, labels), labels)
    except (OSError, ValueError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()

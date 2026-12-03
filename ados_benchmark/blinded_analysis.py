"""Post-unblinding analysis for the blinded A/B protocol (needs numpy)."""

from __future__ import annotations

import collections
import json
import math
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from ados_benchmark.blinded import SCHEDULE, tier_of


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a proportion."""
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return centre - half, centre + half


def boot_ci(x: Sequence[float], draws: int = 20000, seed: int = 7) -> tuple[float, float]:
    """95% percentile bootstrap interval for the mean of ``x`` (resampling its items)."""
    rng = np.random.default_rng(seed)
    arr = np.asarray(x, float)
    means = arr[rng.integers(0, len(arr), (draws, len(arr)))].mean(1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def signflip_p(d: Sequence[float], draws: int = 200000, seed: int = 11) -> float:
    """Two-sided Monte-Carlo sign-flip permutation test on the mean of paired differences."""
    arr = np.asarray(d, float)
    rng = np.random.default_rng(seed)
    observed = abs(arr.mean())
    signs = rng.choice([-1.0, 1.0], (draws, len(arr)))
    hits = (np.abs((signs * arr).mean(1)) >= observed - 1e-12).sum()
    return float((hits + 1) / (draws + 1))


def leak_audit(run: Path, rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Can naive Bayes tell ADOS from CONTROL outputs from the redacted text? (5-fold CV x5)."""
    docs: list[str] = []
    labels: list[int] = []
    for r in rows:
        if r["cond"] not in ("ados", "control"):
            continue
        docs.append((run / "anon_full" / f"{r['opaque_id']}.txt").read_text("utf-8"))
        labels.append(1 if r["cond"] == "ados" else 0)
    y = np.array(labels)
    n = len(y)
    if n < 10:
        return {"n": n, "cv_accuracy": float("nan"), "wilson95": (float("nan"),) * 2, "chance": 0.5}
    toks = [set(re.findall(r"[a-z0-9\[\]_]+", d.lower())) for d in docs]
    accs: list[float] = []
    for rep in range(5):
        idx = np.random.default_rng(rep).permutation(n)
        correct = 0
        for fold in np.array_split(idx, 5):
            train = np.setdiff1d(idx, fold)
            counts = [collections.Counter(), collections.Counter()]
            ndocs = [0, 0]
            for i in train:
                counts[y[i]].update(toks[i])
                ndocs[y[i]] += 1
            vocab = set(counts[0]) | set(counts[1])
            for i in fold:
                lp = [math.log((ndocs[c] + 1) / (len(train) + 2)) for c in (0, 1)]
                for w in toks[i]:
                    if w in vocab:
                        for c in (0, 1):
                            lp[c] += math.log((counts[c][w] + 1) / (ndocs[c] + 2))
                correct += int((lp[1] > lp[0]) == bool(y[i]))
        accs.append(correct / n)
    acc = float(np.mean(accs))
    return {"n": n, "cv_accuracy": acc, "wilson95": wilson(round(acc * n), n), "chance": 0.5}


def _task_means(
    rows: Sequence[Mapping[str, Any]], conds: Sequence[str], tasks: Sequence[str]
) -> dict:
    return {
        c: np.array(
            [
                np.mean([r["correct"] for r in rows if r["cond"] == c and r["task"] == t])
                for t in tasks
            ]
        )
        for c in conds
    }


def main(run: Path, cfg: Mapping[str, Any]) -> dict[str, Any]:
    """Join frozen scores with the (now opened) schedule, write results.json / results.md."""
    sched = json.loads((run / SCHEDULE).read_text("utf-8"))
    scores = json.loads((run / "scores.json").read_text("utf-8"))
    raw = {}
    for path in (run / "raw").iterdir():
        rec = json.loads(path.read_text("utf-8"))
        raw[rec["opaque_id"]] = rec
    rows = [
        dict(
            s,
            correct=scores[s["opaque_id"]]["correct"],
            status=scores[s["opaque_id"]]["status"],
            tok_out=raw[s["opaque_id"]]["tok_out"],
            finish=raw[s["opaque_id"]]["finish"],
            secs=raw[s["opaque_id"]]["secs"],
        )
        for s in sched
        if s["opaque_id"] in scores
    ]
    max_tier = cfg.get("max_tier", 5)
    rows = [
        r
        for r in rows
        if tier_of(r["task"]) <= max_tier
        and r["cond"] in cfg["conditions"]
        and r["seed"] in cfg["seeds"]
    ]
    n_task = len({r["task"] for r in rows})
    # Only complete seed blocks (all conditions x all tasks) enter the analysis (pre-registered).
    per_seed = collections.Counter(r["seed"] for r in rows)
    full = len(cfg["conditions"]) * n_task
    keep = {sd for sd, n in per_seed.items() if n == full}
    seeds = sorted(keep)
    rows = [r for r in rows if r["seed"] in keep]
    conds = list(cfg["conditions"])
    if not rows:
        msg = "# Results\n\nNo complete seed block: nothing was analysed.\n"
        empty: dict[str, Any] = {"model": cfg["model"], "n_tasks": 0, "seeds": [], "n_outputs": 0}
        (run / "results.json").write_text(json.dumps(empty, indent=1), "utf-8")
        (run / "results.md").write_text(msg, "utf-8")
        print(msg)
        return empty
    tasks = sorted({r["task"] for r in rows}, key=lambda t: (tier_of(t), int(t.split("task")[1])))
    tm = _task_means(rows, conds, tasks)
    out: dict[str, Any] = {
        "model": cfg["model"],
        "n_tasks": len(tasks),
        "seeds": seeds,
        "n_outputs": len(rows),
        "conditions": {},
        "contrasts": {},
        "tiers": {},
    }
    lines = [
        "# Results (unblinded after scores were frozen)\n",
        f"Model: {cfg.get('model_source', cfg['model'])}. Tasks: {len(tasks)} (tiers 1-{max_tier}). "
        f"Seed blocks analysed: {seeds}. Outputs graded: {len(rows)}.\n",
        "## Accuracy per condition (over all graded outputs; 95% CI = bootstrap over tasks)\n",
        "| condition | correct / outputs | accuracy | 95% CI (task bootstrap) | mean output tokens "
        "| truncated at token cap | no ANSWER line |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in conds:
        rr = [r for r in rows if r["cond"] == c]
        k, n = sum(r["correct"] for r in rr), len(rr)
        lo, hi = boot_ci(tm[c])
        trunc = sum(r["finish"] == "length" for r in rr) / n
        noans = sum(r["status"] != "ok" for r in rr) / n
        mean_tok = float(np.mean([r["tok_out"] for r in rr]))
        out["conditions"][c] = {
            "correct": k,
            "n": n,
            "acc": k / n,
            "ci_task_bootstrap": [lo, hi],
            "wilson": list(wilson(k, n)),
            "mean_tok_out": mean_tok,
            "truncated": trunc,
            "no_answer": noans,
        }
        lines.append(
            f"| {c} | {k}/{n} | {100 * k / n:.1f}% | {100 * lo:.1f}% - {100 * hi:.1f}% "
            f"| {mean_tok:.0f} | {100 * trunc:.0f}% | {100 * noans:.0f}% |"
        )
    lines += [
        f"\n## Paired contrasts (difference in task-level accuracy; {len(tasks)} tasks; "
        "two-sided sign-flip permutation test, 200k draws)\n",
        "| contrast | mean diff (pp) | 95% CI (task bootstrap) | p | tasks A better / B better / tie |",
        "|---|---|---|---|---|",
    ]
    primary = tuple(cfg["primary_contrast"])
    pairs = [primary] + [p for p in (("ados", "base"), ("control", "base")) if set(p) <= set(conds)]
    for a, b in pairs:
        d = tm[a] - tm[b]
        lo, hi = boot_ci(d)
        p = signflip_p(d)
        win, loss = int((d > 1e-9).sum()), int((d < -1e-9).sum())
        out["contrasts"][f"{a}-{b}"] = {
            "diff": float(d.mean()),
            "ci": [lo, hi],
            "p": p,
            "better": win,
            "worse": loss,
            "tie": len(d) - win - loss,
        }
        tag = "PRIMARY" if (a, b) == primary else "secondary"
        lines.append(
            f"| {a} - {b} ({tag}) | {100 * d.mean():+.1f} | {100 * lo:+.1f} to {100 * hi:+.1f} "
            f"| {p:.3f} | {win} / {loss} / {len(d) - win - loss} |"
        )
    lines += ["\n## By tier (accuracy over outputs)\n", "| tier | " + " | ".join(conds) + " |"]
    lines.append("|---|" + "---|" * len(conds))
    for t in range(1, max_tier + 1):
        cells = []
        for c in conds:
            rr = [r for r in rows if r["cond"] == c and tier_of(r["task"]) == t]
            k = sum(r["correct"] for r in rr)
            if rr:
                cells.append(f"{k}/{len(rr)} ({100 * k / len(rr):.0f}%)")
            else:
                cells.append("-")
            out["tiers"][f"{c}/tier{t}"] = [k, len(rr)]
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    lines.append("\n## Tasks solved at least once per condition\n")
    for c in conds:
        lines.append(
            f"- {c}: {int((tm[c] > 0).sum())} of {len(tasks)} tasks solved in >=1 seed; "
            f"solved in every seed: {int((tm[c] > 0.999).sum())}"
        )
    leak = leak_audit(run, rows)
    out["leak_audit"] = leak
    verdict = (
        "Condition remained **identifiable from redacted reasoning text**: a text-reading judge "
        "would NOT have been blind."
        if leak["wilson95"][0] > 0.55
        else "No clear text-based identifiability above chance."
    )
    lines.append(
        "\n## Blinding audit\n\n- Grader-visible record: opaque id, task id and the extracted "
        "ANSWER line only (no reasoning text, seed, token counts, timings).\n"
        f"- Free-text leakage test (ADOS vs control, redacted full outputs, naive Bayes, 5-fold CV x5, "
        f"n={leak['n']}): accuracy {100 * leak['cv_accuracy']:.1f}% (Wilson 95% "
        f"{100 * leak['wilson95'][0]:.0f}-{100 * leak['wilson95'][1]:.0f}%; chance 50%). {verdict}"
    )
    (run / "results.json").write_text(json.dumps(out, indent=1), "utf-8")
    (run / "results.md").write_text("\n".join(lines) + "\n", "utf-8")
    print("\n".join(lines))
    return out

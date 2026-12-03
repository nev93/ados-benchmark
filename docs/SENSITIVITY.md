# What the tiers 3–5 run can and cannot detect

Written 3 Dec 2026, before any tier 3–5 score exists. Computed with `ados_benchmark/exact_stats.py` (exact enumeration, no simulation).

The confirmatory design is one seed per task and condition, so each task's paired difference (ADOS minus control) is +1, −1 or 0. Ties cannot move a sign-flip test. Two-sided, alpha = 0.05.

| Tasks that differ (not tied) | Smallest split that reaches p < 0.05 |
|---|---|
| 5 or fewer | none (5–0 gives p = 0.0625) |
| 6 | 6–0 (p = 0.031) |
| 8 | 8–0 (p = 0.008) |
| 10 | 9–1 (p = 0.021) |
| 12 | 10–2 (p = 0.039) |
| 15 | 12–3 (p = 0.035) |
| 18 (all of tiers 3–5) | 14–4 (p = 0.031) |

What this means for reading the result:

- Only a large, consistent effect can reach significance on 18 tasks with one seed. A non-significant result will be reported as "no detectable difference at this sample size", not as equivalence (see `blinded-ab/PROTOCOL.md`).
- If fewer than 6 tasks differ, no outcome can be significant. That is a property of the design, stated here in advance.
- The ladder-v2 study (see [ROADMAP.md](../ROADMAP.md)) is planned with enough tasks and seeds to detect smaller effects, with a simulation-based power analysis in its pre-registration.

Reproduce the table:

```bash
python -c "from ados_benchmark.exact_stats import detectable; print(detectable(18))"
```

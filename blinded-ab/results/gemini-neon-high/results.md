# Results (unblinded after scores were frozen)

Model: Google Neon, via AI Studio web chat (https://aistudio.google.com/prompts/new_chat), thinking set to high, max output set to the maximum. Executed by hand in the browser; no API key. Token counts and latency are not available and are recorded as null.. Tasks: 12 (tiers 1-2). Seeds per task per condition: 1. Outputs graded: 24.

## Accuracy per condition (accuracy over all graded outputs; 95% CI = bootstrap over tasks)

| condition | correct / outputs | accuracy | 95% CI (task bootstrap) | mean output tokens | truncated at token cap | no ANSWER line |
|---|---|---|---|---|---|---|
| ados | 12/12 | 100.0% | 100.0% – 100.0% | n/a | n/a | 0% |
| control | 12/12 | 100.0% | 100.0% – 100.0% | n/a | n/a | 0% |

## Paired contrasts (difference in task-level accuracy; 12 tasks; two-sided sign-flip permutation test, 200k draws)

| contrast | mean diff (pp) | 95% CI (task bootstrap) | p | tasks A better / B better / tie |
|---|---|---|---|---|
| ados − control (PRIMARY) | +0.0 | +0.0 to +0.0 | 1.000 | 0 / 0 / 12 |

## By tier (accuracy over outputs)

| tier | ados | control |
|---|---|---|
| 1 | 6/6 (100%) | 6/6 (100%) |
| 2 | 6/6 (100%) | 6/6 (100%) |

## Tasks solved at least once per condition

- ados: 12 of 12 tasks solved in >=1 of 1 seeds; solved in all seeds: 12
- control: 12 of 12 tasks solved in >=1 of 1 seeds; solved in all seeds: 12

## Blinding audit

- Grader-visible record: opaque id, task id and the extracted ANSWER line only (no reasoning text, seed, token counts, timings).
- Free-text leakage test (ADOS vs control, redacted full outputs, naive-Bayes 5-fold CV x5, n=24): accuracy 7.5% (Wilson 95% 2–26%; chance 50%). No clear text-based identifiability above chance.

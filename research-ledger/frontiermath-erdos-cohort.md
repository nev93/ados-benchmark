# FrontierMath Erdős: Fable failure cohort

[Epoch's initial evaluation](https://epoch.ai/latest/announcing-frontiermath-erdos) reports **0/68 for Claude Fable 5 and Claude Fable 5.1**. Every statement had one attempt per model, with up to $300 and 72 working hours, and required a checked Lean proof or disproof. These are the outcomes of the initial runs, not claims about later revisions, model versions, or all AI. InnoEval is a separate benchmark.

[The 68 exact statement IDs](frontiermath-erdos-cohort.csv) are joined from Epoch's [50 formal-conjectures entries](https://github.com/epoch-research/LeanOpenProblems/blob/92bf8f93bb73eaf842676a7181f12ccd11f2acbb/apn/data/erdos/subsets/bloom_selection.json) and [18 autoformalized entries](https://github.com/epoch-research/LeanOpenProblems/blob/92bf8f93bb73eaf842676a7181f12ccd11f2acbb/apn/data/erdos_autoformalized/subsets/bloom_selection.json). A numbered problem may have multiple statements or variants. Join by **statement ID**, not by Erdős number alone. In particular, our first pilot's #138 *difference* variant is not Epoch's selected #138 theorem.

## First queue

| Exact statement | Fable 5 / 5.1 in the initial benchmark | Reference outcome | In-house status |
|---|---|---|---|
| Erdos74.erdos_74 | No checked result in either run | Epoch records a verified disproof by Astra | [Both partial](frontiermath-first-pairs.md) |
| Erdos126.erdos_126 | No checked result in either run | Epoch records a verified proof by Astra | [Plain Sol proof, ADOS partial](frontiermath-first-pairs.md) |
| Erdos1.erdos_1 | No checked result in either run | Disproof in additional Astra attempts outside the fixed protocol, not a scored benchmark success | [Both partial](on-demand-pilot.md) |
| Erdos548.erdos_548 | No checked result in either run | Proof in additional Astra attempts outside the fixed protocol | Queued |
| Erdos571.erdos_571 | No checked result in either run | Proof in additional Astra attempts outside the fixed protocol | Queued |

The initial and additional Astra results are kept separate in the CSV; “not-indexed” is not a failure claim about additional attempts. Source: [Epoch benchmark paper](https://arxiv.org/abs/2609.25050) and [public run archive](https://github.com/epoch-research/LeanOpenProblems-results).

Our local trials with published solutions withheld are **historical reconstructions**, not replications of Epoch's model runs or novel discoveries. Score plain and ADOS under the same local conditions, and distinguish a proof sketch, an independently reviewed mathematical proof, and a kernel-checked Lean certificate. Do not put external budgets in the local timing column.

See the [shared-checkpoint intervention pilot](on-demand-pilot.md) for the follow-up on #126 and #1.

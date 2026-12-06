# First paired tests on Epoch's Fable-miss cohort

One fresh in-house Sol attempt per cell (medium reasoning, eight minutes max, no web or earlier run artifacts). Treatment added the unchanged baseline ADOS text through the subagent interface. These are **historical reconstructions**, not new solutions to open problems, the same model as either Fable, or votes on the official [FrontierMath Erdős](https://epoch.ai/latest/announcing-frontiermath-erdos) leaderboard. The attempt budget, timing, harness, and verifier differ from Epoch's. Times are worker-reported.

| Epoch statement | Plain Sol | Sol + baseline ADOS | Reference |
|---|---|---|---|
| Erdos74.erdos_74 | Partial, ~7:20 | Partial, 7:23 | [Epoch's verified disproof](https://github.com/tadamcz/erdos74) |
| Erdos126.erdos_126 | Complete proof reviewed, 4:06 | Partial, 5:41 | [Epoch's verified proof](https://github.com/tadamcz/erdos126) |

**Plain Sol 1/2; Sol + ADOS 0/2.** #126 is a local mathematical proof pass, not a new Lean evaluation. Read [the standalone proof](erdos126-reconstruction.md). Its polynomial bound is enough for the original statement but is weaker than an exponent already in the reference archive.

On #74, both arms obtained valid subcases or necessary structural bounds but never handled arbitrarily slowly growing deletion budgets. The common endpoint-set bound needs the ordinary bipartite case handled separately when the deletion set is empty.

On #126, both arms found a sign-bit argument for a logarithmic lower bound. Plain Sol kept the weighted prime-power features, bootstrapping negative inner products into a cubic bound. The ADOS arm then sought a general subexponential bound for unit equations, a sufficient but stronger auxiliary problem, and stalled. One hypothesis to test, not a conclusion from this pair: before broadening a problem, compare which structural information the broader version discards, and whether a quantitative argument still works in the original setting.

The two statements were selected before these attempts from cases with checked public reference answers. Counts must not be projected to all 68 statements. No Gemini quota was used.

See [the structure-retention ablation](structure-retention-pilot.md) for matched follow-up runs with no prompt promotion.

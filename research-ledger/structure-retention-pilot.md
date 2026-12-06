# Preserve-structure prompt ablation

This is a six-run exploratory follow-up, not a promotion. Same in-house Sol model and medium effort; independent fresh contexts; local tools allowed; no web or access to prior work; eight-minute cap. The only instruction difference between arms was the following paragraph appended to P0:

> Before generalizing or compressing a useful partial result, identify one distinction the new representation loses. If that distinction could decide the next step, keep both representations and try one concrete inference in the original setting before pursuing the broader problem.

| Case | Unchanged P0 | P0 plus paragraph | Interpretation |
|---|---|---|---|
| Erdős #126, development reruns | 1/2: reviewed proof in 5:33; partial in ~7:15 | 0/2: partials in 7:18 and ~6:37 | Does not support the patch on the task that motivated it. |
| Erdős–Sós #548, classical strict-threshold variant | 0/1: partial in 1:23 | 0/1: partial in 3:27 | No full solve in either arm. The patched attempt independently proved the [broom case](broom-partial.md). This is not Epoch’s exact formal statement: the strict threshold is stronger when the cutoff is half-integral. |

The #126 control proof uses a positive-semidefinite residue kernel, gcd normalization, and a finite set of anchors to prove a polynomial lower bound. A separate grader checked the prime-power cutoff, the self-opposite residue at 2, and the covering estimate. It differs from [the earlier standalone proof](erdos126-reconstruction.md) and does not claim a new exponent or priority. The patched attempts retained more of the valuation structure in some partial arguments, but neither produced a height-independent bound beyond logarithmic. The earlier development attempts are not pooled with this ablation.

On the tree task the control proved paths and leaf-rich trees; matched-agent progress logs also contain a short-leg matching case. The patched final answer added the independently checked path-rotation proof for all brooms. Timing is time to stop, not solve time for partials. Mathematical review is not Lean evaluation.

**Disposition: leave P0 unchanged.** More detailed partial proofs are useful, but they do not offset a missed full solution. The next candidate comparison should test choosing when to apply extra procedure, rather than stacking this paragraph onto every hard task. No Gemini quota was used.

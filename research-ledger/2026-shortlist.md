# 2026 research challenge shortlist

These are **candidate sources, not results**. The solved originals are historical reconstructions, not claims of novelty. A separately generated extension or changed instance can test transfer; it must not be described as solving the original open problem. The paper links on this page are for the operator and grader, not solver inputs.

| Candidate | 2026 source | Full-credit acceptance test |
|---|---|---|
| Erdős #125: restricted-digit sumsets | [DeepMind, formal proof search study, §3 and Table 1](https://arxiv.org/html/2605.22763v2) | Prove the exact lower-density statement for the prescribed sumset; upper density, natural-density assumptions, and finite counts do not suffice. The published result gives an independent reference. |
| Erdős #12(i): sparse sets with a divisibility constraint | [DeepMind, formal proof search study, §3 and Table 1](https://arxiv.org/html/2605.22763v2) | Give a construction and prove both the global no-divisibility condition and the stated asymptotic density lower bound. A finite construction is not the theorem. |
| Erdős #183: multicolour triangle Ramsey numbers | [OpenAI, Ten advances in mathematics and theoretical computer science](https://openai.com/index/ten-advances-in-mathematics/) | For the full reconstruction, prove the stated asymptotic lower bound. For a scoped finite derivative, preregister the vertex and colour targets and require an explicit colouring checked over every triangle; never count the finite witness as the full theorem. |

Priority: **#125** is the best direct comparison because the source reports that agent architecture affected solve efficiency on that exact problem. **#183** offers the cleanest finite-certificate derivative. **#12(i)** adds a different type of construction and is a harder proof track.

## Before a scored run

- Freeze the source revision, exact statement or derivative, acceptance test, and budget. Don't choose a target after seeing the solvers' outputs.
- Separate `reconstruction` (published statement, solution withheld at run time) from `transfer` (new variant, ground truth or verifier held out). No-web trials can't establish that a published idea was absent from training data.
- Compare the same model with baseline, ADOS, and a length-matched control where practical. Report cross-model comparisons separately. Three fresh runs per condition are a useful pilot, not alone a population-level claim.
- A proof needs a faithful formal statement and kernel-checked proof without new proof gaps or axioms, or a separately reviewed complete mathematical argument. Scoped checkpoints, code witnesses, and full theorems get different labels. The scanner pilot is calibration and does not count as a 2026 frontier result.

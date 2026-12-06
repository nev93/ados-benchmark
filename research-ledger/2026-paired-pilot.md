# 2026 research reconstruction: first paired pilot

**Sol solved 3/4 with baseline instructions and 3/4 with baseline ADOS (P0). No ADOS-only solve.** Each pair used fresh in-house gpt-6.2-sol agents, medium reasoning, a limit of eight minutes, local tools allowed and no web or reference papers provided. The added P0 text was delivered through the subagent instruction interface, not a separate ChatGPT system setting. One attempt per cell. Timings are worker-reported to the completed proof or stopping point, not standardized inference latencies.

| Published problem | Plain Sol | Sol + P0 | Grading |
|---|---:|---:|---|
| [Erdős #125: digit-restricted sumset lower density](https://arxiv.org/html/2605.22763v2) | Full proof, ~4:02 | Full proof, 3:52 | Both proved zero lower density. |
| [Erdős #138: van der Waerden gaps](https://www.erdosproblems.com/138) | Full proof, 0:20 | Full proof, 0:29 | Both proved the gaps diverge. Neither claimed the source's stronger gap bound. |
| [Erdős #183: multicolour triangle Ramsey growth](https://openai.com/index/ten-advances-in-mathematics/) | Partial, 0:51 | Partial, 1:41 | Both proved the extended limit exists; neither proved it infinite. Both incorrectly described the already-resolved question as open. The times are early stops, not solve times. |
| [Anchored GDA last-iterate convergence](https://arxiv.org/abs/2604.03782) | Full proof, 0:20 | Full proof, 0:13 | Both proved the squared-residual rate for the requested schedule. |

## Proof checks

- **#125.** Both constructed a limit of closely approximated slopes (4^n/3^m). The exact split into head and tail digits leaves uniform periodic gaps in the projected sumset at the approximating scales. Nested intervals preserve the gaps at their limit slope; period-wise measure bounds force that compact sumset to be null. Disjoint grid cells attached to integer sums near it then give a subsequence of vanishing densities. The proof checks the passage from the compact set to the original integer liminf.
- **#138.** Both extended a colouring that avoids a monochromatic (k)-term progression. For any two constraints on a new point, the last old integer in its congruence class modulo the least common multiple lies in both monochromatic old tails; their assigned colours agree. Any dangerous longer progression meets one of those constraints. This proves a growing gap without assuming a formula for van der Waerden numbers.
- **#183.** The disjoint-palette product is valid and supplies supermultiplicativity. Fekete's argument then gives an extended limit, but it does not imply that the limit is infinite. The cited 2026 paper and [formal proof](https://github.com/openai/ten-proofs/blob/94bc0feb6a9ff12c7d31d6de640a725c9d43d2b6/MulticolorTriangleRamsey.lean) resolve the target. Neither trial gets credit for it.
- **Anchored GDA.** Plain Sol bounded consecutive step lengths. P0 Sol bounded the residual with the anchor coefficient held fixed over one step, then bounded coefficient drift. Both prove the required rate by restoring the exact iterate residual at the end. The [follow-up note](anchored-gda-followup.md) is separate from the score.

These are mathematical proof reviews, not Lean runs of the generated answers. These are public reconstructions; withholding reference papers at run time does not rule out training exposure. No result licenses a general speed or capability claim. This pilot did not use Gemini or another paid external model session.

See [the Ramsey stopping-rule ablation](ramsey-status-ablation.md) for a follow-up with no full solves.

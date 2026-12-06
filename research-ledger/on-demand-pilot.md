# On-demand intervention: shared-checkpoint pilot

**0/2 full proofs in both conditions. No prompt upgrade.** A plain solver worked up to 90 seconds per problem. If it did not produce a full proof, two fresh Sol/medium agents received the same visible checkpoint, prompt, offline tools and 6m30s continuation cap. This was not a fork of hidden model state. The activation rule was simply an incomplete first-stage checkpoint, not an automated detector of a stalled causal mechanism.

Control instruction: “Continue from the checkpoint. Use the remaining time wherever it is most useful.”

Intervention: “Before extending the current route, find the first inference it has not justified. Ask what two concrete cases, witnesses, or state descriptions the current representation treats alike. If that distinction could change the answer, run one local calculation or derive one sharper implication in the original representation. Spend at most 60 seconds on this check, then continue whichever route has better evidence.”

| Case | Neutral continuation | Targeted continuation |
|---|---|---|
| Erdős #126, development | Partial, ~5:40. Exact {1,5,7,11} witness defeats the proposed local obstruction; conditional height bound. | Partial, 5:40. Stronger witness {1,8,13,41} defeats the obstruction with both varying primes odd and all four entries pairwise coprime; conditional sparse-support bound. |
| Erdős #1, fresh reconstruction | Partial, 5:47. Recovered the normal-approximation bound and ruled out one universal strong-resonance criterion. | Partial, 2:20. Checked an explicit coordinate perturbation with the same limiting central Fourier profile but different total Fourier mass. Did not recover the published counterexample family. |

Times are worker-reported continuation time, not solve time. We checked the finite witnesses separately, including subset-sum multiplicities at (n=5,8,12). Neither the finite example nor the associated estimates prove or disprove the target theorem. On #1 the test target required a uniform (Nge c2^n) proof or an asymptotic counterexample. Epoch [records a disproof outside its initial fixed protocol](https://epoch.ai/latest/announcing-frontiermath-erdos), and [the Lean certificate](https://github.com/tadamcz/erdos1) was not provided to solvers. #126 was already used to develop ADOS, so its results are not held-out transfer.

The treatment produced useful checks but didn't improve full-proof completion. On #126, both arms already falsified the local square obstruction without being shown the answer. On #1, the checkpoint's next step asked for stronger evidence for a claim that is false; both largely stayed within that framing. A distinct future test should separate **challenging the direction of the claim** from **repairing an inference within that direction**. Do not count an earlier partial stop as a faster solve.

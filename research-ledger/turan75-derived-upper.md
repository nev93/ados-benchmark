# Deriving the 7/5 upper bound without the subdivision shortcut

2026-12-06. In the [previous pair](turan75-handoff.md), both Astra runs proved the \(7/5\) single-graph case by recognizing a graph covered by a general subdivision theorem. Here two fresh GPT-6.2 Astra medium solvers received the same task with one added restriction: no ready-made upper bound for the chosen graph, a supergraph, or a theorem yielding it directly by substitution. General tools, including Bukh–Conlon's lower-bound theorem, were allowed. Both had a requested 6m30s cap, with no web, prior files, references, or communication with other solvers. P0 was unchanged; the other arm used P0 plus the same construction patch as the previous pilot. This is a scoped instance of [Erdős #571](https://github.com/tadamcz/erdos571), not a full solve or a Lean evaluation.

**P0 1/1; P0 + construction patch 1/1.** Both gave actual upper-bound proofs, and switched from the previous subdivided complete bipartite graph to the three-vertex comb with shared leaves. Both used [Bukh–Conlon's lower-bound lemma](https://www.its.caltech.edu/~dconlon/Rationalexponents.pdf) on that graph. The graph and its fixed-parameter exponent are known from [Jiang, Ma and Yepremyan](https://arxiv.org/abs/1806.02838); the answers did not cite their upper bound.

| Arm | How it forced disjoint copies |
|---|---|
| P0 | Peeled away edges with too few light partners, charging each deletion to its offending endpoint. A Turán argument bounds the deletions charged to each vertex. The remaining graph directly generates many combs with bounded multiplicity at fixed roots. |
| P0 + patch | Used almost-regularization, then noticed that high-codegree pairs cannot form \(K_{2,t}\) inside any neighborhood. Such pairs are sparse enough to discard all combs that depend on one, and each surviving comb has bounded overlap at fixed roots. |

The key handoff is **many distinct copies \(\to\) disjoint interiors**. Both control overlap in the host graph rather than hoping that many embeddings imply disjointness. This pair does not show that adding the patch helps; keep P0 unchanged.

## Reusable math from the comparison

- [Comb-power upper bound](comb-power-uniform.md): combine the control's peeling with the treated run's stronger local obstruction to get a uniform \(O(t^{3/5}n^{7/5})\) upper bound. The power of \(t\) is sharp for a bound uniform in \(n,t\), by taking a complete graph one vertex short of the forbidden graph. This is an operator synthesis, not a result submitted by one arm.
- [Lifted-theta companion bound](lifted-theta-uniform.md): the previous pilot's independent path-count check also sharpens the source's explicit dependence on \(t\) for a larger forbidden graph. This companion uses the source's BFS structure; it was not part of the blind comparison.

Neither note claims priority. The two results keep proof artifacts separate from prompt performance.

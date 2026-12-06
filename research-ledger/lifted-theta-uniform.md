# A quantitative upper bound for lifted length-three thetas

This note follows the layered construction in [Jiang, Ma and Yepremyan, Theorem 5.2](https://arxiv.org/pdf/1806.02838#page=12), which gives a coefficient of \(12^4t^6\) in the arXiv proof. Combining that argument with the [asymmetric path count](turan75-handoff.md#operator-cross-check-a-shorter-asymmetric-counting-lemma) gives
\[
\operatorname{ex}(n,F_t)\le C t^{6/5}n^{7/5}\qquad(t\ge2,\ n\ge1)
\]
for an absolute \(C\). Here \(F_t\) consists of \(t\) internally disjoint three-edge paths between two endpoints, plus a new hub and distinct two-edge paths from the hub to every vertex on one bipartition side of this theta. The \(n\)-exponent and construction are from the literature; this note only improves the displayed dependence on \(t\) relative to that proof. No priority claim is made.

**Proof.** Take a maximum cut of an \(F_t\)-free host and prune to a bipartite subgraph of minimum degree \(d\ge e(G)/(2n)\). All constants below are absolute. If \(d\le C_0t^2\) for a sufficiently large absolute constant \(C_0\), then \(e(G)=O(t^2 n)\). This suffices when \(n\ge t^2\), since \(t^2 \le t^{6/5} n^{2/5}\); when \(n<t^2\), the trivial \(e(G)\le n^2\) suffices instead. Assume, then, \(d>C_0t^2\). Choose a vertex of degree \(d\), construct BFS layers \(L_i\) from it, and write \(b=|L_2|\), \(c=|L_3|\).

The asymmetric count bounds a \(\Theta_t\)-free graph on parts of sizes \(u,v\) by \(O(t^{2/3}(uv)^{2/3}+t(u+v))\) edges. In the \(L_1,L_2\) graph, restrict \(L_2\) to vertices with at least \(2t+2\) neighbors in \(L_1\); a theta there would lift through fresh vertices of \(L_1\) to the BFS root. Adding back the light edges and using \(|L_1|=d\) gives
\[
d(d-1)\le e(L_1,L_2)\le C_1[t^{2/3}(db)^{2/3}+t(d+b)].
\]
Absorb the \(td\) term for large \(C_0\). The first or third term is then \(\Omega(d^2)\); either gives \(b=\Omega(d^2/t)\). Substitution shows \(e(L_1,L_2)/(db)=O(t/d+t/b)\), hence for large \(C_0\) at least \(db/2\) edges go from \(L_2\) to \(L_3\).

Partition \(L_2\) by parent in the BFS tree. For a vertex in \(L_3\), keep all its edges into a branch if it has at least \(2t+2\) neighbors there (rich graph), or keep one edge into that branch if it has fewer (lean graph). If the rich edges originally comprise at least half, the rich graph has \(\Omega(db)\) edges and is \(\Theta_{t^2}\)-free. Otherwise the lean graph has \(\Omega(db/t)\) edges and is \(\Theta_t\)-free. Here is the lift verification. Write any theta's paths as \(u-a_i-b_i-v\) with \(u,b_i\in L_3\). In the lean graph the \(a_i\)'s occupy different branches and none is in \(v\)'s branch, so join \(v,a_1,\dots,a_t\) back to the BFS root via their parents. In the rich graph, if some branch contains at least \(t\) of the \(a_i\)'s, lift from its parent to \(u\) and the corresponding \(b_i\)'s via distinct new neighbors within the branch. The threshold \(2t+2\) leaves a choice even after excluding \(v\), all \(t\) chosen \(a_i\)'s, and any previously used intermediates. If no branch contains \(t\), the \(t^2\) internal \(a_i\)'s occupy at least \(t+1\) branches; choose \(t\) outside \(v\)'s and lift from the BFS root.

Apply the asymmetric count with parameter \(t^2\) on the rich graph or \(t\) on the lean graph, multiplying the latter inequality by \(t\). Either case gives the uniform bound
\[
db=O(t^{5/3}(bc)^{2/3}+t^2(b+c)).
\]
Absorb \(O(t^2b)\) using \(d>C_0t^2\). The remaining terms imply
\[
c=\Omega\!\left(\min\left\{\frac{d^{3/2}b^{1/2}}{t^{5/2}},\frac{db}{t^2}\right\}\right)
 =\Omega(d^{5/2}/t^3).
\]
Now \(c\le n\), so \(d=O(t^{6/5}n^{2/5})\) and \(e(G)\le2nd\), as claimed.

The [template replay](check-turan-lifts.mjs) checks injectivity and required edges for the three lift cases at each \(2\le t\le40\). The preceding pilot checks the asymmetric bound's local path counts on all \(4+4\) graphs. These are finite regressions; the inequalities above give the uniform result.

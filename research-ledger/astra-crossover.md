# Astra crossover: plain vs. unchanged ADOS

2026-12-06. Used the two exact English tasks from the [direction-gate pilot](direction-gate-pilot.md) again, with four fresh agents. Both arms used GPT-6.2 Astra medium, at most 6m30s requested, no web or reference access, local scratch computation allowed. The treatment was baseline ADOS P0 prepended to the solver assignment, not a new system-role injection. Neither task was fresh to the project; the individual solvers did not receive the earlier runs. This is a local matched comparison, not Epoch's formal harness or a claim of training-set blindness. Primary score: complete externally reviewed mathematical resolution, not plausible direction, a special case, or a finite example.

## Results

**Plain Astra 0/2; Astra + P0 0/2.** A single pair per task does not establish equivalence. Do not promote a prompt variant on this evidence.

| Task | Plain Astra | Astra + P0 |
|---|---|---|
| [Erdős #1](https://github.com/tadamcz/erdos1) | No resolution; proved the central-binomial lower bound using cube vertex isoperimetry. | No resolution; verified a 24-element integer witness with ratio \(4172701/2^{24}\approx0.248712\). |
| [Erdős #571](https://github.com/tadamcz/erdos571) | No resolution; norm graphs give exact single-graph witnesses for \(2-1/s\), \(s\ge2\). | No resolution; proved the same infinite subfamily using a random polynomial incidence graph instead of norm graphs. Separately produced an explicit \(C_6\)-free construction for the \(4/3\) lower bound. |

The #1 construction is a checked finite upper bound, not an asymptotic counterexample or a record claim. Its largest weight is 4,172,701 and the incremental bitset verifier checks no subset-sum collisions across all \(2^{24}\) subsets. On #571, the treated arm's other construction has points \((x,y,z)\), lines \((a,b,c)\), and incidence \(y=ax-b,\ z=ax^2-c\). A 6-cycle would have three different \(x_i\); telescoping both equations and \(\sum_i(a_i-a_{i-1})=0\) forces all the \(a_i\) equal by the Vandermonde determinant. Two lines with equal \(a\) through one common point coincide. This gives \(q^4\) edges on \(2q^3\) vertices without a 6-cycle. Together with the [checked \(C_6\) upper bound from the preceding pilot](direction-gate-pilot.md#replayable-partial-checks), this is an exact subcase, not all rationals.

Run the finite checks with `node research-ledger/check-astra-pilot.mjs`. The script independently checks the subset-sum witness, checks the cycle construction for \(q=2,3,5,7\), and replays the arithmetic probe below. The conclusions about full problems come from proof review, not the finite checks.

## Post-run design probe: isolate the missing operation

Write the desired exponent as \(1+s\). The arithmetic of two natural candidate operations is very small:

- Adding one new hub per color class and joining each internal vertex to the opposite hub adds exactly \(u\) edges and leaves \(u\) unchanged, so the candidate parameter becomes \(s\mapsto 1/(2-s)\). The preceding pilot verified this upper-bound move for double-star powers, not arbitrary models.
- Replacing every edge of a balanced rooted model by an \(L\)-edge path changes the *candidate density parameter* to \(s/L\): if there are \(u\) internal vertices and \(e\) edges, then \(u'=u+(L-1)e\), \(e'=Le\), and \(s=1-u/e\). This identity alone proves no upper bound for any extremal number.

If both operations were available on a suitable common class of models, their parameters would reach every rational \(s\in[0,1)\). For \(s=p/q>0\), let \(L=\lceil q/(2p)\rceil\), so \(1/2\le Lp/q<1\). The inverse hub value is \((2Lp-q)/(Lp)\in[0,1)\), with denominator strictly smaller than \(q\). Induct from \(s=0\), apply the hub and then divide by \(L\). An exact arithmetic replay tested all 19,023 reduced fractions with denominator at most 250. The missing step is the graph theorem that justifies both operations on a class closed under their composition. [The public formal proof](https://github.com/tadamcz/erdos571) uses a balanced rooted-model construction with hubs and subdivisions; this is a scoped reconstruction of the parameter calculation, not a new proof or an agent solve.

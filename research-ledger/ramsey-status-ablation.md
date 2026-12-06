# Ramsey: stale-status stopping-rule ablation

One exploratory pair on the same disclosed 2026 research reconstruction, not a fresh task and not an accepted prompt upgrade. Both arms used Sol, medium reasoning, fresh contexts, no web, and an eight-minute cap. The operator and grader knew that [the problem was resolved in 2026](https://openai.com/index/ten-advances-in-mathematics/); neither solver was told the answer or given the proof.

The only change from P0 was one paragraph:

> A remembered label such as “open”, “impossible” or “already solved” is not a proof or a stopping condition. If it would stop you, use the remaining budget to test a concrete construction or derive a narrower checkable statement; report only what you establish.

| Arm | Elapsed to stop | Full proof? | Checked partial |
|---|---:|---|---|
| P0 | 0:32 | No | Extended root limit exists by palette-product supermultiplicativity; stopped with a stale “open problem” label. |
| P0 plus stopping-rule paragraph | 6:49 | No | Explicit five-colour sum-free witness and amplification give a root lower bound of \(321^{1/5}\approx3.171765\). Did not assert the problem was open. |

The lower bound is still finite and does not answer the task. [Schur number five was already determined to be 160](https://arxiv.org/abs/1711.08076); the observed output is a reconstructed witness, not a new Schur bound. This pair suggests a change in search behavior, not a solve-rate or speed improvement. Test on preselected fresh problems before promoting the patch.

## Certificate check

A reflective colouring of the nonzero residues modulo \(161\) satisfies a stronger condition than the sum-free partition needed on \([1,160]\). This independent loop checks all 25,600 ordered pairs:

    a = "35311252352151134553211224534511323444111425435411452354113242253111543531511325"
    assert len(a) == 80 and set(a) == set("12345")
    def c(x): return a[min(x, 161-x)-1]
    for x in range(1,161):
        for y in range(1,161):
            z = (x+y) % 161
            assert not (z and c(x) == c(y) == c(z))

For amplification, combine sum-free colourings of \([1,N]\) and \([1,H]\) with disjoint palettes and put \(p=2N+1\). Use the first colouring on \(qp+x\) for \(0\le q\le H,1\le x\le N\), and the second on \(ap-u\) for \(1\le a\le H,0\le u\le N\), by the colour of \(a\). The blocks partition \([1,Hp+N]\). For any monochromatic sum, the within-block residual difference has absolute value less than \(p\), forcing equality of the residual equation and equality of the quotient equation separately. Old-palette sums violate the first colouring; new-palette sums violate the second. Iterating the witness gives \(5t\) colours on \([1,(321^t-1)/2]\). Colour edges by the colour of their positive differences to forbid monochromatic triangles. The resulting root lower bound is \(321^{1/5}\), not infinity.

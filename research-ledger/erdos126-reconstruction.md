# Erdős #126: in-house reconstructed proof

An offline in-house baseline Sol trial produced the proof below in about 4:06. A separate reviewer checked it, including the \(p=2\) case and all cutoff inequalities. This is a reviewed mathematical argument, not a kernel-checked Lean submission. It does not claim priority: [Epoch's benchmark](https://epoch.ai/latest/announcing-frontiermath-erdos) records an earlier verified proof, and [its proof archive](https://github.com/tadamcz/erdos126) has several polynomial bounds, including a stronger exponent.

**Claim.** If \(A\) is a set of \(n\ge3\) distinct nonnegative integers and \(s\) is the number of distinct primes dividing \(a+b\) for distinct \(a,b\in A\), then \(n-1\le 288s^3\). In particular the extremal minimum number of primes divided by \(\log n\) tends to infinity.

## Proof

Discard zero if present and call the resulting positive set \(B\), of size \(N\ge2\). Retain the original prime support \(P\), so \(|P|=s\). Define
\[
 d(x,y)=\log\frac{\max(x,y)}{\gcd(x,y)},\qquad
 C(x,y)=\log\frac{x+y}{\gcd(x,y)}.
\]
The distance \(d\) is a metric because the multiplicative height of a reduced rational is submultiplicative. Let \(D\) be its diameter and let \(L\) be the maximum of \(C(x,y)\) over distinct \(x,y\). Since \(d(x,y)\ge\log 2\) for distinct \(x,y\), we have \(L\le2D\).

For each \(p\in P\), pair the distinct opposite classes \(r,-r\bmod p^k\) and include a coordinate
\[
 \sqrt{\log p}\,\bigl(1_{x\equiv r}-1_{x\equiv-r}\bigr)
\]
when \((k-v_p(r))\log p\le L\); orient each pair once and omit coordinates identically zero on \(B\). The valuation is well-defined on each such nonzero class. Denote the concatenated feature vector by \(\Phi(x)\), its \(p\)-block by \(\Phi_p(x)\), and its inner-product kernel by \(K(x,y)\). There are at most \(L/\log p\) active levels for each \(x,p\), so \(\|\Phi(x)\|^2\le sL\).

For distinct \(x,y\), an omitted self-opposite level contributes equally to both congruences \(x\equiv y\) and \(x\equiv-y\pmod {p^k}\). Every non-self opposite level is retained: there \(v=v_p(x)=v_p(y)<k\) and \((k-v)\log p\le C(x,y)\). The cutoff can therefore delete only positive contributions to \(K\), giving
\[
K(x,y)\le\sum_{p\in P}\bigl(v_p(x-y)-v_p(x+y)\bigr)\log p
\le\log\frac{|x-y|}{x+y}<0 .
\]
The last inequality uses that all prime factors of \(x+y\) belong to \(P\).

Let \(O(x,y)\) count the weight of the opposite-sign coordinates. The zero-class levels remove exactly the common valuations. There is at most one more self-opposite level, for \(p=2\) and equal \(2\)-adic valuations. Hence \(O(x,y)\ge C(x,y)-\log2\ge d(x,y)/3\), since \(C(x,y)\ge\log3\). Take \(O(x,x)=0\).

Fix \(p\). Partition \(B\) by the sign of its normalized units: choose opposite labels for opposite units modulo \(p\) for odd \(p\), and use the odd unit modulo \(4\) at \(p=2\). Every nonzero coordinate of \(\Phi_p\) has constant sign within each part. A nonempty part \(U\) satisfies
\[
 \left\|\mathbb E_{x\in U}\Phi(x)\right\|^2\le \frac{sL}{|U|}
\]
by off-diagonal negativity. With \(m_p=\mathbb E_{x\in B}|\Phi_p(x)|\), Jensen across parts and the constant signs give \(\|m_p\|^2\le 2sL/N\). Thus \(m=(m_p)_{p\in P}\) satisfies \(\|m\|^2\le2s^2L/N\).

One diameter endpoint \(b\) satisfies \(\mathbb E_xd(x,b)\ge D/2\) by the triangle inequality. Consequently
\[
 D/6\le\mathbb E_x O(x,b)
 \le\langle m,|\Phi(b)|\rangle
 \le \sqrt{2s^3L^2/N}
 \le D\sqrt{8s^3/N}.
\]
Cancel \(D>0\) and square: \(N\le288s^3\), as required.

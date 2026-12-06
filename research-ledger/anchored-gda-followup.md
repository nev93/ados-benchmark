# Anchored GDA: a parameter-range follow-up

AI-assisted mathematical note, independently checked in-house. This extends the parameter range stated in [Surina et al., Theorem 3.1](https://arxiv.org/html/2604.03782), not a claim of literature-wide novelty. The original paired trial asked only about gamma >= 2, and this note is not part of its score.

**Claim.** The same anchored update has squared last-iterate residual O(1/t) for every fixed gamma > 1, for a monotone K-Lipschitz operator on a real Hilbert space with a zero. Constants may depend on gamma and the data.

Normalize F=G/K. Put n=t+gamma, a=n^(-1/2), b=gamma/n, lambda=b/a and r=F(z)+lambda(z-z0), so z_next=z-a*r. Then

    q = sqrt((1-b)^2+a^2)
      = 1 - (gamma - 1/2)/n + O(n^-2).

Choose 1/2 < c < gamma-1/2. Eventually q <= 1-c/n. Since 1-b >= 0, monotonicity against a zero z* and Lipschitzness give
`||z_next-z*|| <= q ||z-z*|| + b ||z0-z*||`.
Induction bounds the iterates: take a tail bound at least the first tail value and gamma times the anchor distance divided by c.

Hold lambda fixed through the update. The new residual with that frozen coefficient is (1-b)r + DeltaF, where DeltaF=F(z_next)-F(z). Monotonicity gives <DeltaF,r> <= 0 from z_next-z=-a*r, and ||DeltaF|| <= a||r||. Thus the frozen residual has norm at most q||r||. Updating lambda changes it by at most C n^(-3/2), by boundedness and the mean-value theorem on gamma/sqrt(n). Hence

    ||r_next|| <= (1-c/n)||r|| + C n^(-3/2).

Choose A large enough for the first tail iterate and with (c-1/2)A >= C. Then ||r|| <= A/sqrt(n) implies
`||r_next|| <= A(1-1/(2n))/sqrt(n) <= A/sqrt(n+1)`.
The latter inequality is convexity of x ↦ (1+x)^(-1/2) at zero. Subtracting lambda(z-z0) gives ||F(z)||=O(n^(-1/2)), proving the claim. This argument does not give the same O(1/t) rate at gamma=1.

See [the boundary follow-up](anchored-gda-boundaries.md) for the sharp universal convergence threshold and the rotation counterexample.

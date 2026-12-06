# Partial proof: brooms at the Erdős–Sós threshold

A broom is a tree on \(k\) vertices consisting of a single length-\(\ell\) path starting at its center and \(p=k-1-\ell\) additional leaves attached to the same center. This is a partial result for the [Erdős–Sós theorem](https://arxiv.org/abs/2609.17877), obtained in one local reconstruction attempt and checked separately. It is not a claim of novelty or a proof of the full theorem.

**Lemma.** A graph of average degree greater than \(k-2\) contains every \(k\)-vertex broom.

**Proof.** Delete vertices while their degree is at most \((k-2)/2\). The positive surplus \(e-(k-2)|V|/2\) cannot decrease, so the remaining graph \(H\) is nonempty. It has minimum degree at least \(q=\lfloor k/2\rfloor\) and a vertex \(u\) of degree at least \(k-1\). If an \(\ell\)-edge path starts at \(u\), it uses at most \(\ell\) other neighbors of \(u\), and at least \(p\) neighbors are left for the leaves.

Otherwise let \(P=(u=v_0,\ldots,v_d)\) be a longest path starting at \(u\); \(d<\ell\). For each neighbor \(v_i\) of \(v_d\), take the path from \(u\) through \(v_i\), jump to \(v_d\), then follow the suffix backwards through \(v_{i+1}\). This has length \(d\), and for \(i=d-1\) denotes the original path. The resulting endpoints form a set \(R\subset V(P)\setminus\{u\}\) with \(|R|\ge q\). None has a neighbor outside \(P\), since that would extend an equally long \(u\)-rooted path.

Every vertex outside \(P\) loses at most \(d-q\) neighbors when deleting \(P\setminus\{u\}\); its remaining degree is at least \(2q-d\). Also \(u\) has a neighbor outside \(P\) since \(d<\ell\le k-1\). Thus a greedy start at \(u\) constructs a path \(Q\) of length \(f=\ell-d\le2q-d\) using no other vertex of \(P\). Reverse \(Q\) and append \(P\), ending with an \(\ell\)-edge path. Its starting vertex has at most \((d+1-q)+(f-1)=\ell-q\) neighbors already on this path, and therefore at least \(2q-\ell\ge p\) unused neighbors. Add \(p\) leaves there.

The local task used the classical strict threshold. When the edge cutoff is half-integral this is stronger than [Epoch's exact formal statement](https://github.com/tadamcz/erdos548/blob/main/Challenge.lean), which uses a rational threshold plus one. Neither arm produced the full theorem.

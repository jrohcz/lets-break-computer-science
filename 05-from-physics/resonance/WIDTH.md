# When does the specification force independent channels?

This is a deduction made after [the wave test was specified](PLAN.md).
It does not assume a chain. A channel here is a common orthogonal
eigendirection of every permitted frequency matrix. It can extend across
the entire material.

## Model

Let S, T, U denote the **missing** positions of the three sources,
each a subset of {1,…,n}. Consider an n-dimensional classical linear wave
system with a Hermitian frequency matrix

    H(S,T,U) = H₀ + A(S) + B(T) + C(U).

A, B and C vanish on the empty set. Each source can act on the whole
medium in an arbitrary basis. The dependence on a source's own set may
be nonlinear. Only the contributions of separate sources must add.
No positive increments, per-item controls, commutation, locality or
sparsity are assumed.

After shifting a fixed threshold to zero, require exactly
n − |S ∪ T ∪ U| negative eigenvalues, counting multiplicity. For all
inputs, every eigenvalue must be ≤ −g or ≥ g, for one g > 0. Define W
as the largest frequency over **all** settings minus the smallest over
**all** settings. This is a span of resonance centers in frequency units.
It says nothing about energy dissipation, observation time or linewidth.

**Claim.** W ≥ 6g. Equality holds precisely when a single unitary change
of basis puts the entire family in the form

    H(S,T,U) = −g I + 2g (P_S + P_T + P_U),

where P_S is the projection onto the coordinates in S. An arbitrarily
small increase in the budget above 6g allows systems with no common
proper nonzero invariant subspace for n ≥ 2.

## The lower bound

Scale g to one. Write X_A(S) = H₀ + A(S), and similarly for B and C.
Use `*` for the full set. Matrix inequalities use the positive semidefinite
order. With all positions present H₀ ≤ −I. With any one source missing
every position `X_A(*), X_B(*), X_C(*) ≥ I`. Thus

    H(*,*,*) = X_A(*) + X_B(*) + X_C(*) − 2H₀ ≥ 5I.

This proves W ≥ 6. Equality forces all spectra into [−1,5], so H₀ = −I.
The full-setting identity then forces each `X_A(*) = I` and similarly for
the other sources. Each of the three increments for a full set equals 2I.

## Rigidity at equality

For an arbitrary set S the lower endpoint gives X_A(S) ≥ −I. Filling
the other two sources with missing positions adds 4I, so X_A(S) ≤ I.
By the gap it has only eigenvalues −1 and 1. Therefore

    X_A(S) = −I + 2P_A(S),      rank P_A(S) = |S|,

for an orthogonal projector. The same holds for each source.

Take two different sources and put P = P_A(S), Q = P_B(T).
The joint matrix is −I + 2(P+Q). The gap excludes eigenvalues of P+Q
strictly between 0 and 1. Thus rank(P+Q) = |S ∪ T|.

* For the same singleton in both sources the sum has rank one, so the
  two lines coincide.
* For disjoint S,T the rank equals the trace. All positive eigenvalues
  must be 1. The ranges are orthogonal, since taking the trace of
  (P+Q)² gives tr(PQ) = 0 and tr(PQ) is the squared Frobenius norm of PQ.

The singleton lines coincide across sources and are pairwise orthogonal.
There are n of them. The range for S is perpendicular to every
singleton outside S, and its dimension is |S|. This fixes it uniquely.
The proposed family attains the claimed span and gap.

## How quickly can the channels mix?

Still with g = 1, allow W ≤ 6 + ε, with 0 ≤ ε < 2/3. Every spectrum
is in [−1−ε,5+ε] by the first bound. A full single-source increment
is at least 2I. Hence all single-source spectra lie in
[−1−ε,−1] ∪ [1,1+ε]. Write P_A(S) for the positive spectral projector.
Then X_A(S) differs from −I + 2P_A(S) in operator norm by at most ε.
A two-source matrix differs from −I + 2(P+Q) by at most 3ε, including
the error of H₀.

For complementary sets in different sources the actual joint matrix is
at least I, so P+Q ≥ (1−3ε/2)I. The ranks add to n. Consequently

    ‖P_A(S) P_B(complement S)‖ ≤ 3ε/2.

Indeed, concatenating orthonormal column bases V and Z for the two ranges
gives a square matrix L with LL* = P+Q. Its Gram matrix has identity
diagonal blocks and off-diagonal block V*Z. Its smallest eigenvalue is
1 − ‖V*Z‖ by the singular value decomposition. Empty blocks are trivial.

In particular, for a unit vector v on the singleton line of *another*
source, c = ‖P_A(S) v‖ satisfies

    i outside S  ⇒  c ≤ 3ε/2,       i in S  ⇒  c ≥ 1 − 3ε/2.

For 0 < |S| < n the two exceptional eigenvalues of P_A(S)+vv* are
1 ± c, with |S|−1 other ones and n−|S|−1 zeros. This follows by
resolving v into its projection and orthogonal remainder, including the
endpoints by continuity. The (|S|+1)-st largest eigenvalue of the ideal
joint matrix is 1−2c. The actual one is ≥ 1 for an outside item and
≤ −1 for an inside item. Eigenvalues can move by at most 3ε. The
empty and full cases follow directly. These are pairwise bounds, with
no assertion of a dimension-independent simultaneous basis estimate.

## No finite slack forces exact decoupling

Let J be the path adjacency matrix with weight 1/2 on every edge, so
‖J‖ ≤ 1. For τ > 0 take

    H = (1+τ)[−I + 2(P_S + P_T + P_U)] + τ J.

Each eigenvalue shifts by at most τ from its ordered unperturbed value.
The gap is at least 1, the span is at most 6+8τ and the count is exact.
Any common invariant subspace would be invariant under all differences,
including every coordinate projector up to scale. It must be spanned by
a subset of coordinate axes. A connected path couples every proper
nonempty subset to its complement. Hence there is no such subspace.

[Finite checks](rigidity.py) also use whole-set perturbations to test
the near-equality inequalities and the integer tensor transform. These
checks do not prove the theorem. Changing dimension, the spectral
observable or the additivity between sources changes the problem.

## Where the arithmetic tensor enters

Let Π be the projector onto the low band. Its rank is F, so

    det(I + Π) = 2^F = Σ_{R ⊆ A ∩ B ∩ C} 1,

where A,B,C here denote the **present** masks. Taking the integer subset
difference on each input separately gives precisely the diagonal tensor
of size 2ⁿ from the [arithmetic experiment](../geometry/radix/ARITHMETIC.md).
This links the spectral observable to the same shared label even modulo
two. We never need to evaluate this determinant in the device.

No approximation result for dyadic tensors is being assumed for noisy
waves. The width and observability arguments use spectral inequalities
and the specified dynamics. A physical control interface that had to
communicate the masks from separated terminals would still have to pay
for that communication under the corresponding channel assumptions.

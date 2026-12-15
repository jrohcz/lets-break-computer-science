# The same modes can be present and inaccessible

## One measurement contract for both directions

Use n = 32,768 sites on a path. Missing controls at site i contribute
16 each to its detuning. Let mᵢ be their number. The small-signal model
uses complex amplitudes in a rotating frame, with time in inverse
angular-frequency units. For one frozen input let

    H = 16 diag(m) + E,            U(t) = exp(−γt) exp(−itH),   γ = 1/10.

E is real symmetric tridiagonal, with absolute row sums ≤ 2 and
off-diagonal magnitudes ≤ 1. It can include static shifts and unknown
couplings. It stays fixed over a read. No wraparound edge is allowed.
The squared amplitude norm decays at rate 2γ. This is a passive
coupled-mode model with externally maintained controls.

A probe prepares a unit vector u and measures the real part of v*U(t)u
with unit v. The two vectors can have support only on accessible sites.
Allow an unknown absolute error up to 10⁻⁶ in each real sample. It may
be correlated between queries and chosen adversarially. There is no
readout of controls, no stored answer and no change of the medium during
a probe. Preparation and coherent weighting are ideal except as covered
by that error. Multiple samples per preparation assume noninvasive
sensing or identical repeated preparation.

The spectrum of H lies in the four intervals 16j + [−2,2] for j = 0,…,3.
Indeed ‖E‖ ≤ 2 by symmetry and the row bound. Each ordered eigenvalue
moves by at most 2 from the corresponding ordered diagonal value. Thus
the number in the central band [−2,2] is exactly the number F of
positions where all properties are present. This survives arbitrary
changes of E inside the specified class. It does not imply that every
mode couples to a given port.

## Negative result, even if the exterior can cooperate

Allow an untouched run of 4s+1 sites, s = 6. Give all path edges unit
coupling and set diagonal disorder to zero. Put 2s sites on either side
of the central site d, in two constant slabs of length s with detunings
16 and 48. Mirror the arrangement on the other side. Change only d,
from detuning 0 to 16. The exact answers differ by one. The exterior
settings can be identical and arbitrary. Let P restrict observations
to all exterior sites.

For either matrix write G(x) = ((x+iγ)I−H)⁻¹ for real x. Every isolated
subchain has resolvent norm ≤ 1/γ. At every x one slab on each side has
detuning a with |x−a| ≥ 16. Its isolated resolvent B has

    |B₁ₛ| ≤ δ = (1/8)^(s−1) / 14.

Expand about (x+iγ−a)I. A walk from one end to the other needs at
least s−1 steps. The path adjacency has norm ≤ 2, giving the geometric
tail above.

To see why a resonance elsewhere cannot undo this estimate, solve
w = G(x)e_d. Cut the link on the inner side of the chosen slab. On the
outer region L and slab together, the only drive is the adjacent
inner amplitude wᵣ applied at the slab's inner end, up to a sign. With
the L-to-slab link removed the response in L would be zero and the
amplitude at the outer end of the slab would be B₁ₛ wᵣ. Reinserting
that link by the resolvent identity gives precisely this latter
amplitude times the coupled (L plus slab) resolvent applied to the
adjacent site in L, up to a sign. Its norm is at most δ |wᵣ| / γ.
An absent exterior on one side contributes zero. Therefore

    ‖P G(x)e_d‖ ≤ √2 δ ‖G(x)e_d‖ / γ.

The chosen slab can change with x. The estimate is uniform. The two
full resolvents differ by a rank-one product with factor 16 by the
resolvent identity. Since they are complex symmetric, the same column
bound applies to the row. The spectral theorem gives for each H

    ∫ ‖G(x)e_d‖² dx = π/γ       (over the real line).

With the positive Fourier exponent, the transform of the causal U(t)
is iG(x). Apply Fourier inversion to the difference, whose norm is
integrable by the column bounds and Cauchy–Schwarz. For every t ≥ 0,

    ‖P(U₁(t)−U₀(t))P*‖
      ≤ 16/(2π) · (2δ²/γ²) · (π/γ)
      = 16δ²/γ³ < 7.61 × 10⁻⁸.

At t = 0 the difference vanishes. For every permitted scalar probe the
midpoint of the two ideal responses is legal in both worlds. This
also defeats adaptive probe selection with fixed accessible sites. More
time or repetitions cannot force independent errors under this contract.
Partitioning the chain into disjoint runs of 25 shows that at least
**1,310 sites** must be touched by preparation or observation **even on the connected
path with all couplings exactly one and no disorder**. This necessary
condition counts spatial access. We have no proof it suffices on that
path. For the larger uncertainty class in the positive result, E = 0
is also allowed. In that case a change at an untouched site is completely
invisible, so a fixed aperture working over the entire class must reach
every site. The screened example needs no broken link.

## Positive result with distributed access

The receiver does not know H. For r = 0,…,47 let uᵣ be constant on the
sites whose zero-based index equals r modulo 48, zero elsewhere, with
unit norm. Let nᵣ be its support size. Measure its own real return yᵣⱼ
at tⱼ = jπ/32 for j = 1,…,57 and set yᵣ₀ = 1. Use the same weights on
every input.

### A filter with an explicit error budget

Put θ = πx/32. The function

    b(θ) = |(1 + exp(iθ) + exp(2iθ) + exp(3iθ))/4|²
         = cos²(θ/2) cos² θ

is at least 19/20 on the desired band. There |θ| ≤ π/16 and the loss
is at most (5/4)(π/16)². In each other band θ lies within π/16 of π/2,
π or 3π/2. At least one factor is then at most (π/16)² < 1/20.
Form the degree-19 polynomial

    f(θ) = Σ_{k=10}^{19} binom(19,k) b(θ)^k (1−b(θ))^(19−k)
         = Σ_{j=0}^{57} aⱼ cos(jθ).

Its error against band membership is at most its binomial upper tail
at b = 1/20 by monotonicity and symmetry. This is a deterministic
polynomial. There are no random trials. The Laurent coefficients of
b are (1,2,3,4,3,2,1)/16. [Exact convolutions](certificate.py) give all
aⱼ. The final estimate is

    Σⱼ aⱼ exp(γ tⱼ) Σᵣ nᵣ yᵣⱼ.

Only a fixed weighted sum and final rounding are specified at the
receiver. Signal capture and this projection are real resources.

### Why these spatial patterns suffice

Without loss and observation errors, summing the weighted returns gives
the real trace of exp(−itH) plus entries with different indices in
the same residue class. All such pairs are separated by at least 48.
Separate the diagonal Hamiltonian exactly in the interaction picture.
Each remaining hop gets a phase of modulus one. Its absolute row sum is
at most 2. In the time-ordered exponential, all terms of order below
48 vanish for the unwanted pairs. The sum of their absolute contributions
in one row at time t is bounded by

    Σ_{k≥48} (2t)^k/k! ≤ (2t)^48 / (48! (1−2t/49)).

This accounts for all other sites together. The bound holds even at
the last sample t = 57π/32. No statistical cancellation is assumed.

### Certificate for every allowed input

The three contributions below are in units of one qualifying position.
Use π < 22/7 and exp(x) ≤ (1−x/32)^(−32) where used here. The program
checks the sum with rational arithmetic.

| Source | Upper bound rounded up |
|---|---:|
| n times filter tail | 0.000195 |
| n times weighted spatial tail | 0.000000000000000001 |
| n × 10⁻⁶ × Σ_{j>0} abs(aⱼ) exp(γ tⱼ) | 0.043558 |
| Total | **0.043752** |

Rounding gives the exact answer with margin to spare under the stated
idealizations. The guarantee does not cover unbounded thermal noise,
unknown nonuniform loss, a drifting phase reference, imprecise sample
times or loading by the taps unless their *combined* effect fits the
declared return error. It also excludes preloaded local computation of F.

## What breaks if we illuminate uniformly?

In the simulation, a single unit vector constant over all sites and
the same temporal filter give about 12,410 for an alternating input
with 16,384 matches. The measurement weights a mode by its overlap
with the excitation. Counting each mode once requires a trace. This
failure of one estimator is distinct from the universal exterior bound.

[Simulation](waves.py) uses a degree-240 Chebyshev expansion of the
propagator after shifting by 24 and scaling by 26. It compares with
dense eigendecomposition on small arrays and evaluates the extreme
signed return errors. Convergence of floating-point propagation is
not required for the analytical certificate.

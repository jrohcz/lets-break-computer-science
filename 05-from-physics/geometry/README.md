# A 16-bit answer can require 32,768 bits across a boundary

**Bound.** Put three independent n-bit vectors A, B and C at distinct points of a plane. Report the exact count F = popcount(A AND B AND C) at C. There is no input-dependent shared state. On a unit equilateral triangle, n = 32,768, the answer fits in 16 bits but the weighted point-to-point communication is at least **49,152 bit-length units**. On a line of unit span the exact optimum is **32,768**. The cut argument below is self-contained. It also covers a randomized protocol that must get the exact integer right with probability at least 99% for every fixed input.

## What we charge

- Allow arbitrary local computation, intermediate sites, and two-way communication. The links have a fixed public schedule of binary slots, with total bidirectional capacity bₑ bits on a link of Euclidean length ℓₑ. Charge W = Σ bₑ ℓₑ. Relays are permitted anywhere. Count the budget even when some slots are unused.
- The schedule and sites are input-independent. A silent slot, choice of recipient, time of arrival or physical side effect cannot transmit extra information. Public and private random coins may be fixed first; the budget is fixed across coin choices.
- Before a query each input is known only at its source. Collaborating nodes can store state during the protocol. Previous answers, synchronized inputs, precomputed correlations with the current input and special promises on the input can change the problem.
- The metric is a model of communication capacity. It has no conversion factor to joules or delay. A shared analog medium, a broadcast radio, prior entanglement or a field that couples several sites directly would require a new channel model.

## Connection to the supplied mathematics

The [December paper](../SOURCES.md) uses diagonal tensors and an auxiliary Euclidean geometry. We can connect our task to a diagonal **exactly** without pretending that arbitrary electronics satisfy all its hypotheses.

Take the sign of the answer, T(A,B,C) = (−1)^F. For a single coordinate the tensor is

    T₁ = u ⊗ u ⊗ u − 2 v ⊗ v ⊗ v,    u = (1,1), v = (0,1).

The pair u,v is independent over the reals. Absorb the −2 in one local map. All three local transformations of a two-value diagonal are invertible. Multiplying n copies gives a diagonal of size 2ⁿ up to invertible local maps. The scalar answer has compressed a *function with an exponentially large index*. Its own bit width does not describe the cost of forming it from separated inputs.

After fixing the coins, a classical protocol is a tensor contraction over one binary index per transmitted bit. At each site multiply consistency indicators for its local sends given the earlier receives, and at the output site include the final sign. Sum over transcripts. Exactly one globally consistent transcript survives for each input because the protocol is causal. This explains why diagonal geometry is a natural question. The proof here uses only the ranks of bisections. We need neither the December manuscript's simultaneous error theorem nor a claim about a new exponent.

## Proof by cuts, including randomized exact output

**1. Any cut separating the three inputs.** Collapse each side to one party with free internal communication. Leave one n-bit input x on one side and another y on the other, setting the remaining input to all ones. The sign of the exact result becomes the Walsh matrix H with entries (−1)^(x·y). Put D = 2ⁿ. Its rows are orthogonal, so HHᵀ = D I and rank(H) = D.

**2. Protocol rank.** For fixed coins each crossing transcript is consistent with a rectangle of input pairs, since each side can independently check its own messages against the transcript. The output sign within that rectangle may depend on the input of the party holding the output. This still gives a rank-at-most-one matrix supported on the rectangle. With b crossing bits the sign matrix M therefore has rank at most 2ᵇ. Exact output needs b ≥ n.

**3. Coin noise.** Suppose the integer is exact with probability at least 1−ε on each fixed input, ε < 1/2. Then for uniform independent x,y some fixing of the coins gets the sign right on at least 1−ε of pairs. For those coins the Frobenius inner product obeys

    (1−2ε) D² ≤ ⟨H,M⟩ ≤ ‖H‖op ‖M‖* ≤ √D √rank(M) ‖M‖F = D^(3/2) √rank(M).

Here ‖·‖* is the sum of singular values and ‖·‖F their root sum of squares. Thus each such cut has at least max(0, ceil(n + 2 log₂(1−2ε))) bits. A different coin fixing per cut is fine because link capacities are fixed. At ε = 0.01 the integer lower bound is still n. This is a fixed budget bound, not a result about expected traffic or allowed numerical error.

**4. Geometry.** Project the plane onto the direction θ. Integrate the cut bound over all thresholds between the outermost projected inputs. Each link contributes its capacity times its projected length. Integrate over θ from 0 to π. Each link's absolute projected length integrates to twice its length. For three sites the projected width equals half the sum of the three absolute pairwise projected differences. Its integral is the triangle perimeter P, also for a collinear triangle with P twice the span. We obtain 2W ≥ nP for the 99% exact case. The same geometry as the diagonal formula has emerged through an elementary argument.

## What can be built inside the model?

On a tree each edge of the minimal connecting subtree separates sources, so it must carry at least n bits. Orient those edges toward C. Merge local inputs and incoming masks by AND before sending one n-bit mask per edge. Count at C. This attains the bound for **any fixed tree**, including the shortest Euclidean tree with a freely placed junction. For an equilateral unit triangle the junction is its center. Minimizing the sum of distances gives √3 by symmetry and convexity. A path spanning collinear inputs also attains the unrestricted cut lower bound.

| Layout, n = 32,768 | Lower bound, arbitrary network | Shortest tree | A and B sent directly to C |
|---|---:|---:|---:|
| Unit line, B in the middle | 32,768 | 32,768 | 49,152 |
| Unit equilateral triangle | 49,152 | 56,755.84 | 65,536 |

The gap between 1.5 n and √3 n on the triangle is left open by this analysis. The perimeter formula alone does not exhibit a classical protocol at its price.

[Follow-up for exact classical messages](three/README.md). A simultaneous three-way cut improves the lower bound to 1.507393356… n, strictly separating the exact classical problem from the half-perimeter benchmark, even with arbitrary relays. The 1% error statement above continues to use the original bound.

[Mixed alphabets and a sharper partition](radix/README.md). A new allocation of length raises the zero-error bound to **1.516899100… n**. The same study turns the count into a shared label by integer differences and tests a ternary machine on the archived read supports.

## Two meanings of “allow 1% error”

The exact lower bound survives a 1% chance of getting the integer wrong. It need not survive a tolerance of **one percentage point of the population**. With input-independent common randomness, sample m distinct coordinates uniformly without replacement. A and B each send those m bits to C, which uses its local C bits. Count sample successes x and return the nearest integer to nx/m. Inputs must be fixed before the sample is drawn. If the parties have to send a new random seed or sample list, charge that separately.

| Required success on each fixed input | m | Worst certified failure bound | Bit-length on the unit triangle by direct sending |
|---|---:|---:|---:|
| Exact count with probability ≥ 99% | 32,768 | 0 by full read | 65,536 sufficient, 49,152 necessary |
| Within 327 people with probability ≥ 99% | 11,264 | 0.917648% | 22,528 sufficient |
| Within 1,638 people with probability ≥ 99% | 675 | 0.913139% | 1,350 sufficient |

These sample sizes are witnesses, not claimed optima. An arbitrary approximate answer can be unsafe for admitting a patient. This experiment separates two mathematical contracts. It does not relax an operational requirement.

### Risk certificate

Given k true successes, X has unnormalized weights binomial(k,x) binomial(n−k,m−x). We count all subsets with nx > m(k+d) and add the upper count for n−k by complement symmetry. This certifies the rational estimate before rounding and hence the rounded estimate, since d and k are integers. The thresholds advance by zero or one as k grows. The code counts exactly which subsets enter or leave the tail when one population element changes. All comparisons to 1/100 are exact integer or rational comparisons.

- Run `python3 geometry.py` to reproduce [tensor, orthogonality and geometry checks](checks.txt).
- Run `python3 accuracy.py` to reproduce [the risk bounds](risks.txt). It first directly enumerates every sample, population success count and integer tolerance through n = 12. It then sweeps **all** 32,769 true counts at full size. The printed decimals are rounded. The table rounds the probability bounds upwards.

## Why this differs from the local machine

A receiver already holding current inputs may maintain a count on each assignment. A one-source update at a known source and time can be described by a 15-bit index and a value. Preparing and keeping that replica current is itself communication. The [local bit-probe result](../one-bit/) and the spatial bound concern different starting information. The system can move cost between time, space and precision. It cannot change the agreement with the observer silently.

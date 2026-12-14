# What if the size, hardware alphabet and local rules all change?

## Claim for an exact count

There are n ≥ 2 independent records. Record i can be in any of aᵢ ≥ 2 different states. Some of them count as one, the others as zero, with both classes present. Different records may have different rules. Require recovery of the original states, an exact sum query and the replacement of a single record, possibly as a function of its old value. The [original task](../one-bit/README.md) forces that recovery by distinguishable futures. For arbitrary rules it is a separate requirement.

Use D ≥ 2 distinguishable values per mutable position. A probe reads one such position. The design knows the rules and sizes, has no information about the particular input at query time outside this memory, and can compute freely using temporary space and fixed tables. Write costs below bound **positions touched**, counting each one once even when both read and rewritten. An edit also needs its index and command. Define

    A = product of the aᵢ         a = max aᵢ
    C = ceil(log_D A)            h = ceil(log_D n)
    H = ceil(log₂ n)             k = 4h + ceil(log_D a) + 5

Then one can attain all three bounds at once.

| Resource | Upper bound |
|---|---:|
| Mutable positions | C + 1 |
| Query probes | h + 1 |
| Positions read, and hence at most this many changed, per edit | (H + 1) k + 1 |

The first is one position beyond raw information capacity. The second is within one of the minimum imposed by n+1 possible answers, meeting it when n is a power of D. The third is O(log² n) for fixed D and bounded local alphabet. The bounds hold for every valid input and every edit sequence, including redundant assignments. For n=1 one can simply retain the record in C positions.

**When the extra position disappears.** Set q₀ = ceil(log_D(n+1)). If

    A / D^(C−q₀) + n + 1 ≤ D^q₀,

then C total, q₀ query and (H+1)k edit probes suffice. This condition is sufficient only. It holds in the 32,768-record example for D=5. The concrete [C++ design](README.md) uses smaller verified budgets than the conservative ones in this proof.

## Construction

Split by record count into halves rounding down and up, with a single record at a leaf. At node v let Aᵥ be the number of input worlds in that subtree, Cᵥ = ceil(log_D Aᵥ), and mᵥ the number of leaves. Let Tᵥ be the total number of positions assigned to that whole subtree **below** the root header.

- Every nonroot uses Tᵥ = max(0, Cᵥ − k). Leaves therefore have Tᵥ = 0.
- The root uses T = C − b, with b = h for the first claim and b = q₀ for the second. Both are nonnegative since A ≥ 2ⁿ ≥ n+1.
- Each internal node v takes dᵥ = Tᵥ − Tₗ − Tᵣ private positions.

The identity Cₗ + Cᵣ ∈ {Cᵥ, Cᵥ+1} and Cᵥ ≥ max(Cₗ,Cᵣ) give 0 ≤ dᵥ ≤ k off the root and 0 ≤ d ≤ 2k−b at the root. For the lower bound with two positive child budgets subtract at most Cᵥ+1−2k. With just one positive budget subtract at most Cᵥ−k. For the upper bound subtract at least Cᵥ−2k whenever the parent has positive budget. The maximum path including the header now gives the claimed edit bound. The binary tree height H and the base-D logarithm h are different quantities.

At a leaf the exported labels are the raw states grouped by their 0/1 result. Let rᵥ(j) count the labels with result j. For a parent, order all pairs of child labels by their sum j, then by child counts and residual indices. Its label counts are

    cᵥ(j) = Σᵢ rₗ(i) rᵣ(j−i)
    rᵥ(j) = ceil(cᵥ(j) / D^dᵥ).

For rank t starting at zero **within** a sum class, store t mod D^dᵥ privately and export the label (j, floor(t / D^dᵥ)). This is inverted by a single multiplication and addition followed by unranking. At the root store the exported label in the header, using consecutive ranges by j. There are no separately stored child labels. To update, unpack the path, keep one sibling label in transient workspace per level, change the leaf and repack the same path. Sibling private positions are independent of this change. Induction proves exact recovery. It remains to show that rounding never exhausts the header.

## Rounding proof

Write Fᵥ = (Σⱼ rᵥ(j)) D^Tᵥ / Aᵥ for nonroots. It is at least one, since the code is injective. At Tᵥ=0 all budgets below are zero as well, so Fᵥ=1. Otherwise each of the mᵥ+1 classes costs less than one additional label from rounding. Since D^Tᵥ / Aᵥ ≤ D^(1−k),

    Fᵥ ≤ Fₗ Fᵣ + (mᵥ+1) D^(1−k)
       ≤ Fₗ Fᵣ exp((mᵥ+1) D^(1−k)).

At any depth the sum of mᵥ+1 is at most 2n. Multiplying over all nonroot levels yields Fₗ Fᵣ ≤ exp(x) for the root's children, where x = 2 n H D^(1−k). Let Z = A / D^T. Let Uⱼ = c(j) / D^d be the unrounded root terms, M = Σⱼ Uⱼ = Z Fₗ Fᵣ, and δ = M−Z. For b=h let P = D^h. Since D^k ≥ a D⁵ P⁴, H ≤ n ≤ P, and exp(x)−1 ≤ 2x on [0,1/2], we have x < 1/2 and

    0 ≤ δ ≤ 4 P n H D^(1−k) ≤ 4/(a D⁴ P) ≤ 1/(4an).

The integer number of used labels is less than M + n + 1. For D≥3 or n<P, this is strictly less than DP+1. Thus the h+1 digit header fits. For the second claim b=q₀, Z ≤ DP, so δ ≤ 4/(a D³ P) < 1. Its displayed slack condition gives fewer than D^q₀+1 labels, as required.

**Tight corner, D=2 and n=P.** If M<P, the previous integer argument works. Otherwise Z ≥ P−δ. Let Vⱼ be the true number of input worlds with answer j divided by D^T. The label recurrence only rounds upwards. Induction on each coefficient gives Uⱼ ≥ Vⱼ, with Σⱼ (Uⱼ−Vⱼ)=δ.

At least one Vⱼ is greater than 1/2 because their average is Z/(n+1). The smaller of the two endpoint terms is at most Z/2ⁿ ≤ 1/2. Indeed the product of the two endpoint probabilities is at most 4⁻ⁿ, since each record contributes pᵢ(1−pᵢ) ≤ 1/4 under uniform raw states. Reverse the labels 0 and 1 everywhere if needed so that Vₙ is the smaller endpoint.

Moving right from a term greater than 1/2, take the first index i with Vᵢ ≤ 1/2. Each step satisfies

    Vᵢ / Vᵢ₋₁ ≥ (n−i+1) / (i (a−1)).

To see this, take a set of i−1 qualifying records and switch one of the remaining n−i+1 records to qualifying. Its multiplicity is multiplied by at least 1/(a−1). Each resulting set is reached i times. Hence Vᵢ > 1/(2n(a−1)) > δ. In particular δ < Uᵢ ≤ 1/2+δ < 1. The positive remainders Uⱼ − (ceil(Uⱼ)−1) therefore sum to **more** than δ. Consequently

    Σⱼ (ceil(Uⱼ)−1) < M−δ = Z ≤ P.

The left side is an integer. Adding n+1 gives at most 2P labels. This handles the one label that an indiscriminate rounding estimate might lose.

## Beyond sums

The node operation can be any deterministic function of two child summaries. It need not be commutative or even the same at different nodes. Replace convolution by summing the products of child label counts for each possible parent output. Count only reachable summaries. Let R be the number of root answers, G the sum of the numbers of possible summaries over **all nonroot nodes**, u = ceil(log_D R), and L = D^u.

Use b=u and take k at least max(1,u,ceil(log_D a),ceil(log_D(4 D L G))). Then x = G D^(1−k) ≤ 1/(4L), so δ ≤ 1/2. Fewer than L+R+1 ≤ DL+1 root labels suffice. This gives C+1 storage and u+1 query positions. When Z+R ≤ L we can use C and u directly. The same path bounds hold. For polynomially many summaries, bounded local alphabets, a balanced tree and fixed radix, path length in digits is still O(log² n). Arbitrary summaries can be prohibitively numerous. The count-specific endpoint argument above is what saves the last query digit for n a power of D.

## Where the cost goes

A nonroot exports at most exp(x) D^k labels, since Aᵥ / D^Tᵥ ≤ D^k. For the polynomial cases, both child labels and a pair rank fit in O(log n) bits. A full fixed lookup table of all pairs per node and its inverse has polynomial size, potentially enormous. Keeping a sibling label on each level takes O(log² n) transient bits. These are **not** limits on physical energy, processor instructions, interconnect length or total hardware. The bounded quantity is the part of the state that depends on the evolving input.

The conceptual relatives include Pătraşcu's [Succincter](https://people.csail.mit.edu/mip/papers/succinct/succinct.pdf) and Li, Liang, Yu and Zhou's [Dynamic “Succincter”](https://www.cs.princeton.edu/~hy2/files/dynamic_succincter.pdf). Both address more general data structure questions with their own space and computational models. This argument specializes to a fixed partition, a single root observable and explicit digit probes. No priority claim or reliance on an unverified preprint is intended.

## Reproduce the arithmetic

Run `python3 -B general.py` with assertions enabled. [Recorded output](general.txt) includes 4,200 plans with one extra position, 1,751 additional plans satisfying the no-extra condition, and five large equal-rule plans. The checks include nonuniform local alphabets, seven radices, unbalanced trees and the difficult binary powers of two. Through n=256 the true class sizes are also computed by a separate left-to-right recurrence. The program checks the planning inequalities, including the excess at the root. The [fixed-size C++ tests](README.md) exercise actual updates. No enumeration of all large input worlds is claimed.

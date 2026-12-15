# The half-perimeter bound is strictly too small for this classical task

[Later refinement](../radix/TRIANGLE.md) increases the three-way weight by a factor of 16/7. This page preserves the original construction.

Under the [fixed binary slot model](../README.md), require **zero error** on every input. For three sources at the vertices of a unit equilateral triangle, arbitrary intermediate sites, and the exact population count delivered at C, the total weighted link budget W satisfies

    W ≥ n [3/2 + λ (log₂ 3 − 3/2)]
    λ = (1 − √3/2) · 3√3/8.

This gives **1.507393356… n**, or **49,394.2655… bit-length units** at n = 32,768. The half-perimeter argument gives 49,152. Both are lower bounds. A tree of length √3 works. There remains a gap. This calculation says nothing about an error-tolerant channel or an unrestricted tensor contraction. The proof uses the classical fact that a fixed transcript describes a product of local input sets.

## Two budgets on the same wires

Every cut separating one terminal from the others needs at least n slots, by the [two-party argument](../README.md). Every partition into **three** groups, each containing exactly one terminal, needs at least **n log₂ 3** slots between distinct groups. These constraints hold for all placements of the relays into groups.

For the second assertion, allow all sites of a group to communicate internally for free. Take the 3ⁿ triples of vectors in which each coordinate is 011, 101 or 110. All give zero. After fixing a transcript of all intergroup messages, each group can check its own sends given its own input and the stated incoming messages. By causality, if two triples have the same transcript, so do all mixtures formed by choosing the three local inputs independently from those two triples. If the triples are different, choose a coordinate where their missing bits differ. One such mixture has three ones there. C has its local input from a zero example and sees just that transcript, so still reports zero, a contradiction. Thus the 3ⁿ transcripts must be distinct. This also covers always-correct random protocols on this finite input domain by fixing good coins. A bounded error probability does not justify this step.

With no relays the three groups are the three sites and every link is of length one. That gives the stronger n log₂ 3 bound immediately. With free relay placement a short link might carry a very large number of slots. Simply adding the three-way lower bound to the two-way bound would charge some links twice. The rest of the proof constructs a fractional mixture of cuts whose charge stays within **each** link's length.

## Recipe for charging one link

Project every site onto the closed unit equilateral triangle ABC. This preserves the terminals and cannot increase any distance. Call the vertices i, j and k in any order. Define

    hᵢ(x) = max(0, 1/2 − distance(x,i))
    s = 1 − √3/2.

The three corner disks of radius 1/2 have disjoint interiors. The integral of the ordinary cut at hᵢ > t over 0 < t < 1/2 charges a segment xy exactly |hᵢ(x)−hᵢ(y)|. Each such cut isolates i. These three integrals alone yield 3n/2.

For the three-way cut we give each point a vector p of probabilities on A, B and C. Use **one global** uniform random permutation of the terminals and **one global** independent uniform number U in [0,1). At each point divide [0,1) into intervals of lengths p in that order. The interval containing U determines the group. In particular every vertex goes to its own group with probability one. Write D(x,y) for the probability of different groups. It satisfies the triangle inequality, by the union bound with the same randomness at all sites.

Two useful facts about this rule:

1. On a common simplex edge (only i and j have nonzero probabilities at both endpoints, allowing one to be zero), D = |pⱼ(x)−pⱼ(y)|.
2. Generally for a fixed order, a change requires crossing at least one of the two interval boundaries. Their displacements equal the absolute changes to the first and last coordinates. Averaging the sum over orders gives D ≤ (2/3) Σ |Δpᵢ|.

### The probability map

Join the three points reached by walking distance 1/2 from each vertex toward the center. This inner triangle has side s. Label its corners by the corresponding original vertices.

- **Outside the open disks**, project the point onto the closed inner triangle and use the barycentric coordinates of the projection for p.
- **Inside the disk of i**, split the 60° sector along its bisector. On the half next to edge ij write r for distance to i, θ for angle from ij, 0 ≤ θ ≤ π/6. Set

      pⱼ = r [1 − (1−cos θ)/s],     pᵢ = 1−pⱼ,     pₖ = 0.

  Interchange j and k in the other half. At the center of the disk set pᵢ = 1.

The bracket varies between 1 and 0, reaching zero on the bisector. This is continuous, including across every circle. To see the latter, put i at (0,0), j at (1,0) and k above. The corresponding side of the inner triangle lies at height 1/4 and runs from x = √3/4 to x = 1−√3/4. On the arc r = 1/2 with 0 ≤ θ ≤ π/6, vertical projection onto that side lands inside it, with coordinate

    pⱼ = (cos θ/2 − √3/4) / s = (1/2)[1 − (1−cos θ)/s].

At the contact between two disks both maps assign half to each of their terminals.

### Why there is enough length

For every segment xy we claim

    (1−λ) Σ |Δhᵢ| + λ D(x,y) ≤ length(xy).                         (1)

Outside the open disks all heights vanish. The closest-point projection onto a closed convex triangle is nonexpanding. Each barycentric coordinate in the inner triangle has gradient norm 2/(√3 s), the reciprocal altitude. Because the three changes sum to zero, their absolute sum is twice the largest absolute change. Thus D ≤ 8 length(xy)/(3√3 s) by fact 2. This is exactly length(xy)/λ.

Inside one half-disk sector only hᵢ varies. Write g = 1−(1−cos θ)/s. By fact 1 an infinitesimal step costs at most

    (1−λ)|dr| + λ |d(rg)|
    ≤ (1−λ + λg) |dr| + (λ/s) sin θ · r |dθ|.

The two coefficients of |dr| and r|dθ| have squared norm

    1 − 2a(1−a)(1−cos θ) ≤ 1,      a = λ/s = 3√3/8 ∈ [0,1].

Cauchy–Schwarz bounds the charge by the Euclidean length element. Integrate along a segment. Split at any disk, vertex or bisector boundaries and add by the triangle inequality. Continuity covers tangencies and the vertex r = 0. This proves (1).

Multiply (1) by link capacities, then sum. The heights charge the integrals of three families of valid two-way cuts. D charges the expectation of the capacity of a valid three-way partition. Hence

    W ≥ (1−λ)(3n/2) + λ n log₂ 3.

No randomization of the computing machine was needed. Randomness only constructs a probability distribution over deterministic partitions for the proof.

## What created the strict gap?

The output being zero can be witnessed by a different missing input at each coordinate. A pairwise rank bound hides those three choices. Point-to-point messages must simultaneously support the partitions into two and three groups. The geometry above spends a small fraction of each link length on this extra constraint, without assuming the computer has any particular instruction set. The result shows why directly identifying a geometric tensor cost with a realizable classical communication protocol can be misleading.

The technique uses established ideas. See [Chattopadhyay, Radhakrishnan and Rudra on topology and communication](https://eccc.weizmann.ac.il/report/2014/074/) and [Călinescu, Karloff and Rabani on simplex embeddings and multiway cut](https://www.cs.huji.ac.il/w~yrabani/Papers/CalinescuKR-JCSS-revised.pdf). The specific derivation above is self-contained. No priority claim is made.

## Checks

    python3 -B check.py

[Checker](check.py) · [Output](checked.txt). The numerical enclosure uses integer squaring for √3 and the bit length of 3 raised to 2²⁰ for log₂ 3. The displayed decimal approximations of the endpoints are rounded. The other tests look for counterexamples to the geometric construction. They evaluate the actual probability of separation by integrating six permutations, test disk seams and tangencies, and check all pairs of distinct witnesses for up to six coordinates. Floating-point samples supplement the proof.

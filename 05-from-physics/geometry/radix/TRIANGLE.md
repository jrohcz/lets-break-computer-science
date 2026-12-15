# More of each link can pay for a three-way partition

**Bound.** Keep the [exact, fixed-slot model](../README.md) with arbitrary
relays, independent inputs and the count at C. Let a slot have any fixed
finite alphabet of size d. Charge its Euclidean length times log₂ d. A
receiver cannot also learn something from timing, silence or routing.
In the unit equilateral triangle we obtain

    W ≥ n [3/2 + λ (log₂ 3 − 3/2)]
    λ = (6√3 − 9)/7.

At n = 32,768 this raises the [earlier certificate](../three/README.md)
from 49,394.2655… to **49,705.7497…** bit-length units. The shortest
tree uses 56,755.84… with binary slots. The optimum is still open.
The result applies to zero error. Keep the original bound for 99% success.

## Two demands

Let B be the sum of log₂ d over slots crossing a partition. There are at
most 2ᴮ transcripts. For a partition separating one source from the other
two, B ≥ n. Fix one of the two inputs on the same side to all ones and
use the [Walsh rank proof](../README.md).

For three groups with one source each, B ≥ n log₂ 3. Use inputs with
exactly one zero per coordinate. Two different such inputs sharing a
transcript would admit every mixture of the local inputs with that same
transcript, by causal consistency. Choose a mixture making at least one
coordinate 111. C still has the transcript and its own input from a
zero-count instance. This contradicts exactness. There are 3ⁿ witnesses.

The same counting works with different alphabet sizes in different slots.
It also works for the [product of observed supports](../../noise/README.md)
if a fixed adverse response forces each slot into its certified hitting
set, with exactness required for every allowed response.

## A partition and three heights

Project all sites onto the closed triangle. This shortens or preserves
every link. Put

    c = 3√3/8,   t = λ/c,   R = (1−t)/2,   H = (1−λ)/2 = 2R/√3.

Draw the concentric, similarly oriented triangle of side t. It has base
from (R,R/√3) to (1−R,R/√3) in coordinates along any outer edge and
inward from that edge. Each site has three nonnegative heights hᵢ and a
probability vector p. In the inner triangle, take zero heights and the
barycentric coordinates for p.

Outside, pick a closest outer edge ij, starting at its nearer endpoint i.
Write x for distance along that edge and y for inward distance. Then
0 ≤ x ≤ 1/2 and 0 ≤ y ≤ min(x,R)/√3. With r = √(x²+y²), set

    pⱼ = max(0,x−R)/t,   pᵢ = 1−pⱼ,   pₖ = 0,
    hᵢ = max(0, H−r + λ pⱼ),   hⱼ = hₖ = 0.

The change from the earlier proof is to start the strip at x = R and
give back λ pⱼ to the radial height. Along an outer edge the total
charge is exactly the distance travelled. The three-way weight grows
by a factor of 16/7.

These definitions agree on all boundaries.

* At a tie between closest sides, y = x/√3 and x ≤ R. Both formulas
  give all probability to their common vertex and the same radial height.
* At x = 1/2 the probabilities split equally and H−r+λ/2 ≤ 0.
* At the inner edge y = R/√3, R ≤ x ≤ 1/2, the probabilities are its
  linear coordinates. The height expression starts at zero at x = R
  and has derivative c−x/r ≤ c−√3/2 < 0 thereafter.

Each vertex i has height H and label i with certainty. Cutting at
hᵢ > u for 0 < u < H isolates that vertex among the terminals. Integrated
over u, the cost charged on a link is the absolute height change.

## Cost of one link

Use a single uniform random ordering of the three terminals and a single
uniform number in [0,1) for the whole configuration. At each point assign
the label of the interval containing this number, using lengths p in the
chosen order. Let D be the probability that two sites receive different
labels. This is the [same rounding rule](../three/README.md) used before.
The global coupling gives the triangle inequality. On a common simplex
edge D = |Δpⱼ|. In general D ≤ (2/3) Σ |Δpᵢ| by bounding the change of
the two interval boundaries and averaging over orderings.

We claim that Σ |Δhᵢ| + λ D never exceeds the length of a segment.

1. Inside the small triangle each barycentric gradient has norm
   2/(√3 t). Three differences summing to zero have absolute sum twice
   the largest magnitude. The charge per length is at most
   λ · 8/(3√3 t) = 1.
2. In an outer sector with x ≤ R the label is fixed and only one
   distance function, truncated at zero, is charged.
3. In a strip x ≥ R the label charge is c |dx|. Where hᵢ is zero
   this suffices. Where positive its gradient is (c−x/r, −y/r).
   The largest combined directional charge on a unit vector is bounded
   by the larger norm of ∇hᵢ ± (c,0). One norm is 1. The other has
   square 1 + 4c(c−x/r) ≤ 1 because y ≤ x/√3.

Integrate on straight pieces, splitting at region boundaries and at the
zero level of the height. Continuity and the triangle inequality handle
the joins, including segments on boundaries. Multiply by slot capacities
and sum over links. The three height integrals demand at least 3Hn,
and the random partition demands at least λ n log₂ 3. This proves the
bound. Only the proof chooses random partitions.

[Checks](triangle.py) enclose the coefficient using integer squaring and
the bit length of a power of three. Floating-point segment tests exercise
the formulas separately. No optimality or priority claim is made.

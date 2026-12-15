# A change of basis that survives reduction modulo two

The [earlier sign tensor](../README.md) is useful over the reals. Modulo
two, both signs become 1. Instead let the output site recode the exact
count F as T = 2^F. This is a local mathematical test. A machine need
never send an exponentially large output. Using subset notation for the
three masks,

    T(A,B,C) = Σ_{S ⊆ A ∩ B ∩ C} 1.

Apply subset differences M independently at each of the three sites.
For one bit M takes (f(0),f(1)) to (f(0),f(1)−f(0)). On n bits take
its tensor power. This sends the function [S ⊆ A] to [S = A]. Thus

    (M ⊗ M ⊗ M) T = Y,     Y(A,B,C) = [A = B = C].

Both M and its inverse have integer entries. The transform preserves
the dyadic grid and divisibility by any integer in both directions. The
identity even works over the field of three elements. A sign transform
that divides by two would lose precisely the information needed at two.

## Direct application of the manuscript

Write T = Z + G + E. Use primes to denote the three local transforms.
Suppose Z is on the grid 2^(−b) times the integers, G is divisible by
2^q entrywise, b ≥ 0 and q ≥ 1 integers. Define

    ε = ‖E′‖F / √(2ⁿ).

Suppose Z is a sum of m local linear images of products of wires, with
each wire of dimension d charged length times log₂ d. Transforming the
three terminal maps preserves that description. In a fixed finite
placement containing the terminals, if b/q → 0, ε → 0 and log₂ m = o(n),
the [two-error corollary](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/Arithmetic-tensor-geometry-December-11-2026/build/main.tex#L279-L298)
gives at least one product of cost **nP/2 − o(n)**, where P is the
terminal perimeter. Y is exactly n copies of the shared binary label.
The auxiliary wire dimensions may be ternary or mixed. This statement
uses the cited preprint as a premise. The classical [stronger triangle
bound](TRIANGLE.md) relies on transcript rectangles unavailable to
arbitrary linear contractions.

## A finite bound with both errors

For a single wire product, even with arbitrarily placed relays, **b = 1,
q = 4 and ε ≤ 1/4 still force at least n binary slots across each terminal
cut**. Here is a self-contained special case of the manuscript's
[minor argument](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/Arithmetic-tensor-geometry-December-11-2026/build/main.tex#L457-L516).

Flatten Y across the cut and retain columns with matching labels on the
two-terminal side. The resulting block is the identity of size D = 2ⁿ.
On these rows and columns write B = Z′ + G′ = I − E′, with rank s and
rank(Z′) = r referring to the restricted blocks. On the kernel of B
the residual acts as identity, so D−s ≤ ‖E′‖F² ≤ D/16.

If r ≥ s the conclusion follows already. Otherwise expand a nonzero
s-minor of B by rows. Terms with more than r rows from Z′ vanish.
Every surviving term is a multiple of 2^(4s−5r), so the minor has
absolute value at least that large. Its Frobenius norm is at most
√s + √D/4 < 2√s. The geometric mean of its singular values is bounded
by their root mean square, so the determinant has magnitude below 2^s.
Consequently r > 3s/5 ≥ 9D/16 > D/2. A product with bₑ binary slots
crossing this cut has rank at most 2^bₑ by expanding the slot indices.
Integrality forces bₑ ≥ n. Integrating as in the
[original cut proof](../README.md) recovers nP/2. For mixed alphabets
the product of crossing dimensions must exceed 9D/16. Rounding the
logarithm up to n is specific to binary slots.

## What to measure

The norm belongs **after** the basis change. A half-unit residual on
the all-ones entry stays on one entry. The same residual at the all-zero
entry spreads to all D³ entries. At n = 5 the squared relative errors
are 1/128 and 256. [The checker](arithmetic.py) exercises both and a
nonzero divisible term. No measured analog noise or chance of returning
the wrong count automatically satisfies this hypothesis.

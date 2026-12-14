# Do these records need an address tag each?

Assume a self-contained, exact membership test. It must identify which 2¹⁵ IDs out of the 2²⁷ possible ones belong to a group. No external dictionary, examples or oracle may be consulted at lookup time. If two sets have the same description, an ID in the symmetric difference makes the test fail on one of them. Thus at least ceil(log₂ number of sets) bits are needed. Enumeration attains this information bound with unrestricted decoding. All values below exclude the records themselves.

| Permitted family | Minimum bits | Bytes rounded up |
|---|---:|---:|
| Aligned block | 12 | 2 |
| Any 15 variable bit positions, other bits constant | 37 | 5 |
| Any affine subspace of dimension 15 over the two-element field | 194 | 25 |
| Any subset of the given size | 440,476 | 55,060 |

The last case uses the ordinary binomial coefficient C(2²⁷,2¹⁵). A direct 27-bit list would take 884,736 bits. These bounds are on exact, standalone membership. Scanning the original data for special values, using a probabilistic filter plus an authoritative fallback, or caching only a subset is a different contract.

## An explicit 219-bit description

For dimension r in d bits, count ordered independent bases by multiplying (2ᵈ−2ⁱ) for i from zero through r−1. Divide by the analogous product with r in place of d, the number of ordered bases of one linear subspace. Each linear subspace has 2^(d−r) affine translates. Setting d=27, r=15 gives the third row. [Integer calculations and small checks](identity.py) · [Output](identity.txt).

Pick 15 pivot coordinates giving an invertible projection on the linear subspace. Store the pivot mask in 27 bits. Each of the remaining 12 coordinates is the XOR of a constant and a subset of those 15 bits. That takes 12·16 further bits, or 219 in all. To find the representation, subtract one address by XOR from the others, perform binary elimination and clear the pivots of the origin.

Given any ID x, extract its 15 pivot bits as q. Reconstruct the unique owner a(q) of that slot. If a(q)=x, the group row q is authoritative. Otherwise the canonical array at x is authoritative. The test is exact even if every later request is an outlier. Every change of map first writes the previous values to their original addresses. A new group may overlap the previous one arbitrarily.

The benchmark actually spends more space for speed. It keeps a 68-byte expanded map with 32-bit offset, mask and 15 vectors. It expands the inverse into two XOR tables of 256 and 128 four-byte entries (1,536 bytes), a flag and alignment. The 32 KiB data copy is extra. Scratch for elimination, the 256 prior commands already in the input, the caller's buffers, compiled code and hardware caches remain separate. A 28-byte description was not timed.

## What learning means here

If 32 samples are independent uniform observations of a fixed affine space of dimension 15, subtracting the first leaves 31 independent uniform linear samples (conditional on the first). The probability of rank less than 15 is at most (2¹⁵−1)·2^−31 by taking a union bound over nonzero linear functionals. This analysis ceases to apply to arbitrary or adversarial inputs. The 224-of-256 acceptance threshold is a performance choice. Correctness requires only a valid full-rank parameterization and the equality check.

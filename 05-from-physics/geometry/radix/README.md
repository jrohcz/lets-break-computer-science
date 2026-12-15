# When does a third state buy an extra computation?

**One isolated trit cannot carry more independent flags than one bit
through repeated exact intersections. Two trits together can carry three
flags.** Which positions a gate can read together changes the answer.
This is a property of the task and interface, even with noiseless devices
and free synthesis.

[Question before testing](PLAN.md) · [Arithmetic tensor argument](ARITHMETIC.md) ·
[Stronger triangle bound](TRIANGLE.md) · [Recorded checks](checked.txt)

Keep the [population task](../../PROTOCOL.md). Three sites initially
hold independent n-bit masks. The site C needs the exact number of
positions set in all three. No input-dependent side information is
available. We distinguish three questions.

| Question | Result for 32,768 flags |
|---|---|
| What must cross a unit equilateral triangle with arbitrary relays and zero error? | At least 49,705.749… bit-length units, even with mixed alphabets |
| What if a gate must emit another mask in exactly the same encoding? | 32,768 isolated trits, or 21,846 trits when pairs can cooperate |
| What if any amount of joint decoding is allowed on a tree edge? | 20,675 trits for one mask |

## What arithmetic tensor geometry changes

A wire with d distinguishable labels has geometric price length × log₂ d.
The base names the unit. A bit, a trit and a five-state position have
unit-length prices 1, 1.58496… and 2.32192… respectively. Two trits have
slightly *more* capacity than three bits. Charging only the number of
positions gives a different comparison.

The [integer basis change](ARITHMETIC.md) turns the recoded count into
an exact shared label, even modulo two. It lets us apply the December
two-error result under explicit hypotheses and prove a finite case
directly. The [classical triangle proof](TRIANGLE.md) improves the
earlier 1.507393… n lower bound to 1.516899… n using a different
allocation of link length to partitions. Neither proof identifies a
bit-length unit with a joule.

## A sharp rule for machines that merge masks

**Interface.** A mask X is a subset of the n flags. Its canonical
encoding consists of blocks Eⱼ(X), each with at most Dⱼ states. No
encoder locality is assumed. The same code is used before and after each
intersection. Block j can use any deterministic operation gⱼ, provided

    Eⱼ(X ∩ Y) = gⱼ(Eⱼ(X), Eⱼ(Y))  for every X,Y.

There is no communication between blocks during a merge. At the end,
all blocks may be read together. A partial mask must remain usable with
any future mask, including a singleton. This forces the full encoding
to distinguish all masks. A count alone cannot serve as this state.

**Bound and construction.** Such a representation exists exactly when

    Σⱼ floor(log₂ Dⱼ) ≥ n.

To prove necessity, assign flag i to any block j that distinguishes
the singleton {i} from the empty mask. At least one such block exists.
If Eⱼ(X) = Eⱼ(Y), merging either state with Eⱼ({i}) must give the same
state. Therefore X and Y agree on membership of i. A block assigned
k flags distinguishes all 2ᵏ patterns on those flags, so 2ᵏ ≤ Dⱼ.
Conversely assign each block up to its integer capacity of flags,
encode their subsets injectively and use the induced intersection
table. Values outside the code may be defined arbitrarily.

For b positions of alphabet q in one block, D = qᵇ. The floor is taken
**once per independently computing block**. A third state helps at
b = 2 because 3² ≥ 2³. Five states first beat two flags per position
at b = 4 because 5⁴ ≥ 2⁹. Pure minimum on an ordered set is even more
restricted. Two protected singleton patterns would have to merge to
the distinct empty pattern, while minimum always returns one operand.

This lower bound is specific to canonical blockwise merging. Recoding
between stages, multiple representations per mask or a global relay
processor require separate arguments. With unrestricted processing, a
fixed tree edge separating sources needs at least 2ⁿ possible transcripts
by the [cut rank proof](../README.md). Sending and merging full masks
toward C achieves the smallest integer L with qᴸ ≥ 2ⁿ on every necessary
edge. This requires equipment that can process the whole encoding.

## Replaying both archived chips

Under the [observed-support model](../../noise/README.md), each write
target admits every reading ever seen for that target on either chip,
expanded by the indicated number of index steps. All combinations are
allowed. [The program](ternary.py) loads both CSVs and recomputes
disjoint targets and a matching hitting set for every radius. We use
the resulting q restored symbols as the gate interface.

| Extra radius | q | Isolated positions | Pairs allowed | Unrestricted |
|---:|---:|---:|---:|---:|
| 0 | 5 | 16,384 | 16,384 | 14,113 |
| 1–3 | 4 | 16,384 | 16,384 | 16,384 |
| 4–8 | 3 | 32,768 | 21,846 | 20,675 |
| 9 | 2 | 32,768 | 32,768 | 32,768 |

The unit here is positions per **one mask**. The existing
[storage analysis](../../noise/README.md) stores all three masks.
The radii are sensitivity assumptions. The two data sets measure
[RRAM retention](../../rram/README.md), with target and address
confounded. They do not measure an interconnect or a ternary processor.

## Simulated ternary data path

At radius 8, write targets starting at 0, 34 and 59 admit respectively
the ranges 0–18, 19–49 and 50–64. Thresholds at 19 and 50 restore every
allowed reading. At radius 9, target 0 can return 19. The old decoder
then fails and a two-element hitting set rules out every three-symbol
alternative in this model.

Pack three flags with mask value m into the trits (m mod 3, floor(m/3)).
The pair (2,2) is unused. The compiler specifies a truth table for
intersection, one for the local population count and one for ternary
addition with carry. It then interpolates each output over the field of
three elements. For a single input x, with values a,b,c at 0,1,2, use

    a + x ((c−b) + x (−a−b−c))   modulo 3.

Recursion handles the remaining inputs. The simulated circuit contains
only single-trit addition and multiplication modulo three with constants
0, 1, 2. The simulator restores a trit after every gate. The source
encoder, the compiler's truth tables and the independent final comparison
use binary masks. No mask decoding or bitwise AND occurs inside the
generated gates.

| Function | Two-input gates | Depth | Most uses of one nonconstant value |
|---|---:|---:|---:|
| Merge two encoded triples | 92 | 15 | 24 |
| Count one encoded triple | 12 | 6 | 5 |
| Add two trits and carry | 18 | 7 | 5 |

This is a constructive implementation with no gate-minimality claim.
Disjoint read sets give correctness after restoration by induction
assuming perfect arithmetic and independent admissible choices of
readings at each step. The checker enumerates all scalar maps of three
flags into a trit, all generated circuit tables, and both associations for all 512
valid triples of masks. It checks every state in 256 chains of 32 merges,
then evaluates empty-intersection, full and fixed-seed inputs at full
size with an eleven-trit accumulator. The results are 0, 32,768 and 4,054.

## When would this help physically?

Take a fixed tree of total length L. Suppose a restored binary or ternary
position costs e₂ or e₃ per unit length. Let Δ be the ternary machine's
extra total cost off the links for the same query. In this linear cost
model the paired machine wins exactly when

    21,846 L e₃ + Δ < 32,768 L e₂.

With equal off-link costs the crossover is e₃/e₂ < 32,768/21,846 ≈ 1.49995.
A fair experiment must also charge encoding, references, sensing,
regeneration, fan-out, control and the endpoint conversion at matched
throughput and reliability. At equal span V, evenly spaced levels and
midpoint decisions have margins V/2 for binary and V/4 for ternary.
The [physics map](../../../00-physics-map/02-sacred-assumptions.md)
and [its critique](../../../00-physics-map/03b-critique-of-assumptions.md)
explain why a link by itself cannot decide a question about computation.
No energy, timing or device advantage is inferred here.

## Reproduction

From this directory, with a POSIX shell and Python 3.10+ and no network,
run the following commands. The checkers use the standard library and
the repository's existing noise helpers and RRAM tables.

    sh check.sh > /tmp/atg-radix.txt
    diff -u checked.txt /tmp/atg-radix.txt

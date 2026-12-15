# Derive an alphabet from observations

**Result for a finite model.** There are exactly five mutually distinguishable write settings per position when we admit all the outputs observed for each target across [both measured chips](../rram/README.md). In this model, independent raw triples for 32,768 people take exactly **42,338** positions. Admitting just one additional step of read-index drift in either direction reduces the alphabet to four and raises the minimum to **49,152** positions.

This is a property of the specified finite sets. A future measurement can add an unseen output. The original measurements do not establish that the same target can be applied to every address. A real chip could have a different capacity, different correlations and very different costs to program a position. The calculation deliberately asks what follows if the observed sets themselves are the contract.

## Five witnesses and an upper bound

Take the 60 write targets from the Ember experiment. Each is a window with start x and end x+4. For each x take the union Sₓ of its observed read indices on both chips. On each use allow **any** output in Sₓ. Across positions and uses allow every combination of those choices. There is no hidden device identifier, address-derived side channel or other input-dependent state. This is a deliberately pessimistic rule about correlations and a deliberately optimistic rule about unobserved values.

| Write window | All observed read indices, inclusive | Number of observations |
|---|---:|---:|
| 0–4 | 2–10 | 544 |
| 21–25 | 12–30 | 544 |
| 36–40 | 34–42 | 544 |
| 47–51 | 46–53 | 544 |
| 56–60 | 55–60 | 544 |

These five sets are disjoint. The upper witness is also short. **Every one of the 60 targets includes at least one of the indices 10, 30, 42, 50 and 58.** Six targets would have to share one of these five possible readings. An exact receiver could then be given the shared reading, leaving those targets indistinguishable.

The same argument settles *all block lengths*, which does not follow from a maximum one-use alphabet alone for general noisy channels. Select one of the five witness outputs for each target as a deterministic adverse response. With L positions this response can produce at most 5ᴸ transcripts. Any two input words with the same transcript can be confused under the allowed product of supports. Conversely, use the five disjoint targets at each position to achieve 5ᴸ. This covers arbitrary joint encoders, even though we found the witnesses using one position at a time. It excludes side information, feedback while programming and auxiliary persistent state.

The [script](support.py) also finds a six-symbol optimum for each chip separately. For the second chip, an upper witness uses six groups of targets, where every pair within a group shares some possible reading. A *single* reading need not be common to the whole group. Two words assigned the same sequence of groups can still be confused coordinate by coordinate. See the [full witnesses](support.txt). Allowing the union at each position is a stronger requirement than receiving a whole block from one unknown, fixed chip.

### Sensitivity

Expand every support by up to d read-index steps, clipped to the alphabet. A set of disjoint targets and a matching hitting set certify each row.

| Allowed added drift d | Alphabet | Minimum positions for 98,304 independent bits |
|---:|---:|---:|
| 0 | 5 | 42,338 |
| 1 through 3 | 4 | 49,152 |
| 4 through 8 | 3 | 62,023 |
| 9 | 2 | 98,304 |

For instance, 10 and 12 can both become 11 with one extra step. That breaks the original code. The new upper witness 11, 33, 48, 57 shows that **no** other choice can keep five symbols with this extra drift. This is a sensitivity test. It does not assert an observed future drift rate.

## Future changes determine the required state

Apply the [distinguishability proof](../one-bit/README.md) to this alphabet. Unbounded temporary computation is permitted between observations.

| Future assignments | Distinct worlds required now | Minimum positions |
|---|---:|---:|
| None | 32,769 | 7 |
| At most one | 5³²⁷⁶⁸ | 32,768 |
| Two or more | 8³²⁷⁶⁸ | 42,338 |

With no edits, the answer alone suffices. With one future edit, one position per person holds exactly the five local cases. With two, a sequence of assignments can expose any raw bit. Whole-world storage now needs the smallest L with 5ᴸ ≥ 8³²⁷⁶⁸. Every comparison in the program uses integers.

A query can still use just seven positions even at the 42,338-position minimum **if rewriting is free**. Substitute five for two in the prefix construction in [the binary proof](../one-bit/README.md). With 7 query positions, at most ceil(8³²⁷⁶⁸/5⁴²³³¹) + 32,768 = 55,334 of the 78,125 possible prefixes suffice. Seven are necessary since 5⁶ < 32,769. This is a count of probed positions in a model that permits arbitrary computation, including huge ranks.

In the opposite direction, if a single assignment changes at most one stored target, a query can be forced to inspect at least 24,576 positions. Use the fixed adverse responses above and start at the world with everyone qualified. The 98,304 ways to clear one bit give distinguishable worlds with a different answer. In the forced transcript each must change exactly one probed position on the original query path, which affords at most four alternatives. This uses the same fixed read rule for every query and does not limit the use of other write settings.

## An executable design that keeps edits local

[observer.py](observer.py) groups 113 consecutive people, ranks their triples in base eight and converts the rank into 146 base-five digits. At the end 111 people take 144 digits. Thus 289 × 146 + 144 = 42,338 data positions, the exact minimum. In a partition into **independent** raw blocks, no smaller maximum group size suffices at this capacity. Among block sizes b=1 through 112 the best ratio ceil(log₅ 8ᵇ)/b is 115/89, and 32,768 × 115/89 exceeds the budget. This does not preclude overlapping or hierarchical encodings.

We choose seven extra positions for a reflected base-five Gray counter. Incrementing or decrementing it changes one digit. The query now needs seven reads with simple arithmetic. Each assignment reads the affected group, decodes and re-encodes it, and accesses the counter only if qualification changes. The test medium can return any supported reading. It cycles deterministically through them and provides no probabilities to the observer.

[Replay](observer.txt) of the original 65,536 CPU assignments and queries matches every answer and every final triple. However **32,845 effective assignments changed 1,960,958 programmed targets**, an average of 59.70 per effective assignment. The largest observed change affected 133 positions. The theoretical maximum for this layout is 147 including the counter. This is a costly way to meet a capacity bound. Counts describe changed settings and requested readings in the model. Reprogramming pulses, analog read settings, addressing, control, temporary state, fault recovery and energy are separate.

Run with Python 3 and a C++20 compiler for the common trace generator.

    python3 -B support.py
    python3 -B observer.py
    python3 -B certificate.py

[What changes if occasional errors are allowed?](RELIABILITY.md) Equal per-position noise can lead to radically different whole-snapshot reliability under different joint distributions.

[Follow-up: keep exactly the same data capacity and reduce the changed positions per effective edit from 59.70 to 8.21](local/README.md). A four-position marker code trades some density for a worst case of two changes in the data plus at most one in the counter.

[Continuous state and noisy readout](INFORMATION.md) gives a lower bound before choosing a storage alphabet and checks the channel capacities of the two empirical tables.

[Fixed-device follow-up](compound/README.md). If a whole word stays on a single unknown chip, three positions carry exactly 131 messages instead of 125, using the same read sets.

[Computing with restored symbols](../geometry/radix/README.md). Under the independent union model, two jointly processed trits carry three flags through exact intersections. A single isolated trit can protect only one.

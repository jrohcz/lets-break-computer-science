# One unknown device can carry more than a device that changes at every position

Take exactly the [same two sets of Ember observations](../../rram/). Change just one quantifier. In the [earlier support model](../README.md) every position can return any output from either chip. Now a **single unknown chip** is used for the entire word. Neither encoder nor decoder gets its identity. Within that chip each position may return any read index observed for its programmed target, and all such combinations are allowed.

| Positions | Chip can change at each position | One unknown fixed chip | Chip known to both ends |
|---:|---:|---:|---:|
| 1 | 5 | 5 | 6 |
| 2 | 25 | 25 | 36 |
| 3 | 125 | **131** | 216 |

This first difference at length three lets us store any seven-bit value (128 possibilities) in three modeled positions. The underlying data are already quantized, limited, and collected at different addresses for different settings. The guarantee depends on the named support sets, including the absence of unseen indices. No new chip writes, calibration or generalization to arbitrary addresses is claimed.

## Why the same readings can have a different capacity

Consider the two codewords (0, 0, 22) and (0, 22, 0). Numbers are starts of the original five-index write windows. Both can give (2, 9, 9) if each position chooses its own chip. At the second position, a 9 from target 0 requires chip 2 and a 9 from target 22 requires chip 1. At the third position the roles reverse. Neither explanation of that output is possible on one fixed chip. The full check covers all other possible outputs too.

For two programmed words x,y to conflict there must be **one ordered pair** of chips (s,t) such that at every coordinate the output sets of x on s and y on t overlap. A four-bit mask records those possible pairs for a symbol pair. Intersect the masks across coordinates. A code is valid exactly when every pair of different words gives the empty mask. Assuming the two competing explanations use the same chip would miss cross-chip ambiguities.

## Inspect the finite code

[33 core triples](core.txt) plus the 98 triples over {0, 21, 36, 52, 59} that contain 52 or 59 give 131. Each of the last two symbols is distinguishable from every other retained symbol under all four chip pairs. Every pair of words is checked. A second check builds an actual lookup table for all possible read triples from both chips. Each of the 128,004 distinct model outputs maps to exactly one message. An output outside that table is unsupported.

    python3 -B small.py

[Output](small.txt) · [Code and inverse](small.py) · [Alphabet reduction](channel.py). Use words(3) as the encoder and inspect(words(3)) as the decoder. The checked list is sufficient to reproduce the lower bound. It was found by a binary independent-set search with a timed integer-programming solver. The solver's reported optimum is not used as evidence.

### Why there was no gain for shorter words

One write setting can replace another if every conflict with any surviving setting becomes a subset of the original four-bit mask. This works independently at all positions, since transposing the pair of settings just reverses the pair of chip indices. It preserves any valid code's size. Mapping distinct valid messages to the same word would create a conflict. The checker verifies the final replacement map on all 3,600 ordered setting pairs. Fifteen settings suffice, including the two fully separated settings 52 and 59.

Strip those two settings to obtain the 13-letter core. Let aₖ be the largest code using only that core in k positions. Group a code by the locations and values of the stripped symbols. Groups cannot conflict with one another. Within a group the common exterior symbols leave all four chip pairs possible, so the exact size on m positions is

    Σₖ binomial(m,k) · 2^(m−k) · aₖ.

The empty word gives a₀=1. For k=1,2 the script forms the confusion graph on all 13ᵏ words. It removes a vertex whose closed neighborhood contains that of another vertex, a safe replacement in any independent set. On what remains it recursively includes or excludes a chosen vertex, deleting its neighbors when included. This gives a₁=3 and a₂=9. Thus 5 and 25 are tight. The explicit code proves a₃≥33. A [separate integer certificate](THREE.md) proves a₃≤33 and therefore proves 131 is optimal in the complete three-position problem.

This is a finite **compound channel** with a common encoder and decoder. See [Nayak and Rose, IEEE Transactions on Information Theory](https://doi.org/10.1109/TIT.2005.858987) for the corresponding capacity framework.

## What happens at long lengths?

The [capacity calculation and proof](CAPACITY.md) narrow the fixed-device rate to **2.49875860489… bits per position**. The upper and lower certificates use exactly the same word constraints, including cross-chip ambiguity. Neither the finite nor the asymptotic result presumes independent probabilities of errors.

[Readout and synthesized logic](logic/README.md). A common scalar readout needs exactly 12 labels for this 131-message code, or 11 for the best 128-message subset. Both interfaces were mapped to FPGA primitives and their complete truth tables checked.

[Working count service](../../path/compound/README.md). The 41,931-position upper bound is attained including a seven-read count and an update path of 111 positions, tested against both empirical support sets.

[Adaptive reader](adaptive/README.md). Choosing the next position after observing the previous one takes the exact query cost for 32,769 possible answers from seven fixed reads to six adaptive reads, at a cost in extra storage.

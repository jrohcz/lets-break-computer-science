# How many memory words does a triple intersect?

Keep exactly the 98,304 raw data bits of the local counter and choose the geometry of the available memory. The iCE40 embedded block RAMs admit logical port widths 2, 4, 8 and 16. We can choose where to put each bit. Which choices force unnecessary block accesses?

## Bound for full raw placement

Take a uniform random person. Require a fetch of every raw bit in their triple in the selected step. Charge one enable per addressed memory word. Every bit is stored once in a fixed position, words are full, and there is no bypass or reuse in this cost model. Inputs have no special promises. This is a placement question. Encoded state, cached answers, short circuiting, compressed or speculative schemes can have different costs. The bound also applies to the worst choice of values per person for a raw data decision tree with no extra hints: an all-ones test that has to distinguish a single missing bit can force inspection of all three bits.

Make a bipartite graph. One side represents people and the other represents memory words. Join a person to every word holding at least one of their bits. The number of edges is the sum of the fetch costs for one visit per person. Every connected component with p people and k words has at least p+k−1 edges. With a fixed port width w, a component satisfies 3p = wk. All four available w are coprime to three, so k is a multiple of three. Components of three words minimize the overhead k−1 per word. Over n people the graph needs at least

    n + (3n/w) × 2/3 = n (1 + 2/w) edges.

**Construction.** Put w consecutive triples in three w-bit words in order. The two internal boundaries split triples, each costing one additional word. No other split occurs. Repeat. This reaches the bound for all four widths. For a single changed input bit, only one of the words has to be written.

| Word width w | People crossing a word boundary per group | Enabled words per person, average | Width × enabled words, average |
|---:|---|---:|---:|
| 2 | 0 and 1 | 2 | 4 |
| 4 | 1 and 2 | 1.5 | 6 |
| 8 | 2 and 5 | 1.25 | 10 |
| 16 | 5 and 10 | 1.125 | 18 |

Mixed widths cannot improve the last line's **number of enables** under the same assumptions. A component needs at least two words. With two words the widest pair with sum divisible by three holds 24 bits. With k ≥ 3 words the total is at most 16k ≤ 24(k−1). Thus k−1 is at least the number of bits in that component divided by 24. Sum over components to get n+n/8.

This result highlights a conflict between two plausible measures of movement. Wider ports reduce the number of enabled blocks while increasing the number of logical bit positions presented on those ports. Internal bit lines and surrounding routing are separate. A model of either counter alone cannot tell us which choice draws less power.

## Hardware prediction

Implement the four placements with eight banks of three physical blocks each. Give each block its own read and write enables. Predict the means above for one full sequential read sweep without a pending write. On a given edit trace the actual total depends on the sequence of people and on forwarding. Predict exactly one enabled write block for each effective single-bit assignment and none when the value is unchanged. Check all counts on mapped primitive pins, and report any extra logic, changed critical path and lost throughput.

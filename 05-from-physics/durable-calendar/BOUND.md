# The cost of losing power can exceed the cost of the data

For the three-meeting job with both schemas, **61 bits** distinguish the schedules. In the [ordered bit-tear model](PLAN.md) even changing one interval at a time forces at least **74 persistent bits**. This applies to any coding of the state, including history-dependent encodings. Our actual PC uses 104 bits with parity and padding. No finite optimum between these bounds is claimed.

There is also a leading-order answer. With m fixed ordered events and increasing time resolution, the least possible persistent capacity approaches **(m+k)/m times the raw information bound** if the system must atomically change any k intervals at once, 1 ≤ k ≤ m. A single-edit service therefore pays the leading cost of one additional record. A whole-calendar transaction pays the leading cost of a second complete copy. None of these conclusions requires organizing the state into actual files or copies.

## 1 · A boundary argument

Make one vertex for each logical state that recovery must distinguish. Join two states if the service allows an update from one to the other, in at least one direction, with the requirement to recover one of those two endpoints at any interrupted stage. Let V and E count the vertices and **unordered** edges. Recovery has access only to the persistent state, the fixed specification and input-independent machinery. All persistent control information, counters and device metadata used for recovery must be counted. A selected durable output must be exact. A pending edit may be lost or completed. A hardware guarantee that prevents interruption altogether would change this model.

Let S persistent bits be available. Necessarily

    V ≤ 2^S
    E ≤ S 2^(S−1).

The first assertion counts words. For the second, color each recoverable persistent word by its logical recovery result. For any allowed nontrivial update pick a successful execution starting at an appropriate reachable representation. Its initial and final colors are distinct. Refine each physical write into single differing bit steps in any order. Under the assumed tears, **every intermediate word is a possible cut**, because any subset of the changed bits may have arrived in the current write. Every color along the refined walk is an allowed endpoint. Somewhere an edge of the S-dimensional binary cube must cross between those two colors. Each such edge can witness only one unordered pair of colors. The cube has S 2^(S−1) edges.

This reasoning permits many words for one state, a different implementation for each transition, scratch space lost at interruption, and arbitrary fixed decoding logic. It does not need each color to be connected. It assumes cuts along the execution, not a simultaneous corruption of untouched bits. A recovery algorithm that performs further repairs can be treated by its final logical answer when run to completion. The logic is related to complete colorings of graphs, where different colors must meet along edges. We use only the elementary edge count, which may be loose.

## 2 · Count the actual changes

There are T possible endpoint positions, numbered 0 through T−1. Every event has strictly positive duration. Two neighboring events may touch. Each of m meetings carries an independent label from r choices, left unchanged by a time edit. The original guest has T=1440, m=3 and r=5, comprising old schema with no room field and new schema with four room possibilities. These distinctions are visible. All label patterns and legal times can be provisioned. The service accepts any legal replacement of one interval with the label fixed. Ignoring separate room and upgrade commands is conservative.

    V = r^m binomial(T+m−1, 2m)
    E₁ = 3m r^m binomial(T+m, 2m+2).

Shift both endpoints of meeting i by i, indexing from zero. The resulting 2m endpoints are strictly increasing in 0 through T+m−2. Reversing the shifts gives the vertex count.

For each choice of a changed meeting, the union of its two distinct intervals' endpoints has either three or four different positions. With three positions there are three ways to choose two distinct pairs among the three possible pairs. With four positions there are three partitions into two unordered pairs. The other meetings contribute two fixed positions each. Apply the same shifts, placing the three or four positions together at the changed meeting. The shifted positions are strictly increasing, and every such subset gives legal endpoints after undoing the shifts. Thus there are three times the sum of the binomials at 2m+1 and 2m+2 positions. Pascal's identity gives the formula.

At T=1440, m=3, r=5 this gives 1,544,705,518,177,437,000 states and 514,423,679,477,197,455,751,500 time transitions. The 73-bit cube has only 344,732,753,249,484,100,599,808 edges. The 74-bit cube passes this necessary test.

## 3 · What the physical write unit changes

If persistence instead comes in a fixed partition into atomic fields of widths bᵢ with total S, and field changes can be observed separately, the graph of one-field changes has

    2^(S−1) Σᵢ (2^bᵢ − 1)

edges. Each word has exactly that sum as its degree, and both orientations name the same edge. Given a maximum field width, the largest edge count comes from as many full-size fields as fit plus a possible shorter final field. Moving one bit from a smaller nonempty field to a larger one that still fits increases the sum. This reasoning requires a fixed partition. It does not model overlapping atomic windows or joint commits across fields.

| Maximum atomic field width | 1 | 2 | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lower bound, r=5 | 74 | 73 | 72 | 69 | 63 | 61 | 61 |

The last columns show the limit of this bound. A **single genuinely durable atomic 64-bit word** would suffice for the abstract job. Rank all valid schedules by the shifted subset and label choices, compute the replacement rank in scratch, then replace the one word. An ordinary CPU store or an SSD sector is not automatically such a word. Read and compute cost can be high.

## 4 · Transaction size

For three meetings we can count larger transactions as well. Here labels stay unchanged. Count time schedules first, ignoring labels. Let V₀ count them and Aⱼ be the number of ordered pairs differing in exactly j intervals, so A₀=V₀ and A₁=2E₁ for r=1. Count pairs agreeing at one designated event, summing over the choice of event. If the agreed interval at index i is [a,b), the left side has binomial(a+i,2i) possibilities and the right side binomial(T−1−b+2−i, 2(2−i)). The two schedules choose independently, so square their product. Summing over i,a,b yields 3A₀+2A₁+A₂. Subtraction gives A₂, then A₃ by the total V₀². Multiply half the positive-distance sums by r³ for unordered pairs with fixed labels.

| Labels per meeting | Raw bits | One time change | Up to two together | Up to three together |
|---|---:|---:|---:|---:|
| 1 | 54 | ≥ 67 | ≥ 85 | ≥ 101 |
| 5 | 61 | ≥ 74 | ≥ 92 | ≥ 108 |

Only the single-record requirement is implemented by the guest. The other two columns deliberately change the task. This also explains why a reboot halfway through the three upgrades may expose intermediate versions.

## 5 · Match the leading term for all fixed m and k

Keep m, k and r fixed and let T grow. Raw information is 2m log₂ T + O(1) bits. For a lower bound, restrict each meeting to its own disjoint band of floor(T/m) endpoints. In one band Θ(T²) intervals are available. Fix the k indices to edit. Choose the m old intervals independently, then a different interval independently for each edited index. There are Ω(T^(2m+2k)) unordered logical edges, losing only a factor of two for orientation. The boundary argument gives

    S + log₂ S ≥ 2(m+k) log₂ T − O(1).

For an upper bound keep m+k physical slots, each able to hold any interval and label with ceil(log₂(r binomial(T,2))) bits. Indicate the m selected positions by a subset index. Keep two such indices and one atomic bit choosing the current one. For an edit affecting j ≤ k events write j replacements to distinct unselected slots. Write the new selection into the inactive index. Finally flip the active-index bit. The selector has 2 ceil(log₂ binomial(m+k,m))+1 bits, constant for fixed m,k. A cut leaves an intact old or new selection. Recovery sorts the selected records by time. As in the PC, logical names denote fixed chronological positions.

Thus S ≤ 2(m+k) log₂ T + O(1). Substituting this into the logarithm in the lower bound shows the optimum is 2(m+k) log₂ T + O(log log T), proving the ratio. This leading term also holds with fixed bounded atomic fields, since their graph degree stays O(S). If atomic field size grows with the problem, the conclusion can change. If the original data can be read from an external authoritative service, it no longer describes the whole persistent boundary.

## Reproduce

    python3 -B edges.py
    python3 -B transactions.py

[Edge results](edges.txt) · [Transaction results](transactions.txt). The [first checker](edges.py) independently counts schedules by gaps, verifies the closed form, exhaustively enumerates 50 small cases and checks 40 physical field partitions. The [second](transactions.py) compares the larger transaction count against all schedule pairs for T=4 through 9. These are deductions under explicit failure semantics. There is no assumption of uniform input frequency or a physical energy per bit.

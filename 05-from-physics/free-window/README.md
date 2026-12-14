# The first two consecutive free slots, including the answer “none”

**32,768 slots.** An exact observer with exactly 32,768 mutable bits can be forced to inspect them all, even on an absence query. With one more mutable bit, **16 reads suffice and are optimal**, and an assignment accesses at most **324** logical bit positions. The decoder uses substantial fixed tables. [Question recorded first](QUESTION.md) · [Results](results.txt).

The calendar stores one free/busy flag per slot and accepts assignments to any flag. Return the earliest start of two consecutive free slots, or −1. No wrap. Slot and time-zone policy are outside this model. This is a separate observer from the [three-meeting PC](../live-calendar/README.md).

## Three exact bounds

1. **Every flag is necessary.** Given two calendars differing at i, choose an adjacent slot. Set it free and all slots except i and that neighbor busy. The final answers differ. This continuation forces all 2ⁿ calendars to be distinguishable.
2. **At exactly n bits, absence can require n probes.** Every word is used, one per world. There are Fₙ₊₂ strings without adjacent ones, with F₀=0, F₁=1. They end in 0 or 01, giving the Fibonacci recurrence. Parity repeats 0,1,1. For n=32,768, the absence class has odd size. Each leaf in a binary adaptive query tree reached after reading fewer than n distinct positions contains an even number of words, since unobserved positions are free. Absence is a union of disjoint leaves, so at least one such leaf must inspect all n bits. The conclusion depends on the parity and the exact storage budget.
3. **At n+1 bits, 15 probes cannot suffice.** There are n possible answers, exactly 2¹⁵. A depth-15 tree has room for only one leaf per answer, each holding at most 2^(n+1−15) words. Yet an answer at slot 0 alone requires 2^(n−2) words. This also follows from the [general prefix criterion](../one-bit/README.md). For an unrestricted update cost, 16 bits give 65,501 required header values out of 65,536. A first hit at i has Fᵢ₊₁ × 2^(n−i−2) worlds. Its prefix avoids pairs and ends busy if nonempty, and its suffix is arbitrary.

## Build the 16-bit decoder and keep edits local

Specialize the [residual construction](../path/GENERAL.md) to a tree of consecutive intervals. A nonroot summary records the first bit and the earliest hit within its interval. **Only if there is no hit** does it also need the last bit. To join two intervals, choose a left hit if present, otherwise the shared boundary if both touching bits are free, otherwise a right hit at its shifted index, otherwise absence. First and last bits drop out at the root.

Each summary has several labels, representing pieces of the underlying input that do not fit in the interval's private fields. Child labels with the same first bit are consecutive. Pairs of labels giving one parent summary can be partitioned into rectangles.

- With a hit on the left, its whole label range pairs with every right label.
- With no hit on the left and a free last slot, the entire range of first-free right labels yields the boundary.
- The remaining pairs consist of one of at most four no-hit summaries on the left and a compatible right summary.

A rectangle of dimensions u,v contains uv pairs, ranked by row then column. Concatenate the rectangles per summary, put the low d bits of each rank in the node's private field and pass the quotient upward with the summary. Decoding reverses each step. Only the root's label and one private field per visited level are accessed. Fixed sibling subtrees never need to be read. The [packed implementation](windows.py) allocates 4,097 bytes with seven unused final bits. Byte loads and masked updates can include adjacent fields. The bound counts logical bit positions in the fields, not every electrical read.

For a nonroot interval of size m the whole private budget is max(0, m−29), except **m=64 uses m−30**. The root has n+1−16 bits below its header. Each internal field takes the local budget minus both child budgets. Using 29 at every nonroot level would need 65,537 header labels. The one change reduces this to **65,536**. A fixed-size search using [separate counting formulas](widths.py) records [other choices](widths.txt), including uniform 30 which works with 333 edit probes. We have no proof of optimal edit length.

## What was paid and what was checked

- 98,302 distinct summaries across levels and 262,102 rectangles, shared by nodes at the same depth. These include interval boundaries, ranks, integer keys and search data. The Python dictionaries and lists occupy much more space than the mutable calendar. A stack of 15 records, arithmetic and scratch are also outside that budget.
- Every input through the tested sizes 2, 4, 8 and 16 was encoded, queried and decoded. Every assignment was checked through size 8. The size-16 test is a static round trip. Small sizes use their own trivially small path budgets.
- At full size the independent recurrence checks all nonroot label populations. Both extreme corners of each rectangle are round-tripped. A missing pair alternates with every possible first hit in 65,534 edits. Directed cases include the central boundary, both ends, full, alternating and redundant commands.
- Two further 65,536-command traces use independent free probabilities 1/2 and 1/128. Every query is compared with a linear byte search. Full decoding and rebuilding occur every 4,096 edits. The two traces saw just 2 and 9 distinct answers respectively, which is why the directed sweep matters. The largest observed number of changed bits across these traces was 147.

Run with Python 3 and assertions enabled.

    python3 -B widths.py
    python3 -B check.py

The counting proof and implementation target mutable probe complexity. An ordinary bitmap with a small index is a strong engineering alternative. Neither the 16-bit query nor the stored 4,097 bytes include the fixed decoder’s physical cost in this model.

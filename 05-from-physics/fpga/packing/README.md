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

## Results

All four placements pass. In the first sweep each of the 32,768 people receives an idempotent assignment to the first property on the all-zero snapshot. Reads happen before the device knows the assignment is redundant. Each measured sweep meets the exact full-placement bound. In the second window the same seed-1009 stream as [the two controls](../README.md) runs without bubbles. The trace is unevenly distributed over the slots, and forwarding can save a read. Four reads were avoided by forwarding in the 16-bit layout. All four layouts commit just one block per effective single-bit assignment.

| Port width | Sweep reads | Trace reads | Trace writes | Trace read width × enables | LUT4 | Logic cells | Estimated internal MHz, min–max |
|---|---:|---:|---:|---:|---:|---:|---:|
| [2](width2.txt) | 65,536 | 131,072 | 32,845 | 262,144 | 236 | 270 | 62.235–67.641 |
| [4](width4.txt) | 49,152 | 98,259 | 32,845 | 393,036 | 301 | 341 | 60.764–61.595 |
| [8](width8.txt) | 40,960 | 81,983 | 32,845 | 655,864 | 460 | 512 | 51.967–55.298 |
| [16](width16.txt) | 36,864 | 73,671 | 32,845 | 1,178,736 | 855 | 930 | 46.514–48.195 |

All use 24 blocks and deliver one result per accepted transaction one edge later. Reset zeros one group of w people per edge, so clearing takes 32,768/w edges. The wider versions spend more logic on routing, extraction, merging and partial-word forwarding. The original flat design uses 160 LUT4s and has 1,572,840 read and 98,535 write enables in the same trace window. This comparison counts logical port events on the mapped netlist. It does not measure chip energy, wire toggles, bus traffic outside the device or board timing.

### Evidence

- [packed.v](packed.v) places consecutive triples in groups of three words with independent enables and forwarding per word. When a triple spans two words, a single-property change can affect only one of them. A multi-property setup transaction can write both.
- [run_width.py](run_width.py) predicts the active block counts from global bit indices and the prior changed words, without reusing the hardware's decode logic. It reads the enables from every mapped memory primitive before every rising edge. It fails on **any** mismatched number of active read or write ports, including during resets, clearing and loading. It also checks the observable outputs after each edge. The testbench includes the extra sweep, so total run lengths differ from the two control runs.
- [prove_width.py](prove_width.py) uses the Yosys representation of each full 32,768-person design. It checks control, capture, holds, one literal edit and fetch formula per slot, and three local RAM write and forwarding identities. Each premise must be satisfiable. The first solver strategy timed out on a 16-bit edit identity. Bit-blasting the finite edit equalities separately finished the same obligations. [Results with four deliberate forwarding faults](formal.txt).
- The argument linking these local identities is by induction. After a clear, all words are zero. On every subsequent input, exactly the parts intersecting the requested triple must be current in the next state. For each requested part the forwarding lemma equates that part to the post-commit memory at the new address. Untouched parts of the old row may be stale. The slot identities allow a write only to a changed part of the selected triple and preserve the rest of that part. The memory lemma at every arbitrary bank address establishes these writes and frame conditions. The count identity adds precisely the change in qualification of the selected person. Thus the global sum and the pending input invariant persist. As with the controls, this mathematical induction uses local checks on synchronous RTL. Gate-level simulations are separate evidence.

Use the same [tools and dry-run constraints](../README.md) as the controls. Run here with assertions enabled.

    python3 -B prove_width.py
    for w in 2 4 8 16
    do
        python3 -uB run_width.py "$w"
    done

The optimizer of **one** objective may lose on another. If the design goal is fewer enabled blocks, the 16-bit candidate wins in this family. If the goal is fewer logical bit positions presented to the read ports, the 2-bit candidate wins. Neither conclusion predicts electrical cost without a better device model or a physical measurement.

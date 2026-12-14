# More messages in the same three positions cost a finer readout

In the [fixed-device support model](../README.md), going from 125 to 128 messages is enough to store the seventh bit. It also **more than doubles** the number of categories needed by a common scalar readout for the tested codebooks. We built and verified the corresponding digital logic.

| Messages | Minimum shared labels | Bits per fixed-width label | LUT4s | Placed logic cells | Internal maximum estimate, MHz |
|---:|---:|---:|---:|---:|---:|
| 125 | 5 | 3 | 344 | 378 | 107.089–115.674 |
| 128 | 11 | 4 | 478 | 509 | 95.621–105.652 |
| 131 | 12 | 4 | 509 | 541 | 101.379–107.009 |

[Plan](PLAN.md) · [Label checks](levels.txt) · [Full synthesis, simulation and placement results](hardware.txt)

All use 55 flip-flops, 56 automatic I/O pins and no RAM blocks. The 12 MHz internal target was met on all nine dry routes. The LUT estimate includes both mapping directions. Logic was synthesized directly from 7-bit indices. Synthesis may fold category boundaries into the decoding logic. The bits-per-label column describes a possible fixed interface between two functions. No such physical bus is required in the optimized circuit.

## The exact scalar question

Apply one deterministic function f separately to each read index y in {0,…,64}. The joint decoder only receives (f(y₀), f(y₁), f(y₂)). No side information. For 125, use the direct product of {0, 21, 36, 47, 56}. For 131, use the certified book in [small.py](../small.py). For 128, we may choose **any 128 messages from those 131**. Other books, distinct functions at different positions, joint sensing and feedback are outside the claim.

The following lists give the first index of each new category. Begin at category zero. Add one for every threshold at or below the observed index.

| Messages | Thresholds |
|---:|---|
| 125 | 11, 31, 43, 54 |
| 128 | 9, 10, 11, 28, 30, 34, 42, 43, 50, 58 |
| 131 | 9, 10, 11, 27, 28, 30, 34, 42, 43, 50, 58 |

**Sufficient.** Drop zero-based entries 8, 9 and 10 for 128. For each of the three books, enumerate every allowed output for each message on each chip. Table lookup on the reduced labels must never give two different messages. [levels.py](levels.py) checks this directly. This part treats the original five-setting product under the fixed-device rule for a common comparison.

**Necessary even for nonmonotone f.** Suppose some pair of messages on an ordered pair of chips can have identical observations at two of the positions, while the third can read x versus y. If those messages survive, f(x) and f(y) must differ. For each such unordered pair of indices record every message pair forcing it. In the 131 book this argument shows all twelve indices

    2, 9, 10, 12, 27, 28, 30, 34, 42, 44, 50, 58

must have different labels. After any three message deletions, every pair involving one of the nine indices outside {12, 27, 28} still has a witness. At least one edge within that trio survives as well. The nine indices plus both endpoints of that edge need eleven labels. The verifier checks this by branching on which endpoint of a forcing message pair to delete, for a budget of three. Finally 4³ < 125 already rules out four labels in the direct product. These lower bounds match the threshold implementations.

## Rejection is another cost

When a reduced tuple has no interpretation the circuit reports 255. Merging raw indices can make some originally impossible observations look valid. Of the 65³ in-range tuples, the following are accepted.

| Messages | Admitted by exact fixed-device supports | Admitted by coarsened decoder | Extra accepted tuples |
|---:|---:|---:|---:|
| 125 | 128,421 | 274,625 | 146,204 |
| 128 | 123,392 | 206,393 | 83,001 |
| 131 | 128,004 | 196,640 | 68,636 |

These are set sizes. They have no associated failure probabilities without a distribution over new observations. The zero-error promise concerns the original finite sets alone. The extra tuples show the cost of giving up some ability to reject unmodeled observations. Every 7-bit index above 64 is rejected in all three implementations.

## Circuit and verification

[Generator](generate.py) · [Clocked testbench](test.v) · [Netlist evaluator](net.py) · [Reproduction driver](implement.py)

Each clock accepts a 21-bit sense vector and an independent 8-bit requested message. Position zero is in the least significant bits. Outputs on the following edge are the decoded message and three 6-bit target starts. A request outside the book gives (63,63,63). The first output edge after startup is ignored. For a read, match a word if **all three** input labels are possible for that word on chip 1, or **all three** on chip 2. Selecting the chip independently for each label could turn two messages into the same observation. No device ID is supplied.

The clocked RTL and the mapped cells each ran 4,096 consecutive read/write pairs per case. Separately, the integer bit-plane evaluator reads the actual LUT masks and synchronous registers of the mapped Yosys netlist. It requires the right register depth and clock on every variable path and rejects dependencies between the two data interfaces. It checks all 2²¹ input read tuples and all 256 requests separately, which suffices for the Cartesian product because the cones are independent. The independent Python lookup is built from explicit products of observed sets. The gate implementation builds a union of per-chip rectangles.

Run from this directory. The category checker uses only Python 3.11+. Use the [same FPGA tools and conditions](../../../fpga/README.md) for synthesis and routing. No ROM macro is inferred, so this compares combinational logic between registered ports.

    python3 -B levels.py
    python3 -B generate.py 128 > /tmp/codec.v
    python3 -B implement.py

**Physical boundary.** These chips did not run this code. The source observations were already quantized, the chip address and write window were correlated, and no data here validates reuse of each setting at every location. We have no measurements of the analog front end, verification pulses, retention over time, calibration, energy or complete device throughput. A smaller label set is not a measurement of how many physical comparators are needed.

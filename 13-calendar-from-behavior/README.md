# 13 · How many bits does time cost?

[Česká interaktivní ukázka](kalendar.html) · [České vysvětlení](CTI.md) · [Plan](PLAN.md) · [Proof certificate](certificate.json) · [Data](results.csv)

An eight-slot recurring agenda needs **exactly eight binary state bits**. Limit every event to changing at most one stored bit and the answer becomes **exactly eleven**. This counts all persistent internal binary state at event boundaries, including hidden state. A separate time register is one solution. The proof does not mandate a register layout.

This test follows the question in [00-physics-map](https://github.com/jrohcz/lets-break-computer-science/tree/7ca00beb8f07c615891bb996c25e5de690eab84a/00-physics-map). Which parts of the design can we derive from external behavior? The experiment involves no CPU or instructions in the implemented data path. We used Python, Verilog and conventional design tools to find, describe and verify the devices. This is a finite design study. It makes no claim to historical priority.

## What the observer gets

At reset every slot is free. Read one stable bit, occupied now. At each event either advance cyclically by one slot, or toggle any one slot 0 to 7 steps ahead. There is no separate read command. Reads occur after settling and cannot change state. Slots repeat until edited. Every sequence is legal. No clock position accompanies a request. No absolute dates, appointment labels, persistence, keyboard, input conditioning or display are included. This deliberately isolates one behavior from the earlier calendars.

Use an 8-bit reference word x, least significant bit first in time. T rotates x right by one, and E(j) complements bit j. These are names for observable futures. We do not require any implementation to store this word. Two different words must have different internal states because reading now and after seven ticks reveals all eight bits. All words are reachable by edits. There are exactly 256 distinct futures. A shift register realizes them, proving the unrestricted optimum. Partition refinement starting only with the output and the nine transitions per state found 2, 4, 8, 16, 32, 64, 128 and 256 classes.

## Why the one-change limit costs three more bits

This **follow-up theorem** arose after the first sweep. The plain advance-only prediction and original controls are in [PLAN.md](PLAN.md). The hash protects against unintentional edits, with no external timestamp.

The machine must be correct after every event with all history in b binary coordinates. One edge changes at most one coordinate. The wiring can implement any fixed transition logic. There may be multiple physical encodings per future. We do not assume reversibility, a unique code, a CPU, or a time counter.

Take the actual history from empty through edits 2 and 3, then two ticks. The displayed occupancy word in ordinary most-significant-bit-first notation goes from 00001100 through 00000110 to **00000011**. Call the last physical state s. It has two occupied slots in positions {0,1}. Observe these endpoints in the *undirected* binary cube around s.

| Physical path of length two from s | Final occupancy | Count |
|---|---|---:|
| Make two distinct edits | {0,1} with any two bits complemented | 28 |
| Follow the actual previous tick edge backward, then branch by one edit | {1,2} with one bit complemented | 8 |
| Advance one tick, then edit | {7,0} with one bit complemented | 8 |
| Trace the two actual past edges, or advance twice | {2,3} or {6,7} | 2 |

The backward distances use recorded states reached by legal prefixes. The device never needs to undo an event. Every edge here changes the future and hence flips exactly one bit. All endpoints differ from the center. A two-edge path cannot undo its first bit flip, so the endpoint is exactly distance two away.

Why are all 46 futures distinct? The 16 single edits have odd weight. Their two starting words differ in four positions, so their one-edit neighborhoods are disjoint. The 28 double edits have even weight and differ from the center in two positions. Both remaining endpoints have even weight and differ from the center in four positions, and they differ from each other. No history-dependent representation can merge distinct futures.

A b-bit cube has exactly b(b−1)/2 vertices at distance two. Ten bits provide only 45. Therefore b ≥ 11. The same witness with two adjacent occupied slots works for n ≥ 5, with C(n,2)+2n+2 = C(n+2,2)+1 endpoints. It yields b ≥ n+3. We claim tightness here for n=8.

**Construction.** Store an eight-bit stationary bitmap and a three-bit phase. Advance around 000, 001, 011, 010, 110, 111, 101, 100 and back to 000. Stop the phase on uniform agendas. Toggling slot j changes just the bit at (phase index + j) mod 8. This gives one flip for every changed future and none otherwise, even through arbitrary edits. There are 12 cyclic one-bit orderings among the 5,040 labelings with the first code fixed to zero. [proof.py](proof.py) enumerates these, checks the 46 endpoints and checks all 18,432 semantic transitions on 2,048 reachable physical states. There are 192 possible witness centers under this counting rule.

## If only ticks must be cheap

Two words are unchanged by T. Every other tick must cost at least one state-bit change. The optimum over the 256 words is 254. We achieved it **even in eight bits**. Take the permutation given by T and enumerate its cycles. There are 30 of length eight, three of length four, one of length two and two singletons. Assign the largest cycles first to aligned blocks of consecutive binary codes. Within each block, order the low bits by the reflected Gray sequence. Its closing edge also flips only one bit. XOR all codes with the code of the empty agenda to force zero initialization.

[discover.py](discover.py) works from shuffled state names. It is explicitly given the tick relation as the privileged action. It uses the above construction, then seeks cheaper edits by swapping equal-sized blocks and changing cycle orientations. Seeds 19, 41, 73 produced 5,360, 5,496 and 5,400 bit flips over 2,048 edits, down from 8,216. The best edit score is a search result. It has no optimality certificate. The entire machine search was restricted to this family. The cursor designs are hand-specified controls.

## Mapped results

Each design was synthesized for iCE40 HX8K CT256 with Yosys, no block RAM, and routed with nextpnr under a 10 MHz target, automatic I/O placement, seeds 19, 41, 73. LC counts are packed device logic cells. LUT4 counts are mapped four-input lookup tables. Timing numbers describe estimated internal register-to-register paths, excluding external I/O timing. There was no board attached.

| Design | Bits | Tick flips | Edit flips | LUT4 | LC | Estimated MHz range | Settled changes per tick including logic |
|---|---:|---:|---:|---:|---:|---:|---:|
| shift | 8 | 4 | 1 | 16 | 18 | 626.57 | 8.00 |
| binary | 11 | 1.75 | 1 | 21 | 25 | 335.35 | 10.38 |
| gray | 11 | 1 | 1 | 25 | 29 | 242.13 | 9.94 |
| orbit | 8 | 0.992 | 4.012 | 1,943 | 1,945 | 78.14–79.05 | 430.00 |
| tuned | 8 | 0.992 | 2.617 | 1,813 | 1,815 | 82.05–84.08 | 378.75 |
| gated | 11 | 0.992 | 1 | 31 | 35 | 201.86–226.55 | 9.93 |

The tables for orbit and tuned were deliberately straightforward combinational truth tables. Their high cost applies to these mappings. A better factorization or another substrate may give different results. The lower bound concerns state only.

[verify.py](verify.py) interprets the mapped SB_LUT4, SB_CARRY, SB_DFF and SB_DFFE cells in bit-parallel Python. It compares all outputs and successor states to independent rotation and toggle arithmetic. All 16 input bit patterns per state were checked, including the eight aliases of tick. The three 8-bit machines and three 11-bit machines give **110,592** checks. Every bit pattern is covered. With zero initial registers, closure establishes correctness for any sequence of accepted events. The tool rejects unknown cells. Three intentional corruptions of the output, a register input and a codebook must fail.

Activity assumes uniform states. For tick the slot bus is zero. For edits all eight choices are equally weighted. The separate Q and logic columns compare state and LUT/carry outputs before and after the edge with command inputs held. The extra uniform_total column adds the settled change of logic due to switching inputs and weights all nine commands equally and independently. Each action permutes the uniform population, so the next command comparison uses the same uniform distribution. This metric is specific to the stated workload. It excludes glitches, clocks, loading, routing and unequal capacitances. No measured joules or speedup on a physical board follow from it.

## Reproduce

From a disposable copy of this folder on Linux run the following. The offline path uses Bash, coreutils and Python 3.12 with only its standard library. The included build directory holds mapped netlists, route reports and logs.

```sh
sha256sum -c SHA256SUMS
python3 proof.py
bash run.sh
```

For a fresh build install the pinned mapping tools in a virtual environment and run the extended check.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements-map.txt
bash run.sh --map
```

The run regenerates derived files in place. The CSV is compared byte for byte with [expected.csv](expected.csv). Logs can vary with platform. Tool versions used were Python 3.12.14, Yosys 0.71 b4c586fd3 and nextpnr 0.11.1. The optional browser_test.py requires Chromium and Playwright. The HTML demo is self-contained.

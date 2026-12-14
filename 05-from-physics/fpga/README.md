# An observer with no instruction execution

**Simulated and routed.** [The circuit](population.v) consumes the same assignments as the [software experiment](../machine/). It has no CPU, operating system, instruction decoder, firmware or separate instruction memory in the data path. The current wiring determines what it can do. A different question may require different wiring. Synthesis, configuration, input sources, output handling, power, a clock and test instrumentation are outside this boundary.

The first version still woke **every** memory block on a read. Selecting a bank before activating memory gives **eight times fewer enabled read ports** for the measured stream. This is a count of simulated signals. A board measurement of electrical energy is open.

## Same contract, different placement of the decision

Each memory word holds two triples. In both designs the three bits per person use exactly 24 blocks of 4,096 bits, with control and summary state in additional registers. The device has room for 32 such blocks. Yosys maps the flat array into eight banks of three blocks in parallel and chooses the read result afterwards. With LOCAL_READS the high three address bits qualify the read enable on each bank first. Both versions already select before writing.

| Quantity | [Flat log](flat.txt) | [Banked log](banked.txt) |
|---|---:|---:|
| RAM blocks × mode | 24 × 2,048 by 2 | 24 × 2,048 by 2 |
| Read enable groups | 1 × 24 | 8 × 3 |
| Four-input lookup tables | 160 | 182 |
| Flip-flop primitives | 62 | 59 |
| Carry primitives | 26 | 26 |
| Placed logic cells | 195 | 214 |
| Enabled read ports on 65,536 edits | 1,572,840 | 196,605 |
| Enabled write ports on those edits | 98,535 | 98,535 |
| Routed internal maximum estimates in MHz, seeds 19 / 41 / 73 | 64.483 / 60.577 / 67.281 | 57.580 / 59.001 / 57.395 |

The [plan](PLAN.md) preceded the banked result. The stimulus replays seed 1009 of the CPU frequent workload, matching its recorded signature. One read out of 65,536 can use the preceding write directly. Of 65,536 assignments, 32,845 actually change the target bit. Each such write commits all three blocks in the original pair. We count the conjunction of clock-enable and port-enable at the actual SB_RAM40_4K primitives in the Yosys netlist. The testbench uses the read edge for each accepted request and the following edge for its write. Reset, clearing and loading the initial snapshot precede this window. Last response 4,135. This comparison does not convert arbitrary logic activity to transferred bytes, latency at the board edge or joules.

[What changes if each physical word has its own enable?](packing/README.md)

## Interface and limits

- All signals use the rising clock edge. Apply synchronous reset for at least one edge. It discards in-flight work and resets the answer. After release the circuit explicitly zeros one pair per cycle, ignoring requests for 16,384 edges. A lost power supply loses the state.
- With ready high, valid accepts one transaction per edge. A 15-bit index selects the person. The three mask bits select the properties assigned the single input value. A zero mask asks for the current number. Single-bit masks implement the original contract. A wider mask is also tested.
- On the **following** edge the answer to that transaction is available with result_valid high, unless reset cancels it. Bubbles hold the count. Results must be consumed immediately. There is no output backpressure, authentication or input synchronization circuit.
- The memory read is synchronous. If the preceding edit changes a word that the next edit needs, the next edit must use the newly committed word. Comparing only the person identifier would miss changes to the other half. That deliberate fault produces the wrong answer at edge 16,397 in both RTL negative controls. Constant-time here means a fixed transaction schedule given the stated interface. Activity is data dependent.
- No arbitrary updates arrive during clear. The CPU timing loop begins with a supplied snapshot. Loading such a snapshot here takes up to 32,768 additional transactions plus drain after clearing, using the snapshot bits as masks and setting the input value to one. The simulated throughput of the circuit alone is not a complete system benchmark.

## Why this should keep working beyond a finite trace

[prove.py](prove.py) asks Yosys for the actual RTL transition system including synchronous RAM. [The obligations](invariant.smt2) use two arbitrary successive states and one arbitrary address. In the banked case the logical word expression selects the correct array and address. Z3 rules out counterexamples to seven steps for **each** design. The premises are also checked for satisfiability, including neighboring lanes and the last clearing step.

1. Reset establishes the clearing invariant at address zero with no pending transaction, no result and a zero total.
2. While clearing, every address below the cursor is zero. For an arbitrary address, the step preserves that statement and advances the cursor, entering ready only after the last word. On entry every word is zero.
3. When ready, the pending field captures exactly the input transaction, result_valid follows the prior pending flag, and the next pending data word, whenever needed, equals the true post-commit memory at its address. This is the forwarding invariant.
4. Conditional on the invariant, a commit changes precisely the intended fields of the stored word. Every other address is unchanged. The change in count equals the difference between the two qualification sums of the old and new pair. Queries and idle cycles have no effect. Idempotent writes are suppressed.
5. The local identities telescope. After reset and clearing, count equals the sum over memory modulo 65,536 at every commit. The sum lies in 0 through 32,768, so the equality is exact. This last step is an ordinary mathematical induction using the machine-checked local properties.

The proof concerns the two-state synchronous RTL, with the Yosys semantics and Z3 as trusted tools. It does not prove synthesis equivalence or physical timing. The independent checker uses three full bitsets and counts their intersection on each accepted command. It checks every post-edge response for 215,077 cycles at RTL and again on the mapped primitive simulation models, including full scale, adjacent addresses, repeated assignments, random masks, bubbles, cancellation by reset and restart during clear. The intentionally faulty forwarding rule also yields a satisfiable counterexample in the solver.

## Reproduce

Run from this directory. The logs name the tool versions. Use Python 3, a C++20 compiler, Icarus Verilog, Yosys and its ice40 simulation library, Z3, nextpnr-ice40 with its chip database, and IceStorm icepack.

    python3 -B prove.py
    python3 -uB run.py flat
    python3 -uB run.py banked

Set YOSYS_DATDIR if the library is in an unusual location. In this VM Debian packages were extracted locally. The nextpnr executable's compiled-in resource path was relocated to the extracted chip database. The test does not require that relocation on a standard installation.

The dry runs target iCE40 HX8K, CT256, with a 12 MHz internal constraint. Pins are automatically assigned. The reported internal path estimates exclude board I/O timing. The scripts pack into temporary files to catch tool errors and delete those files on exit. **Do not program a board from an unconstrained placement.** This project contains no board pinout or programming step.

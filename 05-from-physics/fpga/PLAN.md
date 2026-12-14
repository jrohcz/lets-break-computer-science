# Circuit test plan

The local assignment problem in [the protocol](../PROTOCOL.md) admits a stronger device interface. Each accepted assignment returns the exact count on the following clock edge. A zero mask is a read. A multi-bit mask is a convenience for setup and testing. One-hot writes and reads suffice for the original problem.

1. Target a real device family with no instruction execution in the data path. Include clearing, buffering, independent repeated assignments, back-to-back conflicts, bubbles and interruption by reset. Report primitive counts, mapping and a dry route. A routed design is only a prediction.
2. Check local induction obligations against the RTL, including recovery from arbitrary volatile state after a reset. Test against a recomputed global population, including one previously used CPU trace. Repeat on the mapped logic. Change a single forwarding rule and require both a formal and a simulated failure.
3. Preliminary synthesis exposed one shared read enable across 24 memory blocks for a single six-bit lookup. Count the *enabled read and write ports* on a fixed trace at the primitive level. Compare to a version that selects one of eight banks before reading. Prediction: eight times fewer enabled read ports at unchanged throughput in transactions per cycle. Keep logic, timing and writes visible. Reject the design on any wrong response. Fewer enabled block ports do not imply an equal reduction in switched charge or energy.
4. Use the iCE40 HX8K, CT256 package, 12 MHz internal clock constraint and placement seeds 19, 41, 73. Automatic pins are for a dry run only. Include estimated timing on clocked paths. Do not infer input timing, board speed, energy, or safety to configure a board from it.

The goal is to make hidden movement observable at a lower level. This does not claim that the bit-probe optimum is optimal in hardware.

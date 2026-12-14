# Adaptive reads close a one-position gap

**Exactly six** observations suffice to return any of 32,769 different answers with zero error in the [two-device support model](../README.md), provided each address may depend on earlier observations and the writer may use extra memory. **Exactly seven** are necessary when all the addresses must be selected in advance. Both results use the same observed index sets. The change is in how they can be used.

| Reader | Why fewer cannot work | Why this many suffice |
|---|---|---|
| Addresses fixed in advance | [Rate below 2.5 bits/position](../CAPACITY.md) rules out six. Pick one stored world for each answer and project onto the selected positions. Those projections would have to be a code. | [Two triples and one single](../../../path/compound/README.md) give 85,805 possible headers in seven positions. |
| Addresses chosen after observations | [Six-index hitting set](QUESTION.md) on chip 1 limits depth five to 7,776 distinguishable messages. | [Constructive policy](policy.json.gz) checked below. |

The most direct implementation of the six-read certificate reserves a position for each prefix of 0 through 5 readouts, up to 1,178,420,166 positions in total. The encoder writes the applicable response at every node its message could reach. All of these writes precede the first read. This proves an upper bound on probes given unrestricted storage. The existing seven-read header is still considerably cheaper in space. Nothing here changes the limit on the number of messages that fit into a **total of six** physical positions.

## Check the proof

From this directory with Python 3 and the supplied data only:

    python3 -B check.py

[Integer checker](check.py) · [Output](verified.txt) · [Question and lower bound](QUESTION.md)

A template with d reads left consists of a triple (a, b, c) and a list of pairs (slot, multiplicity). Each of the a messages possible only on chip 1 uses a slot from 0 to 59. Each of the b messages possible only on chip 2 uses 60 through 119. Each of the c messages possible on both uses 120 through 179. In every case the write target is slot modulo 60. Each message takes just one target, even when both devices are still possible.

For each of the 65 possible observations, reconstruct the new class of each message from its allowed devices and the original supports. Delete messages compatible with neither chip. For example, a message consistent with both chips becomes a chip-1-only message if just its first support contains the observation. The hidden device never changes. We track possible **message–device pairs**, so the decoder never has to guess a device ID.

Suppose the resulting triple is (a,b,c). A child template for (x,y,z) covers it precisely under the following slot assignment rule:

    c + max(a−x,0) + max(b−y,0) ≤ z.

Assign shared messages first to shared slots. Fill the chip-specific slots, then put the remaining pure messages into unused shared slots. This last step gives those messages additional hypothetical readouts. Being correct on the superset guarantees correctness on the actual possibilities. Empty slots may be discarded. Both writer and reader assign identities in the same fixed order. Silence or a separate tag never carries information.

Induct on d. A branch with at most one surviving message needs no more reads. Every other branch fits a checked template with one fewer read. The root has 32,769 messages, each possible on both devices. All 724 templates and 47,060 possible observation branches are checked using integers. The policy is a finite witness. No numerical optimizer is trusted by the checker.

The result assumes that every possible read is among the recorded indices of the actual device at that target. The original measurements are finite, quantized, and couple address to target. A single additional index could invalidate a branch. No hardware was reprogrammed. Query count alone says nothing about read latency, decoding work, update cost or energy.

[Search and explicit static layout](BUILD.md). A first address-sharing implementation reduces the upper bound from 1,178,420,166 positions to 112,645. There is still a severe cost for saving a single query probe.

[Simple construction for arbitrary lengths](RATE.md). With q adaptive probes and 2q−2 positions one can always carry half of 6^q messages. This gives the full known-device rate of log₂ 6 bits per probe asymptotically.

[Restricting the available settings](compact/README.md) reduces the initial 112,645-position layout to 8,178. A second solution gives 9,334. Both layouts can be built and checked independently.

[Global allocation and the cost of the fixed reader](README.md#allocate-globally-and-let-a-branch-rename-the-messages). The best checked global allocation uses 259 positions, six reads, and over 27 million bytes of explicit static tables. The allocator can permute labels independently at each node.

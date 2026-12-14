# Reducing the cost of the sixth read

The [six-read proof](../README.md) allows a different position for every observation prefix. The [first packing](../BUILD.md) folded that tree down to 112,645 positions. That still cost more mutable positions to answer one question than storing the entire underlying database in the noiseless binary example.

## Reduce the available targets

Use only 15 of the 60 write targets, window starts 0, 1, 16, 17, 19, 21, 22, 28, 31, 34, 37, 44, 46, 52 and 59. This subset was chosen after exploring the data and the weights used in the relaxed search. It is different from the 15 settings obtained by deleting dominated letters for fixed codes. No optimality claim is made for this selection. Exploratory searches with the subsets below failed to find a complete witness. This does not rule those subsets out.

- 0, 17, 19, 22, 28, 34, 37, 44, 46, 52, 59
- 0, 16, 17, 19, 21, 22, 28, 34, 37, 44, 46, 52, 59

The successful [restricted policy](policy.json.gz) has 234 templates instead of 724. The same allocation procedure now uses **8,178 positions**. It still serves all 32,769 answers with six adaptive reads. Restricting the search simplified one implementation. The full set of 60 naturally allows this same restricted solution.

    python3 -B check_small.py
    python3 -B check_small.py --rebuild

[Checker](check_small.py) · [Output](checked.txt) · [Layout](layout.json.gz). These checks use the Python standard library. The second command also reconstructs the addresses. To regenerate the policy using the optional [optimizer](../search.py) with the versions in [the search notes](../BUILD.md), use a fresh destination and run

    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 -B ../search.py /tmp/new-small.json.gz --limited
    python3 -B ../check.py /tmp/new-small.json.gz

A rerun found a [different policy](second.json.gz) with 243 templates and a [9,334-position layout](second-layout.json.gz). Both searches used the same target subset. The first exploratory run put a 1.5 s cap on each integer feasibility attempt. The published solver removes that cap. The first five differences in assignments are at depth three. Neither the solver nor the estimated budgets establish correctness. The checker verifies both supplied witnesses and both address lists. Each layout can be reconstructed from its own archived policy without a solver.

## Allocate globally and let a branch rename the messages

The smallest working reader found here reserves **259 target positions for the answer**. Every observation path visits at most six distinct positions. The [fixed seven-position alternative](../../../../path/compound/README.md) is far cheaper in storage and fixed logic. This is an existence result about query cost.

The initial packer allocates a separate region to any two subtrees sharing a message. The global allocator only requires that a given message never needs two *different* values at the same address. It tracks the actual possible devices per message and drops unreachable branches. At each node it tests the previously allocated addresses, skipping ancestors. It can reuse any address that agrees with all already assigned values there. An unassigned position in a message can take any target. The assignment is made before any reads. This is the basic first-fit procedure, mode 0.

A stronger allocator can permute the surviving messages among slots each time, since the template specifies how many messages of each kind are needed. For a candidate address, already written targets must be honored. Assign these messages first in each target group, consuming dedicated slots before any shared slots. Test whether all remaining demands fit the pooled residual slots. If the test passes, choose and fix the local permutation. A message still possible on both devices can only enter a shared slot. Each node therefore preserves the proof invariant.

| Mode | Additional choice | First policy, positions | Second policy, positions |
|---:|---|---:|---:|
| 0 | First compatible address, preserve labels | 476 | 477 |
| 1 | Prefer the most already assigned labels | 473 | 469 |
| 2 | First compatible address, permute candidates | 289 | 290 |
| 3 | Permute and prefer most assigned | 280 | 275 |
| 4 | Also give messages with more assigned positions slots with fewer continuations first | **259** | 287 |
| 5 | Include the number of pending branches in that priority | 261 | **273** |
| 6 | Weight pending branches by 2 to the power of remaining depth | 270 | 285 |

The address counts are upper bounds. Other costs move in different directions. In mode 4 on the first policy each snapshot actually constrains between 6 and 180 positions, with median 70. All other targets can be left alone. Setting unused positions uniformly to target zero, the upper median distance between consecutive answer encodings is 67, compared to 38 in mode 3. Adjacent integer labels were not optimized for updates.

## Independent machine check

[Template export](export.py) · [Global allocator](arrange.cpp) · [Independent reader](audit.cpp) · [Full logs](runs.txt)

    sh run.sh
    sh run.sh 4 0 1 2 3 5 6

The first command rebuilds mode 4 for both policies. The second runs the entire table. Use GCC with C++20, a little-endian host, and Python 3.11+. The runner uses a disposable directory. A separate program receives only the resulting binary reader, its writer table and the [two sets of measured indices](../../../../rram/). It derives its own possible observations without the Python channel library. For every one of the 32,769 messages on each device, traverse every possible response. Combine equal child requests after matching the readout, preserving multiplicities. A wrong label, invalid branch, read of an unspecified cell, repeated address or seventh request fails the test. The second implementation also executes a single path for each message and detects removal of an essential target and deliberate corruption of a reachable edge.

For the 259-position result this covers 18,625,721,841 readout sequences on device 1 and 12,335,522,216 on device 2, counting a sequence compatible with both devices once per device. It is an exhaustive calculation over finite supports, not that many physical experiments.

**The fixed cost is high.** One explicit representation of the reader uses 19,048,482 bytes. It has a 65-byte observation classification per template, an 8-byte head per actual node, and 4 bytes per branch destination. Fixed writing tables use another 8,487,171 bytes for 32,769 alternatives of 259 bytes each. A runtime image chooses just one alternative. Those table sizes exclude the 16-byte binary descriptor, executable code, the construction process, transients, and physical sensing and programming. No area or power measurement follows. The large derived tables can be generated from the smaller archived witnesses.

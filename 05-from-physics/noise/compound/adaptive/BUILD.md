# How the reader was found and folded into static addresses

## Search

The [optional solver](search.py) uses a numerical approximation to guide an integer search. It counts messages compatible with the first device only, the second only, or both. Its variable x is a vector of 180 nonnegative integers. Within each of the three message groups it states how many messages receive each target. Each possible output gives a new triple by multiplication with a fixed 0/1 matrix.

Start with a budget of one candidate at zero reads. At one read use the two heuristic inequalities a+b+c ≤ 6 and a+2c ≤ 10 found by exploring the tiny case. For each larger horizon through five, estimate its attainable region with 36 support directions (i, j, 1). The coefficients i,j range over 0, 1/4, 1/2, 3/4, 7/8 and 1. Maximize the corresponding weighted sum of candidates by **fractional** allocation of the 180 counts subject to each possible observation fitting the previous budgets.

Then work in the opposite direction. Start with the requested 32,769 common messages. Minimize the maximum fraction of any estimated child budget consumed, floor all allocations, and add missing messages one by one to the least loaded option. Use integer programming if the estimated loads are high or only two reads remain. At each depth keep only demands which cannot be covered by another demand under the slot rule. If this search fails, it proves nothing. Success gives an ordinary table checked by [integer verification](check.py).

Reproduce the search with SciPy 1.17.0, NumPy 2.3.5 and Python 3.11+:

    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 -B search.py /tmp/new.json.gz
    python3 -B check.py /tmp/new.json.gz

The output path must be new. A clean rerun in the original environment gave the identical compressed policy. Different solver versions can choose different optima. The existence proof does not depend on running any optimizer.

## Allocate addresses once

The [packer](pack.py) constructs a layout bottom up. Every run of messages assigned the same target and the same prior set of possible devices has the same response mask for any given index. Keep only the maximal masks under inclusion. Where possible, merge overlapping branches by taking the union of their masks and choosing any proven child template that fits the resulting demand. An observation can now select any branch whose mask contains all of its actual possibilities.

Position zero is the parent read. Every child gets a list mapping its local positions to distinct positive offsets. Two children can share offsets only if they have **no possible message in common**, even across different device assumptions. Several assignment orders are tried greedily. The writer can compute every applicable position from the message alone. The readout uses just the observed indices and the common tables. A recursive inverse of the slot assignment reconstructs the original message. This saves address space without removing a single required alternative for either device.

Run the complete first construction without an optimizer:

    sh run.sh

[Archived output](packed.txt). The large derived layout is regenerated in a temporary directory, with a SHA-256 digest of its uncompressed representation in the output. The [encoder and decoder](memory.py) independently verify every allocated position, sibling exclusion, target mask and slot assignment on the entire template graph. They then program six example messages and read each using both chips. The example traces illustrate execution. The all-outputs guarantee comes from the structural checks and induction.

The storage count includes one position per possible programmed target in a snapshot. The static templates, the address lists, decoding logic, transient ranks and output apparatus are separate. The Python harness represents a target by one byte and stores the layout explicitly. This first packing is an upper bound and a baseline for further reduction.

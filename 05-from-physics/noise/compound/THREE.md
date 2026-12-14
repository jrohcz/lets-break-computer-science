# Why exactly 131 messages fit three positions

The [explicit table](core.txt) proves that a three-coordinate code on the reduced 13-symbol core has at least 33 words. Here is a checkable upper bound that applies to all word choices. Together with [the reduction and binomial identity](README.md), this gives

    33 + 3·2·9 + 3·2²·3 + 2³ = 131.

Run the standalone proof checker from this directory. The standard library and the bundled input files suffice.

    python3 -B exact_three.py

[Checker](exact_three.py) · [Certificate](cover.json.gz) · [Checked output](exact_three.txt)

## Argument

1. Form the undirected graph on the 2,197 triples. Two words conflict when, for **some** ordered pair of chips, the two sets of read indices overlap at **every** coordinate. Valid codebooks are independent sets. Each word conflicts with itself.
2. As in the shorter checks, a vertex can be deleted if its closed neighborhood contains the closed neighborhood of another live vertex. Any independent set using the former can replace it with the latter. The procedure in [small.py](small.py) leaves 928 words. Add the coordinate permutations of all surviving words. The resulting 931 vertices still belong to the original graph and include the reduced graph, so the optimum has not changed. The graph is again invariant under permutation of positions.
3. A clique is a set of pairwise conflicting vertices. Give each clique a nonnegative integer weight. If every vertex of a set U is in cliques of total weight at least D, any independent subset of U has size at most (sum of clique weights) / D. This follows by adding the cover inequalities over the subset. Each clique contains at most one chosen word.
4. Suppose a code of size at least 34 exists. In a branch, consider one word i in the current graph. If i is in the code, at least 33 other members must lie outside its closed neighborhood. The attached weights cover all those **eligible** vertices with total weight below 33D, impossible. The entire orbit of i under coordinate permutations may be excluded by symmetry. Do this 32 times.
5. The final 760 vertices admit a fractional cover of cost at most **33.998728**, strictly below 34. This last cover is averaged over all six permutations. An independent set has integer size, so 33 is the maximum. All comparisons are exact.

## What is inside the certificate?

A gzip-compressed JSON object. The denominator D is 1,000,000. Each of the 1,042 clique masks is a hexadecimal integer, with bit i corresponding to word i in lexicographic order on the 931 vertices. Each proof step contains a vertex index and a list of (clique index, positive integer weight). Only the final step has vertex index −1. The checker recomputes the graph, verifies all masks and each of the 5,895 weights, and checks complete coverage and strict inequalities. To audit the raw data as text use `gzip -dc cover.json.gz`.

The discovery procedure generated candidate cliques by adding mutually conflicting words in shuffled and price-ranked orders, included their coordinate permutations, and solved fractional covering problems. Conditioning on the inclusion of particular words makes a stronger bound possible than a single fractional cover. The numerical weights were rounded up with slack before checking. The machine-independent artifact is a witness. Re-running the search or obtaining the same floating-point solutions is unnecessary for the proof.

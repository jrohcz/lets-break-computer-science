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

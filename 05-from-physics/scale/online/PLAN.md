# Do the saved accesses pay for learning, moving and putting back the data?

The [earlier address test](../README.md) knew the active set and excluded conversion. This time the service sees only the original numeric IDs. It must start **and finish** with all 2²⁷ records in their canonical 128 MiB array. Every command sets one property of one record and immediately returns the exact count satisfying all three properties. An initial count is supplied to all candidates. Any missed answer or stale record disqualifies a machine. Hotness is a hypothesis, never an input promise needed for correctness.

## Why this shape?

If 32,768 scattered IDs form a 15-dimensional affine subspace of the 27 input bits, 15 pivot bits uniquely identify the member. Two short XOR tables reconstruct its entire original address, including the other 12 bits. Equality to that reconstructed address tests membership without a tag for every element. An outlier still has an ordinary home in the full array. Prior [page controls](../pages/README.md) used prescribed layouts. Here the subject is whether a running machine can infer and use this structure while paying the full cost of leaving that layout again.

## Competitors chosen before timing

- **direct**. The previously successful one-byte transition table. No multiply or address permutation.
- **ahead**. Same with explicit software prefetch for an address 32 commands in the future. This comparison gives the batch implementation extra knowledge. It is not a strict online competitor.
- **tag16, tag18**. Direct-mapped software caches with 2¹⁶ and 2¹⁸ tagged 32-bit entries respectively. Multiplicative indexing, write back on eviction and at the end. Include resetting all entries and the final scan.
- **learn**. Only observed IDs. Process a 256-command sample at each 2¹⁷-command boundary in the current layout. After answering, try eight disjoint groups of 32 IDs in order. Fit a binary affine subspace to each group by row reduction. Accept the first rank-15 candidate covering at least 224 of 256 sample IDs. Retain the current placement if identical. Otherwise write back any previous group and gather the new group. Use direct access when no group qualifies or the group is already one contiguous aligned interval. Validate membership on every command. Write back at the end.
- **told**. Same transfer and lookup mechanism, supplied the true subspace if the source has one. Same 256-command delay at the same boundaries, with the description of the source of the last command in that sample. Pay for making runtime tables, moving records, handling outliers and restoring positions. Omit inference alone. This is diagnostic information, unavailable to learn.

## Test inputs

The address space has exactly **27 bits**, separate from the 3 command bits. Lengths 32,768, 524,288 and 2,097,152, corresponding to 1, 16 and 64 commands per member of a 32,768-element active group on average. Use the same ordered commands and unchanged IDs for all competitors.

| Stream | Address process |
|---|---|
| adjacent | One contiguous aligned 32 KiB subset |
| columns | 15 randomly chosen variable coordinates among the high 21 bits, all other bits constant |
| linear | One member per 4 KiB region, 12 low bits are nonconstant affine parities of 15 high bits |
| exceptions | Same group as linear, 2% of draws replaced by a uniform address from the full space |
| switch | Change to a second independent linear rule after 3/7 of the commands, without notifying the learner |
| random | 32,768 distinct uniform IDs held fixed without a planted affine rule |
| uniform | All 2²⁷ IDs available independently |

Use synthetic seeds 1061, 1063, 1069 and nine paired rounds per case, after one discarded warmup. Shuffle cases per seed and candidate order inside each round. Report every sample, per-seed medians, pooled inclusive quartiles and pair counts. Pin virtual CPU 2. Time with CLOCK_MONOTONIC_RAW. Include all detection, address calculations, readouts, lookup tables built at runtime, migration, cache initialization, evictions, writes of answers and restoration to the original layout. Exclude generation, common initial snapshot setup and restore before timing, scratch allocation, oracle and post-run checks. Verify every output and all 128 MiB after **every** run. A separate untimed accounting pass may count logical operations. This is throughput of an in-memory trace, with all commands already present for the processor. No elapsed time is converted to traffic or power.

## Predictions

Use paired **learn / comparator** elapsed-time ratios. A claim passes only if the median has the stated relation separately for all three seeds. Multiple seeds and rounds on one VM are not hardware replication. Report close calls.

1. On long columns and long linear, learn / direct < 0.75, evaluated separately.
2. On long linear, learn / ahead < 1 and learn / tag18 < 1, evaluated separately. An explicit lookahead or a conventional cache might erase the gain.
3. On short linear, learn / direct > 1. The transfer should cost more than it saves.
4. On long exceptions and long switch, learn / direct < 1, evaluated separately.
5. On long random, 0.85 ≤ learn / direct ≤ 1.15, and tag18 / direct < 1. On unstructured hot records a tag cache has an opportunity that the subspace model lacks.
6. On long uniform, 0.85 ≤ learn / direct ≤ 1.15. There is no planted reuse to learn.

The generator deliberately includes affine workloads and non-affine controls. Success on planted data is a conditional existence demonstration. Workload prevalence, actual hardware traffic, host translation and multi-tenant costs remain open.

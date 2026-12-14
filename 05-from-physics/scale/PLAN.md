# Change addresses and sizes, keep the observable contract

The earlier [17-candidate tournament](../machine/RESULTS.md) found a one-byte local transition machine fast for 32,768 records. Its whole record array fits in the reported 48 KiB L1 data cache. We now change size and locality while continuing to return the exact qualification count after every single-property assignment. This is a fresh study.

## Predictions before timing

1. On uniform requests at n=32,768 the one-byte table takes less time than a two-record byte table.
2. At n=134,217,728 with uniform requests the two-record byte table takes less time than the one-byte table. This is a risky prediction that footprint reduction outweighs extra indexing.
3. With the same logical stream restricted to 32,768 active records in that largest array, scattering their physical array indices makes the one-byte table at least 1.5 times as slow as keeping them adjacent. Both variants pay for the same integer multiplication and mask. Any difference includes caches, translation and other effects of address choice.

Use the median paired ratio within each of three independent input seeds. Call the prediction supported here only if all three seed medians are strictly on the predicted side of 1 (or at least 1.5 for prediction 3). Report disagreements. A single VM is not a hardware population. No model selection or generalization to joules.

## Design

- Five sizes in records, 2^15, 2^19, 2^23, 2^26, 2^27. Logical input values are independent three-bit symbols as in the original job. Repeated assignments allowed. Use 524,288 commands per stream, each with a query and a 32-bit output. Seeds 1021, 1031, 1033. Use a fresh generated initial state per size and seed. All layouts start with the same logical content.
- Four transition implementations. One record per byte and two per byte have their own constant tables. A dense 3-bit stream reads and writes a possibly unaligned pair of bytes. A fourth design uses 21 triples per 64-bit word. The latter two reuse the same single-record transition table. Include all-state validation, including unused zero bits. No scan candidate for this always-query test.
- Each size has uniform, adjacent and scattered traces. Uniform uses all indices. Adjacent and scattered see exactly the same commands and answers. The active set is the first 32,768 logical records. Map the index by multiplying with an odd number modulo the size. The multiplier is 1 except for scattering. Precompute starting images for each machine, and charge the runtime index map on every command. This isolates a running service and excludes converting the initial state, generator, allocation, reset copies, validation and warmups.
- Pin one Linux virtual CPU. Use one discarded warmup per candidate per case, then nine rounds per seed and size. Shuffle the 12 candidate and locality combinations inside each round. Restore the whole initial image by a sequential copy before each timed stream. Use CLOCK_MONOTONIC_RAW. No cache flush. Keep every measured sample. Verify every output and entire final memory image outside the timer against an independent oracle. A wrong answer disqualifies a machine.
- Report paired ratios, individual seed medians and all rounds. Count touched logical storage separately. Read and write instructions, cache or TLB misses, bus transfers, energy and controller behavior cannot be inferred from packed lengths or elapsed time alone.

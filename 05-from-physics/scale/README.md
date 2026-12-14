# The address change mattered more than a twofold reduction in bytes

**Measured on one virtual CPU.** The 32,768 active entries of the one-byte table were placed either together or scattered across a 128 MiB array. The same binary routine produced the same answers to the same requests. Median paired elapsed time was **7.417×** as large for the scattered arrangement. All three seed medians exceeded the specified 1.5× threshold. The test did not directly observe cache misses, translations, DRAM traffic or power.

The small uniform result also passed its prediction. The large uniform result **failed**. Packing two records into a byte roughly halved the mutable footprint, but the paired ratio against one record per byte was 1.028 [0.725, 1.226]. Just 13 out of 27 pairs were faster. The interval is the middle half of observed ratios. At 8,388,608 records the pair table looked better on this workload, an exploratory observation. The largest uniform case alone gives no basis to recommend a universal compaction policy.

[Predictions](PLAN.md) · [Frozen source hashes](before-test.sha256) · [Raw rows](runs.csv) · [Tables and per-seed ratios](RESULTS.md) · [Machine details](platform.txt)

## Two questions this test separates

1. **Physical location in an address space.** For the hot trace, replace logical index i by i times an odd 32-bit constant modulo the array length, a power of two. Identity uses the same machine routine with multiplier 1. The input state is permuted too. Multiplication and masking remain inside all timed loops. The compiler emitted a runtime multiply for every one. The one-byte array now touches 32,768 distinct aligned chunks of 64 bytes instead of 512 in the largest case. This is a count derived from addresses. Host placement of guest memory is unknown.
2. **Representation.** The pair layout has a bigger transition table (1,536 bytes versus 96). The dense layout reads a 16-bit span at a byte boundary to change one triple and reserves a guard byte. The word layout keeps 21 records together with one unused bit per 64-bit word. With a uniform distribution and a fixed number of requests, many accesses are to distinct chunks even after compaction. In the largest array the pair version touched 412,464 chunks versus 463,865 for byte, only about 11% fewer. Other factors include index arithmetic and the memory hierarchy.

## Verification

The [runner](scale.cpp) validates all 849,346,560 timed outputs and all final arrays, including unused zero bits. A logical oracle explicitly clears or sets a specified property. A separate encoder uses the inverse address permutation and packs the final reference bytes independently of each update kernel. Every combination starts from the same logical input for its size and seed. The [reader](report.py) rejects missing, duplicate or unpaired samples and checks trace hashes, sizes and bounds. Warmups and resetting are outside the timer. These are batch throughput measurements.

Use a little-endian Linux host with GCC, Python 3 and taskset. A complete run needs several GiB for independent images. CPU 2 was used here. Choose an available core with the CPU environment variable. Repeating the test writes fresh samples to a new file.

    sha256sum -c before-test.sha256
    sh run.sh check
    python3 -B report.py
    sh run.sh > fresh.csv
    python3 -B report.py fresh.csv

The separate smoke test uses 96 combinations across eight sizes and another seed. The measured candidate set, thresholds and seeds were fixed before measurement. Timing on another day or processor can differ substantially.

[Follow-up](pages/README.md) separates changing the number of aligned 64-byte chunks from changing the number of 4 KiB regions. Two variants share exactly the same set of regions.

[Online test](online/README.md) keeps the original addresses and charges the service for learning a rule, moving the records and putting them back. A long structured stream was 5.64 times faster. The corresponding short stream took 2.14 times as long.

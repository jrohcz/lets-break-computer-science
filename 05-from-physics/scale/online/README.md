# When the address can be inferred from earlier requests

The service maintains 134,217,728 one-byte records. A command gives an unmodified 27-bit record ID and sets one of three flags. The immediate reply is the exact number of records with all three flags. We required each run to **end with all records back at their original addresses**, including those temporarily moved. The initial count is supplied to every method.

**On one virtual CPU, a learned layout took 17.7% of the direct time on a long stream with a planted affine rule. On a short stream with the very same rule it took 214.3%.** The median paired speedup on the long case was 5.64×. Learning, rebuilding the lookup tables, gathering 32,768 scattered bytes, treating outliers, emitting results and returning all 32,768 bytes are inside the timer. Scratch allocation, preparing the common initial snapshot, generating commands and checking outputs are outside. We tested 3,402 batches and compared 3,009,871,872 replies and every byte of every final array to an independent bitwise implementation.

## What survived the test

The [plan and program](https://github.com/jrohcz/lets-break-computer-science/commit/010a405f654daed59b61fe60bc843504f251e4e1) were committed before the timed runs. Nine of ten comparisons passed the stated rule on each of three seeds. Values below one favor learning. Intervals describe the middle half of the 27 paired ratios. The long cases have 2,097,152 requests.

| Address process | Learn / direct | Interpretation |
|---|---:|---|
| Long, one ID per 4 KiB region, 12 low bits determined by parity | **0.177 [0.148, 0.203]** | All 27 pairs beat the 0.75 threshold |
| Same construction, only 32,768 requests | **2.143 [1.141, 3.842]** | Copying the group was a losing choice in 22 pairs |
| Long, 15 freely varying bit positions | 0.274 [0.164, 0.370] | Still learned the mapping |
| Long, 2% unexpected uniform requests | 0.411 [0.318, 0.689] | All exceptions handled, 25 of 27 faster |
| Long, unannounced replacement of the rule | 0.218 [0.178, 0.326] | Two migrations, 26 of 27 faster |
| Long, random fixed set of 32,768 IDs | 0.913 [0.743, 1.520] | **Failed** the per-seed ±15% prediction. One seed gave 1.301 |
| Long, uniform across 128 MiB | 0.998 [0.788, 1.330] | Per-seed condition passed, only eight pairs within ±15% |

The long parity case also beat explicit software prefetch with a 32-command lookahead (0.212) and the larger 1 MiB tagged software cache (0.351), each in 27 of 27 pairs. The latter cache did well on **unstructured** reuse with a ratio of 0.451 to direct. No learner migration occurred there. For already adjacent records the learner stayed with the original array. Supplied correct maps and inferred maps gave the same migration and hit counts on all the scattered structured cases. Individual timings varied substantially.

[Order check](audit.txt), added after the plan. Splitting rounds by which method ran first gives 0.178 and 0.174 on the long parity stream. For the unstructured hot set they are 0.907 and 1.301. That second difference is a warning against attributing small timing differences to a mechanism. Timings are elapsed batch times in one guest with 4 KiB pages. No independent hardware replication, physical transaction counter or energy sensor was available. Reuse was deliberately planted. These observations cannot establish how common such structure is.

## How can the learner be wrong without corrupting data?

Each group is described by 15 selected bit positions and an inverse map to 27-bit addresses. The description is much smaller than a general dictionary for 32,768 arbitrary addresses. See the [information bound](ADDRESS.md) and [integer checks](identity.txt). At every lookup, compute the slot from the selected bits and reconstruct its owner. Only an **exact** match authorizes access to that slot. A different ID with the very same selected bits still goes to its regular location. A poor prediction can waste work, including copying the wrong group, without silently aliasing two records.

The invariant is that a member's authoritative byte lives in the compact region and every non-member's byte stays in the original array. Each step reads and writes exactly that byte, with the usual transition table. At a change of map the entire old group is returned before the next group is gathered. This covers overlapping groups too. At the end the canonical array is again authoritative for every ID. There is one writer, no external observer of the array during the batch, and no crash recovery in this test.

## Reproduce

[Input and predictions](PLAN.md) · [Frozen source digests](before-test.sha256) · [All measured times](runs.csv.gz) · [Complete results](RESULTS.md) · [Completion log](validation.txt) · [Order check](audit.txt) · [Smoke test](check.txt)

    python3 -B report.py
    python3 -B audit.py
    sha256sum -c before-test.sha256
    sh run.sh check
    sh run.sh > fresh.csv 2> fresh.log
    python3 -B report.py fresh.csv
    python3 -B audit.py fresh.csv fresh.log

The first two commands use the bundled data with Python 3 and the standard library. The others require Linux x86-64, BMI2, GCC with C++20, a 4 KiB guest page size, accessible process mapping information, and about 0.5 GiB of available RAM. Set CPU to an allowed core if virtual CPU 2 is unavailable. The [platform](../platform.txt) is shared with the earlier experiments. Random sequences can depend on the C++ standard library implementation. Some checks in the independent audit are observations specific to these seeds, including complete coverage of the planted sets in the long runs.

[Lookup implementation](service.hpp) · [Generators and separate bitwise oracle](stream.hpp) · [Harness](experiment.cpp) · [Analysis](report.py) · [Independent check](audit.py)

## Context

Adapting layouts and clustering frequently accessed records have long histories. See [Online Phase-Adaptive Data Layout Selection](http://hirzels.com/martin/papers/ecoop08-layout-auditing.pdf) and [OBASE](https://www.usenix.org/system/files/osdi26-banakar.pdf). This experiment restricts IDs to an especially simple family when possible. It does not evaluate either prior system, arbitrary objects with pointers, or the costs of coordinating concurrent writers.

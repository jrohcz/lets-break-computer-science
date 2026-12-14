# Hold the page set fixed while changing the byte addresses

The [earlier result](../README.md) changed two things together. This time layouts **B and C touch exactly the same 512 virtual 4 KiB regions** in one allocation. B puts 64 records together in each region and C distributes them over its 64 different chunks. The C/B paired time ratio was **2.603** [1.691, 3.790], exceeding 1.2 in 60 of 63 pairs.

Both C and D address 32,768 different chunks. Moving to a different region for each chunk gave **4.025** [2.788, 5.973] for D/C. The increase from just 8 regions to 512 while holding the number of addressed chunks at 512 failed the stated threshold. B/A was **1.169** [0.811, 1.559]. These results came from a single guest CPU. Ratios compare distinct address sequences. They do not measure TLB cost, physical contiguity, cache misses, bus traffic or energy separately.

[Plan](PLAN.md) · [Frozen source hashes](before-test.sha256) · [Report](RESULTS.md) · [Raw samples](runs.csv)

Each pattern maps the lowest 15 bits of the same command with the same `PDEP` instruction and a different runtime mask. A page-dependent XOR shifts the offsets within each region, preserving chunk counts. A different construction checks all 32,768 addresses and their uniqueness, and checks equality of the B and C region sets. Every timed trace hits all 32,768 logical records, every answer is checked, and every active byte is compared to the logical oracle after each batch. The inactive part is unused. It can contain values left over from other mappings.

The single 128 MiB array is aligned to a page. Guest Linux reports a 4 KiB mapping with no anonymous huge pages both [before and after](mapping.txt). The reader uses all elapsed times, with the same pinned CPU and [toolchain](../platform.txt) as the preceding test. Frequency variation and host scheduling can affect the measurements. The arithmetic and active-only reset are different here, so absolute times should be compared **within this experiment**.

Requires Linux with 4 KiB pages, readable /proc/self/smaps and a BMI2 x86 processor. The shell script reuses the archived definitions in [scale.cpp](../scale.cpp) up to its main function.

    sha256sum -c before-test.sha256
    sh run.sh check
    python3 -B report.py
    sh run.sh > fresh.csv
    python3 -B report.py fresh.csv

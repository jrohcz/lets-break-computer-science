# The counter can recommend the opposite direction

**Reanalysis of measured hardware, separate from our VM.** Alt et al. instrumented the supply rails of memory modules and recorded CPU-reported memory energy during the same experiments. They already documented systematic discrepancies. We ask how often those discrepancies would change an actual decision.

## One revealing pair

Two STREAM Copy runs in the archive's Ice Lake `ddr4-32gb-3200-socket1` configuration, with a 32 GB DDR4 module on each socket. Sum both memory domains, as specified by the configuration. Work is assigned to socket 1.

| Quantity | 1 thread | 32 threads |
|---|---:|---:|
| External module power in the primary window | 5.978 W | 7.590 W |
| RAPL memory power in the same window | 12.074 W | 10.316 W |
| Approximate recorded full duration | 29.461 s | 17.033 s |
| Module energy over the full recording convention | 175.453 J | 128.624 J |
| RAPL memory energy, whole trace | 354.574 J | 175.496 J |

The external power goes **up 27%** and the counter goes **down 15%**. The full trace is shorter with 32 threads. Both instruments rank that trace lower in energy. A watt is a rate. Doubling a rate for a quarter of the time would halve the energy.

For steady throughput Q and mean power P, energy per completed item is P/Q. For the two primary windows above, the 32-thread option would need a throughput ratio above **1.270** to use less energy per item according to the probes. The counter alone would put the threshold at **0.854**. [Every pair](ratios.csv) gives both thresholds for the same B/A comparison and two alternative trims. The primary windows do not give completed work counts, so we do not infer per-item joules from them. The archive's separate Copy source has a fixed loop count, but the recording includes other work and offers no synchronized kernel iteration counts. The full-run numbers describe the recorded invocations.

## What generalized

- [Fixed comparison rules](PLAN.md) · [Results](RESULTS.md). Across **138** within-configuration thread-count pairs there were 11 power reversals, 10 stable to window trims and **7** meeting the 5% separation test. All seven come from the **same configuration** above, with shared runs. The effect lies mainly on socket 1. Its probe went from 4.141 W to 5.717 W while its counter went from 8.211 W to 6.440 W. This is a discrepancy between instruments. The data do not establish its cause.
- Only eight workload names match exactly between DRAM and PMM allocation in the mixed-memory setups. Four rankings reverse, only one survives the trim tests and none clears the 5% rule. A 32-thread workload is not paired with its differently named 4-thread counterpart.
- **Exploratory whole-run check.** Across the 138 thread-count pairs, 13 whole-recording energy rankings reversed. None differed by at least 5% on both instruments. Nine of ten configurations agree on the lowest observed energy choice. The average-power result cannot be generalized to energy per job.
- **Calibration.** Fit a separate line per configuration from idle and the smallest and largest available Copy thread counts. On 157 other workloads the median absolute percentage discrepancy falls from 24.85% to 2.22%. Subtracting the idle discrepancy alone gives 10.71%. The fitted line still misses by **32.47%** on a busy-wait trace. Calibration here uses module measurements on the actual configuration. It does not validate applying a universal correction on another host.

## Independent checks and limitations

[Trace integrals](traces.csv) · [Fitted predictions](predictions.csv) · [Diagnostics](reduction.txt) · [Audit](audit.txt)

- 3,442,752 eight-channel scans and 765,928 selected RAM-counter intervals across 187 trace pairs. There is one recording per configuration and workload, with no independent repeats under identical conditions. The 19 additional voltage traces in `icelake/ddr4-32gb-3200-both` have no paired counter file. Nine combined STREAM logs carry an OpenMP warning about an invalid thread count. They enter neither the thread nor allocation comparison. Excluding them from calibration testing changes the affine median discrepancy to 2.14%.
- Reference power is the sum of mapped rail voltages multiplied by the inferred currents. Use the supplied voltage gains, current-amplifier gains, resistances and configuration socket list, defaulting to socket 0 if unspecified. Where recorded, hardware and assignment are taken from the artifact's own descriptions. The directory suffix describes placement, and can differ from the set of measured sockets.
- Align at nominal recording start. Use complete 200 ms blocks inside the common support, then trim 0, 1 or 2 seconds at each end. The primary trim is 1 s. Each 1 kHz scan covers a 1 ms bin. Counter intervals contribute fractional recorded joules at the ends. Interior timestamp differences agree with the reported interval lengths to the microsecond. The independent audit re-derives the unexpected configuration's rail power with explicit channel pairs. It uses duration-weighted printed counter **watts** on complete intervals, agreeing to within 0.005 W. Both analyses share the same raw measurements.
- For the authors’ whole-run comparison, sum the counter increments and use a 1 ms trapezoidal integral through the last selected counter timestamp truncated to milliseconds or the available reference length. In trace 688635e0 the reference has 10,068 samples for a counter trace ending at 10.071063 s. The primary tests use only common complete blocks.
- Checking the original PDF's Table 3 gives **45 of 57** numerical matches to the printed tenth of a percentage point using the archived names. The other 12 match exactly if the `addpd` and `mulpd` row labels are exchanged for comparison. The source of that discrepancy is unresolved. The data here retain their original labels. Neither row enters the Copy comparisons.
- Reference instrumentation also has error. The paper's §4.5 discusses shunt tolerance, gain, bias current, conversion error and particularly uncertain low currents. The 5% rule is a descriptive screen, not an instrument error bound, a confidence interval or a significance test. The data measure specific module power rails and RAPL domains. They exclude the rest of the system, and do not provide electrical measurements of any other experiment in this repository.

## Reproduce

Python 3.11+ suffices for the main reduction. The optional raw socket audit also uses NumPy. Run from this directory. The compact checked-in files support the first two commands offline.

    python3 -B compare.py
    python3 -B audit.py

For the full reduction obtain [the 289,312,524-byte ZIP](https://zenodo.org/api/records/10783503/files/icpe-2024-rapl-validation-main.zip/content) from Zenodo. The reducer reads data files inside the ZIP and never executes its code.

    python3 -B reduce.py /path/to/data.zip > fresh.csv
    cmp traces.csv fresh.csv
    python3 -B audit.py /path/to/data.zip

[Reduction](reduce.py) · [Ranking and calibration](compare.py) · [Separate checks](audit.py). Rounding at the ninth decimal place can depend on the Python build. Original archive SHA-256 `1bc329d4459b0b0464ffc22aeaeaee7b0e9aee7c7f36ff36fb906eaefdac41d5`.

## Attribution

Lukas Alt, Anara Kozhokanova, Thomas Ilsche, Christian Terboven and Matthias S. Mueller, 2024. [An Experimental Setup to Evaluate RAPL Energy Counters for Heterogeneous Memory](https://doi.org/10.1145/3629526.3645052). [Conference PDF](https://research.spec.org/icpe_proceedings/2024/proceedings/p71.pdf) · [Data and software artifacts, version 10783503](https://doi.org/10.5281/zenodo.10783503). The Zenodo record lists [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The CSV summaries, integer windowing, modeling, comparisons and audit here are our transformations. No upstream software, notebooks, macros or raw voltage files are redistributed. These are our interpretations and do not imply endorsement.

# Size and address permutation

All 1,620 timed streams passed every answer and final image check. The [plan](PLAN.md) fixes the three tests. Each ratio below pairs times by seed, size and round. The three seed columns are medians of nine pairs. The quartiles and threshold counts pool all 27 pairs.

| Prediction, ratio | 1021 | 1031 | 1033 | Pooled median [Q1, Q3] | Pairs meeting test | All seed medians meet test |
|---|---:|---:|---:|---:|---:|---|
| Small uniform, byte / pair < 1 | 0.610 | 0.764 | 0.692 | 0.750 [0.504, 0.979] | 20/27 | yes |
| Large uniform, pair / byte < 1 | 0.999 | 1.035 | 1.028 | 1.028 [0.725, 1.226] | 13/27 | no |
| Large hot, scattered / adjacent byte ≥ 1.5 | 10.099 | 6.708 | 5.560 | 7.417 [5.245, 10.728] | 27/27 | yes |

## Median elapsed nanoseconds per assignment including its answer

The batch time is divided by 524,288. This is a throughput measure. Quartiles use linear interpolation at inclusive percentiles. Different medians in the two tables result from pairing before division above.

| Records | Pattern | Byte | Pair | Dense | Word |
|---:|---|---:|---:|---:|---:|
| 32,768 | uniform | 1.773 | 2.222 | 3.705 | 5.516 |
| 32,768 | adjacent | 2.196 | 3.010 | 3.477 | 5.317 |
| 32,768 | scattered | 1.914 | 2.404 | 3.752 | 4.841 |
| 524,288 | uniform | 2.799 | 3.177 | 4.043 | 6.140 |
| 524,288 | adjacent | 3.015 | 2.489 | 3.782 | 7.226 |
| 524,288 | scattered | 2.876 | 3.036 | 4.342 | 6.165 |
| 8,388,608 | uniform | 15.413 | 9.893 | 11.016 | 16.919 |
| 8,388,608 | adjacent | 2.312 | 3.316 | 4.176 | 6.796 |
| 8,388,608 | scattered | 10.020 | 8.885 | 7.124 | 12.315 |
| 67,108,864 | uniform | 31.665 | 34.920 | 38.115 | 45.586 |
| 67,108,864 | adjacent | 2.686 | 3.560 | 4.148 | 6.192 |
| 67,108,864 | scattered | 16.742 | 20.109 | 20.312 | 16.890 |
| 134,217,728 | uniform | 44.235 | 43.990 | 43.990 | 60.443 |
| 134,217,728 | adjacent | 3.210 | 4.529 | 4.821 | 8.414 |
| 134,217,728 | scattered | 22.587 | 21.541 | 17.660 | 28.406 |

## Distinct aligned 64-byte chunks addressed in the record array

Median across three seeds by counting the offsets of the logical loads and stores. These counts exclude the output stream, input stream, counter, lookup tables, other program activity and any reset copy. One chunk can have many requests. This is a description of the address sequence. No cache miss or bus traffic was measured.

| Records | Pattern | Byte | Pair | Dense | Word |
|---:|---|---:|---:|---:|---:|
| 32,768 | uniform | 512 | 256 | 193 | 196 |
| 32,768 | adjacent | 512 | 256 | 193 | 196 |
| 32,768 | scattered | 512 | 256 | 193 | 196 |
| 524,288 | uniform | 8,192 | 4,096 | 3,073 | 3,121 |
| 524,288 | adjacent | 512 | 256 | 193 | 196 |
| 524,288 | scattered | 7,144 | 4,096 | 3,072 | 3,121 |
| 8,388,608 | uniform | 128,656 | 65,512 | 49,151 | 49,933 |
| 8,388,608 | adjacent | 512 | 256 | 193 | 196 |
| 8,388,608 | scattered | 32,768 | 26,847 | 20,787 | 21,039 |
| 67,108,864 | uniform | 412,599 | 331,410 | 291,746 | 292,028 |
| 67,108,864 | adjacent | 512 | 256 | 193 | 196 |
| 67,108,864 | scattered | 32,768 | 32,768 | 33,280 | 32,768 |
| 134,217,728 | uniform | 463,865 | 412,464 | 386,809 | 384,655 |
| 134,217,728 | adjacent | 512 | 256 | 193 | 196 |
| 134,217,728 | scattered | 32,768 | 32,768 | 33,280 | 32,768 |

At the smallest size the active region is the entire array, so uniform and adjacent are duplicate inputs, separately timed. At other sizes only adjacent and scattered share the hot trace. The per-row stream hash and final total agree for each shared trace. All [raw timings](runs.csv) include slow rounds. Repetitions on this VM share the machine and the synthetic workload family.

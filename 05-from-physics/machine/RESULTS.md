# Held-out timings

Every sampled response and final state passed. No warmup or failed batches appear as measured rounds. For each regime the three seeds have 11 paired rounds each. A value below 1 means the frozen choice took less time than the reference. Each entry gives median [first quartile, third quartile] followed by the number of faster rounds.

| Regime | Frozen | vs bits-scan | vs bits-count | vs byte-count | Best on test, hindsight only |
|---|---|---:|---:|---:|---|
| frequent | byte-table | 0.006 [0.004, 0.010] · 33/33 | 0.360 [0.166, 0.538] · 26/33 | 0.676 [0.342, 0.747] · 27/33 | byte-table |
| cluster | byte-table | 0.254 [0.126, 0.400] · 30/33 | 0.249 [0.073, 0.363] · 28/33 | 0.647 [0.491, 2.347] · 23/33 | byte-table |
| sparse | byte-table | 0.637 [0.539, 1.008] · 24/33 | 0.314 [0.184, 0.833] · 25/33 | 0.688 [0.555, 2.127] · 23/33 | byte-table |
| end | byte-table | 0.628 [0.497, 0.704] · 29/33 | 0.308 [0.092, 0.314] · 31/33 | 0.632 [0.520, 0.644] · 30/33 | byte-table |
| shift | byte-table | 0.014 [0.010, 0.022] · 33/33 | 0.345 [0.120, 0.447] · 29/33 | 0.599 [0.318, 0.785] · 27/33 | byte-table |

## Charge setup too

| Regime | Frozen vs bits-count | Global vs bits-count | Best on test with setup, hindsight only |
|---|---:|---:|---|
| frequent | 0.249 [0.051, 0.883] · 25/33 | 0.249 [0.051, 0.883] · 25/33 | byte-table |
| cluster | 0.175 [0.057, 0.256] · 29/33 | 0.175 [0.057, 0.256] · 29/33 | byte-table |
| sparse | 0.233 [0.155, 0.584] · 25/33 | 0.233 [0.155, 0.584] · 25/33 | byte-table |
| end | 0.208 [0.060, 0.226] · 32/33 | 0.208 [0.060, 0.226] · 32/33 | byte-scan |
| shift | 0.206 [0.113, 0.317] · 30/33 | 0.206 [0.113, 0.317] · 30/33 | byte-table |

## Logical transitions vs time

Compare Gray and binary counters on each underlying layout. Values above 1 mean extra time for Gray. The two-flip guarantee concerns stored bits, irrespective of how a CPU happens to perform the write.

| Regime | bits-gray / bits-count | byte-gray / byte-count |
|---|---:|---:|
| frequent | 2.110 [0.758, 6.785] · 9/33 | 2.725 [1.528, 10.047] · 8/33 |
| cluster | 1.122 [0.392, 1.985] · 15/33 | 2.908 [2.073, 10.774] · 3/33 |
| sparse | 1.381 [1.105, 2.199] · 8/33 | 2.920 [2.505, 9.446] · 3/33 |
| end | 1.446 [0.446, 3.211] · 11/33 | 2.777 [2.393, 5.528] · 4/33 |
| shift | 1.951 [1.057, 3.603] · 7/33 | 2.862 [1.481, 7.264] · 5/33 |

## All candidates

Table values are median batch nanoseconds divided by 65,536 writes, including the queries specified by the regime. State includes C++ object padding, excludes instructions, stack scratch, fixed lookup data and common inputs and outputs. A 96-byte constant table is used for byte-table.

| Candidate | Mutable object (B) | frequent | cluster | sparse | end | shift |
|---|---:|---:|---:|---:|---:|---:|
| bits-count | 12296 | 3.70 | 5.81 | 3.34 | 3.10 | 4.33 |
| bits-gray | 12296 | 13.03 | 5.04 | 5.46 | 4.83 | 10.76 |
| bits-scan | 12288 | 222.09 | 5.52 | 1.68 | 1.46 | 100.37 |
| byte-count | 32770 | 1.98 | 1.48 | 1.48 | 1.45 | 2.02 |
| byte-gray | 32770 | 12.26 | 4.36 | 6.06 | 4.27 | 6.85 |
| byte-scan | 32768 | 12510.81 | 369.77 | 5.57 | 1.05 | 4882.76 |
| byte-table | 32770 | 1.26 | 1.00 | 0.99 | 0.92 | 1.18 |
| defer-1024 | 12368 | 46.13 | 2.87 | 2.12 | 1.84 | 16.39 |
| defer-128 | 12840 | 56.46 | 3.09 | 2.58 | 2.19 | 20.52 |
| defer-16384 | 12304 | 150.26 | 3.85 | 1.84 | 1.66 | 57.08 |
| defer-2048 | 12336 | 48.11 | 2.39 | 1.98 | 1.64 | 24.07 |
| defer-256 | 12568 | 48.31 | 5.99 | 2.63 | 2.32 | 13.11 |
| defer-32768 | 12304 | 257.28 | 7.86 | 1.78 | 1.64 | 85.12 |
| defer-4096 | 12320 | 47.69 | 2.55 | 2.02 | 1.75 | 25.13 |
| defer-512 | 12432 | 24.93 | 2.64 | 2.54 | 2.38 | 11.44 |
| defer-64 | 13384 | 65.17 | 3.23 | 2.97 | 2.15 | 25.71 |
| defer-8192 | 12312 | 102.23 | 2.99 | 1.87 | 1.81 | 39.43 |

Hindsight uses a geometric mean across seeds of median ratios to bits-count, as did selection. The two rankings can differ from comparing unpaired medians. Repeated rounds on one VM are not independent replications across processors.

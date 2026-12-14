# Chunk and region comparisons

All 252 batches checked. Medians of paired elapsed-time ratios. Inclusive Q1 and Q3 from all 63 pairs. The last column requires each of the three seed medians to exceed 1.2.

| Ratio | 1039 | 1049 | 1051 | Pooled median [Q1, Q3] | > 1.2 | Prediction |
|---|---:|---:|---:|---:|---:|---|
| B/A | 1.380 | 0.905 | 1.252 | 1.169 [0.811, 1.559] | 31/63 | failed |
| C/B | 1.857 | 3.448 | 2.509 | 2.603 [1.691, 3.790] | 60/63 | met |
| D/C | 4.036 | 4.136 | 3.687 | 4.025 [2.788, 5.973] | 62/63 | met |

Median batch time per command, including an output for every command.

| Layout | 64-byte chunks | 4 KiB regions | ns/command |
|---|---:|---:|---:|
| A | 512 | 8 | 3.849 |
| B | 512 | 512 | 4.321 |
| C | 32,768 | 512 | 12.086 |
| D | 32,768 | 32,768 | 47.274 |

[Rows](runs.csv) · [Mapping checks](mapping.txt) · [Prediction contract](PLAN.md)

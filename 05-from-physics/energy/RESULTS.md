# Comparing the two instruments

187 paired traces. Each row comes from one configuration and workload. Power ratios are B/A. A reversal means opposite rankings of average power. Stable requires each sign to survive trims of zero, one and two seconds. Strong also requires at least a 5% difference in each direction in the primary window.

| Alternatives | All | Reversed | Stable | Strong |
|---|---:|---:|---:|---:|
| threads | 138 | 11 | 10 | 7 |
| allocation | 8 | 4 | 1 | 0 |

## Calibration on three distinct workloads per configuration

All remaining workloads are scored once. The second group omits the nine combined STREAM runs carrying OpenMP warnings, without changing any fit. Percentages use the respective external measurement as denominator.

| Method | Test cases | Median absolute W | Maximum absolute W | Median absolute % | Maximum absolute % |
|---|---:|---:|---:|---:|---:|
| direct | 157 | 1.848 | 5.973 | 24.85 | 148.44 |
| offset | 157 | 0.522 | 3.208 | 10.71 | 41.92 |
| affine | 157 | 0.112 | 2.114 | 2.22 | 32.47 |
| constant | 157 | 1.552 | 7.202 | 25.12 | 145.93 |
| direct | 148 | 1.853 | 5.973 | 24.75 | 148.44 |
| offset | 148 | 0.468 | 3.208 | 10.40 | 41.92 |
| affine | 148 | 0.110 | 2.114 | 2.14 | 32.47 |
| constant | 148 | 1.624 | 7.202 | 25.69 | 145.93 |

## Direct counter discrepancy by configuration

All workloads included. Positive values mean higher power at the counter. Configurations can cover different sockets or modules.

| Configuration | N | Median signed % | Range of signed % |
|---|---:|---:|---:|
| ddr4-2x16gb-2400-both | 19 | -2.71 | -9.92 to +30.37 |
| ddr4-2x16gb-2400-socket0 | 19 | -6.99 | -10.18 to +31.78 |
| ddr4-2x16gb-2400-socket1 | 19 | -4.94 | -9.99 to +29.12 |
| ddr4-16gb-2400 | 19 | +37.04 | +24.59 to +121.63 |
| ddr4-2x32gb-3200 | 19 | +13.25 | +7.80 to +57.74 |
| ddr4-32gb-3200-socket0 | 19 | +71.91 | +60.44 to +151.21 |
| ddr4-32gb-3200-socket1 | 19 | +77.00 | +34.18 to +157.24 |
| ddr4-32gb-3200 | 19 | +31.97 | +21.47 to +120.77 |
| dram | 19 | +25.56 | +23.14 to +50.09 |
| optane | 16 | +17.81 | +15.91 to +48.18 |

[Trace integrals](traces.csv) · [Paired ratios](ratios.csv) · [Calibration and test rows](predictions.csv)

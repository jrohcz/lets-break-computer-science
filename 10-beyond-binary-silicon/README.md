# 10. Beyond Binary Silicon: Physical Noise Computing & Dual-Crystal Kill-Tests

**Can you compute faster with real physical silicon noise than with deterministic software PRNGs, and can analog pulse-interval timing encoding beat classical binary framing between autonomous crystals?**

We tested both claims directly in bare-metal firmware on two physical microcontrollers sitting side-by-side on the bench, with **zero OS, zero SDK, zero flash writes (100% RAM-only ROM boot), and zero eFuse operations**:

1. **Board A (`ESP32-C3`):** RV32IMC RISC-V core, physical 40 MHz crystal locked to 160 MHz PLL, native USB-Serial-JTAG (`0x60043000`), hardware TRNG (`0x600260B0`), internal SAR ADC2 (`0x60040030`), machine cycle counter CSR `0x7E2` (`mpccr`), and 40 MHz XTAL `TIMG0`.
2. **Board B (`ESP8266EX`):** Xtensa LX106 core, physical 26 MHz crystal locked to 80 MHz PLL, CH340 115,200-baud UART, cycle counter `ccount`.

Every non-binary hypothesis that lost to classical binary computation on real silicon is flagged below as **`PRUNED / NEGATIVE RESULT`** with exact measured numbers.

---

## Executive Verdict Table

| Hypothesis Tested on Live Silicon | Verdict | Hard Physical Evidence |
|---|---|---|
| **H1a: Use raw un-whitened silicon thermal noise (`SAR ADC2` LSBs) directly as a p-bit Ising resource** | **`PRUNED / NEGATIVE RESULT`** | Raw SAR ADC2 thermal noise (`std = 0.567 LSB`, `p1 = 0.288`, lag-32 `r = +0.755`) breaks Glauber detailed balance: ground-state hit rate collapses to **4.7%-14.1%** (vs **70.3%** for software `xorshift32`), and time-to-solution (`TTS99`) is **14.7x-186.8x worse** (`213.4 ms - 2,705.3 ms` vs `14.48 ms`). |
| **H1b: Use paced hardware TRNG (`0x600260B0`, SAR ON) inside a digital MCU p-bit Ising solver to beat software PRNG** | **`PRUNED / NEGATIVE RESULT`** | Respecting even a single 25 us SAR conversion cycle (`4,000` CPU cycles/word) costs **8.08x more cycles/trial** (`4,679,355` vs `579,186` cycles) and **6.06x worse `TTS99`** (`87.74 ms` vs `14.48 ms`), while burning extra analog SAR ADC power for statistically indistinguishable hit rate (**79.7%** vs **70.3%**, `n=64`, binomial SE ~5.4%). |
| **H1c: Naive 1st-order statistics (`H_bit`, `H_byte`, `chi2`, lag autocorrelation) can verify physical hardware TRNG entropy** | **`PRUNED / NEGATIVE RESULT`** | With SAR ADC and `DIG_CLK8M_EN` OFF, `0x600260B0` passes every 1st-order test (`H_bit = 1.000000`, `H_byte = 7.9975`, `chi2_b = 224.2`, `p = 0.919`, `16,384/16,384` unique words) while actually being **trapped inside a 29-dimensional GF(2) subspace** where 3 exact parity equations hold on **16,384/16,384 words (100.00%)**. |
| **H2: Analog pulse-interval / timing encoding beats classical binary framing across real asynchronous silicon links** | **`PRUNED / NEGATIVE RESULT`** | Loses by **1,550x-58,396x** on ESP32-C3 USB-JTAG (best 0%-SER timing goodput **3,077.9 bps** vs **5,805,124 bps** binary) and **99x-883x** on ESP8266EX CH340 UART (first 0%-SER timing goodput **216.5 bps** at `step = 2000 us` vs **87,750.7 bps** binary; catastrophic **82.8%-87.5% SER** below `250 us`). Scaling alphabet size `M = 16 -> 64 -> 128` strictly *worsens* goodput (`1,548 -> 466 -> 257.5 bps`) because `O(2^k)` duration beats `O(k)` bits. |
| **S1: Hybrid 1-shot physical TRNG seeding + register PRNG expansion + GF(2) subspace audit** | **SURVIVED** | Adds true physical non-determinism across runs for only **+0.7% cycle overhead** (`583,167` vs `579,186` cycles/trial, **75.0%** ground-state hit rate), while global GF(2) rank immediately separates entropy-starved (`rank = 29/32`) from physically active (`rank = 32/32`) TRNG silicon. |
| **S2: Real autonomous dual-crystal phase slip & 50 ns on-chip timing stability** | **SURVIVED** | Two real quartz crystals on the same desk drift apart at **`-8.666 ppm`** (`8.666 us/s = 0.520 ms/min`), proving global-clock assumptions fail physically over seconds. Meanwhile ESP32-C3 on-chip `mpccr` vs `TIMG0` holds **`50.0 ns` max jitter** (1,100x cleaner than USB/UART bridges), bounding where timing-domain computing can actually live: inside dedicated direct-wire / on-chip physics, not across packetized serial bridges. |

---

## Experiment 1: Real Silicon Noise as a Computational Resource (`ESP32-C3`)

### 1A. Physical Hardware TRNG (`0x600260B0`) & Raw SAR ADC2 (`0x60040030`)

We loaded `build/c3_lab.bin` (10.5 KB total) into ESP32-C3 SRAM1 (`0x40380000`) at 160 MHz PLL and captured **16,384 raw 32-bit words (65,536 bytes = 524,288 bits)** directly into an on-chip 64 KB SRAM buffer before streaming to the host. Buffering in SRAM eliminates USB FIFO stalls during acquisition so burst reads execute at true APB bus speed.

We toggled physical entropy sources using the exact Espressif `bootloader_random_esp32c3` register sequence (`RTC_CNTL_SENSOR_CTRL_REG`, `RTC_CNTL_ANA_CONF_REG`, ROM `rom_i2c_writeReg_Mask(0x69, 0, 7, ...)` bridging SAR ADC2 internal Vref, `APB_SARADC` timer @ 50 kHz = 20 us/conversion, and `RTC_CNTL_CLK_CONF_REG` `DIG_CLK8M_EN` / `CK8M_FORCE_PD`).

| Regime | Cyc/Word | Rate (Mbps) | `H_bit` | `H_byte` | `H_min` | `chi2_byte` (`p`) | `r_bit(1)` | `r_bit(32)` | Block GF(2) Rank | Global GF(2) Rank | Unique Words |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ALL_OFF_UNROLLED` (4x unrolled) | 8.50 | 602.22 | 1.000000 | 7.9975 | 7.790 | 229.2 (0.876) | -0.0006 | +0.0007 | 29.86 | 32/32 | 16384/16384 |
| `ALL_OFF_BURST` (SAR+CK8M OFF) | 14.00 | 365.69 | 1.000000 | 7.9969 | 7.729 | 285.8 (0.090) | -0.0001 | -0.0016 | **29.00** | **29/32** | 16384/16384 |
| `SAR_OFF_BURST` (SAR+DIG8M OFF) | 14.00 | 365.69 | 0.999999 | 7.9975 | 7.795 | 224.2 (0.919) | +0.0029 | -0.0003 | **29.00** | **29/32** | 16384/16384 |
| `CLK8M_ONLY_BURST` (`DIG_CLK8M=1`) | 14.00 | 365.69 | 0.999996 | 7.9971 | 7.786 | 266.8 (0.293) | -0.0005 | -0.0028 | 31.17 | 32/32 | 16384/16384 |
| `SAR_ON_UNROLLED` (4x unrolled) | 8.50 | 602.22 | 1.000000 | 7.9970 | 7.710 | 277.6 (0.158) | -0.0014 | +0.0005 | 31.07 | 32/32 | 16384/16384 |
| `SAR_ON_BURST` (SAR ON, 0 wait) | 14.00 | 365.69 | 0.999998 | 7.9970 | 7.757 | 269.7 (0.252) | +0.0005 | +0.0006 | 31.07 | 32/32 | 16384/16384 |
| `SAR_ON_PACED_500` (3.125 us/w) | 500.00 | 10.24 | 1.000000 | 7.9969 | 7.757 | 285.1 (0.095) | +0.0023 | +0.0002 | 31.22 | 32/32 | 16384/16384 |
| `SAR_ON_PACED_4000` (25.0 us/w) | 4000.00 | 1.28 | 0.999998 | 7.9974 | 7.766 | 235.8 (0.800) | +0.0006 | +0.0008 | 31.12 | 32/32 | 16384/16384 |
| `SW_XORSHIFT32` (CPU registers) | 12.25 | 417.92 | 1.000000 | 7.9970 | 7.766 | 273.8 (0.200) | -0.0028 | -0.0011 | 32.00 | 32/32 | 16384/16384 |
| `RAW_SAR_OFF_4000` (`0x60040030`) | 4000.01 | 1.28 | 0.896038 | 2.0000 | 2.000 | 1032192.0 (0.0) | +0.2500 | +1.0000 | 1.00 | 1/32 | **1/4096** |
| `RAW_SAR_ON_4000` (`0x60040030`) | 4000.01 | 1.28 | 0.794147 | 2.3606 | 1.300 | 999573.7 (0.0) | +0.4796 | +0.7552 | 3.82 | 4/32 | 8/4096 |

#### Key Silicon Findings in 1A
1. **GF(2) Subspace Collapse Caught Live on Silicon:** When `DIG_CLK8M_EN = 0` and SAR/RF entropy are OFF (`ALL_OFF_BURST` and `SAR_OFF_BURST`, read at uniform 14-cycle / 7-APB-cycle intervals), the ESP32-C3 hardware RNG's APB-clocked linear whitener orbits inside a **strict 29-dimensional GF(2) invariant subspace** (`global_rank = 29/32`, every 32-word block rank = `29.00`). Three exact linear parity invariants (`['0xab4abf71', '0x0ede3a6a', '0xea303f64']` in `ALL_OFF_BURST`; `['0x2f743e81', '0x0a4e547a', '0x20f42bf4']` in `SAR_OFF_BURST`) satisfy `popcount(w & mask) % 2 == 0` on **16,384/16,384 words (100.00%)**. Yet every naive 1st-order metric (`H_bit = 1.000000`, `H_byte = 7.9975`, `chi2_b = 224.2`, `p = 0.919`) looks indistinguishable from a true random source. Enabling a single asynchronous hardware entropy bit (`DIG_CLK8M_EN = 1` or full `SAR_ON`) immediately shatters the subspace: `global_rank = 32/32`, block rank snaps to the exact theoretical random expectation `31.11` (`31.07-31.22`).
2. **Raw Un-Whitened Analog Noise Verification (`0x60040030`):** Reading `APB_SARADC_2_DATA_STATUS_REG` directly proves SAR ADC2 is physically alive when enabled and dead when off:
   - `RAW_SAR_OFF_4000`: Frozen at constant `1755` (`std = 0.00`, `1/4096` unique words, `lsb_H = 0.000`).
   - `RAW_SAR_ON_4000`: Live channel-9 Vref conversions (`n = 2,560` valid ch9 samples, `mean = 1755.88`, `std = 0.567 LSB`, fluctuating across `1754..1757`), raw LSB heavily biased (`lsb_p1 = 0.2878`, `lsb_H = 0.8659`, lag-32 autocorrelation `+0.755`).
3. **Physical Entropy Bandwidth Wall:** In Espressif's official SAR ADC entropy configuration (`80 MHz / 16 / 100 = 50 kHz`), SAR ADC2 performs 1 conversion every **20 us (3,200 CPU cycles)**. Even at 2 bits of physical thermal noise per conversion (~100 kbps), a 160 MHz RV32I core reading `xorshift32` at 418 Mbps outruns the physical analog sensor by **~4,000x**.

---

### 1B. Live Silicon 32-Spin Frustrated Ising / p-bit Solver Kill-Test (`ESP32-C3`)

To test whether real physical silicon noise helps solve a hard combinatorial optimization problem, we generated a **32-spin frustrated spin glass** (`4x8` periodic torus + 16 long-range frustrated chords = 80 signed weighted edges `w in {-2, -1, +1, +2}`, degrees `4..6`) and proved its **exact global ground-state energy `E* = -78`** (`mask = 0xc7e62acf`) offline using Z3 (`gen_instance.py`).

All 9 solvers ran on the **exact same ESP32-C3 silicon** over **64 paired trials** (identical initial spin configurations per trial) x **128 sweeps** (4,096 spin updates/trial) using an identical 16-stage integer fixed-point Glauber sigmoid LUT (`beta = 0.15 -> 2.00`, 8-bit threshold per spin = 4 spins per 32-bit random word). Every returned spin configuration's energy was independently re-verified on the host.

| Solver Mode (Live ESP32-C3 RV32I @ 160 MHz) | Ground Hits (`E*=-78`) | Hit Rate (`p_opt`) | Mean Best `E` | Cycles / Trial | Time / Trial | `TTS99` (Cycles) | `TTS99` (ms) | Cycles vs SW PRNG |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `DETERMINISTIC_GREEDY` (no noise) | 1 / 64 | 1.6% | -65.84 | 12,213 | 0.076 ms | 3,578,327 | 22.36 ms | 0.02x (trapped) |
| `RAW_SAR_UNWHITENED_BURST` (raw ADC LSB) | 9 / 64 | 14.1% | -71.97 | 1,101,675 | 6.886 ms | 34,151,918 | 213.45 ms | **1.90x (`TTS99` 14.7x worse)** |
| `RAW_SAR_UNWHITENED_P100` (raw ADC, paced) | 3 / 64 | 4.7% | -69.66 | 4,508,887 | 28.181 ms | 432,853,182 | 2,705.33 ms | **7.78x (`TTS99` 186.8x worse)** |
| `HW_TRNG_SAR_ON_PACED_4000` (25 us/word) | 51 / 64 | 79.7% | -77.59 | 4,679,355 | 29.246 ms | 14,038,064 | 87.74 ms | **8.08x (`TTS99` 6.06x worse)** |
| `HW_TRNG_SAR_ON_PACED_500` (3.125 us/word) | 46 / 64 | 71.9% | -77.38 | 1,095,327 | 6.846 ms | 4,381,309 | 27.38 ms | **1.89x (`TTS99` 1.89x worse)** |
| `HW_TRNG_SAR_ON_BURST` (0 wait, oversampled) | 49 / 64 | 76.6% | -77.53 | 581,340 | 3.633 ms | 2,325,361 | 14.53 ms | 1.004x (`TTS99` 1.004x) |
| `HW_TRNG_ALL_OFF_BURST` (entropy OFF control) | 50 / 64 | 78.1% | -77.53 | 581,423 | 3.634 ms | 2,325,694 | 14.54 ms | 1.004x (`TTS99` 1.004x) |
| `HYBRID_HW_SEED_SW_PRNG` (1 HW seed + PRNG) | 48 / 64 | 75.0% | -77.50 | 583,167 | 3.645 ms | 2,332,666 | 14.58 ms | **1.007x (`TTS99` 1.007x)** |
| **`SW_PRNG_XORSHIFT32` (3-op register PRNG)** | **45 / 64** | **70.3%** | **-77.41** | **579,186** | **3.620 ms** | **2,316,745** | **14.48 ms** | **1.000x (WINNER)** |

#### Brutal Kill-Test Diagnosis for Experiment 1
- **`PRUNED / NEGATIVE RESULT` (Raw Silicon Noise Computing):** Feeding raw un-whitened analog thermal noise (`RAW_SAR_UNWHITENED_*`) directly into a stochastic p-bit solver is a disaster: `p_opt` drops from ~75% to **4.7%-14.1%** and `TTS99` worsens by **14.7x-186.8x** because raw analog noise is biased (`p1 = 0.288`) and temporally correlated (`r = +0.755`).
- **`PRUNED / NEGATIVE RESULT` (MMIO Hardware TRNG vs Software PRNG on Digital MCUs):** Once you digitally whiten the noise and pace reads to respect physical SAR ADC refresh (`HW_TRNG_SAR_ON_PACED_4000`), `SW_PRNG_XORSHIFT32` crushes it by **8.08x in raw cycles/trial** and **6.06x in `TTS99`** with zero analog peripheral power. Even the unpaced `HW_TRNG_SAR_ON_BURST` only ties `SW_PRNG_XORSHIFT32` (within 0.4% cycles) because at 14 cycles/word it is **not consuming fresh physical entropy**; `HW_TRNG_ALL_OFF_BURST` with all physical entropy sources shut off matches it identically (`581,423` cycles, `78.1%` hit rate).
- **Physical Lesson:** Why do real hardware p-bit chips (like stochastic magnetic tunnel junctions) matter in physics, while an ESP32-C3 TRNG loses to `xorshift32`? Because a centralized APB-bus TRNG pays bus-crossing and analog-refresh latency behind a von Neumann CPU; true physical noise computing only wins when the stochastic physical device is **co-located at each bit cell** with zero bus traversal and sub-nanosecond uncorrelated switching! On a digital MCU, the Pareto-optimal design is **`HYBRID_HW_SEED_SW_PRNG`** (1 physical TRNG seed per trial + register PRNG = **+0.7% overhead**).

---

## Experiment 2: Real Dual-Crystal Asynchronous Physics & Pulse-Interval Kill-Test (Both Boards)

### 2.1. Simultaneous 60-Second Dual-Crystal Drift, Thermal Warm-Up & Jitter

We simultaneously booted RAM-only firmware on **ESP32-C3** (40 MHz XTAL -> 160 MHz PLL) and **ESP8266EX** (26 MHz XTAL -> 80 MHz PLL) sitting side-by-side on the desk and emitted **600 phase-locked hardware-cycle beacons at nominal 100 ms intervals** (`16,000,000` cycles on C3, `8,000,000` cycles on ESP8266) simultaneously against the host monotonic clock (`time.perf_counter_ns()`).

To separate **intrinsic on-chip silicon crystal/PLL stability** from **external USB/UART transport jitter**, we also ran an on-chip cross-check (`2.0`) comparing ESP32-C3 `mpccr` (160 MHz PLL) against `TIMG0` (20 MHz directly divided from the 40 MHz crystal) over 255 x 1.000 ms intervals:

- **On-chip ESP32-C3 internal stability (`mpccr` vs `TIMG0`):** `std = 49.80 ns`, **`max = 50.0 ns`** (literally +/-1 single 20 MHz timer quantization tick!), `PLL/TIMG0` ratio = `7.99999903` (exact `8.00000000` to 0.1 ppm).

| Physical Board | Crystal -> CPU Clock | Frequency Offset vs Host (ppm) | Warm-Up Drift (`Q1 -> Q4`) | Link Arrival Jitter `std` | Link Jitter `p95` / `p99` / `max` | Allan Dev @ `0.1s` / `1.0s` / `10.0s` |
|---|---|---:|---:|---:|---:|---:|
| **ESP32-C3** | 40 MHz XTAL -> 160 MHz PLL (USB-JTAG) | **`-8.218 ppm`** | `-7.673 -> -7.885` (`-0.212 ppm`) | `56.8 us` | `65.6 / 97.8 / 853.1 us` | `699.8 / 69.4 / 5.46 ppm` |
| **ESP8266EX** | 26 MHz XTAL -> 80 MHz PLL (CH340 UART) | **`+0.448 ppm`** | `-0.165 -> +1.079` (`+1.244 ppm`) | `62.2 us` | `127.9 / 224.4 / 294.2 us` | `712.5 / 129.0 / 10.98 ppm` |
| **Relative (`C3 - 8266`)** | Autonomous dual-crystal divergence | **`-8.666 ppm`** | **Phase slip: `8.666 us/s = 0.520 ms/min` (`31.2 ms/hour`)** | External link is **~1,100x noisier** than on-chip `50 ns` silicon timing | | |

Notice the `1/tau` white phase-noise Allan deviation slope on both boards (`699.8 -> 69.4 -> 5.46 ppm` as `tau` grows 100x from `0.1 s` to `10.0 s`): short-term timing observations over USB-JTAG and CH340 UART are completely dominated by **tens to hundreds of microseconds of USB/bridge framing jitter**, NOT by the quartz crystals themselves.

---

### 2.2. Non-Binary Analog Pulse-Interval / Timing Encoding vs Classical Binary Framing

On **both live physical links**, each chip transmitted PRBS symbol sequences encoded purely in **inter-pulse silence duration** (`T_gap = T_base + sym * Delta_t`, timed by exact hardware `mpccr` / `ccount` cycles between single-byte `0xAA` pulses), decoded on the host both **uncalibrated** (nominal crystal rate) and **ppm-calibrated** (using each board's measured ppm offset from 2.1). We raced every timing configuration directly against **classical binary framing** (`1,024 B` payload + header + CRC32).

#### Board A: ESP32-C3 (Native USB-Serial-JTAG)
- **Classical Binary Framing Baseline (`1,024 B + CRC32`):** **`5,805,124.4 bps`** host goodput (`7,527,033.6 bps` chip-side, `21.3 cyc/bit`), **`BER = 0.000000`**, `CRC32 = OK`.

| Timing Mode | Step (`Delta_t`) | Gap Err `std` / `max` | SER (uncal / cal) | BER (cal) | Mutual Info | Effective Goodput | Slowdown vs Binary |
|---|---:|---:|---:|---:|---:|---:|---:|
| `M16_step50us` (4 b/pulse) | 50 us | 29.3 / 89.2 us | 32.8% / 32.8% | 13.28% | 3.05 / 4 b | 3,745.2 bps | **1,550.0x slower** |
| `M16_step100us` (4 b/pulse) | 100 us | 17.0 / 37.7 us | 0.0% / 0.0% | 0.00% | 3.70 / 4 b | 3,077.9 bps | **1,886.1x slower** |
| `M16_step250us` (4 b/pulse) | 250 us | 25.2 / 64.0 us | 0.0% / 0.0% | 0.00% | 3.77 / 4 b | 1,547.7 bps | **3,750.8x slower** |
| `M16_step500us` (4 b/pulse) | 500 us | 27.8 / 60.8 us | 0.0% / 0.0% | 0.00% | 3.89 / 4 b | 789.9 bps | **7,349.4x slower** |
| `M16_step1000us` (4 b/pulse) | 1000 us | 30.0 / 81.5 us | 0.0% / 0.0% | 0.00% | 3.89 / 4 b | 483.4 bps | **12,008.2x slower** |
| `M16_step2000us` (4 b/pulse) | 2000 us | 24.8 / 77.4 us | 0.0% / 0.0% | 0.00% | 3.80 / 4 b | 216.5 bps | **26,813.5x slower** |
| `M16_step4000us` (4 b/pulse) | 4000 us | 36.4 / 110.1 us | 0.0% / 0.0% | 0.00% | 3.55 / 4 b | 99.4 bps | **58,395.8x slower** |
| `M64_step250us` (6 b/pulse) | 250 us | 28.0 / 61.6 us | 0.0% / 0.0% | 0.00% | 4.50 / 6 b | 466.0 bps | **12,457.9x slower** |
| `M128_step250us` (7 b/pulse) | 250 us | 30.6 / 68.7 us | 0.0% / 0.0% | 0.00% | 4.62 / 7 b | 257.5 bps | **22,546.8x slower** |

*(Note: In an initial pre-run before adding `M64`/`M128`, `M16_step100us` hit 7.8% SER on ESP32-C3 when USB jitter spiked to 66.5 us; the truly robust 0%-SER guard band on native USB-JTAG is `step >= 250 us`, yielding `1,547.7 bps` = **3,751x slower than binary**.)*

#### Board B: ESP8266EX (CH340 115,200-baud UART)
- **Classical Binary Framing Baseline (`1,024 B + CRC32`):** **`87,750.7 bps`** host goodput (`91,591.8 bps` chip-side, `873.4 cyc/bit`), **`BER = 0.000000`**, `CRC32 = OK`.

| Timing Mode | Step (`Delta_t`) | Gap Err `std` / `max` | SER (uncal / cal) | BER (cal) | Mutual Info | Effective Goodput | Slowdown vs Binary |
|---|---:|---:|---:|---:|---:|---:|---:|
| `M16_step50us` (4 b/pulse) | 50 us | 3,327.8 / 25,874.2 us | **87.5% / 87.5%** | **44.14%** | 0.10 / 4 b | 213.0 bps | **412.0x slower** |
| `M16_step100us` (4 b/pulse) | 100 us | 5,759.1 / 38,615.4 us | **82.8% / 82.8%** | **42.58%** | 0.27 / 4 b | 252.8 bps | **347.1x slower** |
| `M16_step250us` (4 b/pulse) | 250 us | 998.5 / 3,259.8 us | 54.7% / 54.7% | 18.75% | 2.10 / 4 b | 883.5 bps | **99.3x slower** |
| `M16_step500us` (4 b/pulse) | 500 us | 725.0 / 1,993.9 us | 21.9% / 21.9% | 7.81% | 3.26 / 4 b | 661.2 bps | **132.7x slower** |
| `M16_step1000us` (4 b/pulse) | 1000 us | 545.1 / 2,113.1 us | 9.4% / 9.4% | 3.91% | 3.56 / 4 b | 442.1 bps | **198.5x slower** |
| `M16_step2000us` (4 b/pulse) | 2000 us | 95.9 / 216.0 us | **0.0% / 0.0%** | **0.00%** | 3.80 / 4 b | 216.5 bps | **405.4x slower** |
| `M16_step4000us` (4 b/pulse) | 4000 us | 92.3 / 206.4 us | 0.0% / 0.0% | 0.00% | 3.55 / 4 b | 99.4 bps | **882.6x slower** |
| `M64_step250us` (6 b/pulse) | 250 us | 564.7 / 1,979.4 us | 25.0% / 25.0% | 7.81% | 4.31 / 6 b | 446.8 bps | **196.4x slower** |
| `M128_step250us` (7 b/pulse) | 250 us | 798.1 / 1,980.3 us | 31.2% / 31.2% | 7.59% | 4.31 / 7 b | 240.1 bps | **365.5x slower** |

#### Brutal Kill-Test Diagnosis for Experiment 2
- **`PRUNED / NEGATIVE RESULT` (Analog Pulse-Interval Encoding vs Binary Framing):** Classical binary framing wins by **two to four orders of magnitude** on both real physical links (`99x-883x` on 115,200-baud CH340 UART; `1,550x-58,396x` on native USB-Serial-JTAG) with `0.000000` BER!
- **Two Fundamental Physical Reasons Why Timing Encoding Lost:**
  1. **Transport Jitter Floor (`20 us - 5.7 ms`):** USB Full-Speed polling frames and CH340 UART-to-USB coalescing obliterate fine pulse intervals (forcing `Delta_t >= 250 us` on USB-JTAG and `>= 2,000 us` on CH340 UART for 0% SER), whereas classical binary framing packs 8 bits inside a single `86.8 us` UART byte (or 512 bits inside a 64-byte USB packet) immune to inter-packet jitter!
  2. **Exponential Unary Time Scaling (`k / (2^k * Delta_t)`):** Trying to pack more bits per pulse (`M = 16 -> 64 -> 128` at fixed `Delta_t = 250 us`) **cuts effective goodput by 6x** (`1,548 -> 466 -> 257.5 bps` on C3) because each extra bit doubles average waiting time while adding only +1 bit of information!
- **Why ppm Calibration Didn't Rescue Short Pulses (Yet Still Matters Over Time):** Crystal ppm drift (`-8.2 ppm` / `+0.45 ppm`) shifts a `1 ms` pulse by only `0.008 us` (10,000x below link jitter), so `uncal` and `cal` SER are identical per pulse. However, without periodic resynchronization, the two crystals' real relative drift (`8.666 us/s`) walks completely out of a `250 us` timing slot in **14.4 seconds** (`125 us / 8.666 us/s`)!

---

## Reproducing Everything

All firmware builds cleanly from source and runs **100% in RAM** (zero flash writes, zero eFuses):

```bash
# 1. Generate Z3-certified 32-spin Ising instance & compile both bare-metal firmwares
make all

# 2. Run offline verification tests (Z3 ground state, GF(2) nullspace math, recorded JSON checks)
python test_analysis.py

# 3. Run Experiment 1 on live ESP32-C3 (RAM-only)
python exp1_silicon_noise.py --port /dev/cu.usbmodem1101

# 4. Run Experiment 2 simultaneously on BOTH live boards (RAM-only)
python exp2_dual_crystal_timing.py --c3-port /dev/cu.usbmodem1101 --esp8266-port /dev/cu.usbserial-3120
```

### Files
- `gen_instance.py` - Deterministic 32-spin frustrated spin glass generator + Z3 exact ground-state prover (`E* = -78`).
- `fw_c3/` (`c3.ld`, `c3_start.S`, `ising_instance.h`, `c3_lab.c`) - Bare-metal RV32I ESP32-C3 firmware (160 MHz PLL, TRNG/SAR ADC control, Ising solver, `TIMG0` cross-check, beacons, timing/binary TX).
- `fw_8266/` (`esp8266.ld`, `start.S`, `esp8266_lab.c`) - Bare-metal Xtensa LX106 ESP8266EX firmware (80 MHz PLL, 26 MHz crystal beacons, timing/binary TX).
- `exp1_silicon_noise.py`, `exp2_dual_crystal_timing.py` - Live dual-board hardware harnesses.
- `test_analysis.py` - Offline unit & artifact verification tests.
- `results/` (`exp1_silicon_noise.json`, `exp1_transcript.txt`, `exp2_dual_crystal.json`, `exp2_transcript.txt`) - Exact unmodified live silicon logs and structured measurements.

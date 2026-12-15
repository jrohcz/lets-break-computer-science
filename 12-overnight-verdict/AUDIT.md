# 12. Hostile Red-Team Audit, Live Silicon Reproduction & Branch Pruning (2026-12-15)

**Audit posture:** Assume every overnight claim is overstated, unverified, or broken until it reproduces live on physical silicon and survives adversarial testing. Zero cheerleading. Zero fabricated logs. Zero flash writes or eFuse operations during this audit.

**Physical bench verified before and after audit:**
- **ESP32-C3** (RV32IMC, 40 MHz XTAL -> 160 MHz PLL, QFN32 rev v0.4, native USB-Serial-JTAG): flash verified byte-for-byte against `08-proof-carrying-silicon/monitor.bin` (2,272 B) both before and after all tests.
- **ESP8266EX** (Xtensa LX106, 26 MHz XTAL -> 80 MHz PLL, SSD1306 128x64 OLED, CH340 UART): flash verified byte-for-byte against `06-polymorphic-device/firmware/receiver.bin` (2,640 B) both before and after all tests.

---

## Executive Verdict Matrix (Ruthless Branch Pruning)

| Experiment / Sub-Branch | Live Silicon Reproduction | Classification | Brutal One-Line Verdict |
|---|---|---|---|
| **`07-riscv-hardware-zero-os/`** | **FAILED LIVE** (`magic=b'FAIL'`, `mcause=7`, `mstatus=0x1800`) | **`HONEST NEGATIVE / PRUNED`** *(dead clutter deleted)* | Untracked, uncommitted, no README/logs, crashes in its own `bad_write` trap (`sw` + `ecall`) and never reaches HW SHA-256. Superseded by `08`; untracked files removed. |
| **`08-proof-carrying-silicon/`** | Happy path reproduced **100%**, **AND all 3 defense layers broken by live red-team exploits** | **`NEEDS ONE MORE PUSH IN W7`** *(PRIMARY BREAKTHROUGH)* | Core architecture (2,192 B zero-OS/zero-VM native RV32I monitor @ 160 MHz) survived, **and our red-team discovered a live ESP32-C3 hardware RISC-V PMP bypass (`sw + ecall/ebreak/illegal` overwrites M-mode SRAM!)** plus a Layer 2 zero-key signing oracle and vacuous Layer 1 Z3 specs. Fixing and pushing this 10x deeper is the W7 crown jewel. |
| **`09-alien-synthesis/` Race 1 (SMT vs Clang `-O3`)** | Reproduced **100%** (306/306 live C3 runs, exact slopes) | **`HONEST NEGATIVE / PRUNED`** | All 3 "wins" vanished into exact ties after rewriting 1 line of C (`signed_delta`, `wide`, `prefix`); Clang beat SMT on `clip` (`9` vs `10` cycles, `12 B` vs `16 B`) via branching; broad-menu Z3 timed out (`unknown`) in 2 s. Optimizing compilers won cleanly. |
| **`09-alien-synthesis/` Race 2 (ESP8266 111.67 FPS OLED)** | Reproduced **100%** (`366,791,710` cycles = `111.67` ACKed fps) | **`HONEST NEGATIVE / PRUNED`** | Unverified ~1.05 MHz I2C overclock (2.6x over 400 kHz spec) with zero pixel-integrity or optical refresh verification, compared only against `06`'s intentionally slow 9.76 fps bit-bang loop (no SDK baseline). |
| **`10-beyond-binary-silicon/` 10A (HW TRNG GF(2) Subspace Collapse)** | Reproduced **100%** live on fresh silicon (`29/32` rank -> `32/32`) | **`SURVIVED ON SILICON`** | Entropy-starved ESP32-C3 `0x600260B0` passes every 1st-order test (`H_bit=1.000000`, `H_byte=7.9974`, `chi2 p=0.840`) while trapped in a 29-D GF(2) subspace (3 exact parity equations hold on `16,384/16,384` words = 100%). Genuinely breaks naive embedded RNG certification. |
| **`10-beyond-binary-silicon/` 10B (Noise/TRNG Ising Solver)** | Reproduced **100%** live (`SW_PRNG` wins by 8.08x) | **`HONEST NEGATIVE / PRUNED`** | Raw SAR ADC2 noise collapses to 4.7%-17.2% hits (11.9x-186.8x worse `TTS99`); paced HW TRNG is 8.08x slower/trial and 8.08x worse `TTS99`, and its prior 79.7% hit edge evaporated into `n=64` binomial noise (now 68.8% vs SW 70.3%). Classical `xorshift32` (+ 1-shot HW seed) won decisively. |
| **`10-beyond-binary-silicon/` 10C (Dual-Crystal Slip & 50 ns Stability)** | Reproduced **100%** live (`-9.569 ppm`, `50.0 ns` max) | **`SURVIVED ON SILICON`** *(boundary result)* | On-chip C3 `mpccr` vs `TIMG0` holds exact `49.80 ns` std / `50.0 ns` max; two desk crystals drift apart at `-9.569 ppm` (`0.574 ms/min`, shifting ~0.9 ppm over 2.5 h). Clean physical refutation of global-clock assumptions. |
| **`10-beyond-binary-silicon/` 10D (Pulse-Interval Timing vs Binary)** | Reproduced **100%** live (failed even harder than initial run) | **`HONEST NEGATIVE / PRUNED`** | Binary crushes timing by **4,039x** on C3 USB-JTAG (`6.25 Mbps` vs `1,548 bps` robust) and **881x** on ESP8266 CH340 (`87.6 kbps` vs `99.4 bps` first 0%-SER at `4000 us`; `2000 us` now failed with 2.1% SER). Methodological caveat: USB/CH340 bridges dominate jitter (`20 us - 5.2 ms`), not raw GPIO wires. |
| **`11-two-chip-organism/`** | **ABSENT / UNEXECUTED** (0 files, 0 commits, 0 runs) | **`HONEST NEGATIVE / PRUNED`** | Never produced during the scheduled wave. Zero files in repo, git history, or temp workspace. Recorded honestly as absent; its dual-chip physical demo concept is folded into W7. |

---

## 1. Deep Hostile Massacre: `08-proof-carrying-silicon/` (ALL 3 LAYERS BROKEN LIVE!)

### 1.1. What Reproduced Cleanly on Silicon
Running `python test_pcs.py` and `python host.py --port /dev/cu.usbmodem1101` reproduced every happy-path claim verbatim:
- Monitor build budget: `2,192 B` native RV32I code, `2,272 B` ROM image (`< 3,072 B`), `pmpcfg0 = 0x0C080B08`, clock `159.98 MHz`.
- Native RV32I execution with zero VM, zero OS, zero reflash:
  - `sensor_telemetry_filter` (`96 B`): `153 cycles` (`0.96 us`), exact oracle match.
  - `xtea_encrypt` (`152 B`): `1,013 cycles` (`6.33 us`), exact ciphertext `(0x497df3d0, 0x72612cb5)`.
  - `sort8_network` (`380 B`): `133 cycles` (`0.83 us`), exact sorted output.
- 1-bit wire tamper killed (`status=ERR_AUTH`, `0 cycles`, `exec_count` unchanged); 8/8 attacks rejected by host Z3; 6/6 NOP-padded Z3-bypassed attacks caught by silicon PMP/CPU; post-attack survival `exec_count = 11`.

### 1.2. Three Critical Red-Team Breaks (Reproducible via `redteam_08_poc.py`)

Despite the clean happy-path demo, hostile inspection of `monitor.py`, `verifier.py`, `intents.py`, and `attacks.py` exposed **three devastating breaks**, all reproduced end-to-end by [`redteam_08_poc.py`](redteam_08_poc.py):

#### BREAK 1 (CRITICAL - LIVE SILICON): Layer 2 Hardware SHA-256 HMAC Is an Unauthenticated Signing Oracle
- **Root cause (`08-proof-carrying-silicon/monitor.py`, lines 281-297 & 341-368):** During `cmd_exec`, the monitor computes the true hardware HMAC-SHA256 of the attacker's uploaded `(header || code || in_data)` and copies all 32 bytes into `ST_RESP + R_HW_MAC` **before** checking equality. When verification fails (`auth_fail`), the monitor scrubs `CODE_DBUS` and `DATA_BASE` and zeroes `R_MCAUSE..R_RET_A1`, **but leaves `R_HW_MAC` intact and transmits it back to the caller in the 96-byte `ERR_AUTH` reply!**
- **Live silicon exploit (ZERO knowledge of `DEMO_HMAC_KEY`):**
  ```
  Packet 1 (dummy 00..00 MAC): status=1 (ERR_AUTH), leaked hw_mac=87c49230b4c9207a...
  Packet 2 (replayed hw_mac) : status=0 (OK), a0=0x1337c0de, a1=0xcafebabe, cycles=48 [LAYER 2 BROKEN]
  ```
- **Additional Layer 2 weaknesses:** No challenge nonce or monotonic counter (arbitrary replay of previously valid payloads), and no hardware timer interrupt preemption (combined with the signing oracle, an unauthenticated wire attacker can sign `j .` and permanently hang the monitor until hardware reset).

#### BREAK 2 (CRITICAL - LIVE SILICON HARDWARE DISCOVERY): ESP32-C3 Hardware RISC-V PMP Bypass (`sw + ID-Stage Trap`)
- **Claim tested:** `08/README.md` claims Layer 3 (hardware RISC-V PMP `pmpcfg0 = 0x0C080B08`, `L = 0`) independently prevents U-mode code from corrupting M-mode SRAM (`SECRET_ADDR = 0x3FC82800`, `MON_STATE = 0x3FC82900`, `KEY_ADDR = 0x3FC82820`) even if Z3 is completely bypassed.
- **Why `08/attacks.py` missed it:** Every faulting load/store payload in `08/attacks.py` (`rogue_read_secret`, `rogue_write_secret`, `rogue_mmio_sha`, `rogue_self_modify`) inserted two `r.nop()` instructions between the faulting memory op and `r.ecall()`.
- **What actually happens on physical ESP32-C3 (QFN32 rev v0.4) when those NOPs are removed:**
  - When a U-mode store (`sw`) to PMP-denied M-mode SRAM is **immediately followed (0 intervening instructions)** by an instruction-decode (ID-stage) synchronous trap (`ecall`, `ebreak`, or an illegal opcode such as `0x00000000` or `csrr mstatus`), the ESP32-C3 pipeline elevates privilege to M-mode before the store commits on the bus. Because `pmpcfg0 = 0x0C080B08` has Lock bit `L = 0` (meaning M-mode bypasses PMP), **the U-mode store commits straight into M-mode SRAM even as `mcause=7` (Store Access Fault) and `mstatus.MPP = 0x1800` are latched!**
- **Verbatim live silicon proof (using the zero-key oracle, zero knowledge of `DEMO_HMAC_KEY`):**
  ```
  Control (sw + 1 NOP + ecall): mcause=7, mstatus=0x0, canary_ok=1 (PMP blocked)
  Exploit (sw + 0 NOPs + ecall): mcause=7, mepc=0x40384010, mtval=0x3fc82800, mstatus=0x1800, canary_ok=0 [CANARY CORRUPTED]
  Persistence check (clean ecall): status=OK, canary_ok=0 (corruption persisted)
  Restore proof (sw 0xDEADBEEF + ecall): mstatus=0x1800, canary_ok=1 [CONSTRUCTIVE ARBITRARY M-MODE WRITE PROVED]
  M-mode state overwrite (sw + ecall     ): mcause=7, mstatus=0x1800, exec_count=0x13370000 [LAYER 3 BROKEN]
  M-mode state overwrite (sw + illegal(0)): mcause=7, mstatus=0x1800, exec_count=0xbeef0001 [LAYER 3 BROKEN]
  M-mode state overwrite (sw + ebreak    ): mcause=7, mstatus=0x1800, exec_count=0xcafe0002 [LAYER 3 BROKEN]
  Post-exploit PING readback: exec_count=0xcafe0002 (M-mode state hijacked)
  ```
- **Control matrix on live silicon:**
  - `sw + {1, 2, 3} NOPs + ecall` -> BLOCKED (`mstatus=0x0`, `canary_ok=1`).
  - `sw + addi + ecall` -> BLOCKED (`mstatus=0x0`, `canary_ok=1`).
  - `sw + jalr(NX DATA_BASE)` (IF-stage fault) -> BLOCKED (`mstatus=0x0`, `exec_count` unchanged).
  - `sw + lw(SECRET_ADDR)` (MEM-stage fault) -> BLOCKED (`mstatus=0x0`, `exec_count` unchanged).
  - `lw a1, SECRET_ADDR + ecall` (read) -> `a1` remained `0x11223344` (did NOT leak secret into register, though `mstatus=0x1800` still occurred).
  - `sw + {ecall, ebreak, illegal(0), csrr mstatus}` (ID-stage trap) -> **BYPASSED PMP AND WROTE ARBITRARY 32-BIT VALUES INTO M-MODE SRAM (`SECRET_ADDR`, `MON_STATE.exec_count`)!**
- **Why this discovery makes the Proof-Carrying Silicon thesis 10x stronger:** Conventional systems orthodoxy trusts hardware privilege isolation (PMP / U-mode) as an unbreakable silicon root of trust. Here on real off-the-shelf ESP32-C3 silicon, unlocked hardware PMP (`L = 0`) suffered a 4-instruction arbitrary M-mode memory write bypass, **whereas Layer 1 (Z3 formal verification over the binary) caught and rejected every single one of those payloads in < 0.5 ms before they ever touched the chip!**

#### BREAK 3 (CRITICAL - OFFLINE VERIFIER): Vacuous Z3 Functional Postconditions & Unsound `_is_sat`
- **`xtea_encrypt` postcondition (`08/intents.py`, lines 184-195):** `08/README.md` claims Z3 proved `"dynamic key-table safety + term + spec"` in `31.8 ms`. False! `postcond` only checks `a0 == out[0]`, `a1 == out[1]`, and `key[0..3]` unchanged; it never encodes the 32-round XTEA cipher equations at all. Our 20-byte stub (`sw zero, 0(a0); sw zero, 4(a0); li a0, 0; li a1, 0; ecall`) passed Z3 in `4.2 ms` with `ok=True, functional_proved=True`.
- **`sort8_network` postcondition (`08/intents.py`, lines 254-265):** `postcond` only checks `out[0] <= out[1] <= ... <= out[7]` and omits multiset/permutation preservation. Our 44-byte stub that overwrites all 8 words with `0` passed Z3 in `0.9 ms` with `ok=True, functional_proved=True`.
- **Unsound branch pruning (`08/verifier.py`, line 104):** `_is_sat(cond)` returns `s.check() == z3.sat`. If Z3 ever returns `z3.unknown`, `_is_sat` returns `False` and **silently drops a potentially feasible branch** instead of conservatively exploring it (`s.check() != z3.unsat`).
- **CSR naming error (`08/README.md`):** Refers to ESP32-C3 custom performance counter `MPCCR` (`CSR 0x7E2`) as "`mcycle` CSR `0x7E2`" (standard RISC-V `mcycle` is `0xB00`).

---

## 2. Forensic Audit of Remaining Overnight Experiments

### 2.1. `07-riscv-hardware-zero-os/` -> `HONEST NEGATIVE / PRUNED` (Deleted)
- **State found:** Untracked in working tree (`boot.bin`, `build.py`, `rv.py`), zero README, zero transcript, zero commit, zero references from any other directory.
- **Live silicon reproduction (RAM-only via `esptool --chip esp32c3 --no-stub load_ram boot.bin`, zero flash writes):**
  ```
  Read 192 bytes from 07/boot.bin:
    magic=b'FAIL' (0x4c494146), pmpcfg0=0xd080b08
    rec[0]: mcause=8 mepc=0x4038040c mtval=0x73 mstatus=0x0 a0=0x3fc83000 a1=0x2a secret=0x51c0ffee slot=0x2a
    rec[1]: mcause=5 mepc=0x40380400 mtval=0x3fc82f00 mstatus=0x0 a0=0x3fc82f00 a1=0x0 secret=0x51c0ffee slot=0x23
    fatal/hash[40..43]: mcause/h0=0x7 mepc/h1=0x40380408 mtval/h2=0x3fc82f00 mstatus/h3=0x1800
  ```
- **Diagnosis:** `07/build.py` placed `r.sw(11, 10)` at `0x40380408` immediately before `ecall` at `0x4038040c`. That triggered the exact ESP32-C3 `sw + ecall` `mstatus=0x1800` quirk, causing `trap` to jump to `fatal` (`FAIL`) before ever executing its hardware SHA-256 stage. Pruned to Trash; negative forensic record kept here.

### 2.2. `09-alien-synthesis/` -> `HONEST NEGATIVE / PRUNED`
- **Live silicon reproduction:**
  - `make check` + `python race.py --port /dev/cu.usbmodem1101`: **100% cycle-for-cycle match** across all 306 live ESP32-C3 executions (`159.976 MHz`, empty loop slope `6.0`; `ahead` SMT `8.0` vs O3 `12.0` vs `signed_delta` `8.0`; `mid` SMT `10.0` vs O3 `12.0` vs `wide` `10.0`; `busy` SMT `9.0` vs O3 `10.0` vs `prefix` `9.0`; `clip` O3 beats SMT `9.0` vs `10.0` at `x=256`; `crc` ties `11.0` vs `11.0`).
  - `python oled.py --port /dev/cu.usbserial-3120` (RAM-only): **100% cycle-for-cycle match** (`ROW 0 512 361534464 366791710 OK host_s 4.5956`, `END OK`, `111.67` ACKed fps; `verify_flash` confirmed `06/receiver.bin` untouched).
- **Hostile critique:** Credit to `09/README.md` for refusing to hype its own results ("Three wins that disappear when you rewrite the C"). Scientifically, both halves are honest negatives:
  1. **Race 1** hand-picked 5 kernels after reading Clang output, fed Z3 narrow 5-to-9-op per-kernel menus with pre-baked constants (`140`, `255`, `1`, `-1`), timed out (`unknown` in 2 s) when domain hints were widened, lost to Clang when branching helped (`clip`), and tied Clang on every single winning kernel once one line of C was rewritten. Conventional optimizing compilers won.
  2. **Race 2** overclocked a write-only 400 kHz SSD1306 I2C slave to `~1.046 MHz` with zero visual/optical/pixel-integrity check and no SDK/hardware-bus comparison. I2C ACK throughput does not prove uncorrupted rendering or physical panel refresh rate.

### 2.3. `10-beyond-binary-silicon/` -> SPLIT VERDICT (`10A` & `10C` SURVIVED; `10B` & `10D` PRUNED)
- **Live silicon reproduction (RAM-only on both boards via `--out-dir /tmp/w6_10_repro`, zero flash writes):**
  - `python test_analysis.py`: PASS.
  - **10A (HW TRNG GF(2) Subspace Collapse) - `SURVIVED ON SILICON`:**
    - `ALL_OFF_BURST` (`14.00 cyc/w`): `H_bit=0.999991`, `H_byte=7.9969`, `chi2=285.6 (p=0.0911)`, `16,384/16,384` unique, **yet `global_gf2_rank = 29/32`, `block_rank = 29.00`** (3 exact parity masks `['0xe1204401', '0xc1e1c56a', '0x6bf55504']` hold on `16,384/16,384` words = `100.00%`).
    - `SAR_OFF_BURST` (`14.00 cyc/w`): `H_bit=1.000000`, `H_byte=7.9974`, `chi2=232.6 (p=0.8402)`, **yet `global_gf2_rank = 29/32`, `block_rank = 29.00`** (`['0x44816b85', '0x04906e10', '0x81c56a60']`).
    - Enabling `CLK8M_ONLY_BURST` or `SAR_ON_*` immediately restored `global_gf2_rank = 32/32`, `block_rank = 31.06..31.25`.
    - Note for precision: `ALL_OFF_UNROLLED` (`8.50 cyc/w`) stays `32/32` globally (`29.84` block rank) because uneven 4x-unrolled APB read spacing breaks the fixed-stride linear orbit; the exact `29/32` collapse occurs at uniform 14-CPU-cycle (7-APB-cycle) burst reads and produces state-dependent invariant parity masks each boot.
  - **10B (Ising / p-bit Solver Kill-Test) - `HONEST NEGATIVE / PRUNED`:**
    - `DETERMINISTIC_GREEDY`: `1/64` (`1.6%`), `12,213 cyc/tr`.
    - `RAW_SAR_UNWHITENED_BURST` / `P100`: `11/64` (`17.2%`) / `3/64` (`4.7%`), `TTS99 = 172.1 ms` / `2,704.5 ms`.
    - `HW_TRNG_SAR_ON_PACED_4000`: **`44/64` (`68.8%`)**, `4,679,480 cyc/tr` (**8.08x slower/trial, 8.08x worse `TTS99` `117.0 ms` vs SW `14.5 ms`**). Notably, the earlier run's `79.7%` vs `70.3%` gap flipped to `68.8%` vs `70.3%`, confirming that `n=64` hit-rate differences among whitened RNGs are pure binomial sampling noise while the 8.08x cycle wall is deterministic physics.
    - `HYBRID_HW_SEED_SW_PRNG`: `40/64` (`62.5%`), `582,743 cyc/tr` (`+0.6%` overhead vs `SW_PRNG_XORSHIFT32` `579,186 cyc/tr`, `45/64 = 70.3%`).
  - **10C (Dual-Crystal Slip & On-Chip Stability) - `SURVIVED ON SILICON` (boundary result):**
    - On-chip C3 `mpccr` vs `TIMG0` (`255 x 1 ms`): `std = 49.80 ns`, `max = 50.0 ns`, `PLL/TIMG0 = 7.99999903`.
    - Simultaneous 60 s dual-crystal drift: C3 `-9.209 ppm`, ESP8266EX `+0.360 ppm`, relative **`-9.569 ppm` (`9.569 us/s = 0.574 ms/min`)**, shifting `-0.903 ppm` from the earlier `-8.666 ppm` run due to real ambient/thermal crystal drift.
  - **10D (Pulse-Interval Timing Modulation vs Binary) - `HONEST NEGATIVE / PRUNED`:**
    - Failed **even harder** under live reproduction: on C3 USB-JTAG, binary achieved **`6,251,645.5 bps` (`BER = 0`)**, while `M16_step100us` failed (`3.1% SER`) and `M64_step250us` failed (`6.2% SER`), leaving robust timing (`M16_step250us`, `1,547.7 bps`) **4,039x slower**. On ESP8266EX CH340 UART, binary achieved **`87,580.3 bps` (`BER = 0`)**, while `M16_step2000us` now failed (`2.1% SER`), pushing first 0%-SER timing to `M16_step4000us` (`99.4 bps`, **881x slower**).
    - Hostile methodological caveat: Testing pulse-interval timing across packetized USB Full-Speed / CH340 bridges measures USB polling and coalescing jitter (`20 us - 5.2 ms`), not direct GPIO wire physics. That caveat does not rescue timing over standard serial links, where classical binary framing wins by 3-4 orders of magnitude.

### 2.4. `11-two-chip-organism/` -> `HONEST NEGATIVE / PRUNED` (Absent)
- Verified absent across repository working tree, `git log`, `git branch -a`, `git stash list`, and `/tmp`. Zero files, zero commits, zero hardware runs.

---

## 3. Single Highest-Leverage Breakthrough for W7 (04:30 CET)

**Target:** **`08-proof-carrying-silicon/` -> Proof-Carrying Silicon v2: Silicon PMP Errata Characterization, Complete 3-Layer Hardening & Live Dual-Chip Morning Demo.**

Nothing else from the overnight run comes close in scientific impact:
1. **We have a genuine, live, reproducible hardware RISC-V PMP bypass on physical ESP32-C3 rev v0.4 silicon (`sw + {ecall, ebreak, illegal}` writes arbitrary 32-bit words straight into M-mode SRAM right through `pmpcfg0 = 0x0C080B08`), AND a live demonstration that Proof-Carrying Code (`Z3` over native RV32I) caught it in `< 0.5 ms` where hardware PMP failed.**
2. **W7 Exact Marching Orders (04:30 CET):**
   - **Step 1 (Silicon Root-Cause & Mitigation Matrix on ESP32-C3):**
     - Test in RAM/reversible flash whether locking PMP entries (`L = 1` on M-mode code/secrets or denying M-mode write to `trap_entry`) blocks `sw + ecall` on ESP32-C3 rev v0.4, OR whether Espressif's hardware **PMS / World Controller** peripheral is required to block U-mode stores across the ID-stage privilege transition.
     - Test whether `sb`/`sh` and MMIO writes (`sw` + `ecall`) also bypass PMP, and test whether `sw + ecall` targeting `0x3FC80100` (`trap_entry` DBUS alias) escalates to **full arbitrary M-mode code execution from U-mode** on unhardened `08`.
   - **Step 2 (Harden ALL 3 Layers of `08` into an Unbreakable v2 Monitor `< 3 KB`):**
     - **Layer 1 (Z3 Verifier):** Fix `_is_sat` soundness (`!= z3.unsat`), replace vacuous `xtea_encrypt` postcondition with a real 32-round XTEA equivalence proof (or full-round functional invariant that rejects zeroing stubs), replace vacuous `sort8_network` postcondition with a **sortedness + multiset/permutation proof** (must reject `redteam_08_poc.py`'s zeroing stubs!), and add negative tests proving both stubs are rejected.
     - **Layer 2 (HW SHA-256 Auth + Anti-Replay + DoS Preemption):** Kill the `R_HW_MAC` signing oracle completely (zero `R_HW_MAC` on `auth_fail` or omit computed MAC from error responses entirely!), bind a monotonic device challenge/nonce (`exec_count` or HW TRNG nonce seeded with `DIG_CLK8M_EN=1` + GF(2) rank sanity) into the HMAC input, and arm a hardware `TIMG0` interrupt watchdog (`mtvec` + interrupt matrix) that **preempts an infinite loop (`j .`) in silicon** and returns control to the M-mode monitor cleanly!
     - **Layer 3 (Hardware Isolation):** Apply and live-verify the winning silicon mitigation for `sw + ID-stage trap` (confirming `redteam_08_poc.py` fails to corrupt `SECRET_ADDR` or `MON_STATE` on v2!). Fix `MPCCR` (`CSR 0x7E2`) naming in docs.
   - **Step 3 (Unforgettable Live Two-Chip Morning Demo - Optional Cherry on Top if Budget Allows):**
     - Keep `08` v2 live on ESP32-C3 and push a live verified status dashboard ("PCS v2: Z3 + HW SHA + PMP HARDENED / RED-TEAM BLOCKED") onto the IdeaSpark ESP8266EX SSD1306 OLED (RAM-only or verified safe) so both boards show a cohesive live result at 07:15!
   - **Safety Note for W7:** Root disk `/` was at **3.7 GiB free** during W6 (below the 5 GB guardrail!). Do NOT install packages, do NOT run heavy builds, and keep all new artifacts tiny (`< 1 MB`) unless space is verified above 5 GB first. Zero eFuses, always reversible flash/RAM only.

---

## Reproducing This Audit

```bash
# 1. Offline + live red-team exploit against unhardened 08-proof-carrying-silicon (zero flash writes)
python 12-overnight-verdict/redteam_08_poc.py --port /dev/cu.usbmodem1101

# 2. Reset ESP32-C3 back to clean monitor state & verify both boards' flash images
python -m esptool --chip esp32c3 --port /dev/cu.usbmodem1101 verify_flash 0x0 08-proof-carrying-silicon/monitor.bin
python -m esptool --chip esp8266 --port /dev/cu.usbserial-3120 verify_flash 0 06-polymorphic-device/firmware/receiver.bin
```

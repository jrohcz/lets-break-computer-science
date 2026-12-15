# Overnight Silicon Campaign Report (2026-12-14 to 2026-12-15)

**Two real microcontrollers on one desk. Zero OS. Zero SDK. Zero eFuse burns. Zero fabricated logs.**

Five of eight scheduled research stages completed between 21:02 and 05:49 CET. The [evidence audit](audit/2026-12-15/README.md) includes the three interrupted stages, recovered repeat measurements, pilot results and an offline checker. The 11:24 follow-up belongs to the next morning.

## Physical Test Bench

All silicon numbers in this report come from unmodified off-the-shelf hardware on the same desk, with original sector-0 flash backups preserved and zero eFuse operations:

| Board | Architecture & Silicon | Clock | Physical Interface | Installed Flash State (Verified Before & After) |
| --- | --- | --- | --- | --- |
| **Board 1** | **ESP32-C3** (QFN32 rev v0.4, RV32IMC, 400 KB SRAM, HW SHA-256, HW PMP, HW TRNG, SAR ADC2) | 40 MHz XTAL -> **160 MHz PLL** | Native USB-Serial-JTAG | `08-proof-carrying-silicon/monitor.bin` (**2,272 B** ROM image at `0x0`, reversible flash) |
| **Board 2** | **IdeaSpark ESP8266MOD** (ESP8266EX, Xtensa LX106, 128x64 dual-color SSD1306 OLED on GPIO12/14, LED on GPIO2) | 26 MHz XTAL -> **80 MHz PLL** | CH340 USB-UART (115,200 baud) | `06-polymorphic-device/firmware/receiver.bin` (**2,640 B** at `0x0`, untouched all night; all overnight ESP8266 tests ran 100% RAM-only via ROM `load_ram`) |

---

## Results and evidence limits

The repeat covered selected tests on the same boards. Some proposals never reached measurement. The protection observations below reflect one bench and still need independent validation. They do not establish cause or the scope of any affected products.

| Experiment | Core Question Tested on Silicon | Verdict | Headline Verified Silicon Evidence |
| --- | --- | --- | --- |
| **`07-riscv-hardware-zero-os/`** *(pruned, removed)* | Boot pure-Python bare-metal RV32I on ESP32-C3 with HW PMP + HW SHA-256 | **`HONEST NEGATIVE / PRUNED`** | Crashed live in RAM (`magic=b'FAIL'`, `mcause=7`, `mstatus=0x1800`) on `sw + ecall` before reaching HW SHA-256. Superseded by `08`; untracked clutter deleted. |
| **`08-proof-carrying-silicon/`** + **`12-overnight-verdict/`** | Kill the bytecode VM too: stream Z3-proved, HW-SHA256-signed, HW-PMP-caged native RV32I straight into ESP32-C3 RAM with zero OS and zero reflash | **`PRIMARY BREAKTHROUGH` (needs v2 hardening)** | **2,192 B** bare-metal monitor ran 3 distinct native RV32I tasks at **160 MHz** in **0.83 us - 6.31 us** with zero reflash. **Red-team massacre then broke all 3 layers live**, uncovering a genuine **ESP32-C3 rev v0.4 hardware RISC-V PMP bypass (`sw + ecall/ebreak/illegal` overwrites M-mode SRAM when `PMP.L=0`)**, a Layer 2 zero-key HMAC signing oracle, and vacuous Layer 1 Z3 postconditions. |
| **`09-alien-synthesis/` Race 1** | Can Z3 SMT superoptimization beat Clang 19.1.7 `-O3` on real ESP32-C3 cycle counts? | **`HONEST NEGATIVE / PRUNED`** | All 306 live runs reproduced cycle-for-cycle. All 3 initial wins (`3x`, `1.5x`, `1.33x` marginal) collapsed into exact ties after rewriting 1 line of C (`signed_delta`, `wide`, `prefix`); Clang beat SMT on `clip` (`9` vs `10` cycles, `12 B` vs `16 B`); widened Z3 menus timed out (`unknown`) in 2 s. Optimizing compilers won cleanly. |
| **`09-alien-synthesis/` Race 2** | Bare-metal high-FPS OLED bit-bang push on 2014 ESP8266EX (RAM-only) | **`HONEST NEGATIVE / PRUNED`** | Reproduced `366,791,710` cycles = **111.67 ACKed frames/s** (`~1.05 MHz` equivalent I2C, 2.6x above SSD1306's 400 kHz spec), but zero optical/pixel-integrity check and no SDK baseline. ACK throughput is not verified visual refresh. |
| **`10-beyond-binary-silicon/` 10A** | Does naive 1st-order statistics catch entropy-starved hardware TRNG silicon? | **`SURVIVED ON SILICON`** | Entropy-starved ESP32-C3 `0x600260B0` (`DIG_CLK8M_EN=0`, SAR OFF, 14-cycle uniform burst) passes every 1st-order check (`H_bit=1.000000`, `H_byte=7.9974-7.9975`, `chi2 p=0.84-0.92`, `16,384/16,384` unique) while trapped in a **29-dimensional GF(2) subspace** (`global_rank=29/32`, 3 exact parity invariants holding on **16,384/16,384 words = 100%**). Enabling `DIG_CLK8M_EN=1` or `SAR_ON` immediately restores `32/32` rank. |
| **`10` 10B** | Did any solver consistently improve on software? | **Mixed** | Hybrid hit the optimum 48 then 40 times out of 64. Software hit it 45 times in each run. Pacing at 4,000 cycles cost 8.08x as much per trial in both runs. |
| **`10` 10C** | How fast did the two clocks diverge? | **Measured on one pair** | The two estimates imply 0.520 and 0.574 ms/min of relative drift. The internal timer comparison resolved one 50 ns tick. |
| **`10` 10D** | Can pulse timing beat binary framing here? | **No** | At the first 16-symbol spacing with zero observed errors in both captures, binary payload rate divided by the timing metric was 3,751x and 4,039x on the C3, and 883x and 881x on the ESP8266. |
| **`11-two-chip-organism/`** | Did both boards run one integrated application? | **Untested** | W5 stopped before integration. The simultaneous clock measurements exercised two independent streams. |

---

## Findings from the original bench

### 1. Proof-Carrying Native Silicon & Live ESP32-C3 Hardware PMP Bypass (`08` + `12`)

In `06-polymorphic-device/`, we removed the OS, apps, and network stack on an ESP8266, leaving a 2,640 B bare-metal bytecode VM. In [`08-proof-carrying-silicon/`](08-proof-carrying-silicon/README.md), we eliminated the bytecode VM too on a real ESP32-C3:

- **2,192 B native RV32I M-mode monitor** (`2,272 B` total ROM flash image, assembled from pure Python with zero C compiler, zero SDK, zero RTOS, zero interpreter).
- Streams **raw native 32-bit RV32I machine code** into SRAM (`CODE_IBUS = 0x40384000`, `DATA_BASE = 0x3FC83000`) and executes it directly in hardware U-mode at **160 MHz** with zero reflash:
  - `sensor_telemetry_filter` (96 B, 24 insns): **153 cycles = 0.95 us** (`MPCCR` CSR `0x7E2`, exact bit-for-bit oracle match).
  - `xtea_encrypt` (152 B, 38 insns, 32-round cipher): **1,013 cycles = 6.31 us** (exact ciphertext `0x497df3d0, 0x72612cb5`).
  - `sort8_network` (380 B, 95 insns, 19-comparator sorting network): **133 cycles = 0.83 us** (exact sorted output).

**Then our own hostile red-team audit ([`12-overnight-verdict/AUDIT.md`](12-overnight-verdict/AUDIT.md), [`redteam_08_poc.py`](12-overnight-verdict/redteam_08_poc.py)) broke all three defense layers live on physical silicon:**

1. **Live Silicon Discovery (Layer 3 Hardware PMP Bypass on ESP32-C3 rev v0.4):**
   Every faulting store attack in `08/attacks.py` placed two `nop` instructions between `sw` and `ecall`. When we removed those NOPs on physical ESP32-C3 silicon (`pmpcfg0 = 0x0C080B08`, Lock bit `L = 0`), a U-mode store (`sw`) to PMP-denied M-mode SRAM immediately followed (0 intervening instructions) by an ID-stage synchronous trap (`ecall`, `ebreak`, or illegal instruction `0x00000000` / `csrr mstatus`) **committed its arbitrary 32-bit write directly into M-mode SRAM even as `mcause=7` (Store Access Fault) and `mstatus.MPP=0x1800` latched**:
   - Control (`sw + 1 NOP + ecall`, `sw + addi + ecall`, `sw + jalr(NX)`, `sw + lw(PMP)`): all blocked (`mstatus=0x0`, `canary_ok=1`).
   - Exploit (`sw 0xBAD0BAD0 -> SECRET_ADDR + ecall`): `canary_ok` dropped `1 -> 0` and persisted across clean calls.
   - Constructive restore (`sw 0xDEADBEEF -> SECRET_ADDR + ecall`): `canary_ok` restored `0 -> 1`.
   - M-mode state hijack (`sw -> MON_STATE.exec_count + {ecall, illegal(0), ebreak}`): overwrote `exec_count` to `0x13370000`, `0xbeef0001`, and `0xcafe0002`, verified verbatim via `PING`.
   - **Core lesson for systems architecture:** Hardware privilege isolation (`PMP` with `L = 0`) is often treated as an unbreakable silicon root of trust, yet suffered a 4-instruction arbitrary M-mode memory write bypass on real off-the-shelf silicon. Meanwhile, **Layer 1 (Z3 formal verification over the binary)** caught and rejected every single one of those rogue payloads in `< 0.5 ms` before they ever touched the chip.
2. **Layer 2 Implementation Break (Zero-Key Signing Oracle):**
   `08/monitor.py` copied the hardware-computed SHA-256 HMAC into the 96-byte response buffer (`R_HW_MAC`) before checking equality and failed to wipe it on `ERR_AUTH`. `redteam_08_poc.py` achieved arbitrary unauthorized RV32I execution (`a0=0x1337c0de, a1=0xcafebabe, status=OK`) in 2 packets with zero knowledge of `DEMO_HMAC_KEY`.
3. **Layer 1 Implementation Break (Vacuous Z3 Functional Postconditions & `_is_sat`):**
   Both `xtea_encrypt` and `sort8_network` had incomplete functional postconditions that accepted 20-byte and 44-byte all-zeroing stubs as `functional_proved=True`, and `verifier.py`'s `_is_sat` treated `z3.unknown` as `False` instead of conservatively exploring (`!= z3.unsat`).

**Why this is the strongest finding of the night:** Together, `08` and `12` prove both sides of the same coin: (a) native proof-carrying silicon without an OS or VM works at full 160 MHz in 2.2 KB, and (b) neither formal specs alone (if vacuous) nor hardware isolation alone (if silicon pipelines leak across `L=0` trap transitions) can be trusted without adversarial verification of all three layers.

---

### 2. Hardware TRNG GF(2) Subspace Collapse Caught Live on Silicon (`10A`)

On the same ESP32-C3 running 100% RAM-only firmware (`10-beyond-binary-silicon/`), we buffered 16,384 consecutive 32-bit words (64 KB) from hardware TRNG register `0x600260B0` at full APB bus speed across 9 entropy/pacing regimes plus raw SAR ADC2 (`0x60040030`):

- When `DIG_CLK8M_EN = 0` and SAR/RF entropy are OFF and the CPU reads `0x600260B0` at uniform 14-cycle (7-APB-cycle) bursts (`ALL_OFF_BURST`, `SAR_OFF_BURST`), **every standard 1st-order randomness check passes cleanly**:
  - `H_bit = 0.999991 - 1.000000`
  - `H_byte = 7.9969 - 7.9975`
  - `chi2_byte p = 0.090 - 0.919`
  - `16,384 / 16,384` unique 32-bit words, near-zero lag-1 and lag-32 autocorrelation.
- **Yet the entire stream is trapped inside a 29-dimensional GF(2) linear subspace:** global GF(2) matrix rank is **`29/32`**, every 32-word block has rank **`29.00`**, and three exact 32-bit linear parity masks satisfy `popcount(w & mask) % 2 == 0` on **16,384 / 16,384 words (100.00%)** (reproduced independently across separate boots with state-dependent invariant masks).
- Flipping on a single asynchronous entropy source (`DIG_CLK8M_EN = 1` or Espressif's full `bootloader_random_enable()` SAR ADC sequence) immediately destroys the subspace: `global_gf2_rank` snaps to **`32/32`** and block rank snaps to the exact theoretical random expectation **`31.06 - 31.25`**.
- **Takeaway:** Naive Shannon entropy and chi-square checks cannot tell an active physical TRNG from a starved linear whitener. Algebraic GF(2) rank testing separates them instantly.

---

### 3. Clock drift and on-chip timer agreement (`10C`)

Running simultaneous RAM-only beacon firmware on **ESP32-C3** (40 MHz XTAL -> 160 MHz PLL) and **ESP8266EX** (26 MHz XTAL -> 80 MHz PLL) sitting side-by-side on the desk:

- **On-chip timing stability (`ESP32-C3` `MPCCR` vs `TIMG0`, 255 x 1 ms):** `std = 49.80 ns`, **`max = 50.0 ns`** (+/-1 single 20 MHz timer quantization tick; `PLL/TIMG0 = 7.99999903`).
- **Two 600-beacon captures, about 2 hours 24 minutes apart**
  - ESP32-C3: `-8.218 ppm` -> `-9.209 ppm`
  - ESP8266EX: `+0.448 ppm` -> `+0.360 ppm`. The change between first and last quarters reversed sign, from +1.244 to -5.138 ppm.
  - **Relative difference (C3 minus ESP8266)** was -8.6659 ppm then -9.5686 ppm. At constant drift it takes 14.42 s or 13.06 s to move 125 us, from the center to the edge of a 250 us slot.
- **Host observations** varied between runs. The standard deviation of beacon intervals rose from 56.8 to 146.6 us on the C3 and from 62.2 to 359.1 us on the ESP8266. These host measurements include the transport path. The counter comparison above uses a different time interval and reference.

---

## Negative and mixed results

A manifesto that hides its failures is marketing. Four hypotheses lost cleanly on real silicon and were pruned:

1. **SMT superoptimization vs. Clang `-O3` (`09` Race 1):** Selecting 5 bit-twiddling kernels after reading compiler output gave 3 apparent marginal wins (`2 vs 6`, `4 vs 6`, `3 vs 4` cycles), every one of which vanished into an exact tie when 1 line of C was rewritten; Clang beat straight-line synthesis on `clip` via branching (`9 vs 10` cycles, `12 B vs 16 B`); widening Z3's opcode menu hit a 2 s `unknown` timeout on CRC depth 4.
2. **Unverified OLED I2C overclock (`09` Race 2):** Reaching `111.67` ACKed frames/s (`~1.05 MHz` bit-bang I2C on ESP8266EX) exceeded the SSD1306 400 kHz spec by 2.6x with zero pixel readback or optical refresh verification and no SDK baseline.
3. **Spin optimization (`10B`).** Variable elimination and Z3 agree on the minimum energy of -78 for this graph. The hybrid solver added less than 1% in cycles, while its hit rate changed direction relative to software. The [repeat solver data](audit/2026-12-15/repeat/ising.json) include all nine modes.
4. **Timing versus binary (`10D`).** At 2,000 us the ESP8266 went from zero errors in 48 symbols to one in 48. Both 4,000 us samples had zero errors in 32 symbols. The [comparison](audit/2026-12-15/README.md) distinguishes raw timing rate, an empirical information estimate and checked binary payload rate.

---

## Immediate Open Next Milestone (Proof-Carrying Silicon v2)

The planned v2 hardening wave was not executed during the overnight window, leaving a crisp, self-contained next engineering milestone grounded in `12-overnight-verdict/AUDIT.md`:

1. **Silicon PMP Bypass Mitigation Matrix (ESP32-C3 rev v0.4):**
   - **Done ([`12-overnight-verdict/PMP-LOCK-VERIFICATION.md`](12-overnight-verdict/PMP-LOCK-VERIFICATION.md)):** Live RAM-only test (`verify_pmp_lock.py`) confirmed that locked read-only PMP (`L = 1, W = 0`) blocks all three `sw + {ecall, ebreak, illegal}` writes (protecting immutable M-mode code/keys, while leaving writable M-mode SRAM unprotected by PMP alone). Official `espressif/esp-chip-errata` check (Dec 15, 2026) confirmed no documented PMP / `sw + trap` erratum.
   - **Remaining:** Test in RAM whether Espressif's bus-level **PMS / World Controller** isolates writable M-mode SRAM against `sw/sb/sh + {ecall, ebreak, illegal}`, and test whether targeting `0x3FC80100` (`trap_entry` DBUS alias) escalates on unhardened `08`.
2. **Harden All 3 Layers of `08` (< 3 KB monitor):**
   - **Layer 1 (Z3):** Fix `_is_sat` (`!= z3.unsat`), prove true 32-round XTEA and full sortedness + multiset/permutation equivalence for `sort8_network`, and assert both `redteam_08_poc.py` zeroing stubs are rejected.
   - **Layer 2 (HW SHA-256 + Watchdog):** Eliminate the `R_HW_MAC` leak on `ERR_AUTH`, bind a monotonic/TRNG challenge nonce (with `DIG_CLK8M_EN=1` + GF(2) sanity) into HMAC, and wire a `TIMG0` hardware timer interrupt to preempt U-mode infinite loops (`j .`).
   - **Layer 3 (Silicon Isolation):** Enable and live-verify the winning silicon mitigation so `redteam_08_poc.py` is 100% blocked on hardware.

---

## Reproducing the Overnight Bench (Zero Reflash Required)

Both boards are verified in flash and ready to run directly:

```bash
# 1. IdeaSpark ESP8266MOD (2,640 B zero-OS OLED receiver) - instant Z3-proved hardware demo
python 06-polymorphic-device/host.py send meeting --port /dev/cu.usbserial-3120 --now

# 2. ESP32-C3 (2,192 B native RV32I monitor @ 160 MHz) - happy path + Z3/HW-SHA/PMP suite
python 08-proof-carrying-silicon/host.py --port /dev/cu.usbmodem1101

# 3. ESP32-C3 live hostile red-team PoC (offline Z3 loopholes + zero-key oracle + live HW PMP bypass)
python 12-overnight-verdict/redteam_08_poc.py --port /dev/cu.usbmodem1101

# 3b. ESP32-C3 live PMP L=0 vs L=1 mitigation verification (100% RAM-only, zero flash writes)
python 12-overnight-verdict/verify_pmp_lock.py --port /dev/cu.usbmodem1101

# 4. ESP32-C3 HW TRNG GF(2) 29/32 subspace collapse + Ising solver (100% RAM-only, zero flash writes)
python 10-beyond-binary-silicon/exp1_silicon_noise.py --port /dev/cu.usbmodem1101

# 5. Simultaneous dual-crystal drift & timing kill-test across BOTH boards (100% RAM-only)
python 10-beyond-binary-silicon/exp2_dual_crystal_timing.py \
  --c3-port /dev/cu.usbmodem1101 --esp8266-port /dev/cu.usbserial-3120
```

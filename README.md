# lets-break-computer-science

> Most of the last 70 years of Computer Science above physics is stacked UX for human working memory.
>
> What happens when we move universality from **runtime** to **synthesis time** - compiling human intent directly into minimal, formally verified machines without an OS, apps, or a human-readable middle - and then red-team every claim on real physical silicon?

We test which parts of an application can move from a running system into a generated program. The repository includes proofs, emulators, hardware observations and failed experiments. Each type of evidence answers a different question.

**Start with the [overnight evidence audit](audit/2026-12-15/README.md).** It pairs the first measurements with the repeat, records three interrupted stages, and includes a Python checker that needs no boards. The [campaign report](OVERNIGHT-2026-12-15.md) gives the original research context.

The hardware protection observations come from a single bench. Independent confirmation, root cause and the scope of any product impact remain open.

---

## Headline Physical Silicon Findings

1. **Killing the OS, Apps, and Bytecode VM (`06` + `08`):**
   - On **ESP8266EX** (`06-polymorphic-device/`), a single **2,640-byte** zero-OS receiver switches live between Z3-proved 32 B and 192 B OLED/LED machines with zero reflash (versus a 119.4 MB Linux/Docker/Python/SQLite/HTTP baseline).
   - On **ESP32-C3** (`08-proof-carrying-silicon/`), we killed the bytecode VM too: a **2,192-byte** bare-metal RV32I M-mode monitor (`2,272 B` ROM image, zero C compiler, zero SDK, zero RTOS, zero interpreter) executes Z3-verified, hardware-SHA256-signed, raw native RV32I machine code directly at **160 MHz** inside hardware RISC-V PMP (`0.83 us - 6.31 us` per task, zero reflash).
2. **Live ESP32-C3 Hardware RISC-V PMP Bypass & Full 3-Layer Red-Team Audit (`12`):**
   - Hostile testing (`12-overnight-verdict/redteam_08_poc.py`) broke all three layers of unhardened `08` live on physical silicon, uncovering an **ESP32-C3 rev v0.4 hardware RISC-V PMP bypass**: with `PMP.L = 0`, a U-mode store (`sw`) to PMP-denied M-mode SRAM immediately followed (0 intervening instructions) by an ID-stage trap (`ecall`, `ebreak`, or illegal opcode) **commits an arbitrary 32-bit write directly into M-mode SRAM** (`SECRET_ADDR` canary and `MON_STATE.exec_count` overwritten and verified via `PING`) even as `mcause=7` latches.
   - **Follow-up `PMP.L = 1` verification & errata check ([`PMP-LOCK-VERIFICATION.md`](12-overnight-verdict/PMP-LOCK-VERIFICATION.md)):** Locking a read-only PMP entry (`L = 1, W = 0`) blocked all three `sw + {ecall, ebreak, illegal}` writes live on physical silicon (`verify_pmp_lock.py`, RAM-only), confirming that the ID-stage trap raises privilege before the store commits. `PMP.L = 1` protects immutable M-mode memory (code/keys), but cannot protect writable M-mode SRAM (stack/state) because M-mode itself needs `W = 1` - requiring bus-level World Controller / PMS and/or pre-execution Z3 verification. Checked against `espressif/esp-chip-errata` on Dec 15, 2026 (lists `CPU-863`, `RMT-897`, `ADC-183`, `ADC-270`; no PMP / `sw + trap` erratum documented).
   - **Z3 formal verification over the binary rejected every single bypass payload in `< 0.5 ms` before it touched the chip**, while the audit also caught a Layer 2 MAC-leak signing oracle and vacuous Layer 1 Z3 postconditions (setting up v2 hardening as the next milestone).
3. **Hardware TRNG GF(2) Subspace Collapse Caught Live on Silicon (`10`):**
   - Entropy-starved ESP32-C3 hardware TRNG (`0x600260B0`, `DIG_CLK8M_EN=0`, SAR OFF, 14-cycle uniform bursts) passes every 1st-order randomness check (`H_bit = 1.000000`, `H_byte = 7.9974-7.9975`, `chi2 p = 0.84-0.92`, `16,384/16,384` unique words) while trapped inside a **29-dimensional GF(2) subspace** (`global_rank = 29/32`, 3 exact parity invariants holding on **16,384/16,384 words = 100%**). Enabling a single physical entropy source immediately restores `32/32` rank.
4. **Clock drift on two boards (`10`)**
   - The relative frequency estimates were -8.6659 and -9.5686 ppm. At those rates a clock would move from the center to the edge of a 250 us slot in 14.42 and 13.06 seconds. Two counters on the C3 agreed to within one 50 ns reference tick in these captures.

---

## Repository Map (Live & Reproducible)

### Foundations, x86 Bare-Metal, RTL & Physical Bounds
1. **[`00-physics-map/`](00-physics-map/README.md)** - First-principles map of physical computation substrates (`01-physical-substrates.md`), audit of 12 foundational CS & hardware pillars (`02-sacred-assumptions.md`), hostile cross-critiques (`03a`, `03b`), and synthesis.
2. **[`01-delete-the-middle/boot-sector-calendar/`](01-delete-the-middle/boot-sector-calendar/README.md)** - 512-byte x86 boot-sector calendar (201 B code + 236 B schedule). Boots on real SeaBIOS with zero OS, reads hardware RTC, writes VGA text memory, sets the next alarm, and executes `HLT` (`0.0 mIPS` idle).
3. **[`05-from-physics/`](05-from-physics/README.md)** - Formal proofs, real-chip reanalyses, and hardware builds:
   - [`live-calendar/`](05-from-physics/live-calendar/README.md) - 512-byte editable x86 calendar with 2 hardware interrupts (RTC + PS/2 keyboard) and zero software register spills.
   - [`durable-calendar/`](05-from-physics/durable-calendar/README.md) - 1,536-byte x86 calendar surviving 25 forced QEMU crashes mid-write across a 13-byte persistent medium, with live schema migration.
   - [`fpga/`](05-from-physics/fpga/README.md) - Synthesized & Z3-verified Verilog RTL (`iCE40 HX8K`, zero CPU, 8x fewer enabled RAM read ports).
   - [`rram/`](05-from-physics/rram/README.md), [`noise/`](05-from-physics/noise/README.md), [`energy/`](05-from-physics/energy/README.md), [`geometry/`](05-from-physics/geometry/README.md), [`one-bit/`](05-from-physics/one-bit/README.md) - Real Ember RRAM chip measurements, 3.44M ICPE memory power scans, adaptive zero-error read proofs, and exact communication/storage bounds.
   - [`laborator.html`](05-from-physics/laborator.html) - Standalone offline interactive lab with 6 experiments.

### Physical Dual-Board Silicon Bench (`ESP8266EX` + `ESP32-C3`)
4. **[`06-polymorphic-device/`](06-polymorphic-device/README.md)** - Zero-OS polymorphic device on physical **IdeaSpark ESP8266MOD** (2,640 B bare-metal receiver + Z3 safety verifier + pixel-exact offline emulator [`oled.html`](06-polymorphic-device/oled.html) + [`COMPARISON.md`](06-polymorphic-device/COMPARISON.md) + verified hardware run photos).
5. **[`08-proof-carrying-silicon/`](08-proof-carrying-silicon/README.md)** - Zero-OS, zero-VM native RV32I proof-carrying execution on physical **ESP32-C3** (2,192 B M-mode monitor @ 160 MHz, Z3 over RV32I semantics, hardware SHA-256 HMAC, hardware RISC-V PMP, verbatim silicon transcript [`live-silicon-transcript.txt`](08-proof-carrying-silicon/live-silicon-transcript.txt)). *Note: see `12-overnight-verdict/` for live red-team breaks requiring v2 hardening.*
6. **[`09-alien-synthesis/`](09-alien-synthesis/README.md)** - *(Honest Negative / Pruned)* Bounded Z3 superoptimization vs. Clang 19.1.7 `-O3` across 306 live ESP32-C3 runs (all 3 wins collapsed to ties on 1-line C rewrites; Clang won on branching `clip`) + RAM-only 111.67 ACKed fps ESP8266 OLED overclock (unverified visually, no SDK baseline).
7. **[`10-beyond-binary-silicon/`](10-beyond-binary-silicon/README.md)** - Spin optimization, sample statistics and clock measurements. The hybrid solver changed rank between runs. Binary framing beat every pulse timing setting on both links. See the [paired evidence](audit/2026-12-15/README.md).
8. **[`12-overnight-verdict/`](12-overnight-verdict/AUDIT.md)** - Hostile red-team audit, live hardware reproduction across both chips, ruthless branch pruning, standalone live PoC ([`redteam_08_poc.py`](12-overnight-verdict/redteam_08_poc.py)), and RAM-only `PMP.L = 1` mitigation verification + official errata check ([`PMP-LOCK-VERIFICATION.md`](12-overnight-verdict/PMP-LOCK-VERIFICATION.md), [`verify_pmp_lock.py`](12-overnight-verdict/verify_pmp_lock.py)).

### Geometrie stavů, paměť a chování hmoty (v češtině)
9. **[`13-calendar-from-behavior/`](13-calendar-from-behavior/CTI.md)** — Kolik bitů stojí čas? Odvození hranice 11 bitů (`8 dat + 3bitový ukazatel`) z čistého chování při max. 1 změně na operaci, 60× exploze logiky na FPGA bez ukazatele (`31 → 1 813 LUT`), interaktivní ukázka [`kalendar.html`](13-calendar-from-behavior/kalendar.html).
10. **[`14-state-geometry/`](14-state-geometry/README.md)** — Odstranění předpokladu binární buňky: 8 konečných přímek nestačí nikdy / 9 stačí ([`DUKAZ.md`](14-state-geometry/DUKAZ.md)), přesná mez 10 pro 3polohové přímky s RUP/SAT certifikáty ([`TROJICE.md`](14-state-geometry/TROJICE.md)), topologické vynucení ukazatele na 5 kruzích ([`PET.md`](14-state-geometry/PET.md)), fyzikální limit sinusových jamek ([`HMOTA.md`](14-state-geometry/HMOTA.md)) a jeho prolomení 3. harmonickou ve tvaru jamky ([`TVAR.md`](14-state-geometry/TVAR.md)), jeden nosič v 256 jamkách a 1 277 průchodech ([`CASTICE.md`](14-state-geometry/CASTICE.md)), plus 8 interaktivních HTML laboratoří a [`experiment-14.pdf`](14-state-geometry/experiment-14.pdf).

### Zero-OS x86-64 AVX AI & Gigabit Ethernet uzel (Lenovo M92p, v češtině)
11. **[`15-zero-os-x86-datacenter/`](15-zero-os-x86-datacenter/README.md)** — Holý 64bitový x86-64 křemík (Intel Core i5-3470T @ 2,90 GHz, 0 OS, 0 Linuxu, 0 TCP/IP, 0 přerušení `cli`): **15A** (`zero_os_ai.c`, 38 KiB) měří fyzickou paměťovou zeď přes hardwarový RAPL (`L1D 107 pJ/B` vs `DDR3 762 pJ/B`), ověřuje `atg-radix` 5 tritů/bajt (`3^5 = 243 ≤ 256`, `err=0`) na `10,70 GMAC/s` (`914 pJ/MAC`, 2,85× rychleji a 3,51× úsporněji než AVX FP32) a 10,49M 4vrstvý Transformer v 3 MiB L3 na `837,39 tok/s` (`11,47 mJ/tok`, 3 µs jitter). **15B** (`zero_os_node.c`, 24,7 KiB) přidává vlastní DMA ovladač gigabitové síťovky Intel 82579LM (se živým Intel ME/AMT): PING na M92p `0,5 µs` (`med RTT 181,8 µs` přes macOS), `2048×2048` GEMV po síti `1 820 RPC/s` (`7,63 GMAC/s`) a 10,49M Transformer po drátě `724,36 tok/s`. **15C** (`zero_os_llm.c`, 37,6 KiB) nahrazuje syntetické váhy skutečným natrénovaným **7,88M BitNet b1.58 LLM** (`2,16 MiB` v `atg-radix`, 100 % v `3 MiB` L3, TinyStories `val_loss = 1,5704` / `ppl = 4,81`): upload vah po UDP za `525 ms` (`CRC32 = 0x2a9820a4`), **5/5 = `593/593` tokenů 100 % exact match** proti PyTorch/NumPy a živý streaming anglických příběhů po Gigabit Ethernetu rychlostí **`838,7 tok/s`** (`11,45 mJ/tok` RAPL).
12. **[`18-cas-v-registrech/`](18-cas-v-registrech/README.md)** — **Čas v registrech: přenositelné pokračování napříč architekturami (Apple Silicon arm64 ↔ holé 2012 x86-64 Lenovo M92p bez OS).** Mac začne příběh (`109` tokenů), proces zanikne a uloží jen **`192 B`** (12 B hlavička + `128 × 11` bitů historie ID + 4 B CRC32, tj. **4 096× méně** než `786 432 B` živé KV cache). Holé Lenovo M92p naváže ze 192 B (`+43` tokenů, `252 B`) a nový proces na Macu příběh dokončí (`+23` tokenů, `283 B`) — **`175/175` tokenů shodných znak po znaku** s nepřerušeným během (včetně předání uprostřed věty), plus `5/5` referencí (`395` tokenů po předání, `144/144` shodných CRC32). K tomu vektorový prefill přes čas v AVX registrech (`lanes.inc` — 4/8 pozic naráz v L1D tabulce `atg-radix` + vynechání nepozorovatelného konce 6. vrstvy): při 128 známých ID klesá čas na čipu **`2,74×`** (`128,46 → 46,86 ms`), energie CPU pouzdra o **`64 %`** (`1 234,5 → 442,3 mJ` RAPL) a čekání člověka po kabelu **`3,44×`** (`169,44 → 49,29 ms`). Ověřeno přes **`712 458 240` bajtů KV cache s 0 rozdíly** (základní sada + pokrytí délek `1..255`), negativní kontrola 1 bitu dává `197 996` rozdílů.

---

## The Honest Boundary (What Survived Every Attack)

Removing human-facing layers does not repeal physics or security engineering. Across all 12 experiments and hostile audits, four boundaries proved irreducible:

- **Physical noise, entropy & information geometry:** Digital restoration, word/cache-line geometry, binary framing over jittery links (`881x - 4,039x` over timing), and algebraic GF(2) verification of hardware entropy sources remain load-bearing.
- **Optimizing compilers on standard ISA kernels:** Local SMT synthesis does not easily beat modern `-O3` compilers once source idioms are clean or branches help.
- **Defense-in-depth cannot trust any single layer blindly:** Unlocked hardware isolation (`PMP.L = 0`) failed on real silicon under `sw + ID-stage trap`; authentication failed when error paths leaked computed MACs; formal verification failed where functional postconditions were vacuous.
- **Formal verification becomes mandatory, not optional**, once humans stop reading the middle - and the specifications themselves must be tested adversarially with negative stubs.

## Status

Open research playground started December 14, 2026. All hardware runs use reversible flash or RAM-only ROM boot (`zero eFuses touched`).

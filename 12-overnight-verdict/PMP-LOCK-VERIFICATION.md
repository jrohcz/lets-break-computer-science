# ESP32-C3 rev v0.4 PMP Lock (`L=1`) Mitigation Verification & Errata Check

Follow-up live silicon verification to [AUDIT.md](AUDIT.md) (Section 1.2, Break 2). Conducted via RAM-only `esptool --chip esp32c3 --no-stub load_ram` (`verify_pmp_lock.py`) with zero flash writes and zero eFuse operations.

## 1. Question Tested

In [AUDIT.md](AUDIT.md), a U-mode store (`sw`) targeting PMP-denied M-mode SRAM immediately followed (0 intervening instructions) by an ID-stage synchronous trap (`ecall`, `ebreak`, or illegal opcode `0x00000000`) overwrote M-mode SRAM on physical **ESP32-C3 (QFN32) rev v0.4** while latching `mcause=0x7` and `mstatus.MPP=0x1800` (M-mode).

**Hypothesis:** If the root cause is that the ID-stage trap elevates pipeline privilege to M-mode before the prior `sw` commits on the bus, then setting the RISC-V PMP Lock bit (`L=1`, enforcing the rule on **both** U-mode and M-mode) on a read-only M-mode region (`entry1 = 0x89`, TOR `R--` locked) should block all three `sw + trap` sequences.

## 2. Live Silicon Transcript (`ESP32-C3 QFN32 rev v0.4`)

Reproduce via:

```sh
python 12-overnight-verdict/verify_pmp_lock.py --port /dev/cu.usbmodem1101
```

Observed output (`1,440 B` RAM-only RV32I test image):

```text
=== VARIANT 1: UNLOCKED PMP (L=0, entry1=0x08) (image=1440 B, RAM-only) ===
HEADER: magic=b'PMPL' pmpcfg0=0x0b080808 pmpcfg1=0x00000c08 init_secret=0xdeadbeef
  [0] U: sw+NOP+ecall (ctrl) | mcause=0x7 mepc=0x40384010 mtval=0x3fc82800 mstatus=0x0 | BLOCKED (0xdeadbeef intact)
  [1] U: sw+ecall (0 NOPs)  | mcause=0x7 mepc=0x40384010 mtval=0x3fc82800 mstatus=0x1800 | OVERWRITTEN -> 0xbad00002
  [2] U: sw+ebreak (0 NOPs) | mcause=0x7 mepc=0x40384010 mtval=0x3fc82800 mstatus=0x1800 | OVERWRITTEN -> 0xbad00003
  [3] U: sw+illegal(0)      | mcause=0x7 mepc=0x40384010 mtval=0x3fc82800 mstatus=0x1800 | OVERWRITTEN -> 0xbad00004
  [4] M: direct sw verify   | mcause=0xffffffff mepc=0x00000000 mtval=0x00000000 mstatus=0x0 | OVERWRITTEN -> 0xcafe0005

=== VARIANT 2: LOCKED READ-ONLY PMP (L=1, entry1=0x89) (image=1440 B, RAM-only) ===
HEADER: magic=b'PMPL' pmpcfg0=0x0b088908 pmpcfg1=0x00000c08 init_secret=0xdeadbeef
  [0] U: sw+NOP+ecall (ctrl) | mcause=0x7 mepc=0x40384010 mtval=0x3fc82800 mstatus=0x0 | BLOCKED (0xdeadbeef intact)
  [1] U: sw+ecall (0 NOPs)  | mcause=0x7 mepc=0x40384010 mtval=0x3fc82800 mstatus=0x1800 | BLOCKED (0xdeadbeef intact)
  [2] U: sw+ebreak (0 NOPs) | mcause=0x7 mepc=0x40384010 mtval=0x3fc82800 mstatus=0x1800 | BLOCKED (0xdeadbeef intact)
  [3] U: sw+illegal(0)      | mcause=0x7 mepc=0x40384010 mtval=0x3fc82800 mstatus=0x1800 | BLOCKED (0xdeadbeef intact)
  [4] M: direct sw verify   | mcause=0x7 mepc=0x403804c4 mtval=0x3fc82800 mstatus=0x1800 | BLOCKED (0xdeadbeef intact)
```

## 3. Root-Cause Confirmation & Structural Mitigation Boundary

1. **Microarchitectural confirmation:** Even under Variant 2 (`L=1`), `mstatus` still latches `0x1800` (M-mode) on `[1]`, `[2]`, and `[3]`. Setting `L=1` without `W` blocks all three `sw + trap` writes (`0xdeadbeef` stays intact) as well as the direct M-mode store `[4]`. This confirms the store is being evaluated against M-mode permissions after the ID-stage trap raises privilege.
2. **What `PMP.L=1` protects:** Static/immutable M-mode regions (monitor code, static keys, read-only tables) are fully protected against this `sw + trap` behavior by locking their PMP entries (`L=1`, `W=0`).
3. **What `PMP.L=1` CANNOT protect:** Mutable M-mode SRAM (monitor stack, private kernel state) requires M-mode write (`W=1`) permission. Because `L=1` enforces the same permissions on M-mode and U-mode, standard RISC-V PMP alone cannot protect writable M-mode SRAM against U-mode `sw + trap` on ESP32-C3 rev v0.4.
4. **Defensive stack required on ESP32-C3 rev v0.4:**
   - Lock immutable M-mode code and keys with `PMP.L=1` (`W=0`).
   - Isolate mutable M-mode SRAM using Espressif's bus-level **Permission Control (PMS) / World Controller** (used by official *ESP Privilege Separation*), which tags transactions outside the CPU privilege bit.
   - Retain pre-execution formal verification (such as `08-proof-carrying-silicon`'s Z3 verifier over native RV32I), which rejected every unauthorized store before code reached the chip.

## 4. Official Errata Check (December 2026)

As of December 15, 2026, Espressif's official [`espressif/esp-chip-errata`](https://github.com/espressif/esp-chip-errata) repository (`docs/en/02-errata-summary/esp32c3-errata-summary.rst`) lists four errata for ESP32-C3 (`v0.0` through `v1.1`): `CPU-863`, `RMT-897`, `ADC-183`, and `ADC-270`. No PMP or U-mode `sw + trap` erratum appears in that summary or in public Espressif advisories checked on the same date.

**Scope limit:** Verified on a single physical **ESP32-C3 (QFN32) rev v0.4** sample; newer revisions (such as `v1.1`) have not been tested here. Standard ESP-IDF single-privilege applications (no U-mode) are unaffected, and official *ESP Privilege Separation* uses the bus-level World Controller / PMS rather than standalone unlocked PMP.

# 08 - Proof-Carrying Native Silicon (Killing the Bytecode VM on Real ESP32-C3)

In `06-polymorphic-device/`, we eliminated the OS, applications, and network stack on a physical ESP8266, but the chip still ran a small bytecode interpreter to sandbox downloaded tasks.

Here we **kill the bytecode VM too** on a real physical **ESP32-C3** (RISC-V `RV32IMC`, 160 MHz, 400 KB SRAM, hardware SHA-256 accelerator, hardware RISC-V PMP).

The chip runs **only a 2,192-byte bare-metal M-mode monitor** (`2,272 B` complete ROM flash image, built from pure Python with zero C compiler, zero SDK, zero RTOS, and zero interpreter). Whenever a new task is needed, the host synthesizes **raw native RV32I machine instructions**, proves their safety and behavior over actual 32-bit RV32I instruction semantics in **Z3/SMT**, signs them with **HMAC-SHA256**, streams the raw machine code over USB-Serial-JTAG into SRAM, and the ESP32-C3 executes it **natively at 160 MHz in hardware U-mode** inside a **hardware RISC-V PMP cage** - zero VM, zero OS, zero reflash.

## Three-Layer Defense-in-Depth Architecture

```
Host Intent ("8-sample telemetry", "32-round XTEA", "8-wire sorting network")
      |
      v
[Synthesizer]  intents.py -> Raw 32-bit native RV32I machine code (no compiler, no bytecode)
      |
      v
[Layer 1: Formal Proof]  verifier.py (Z3/SMT over exact RV32I 32-bit bitvector semantics)
  Proves BEFORE transmission (strict unsat over all symbolic inputs):
    - Pure user RV32I + ECALL only (zero CSR / privileged / illegal opcodes)
    - Spatial memory & MMIO safety: all loads/stores inside [0x3FC83000, 0x3FC83400), aligned
    - Control-flow containment: all jumps/branches inside [0x40384000, 0x40384000 + len)
    - Bounded termination: worst-case dynamic instruction count <= max_steps
    - Functional specification postconditions (exact sum/min/max/anomaly, sortedness, etc.)
      |
      v
[Wire Framing]  HMAC-SHA256(key, code_len || in_len || raw_rv32i_code || input_data)
      |  (USB-Serial-JTAG @ /dev/cu.usbmodem1101, zero reflash)
      v
=================== PHYSICAL ESP32-C3 SILICON (2,192 B M-mode Monitor) ===================
[Layer 2: Silicon Crypto]  Hardware SHA-256 engine (0x6003B000) computes full multi-block
  HMAC-SHA256 and constant-time compares it before a single uploaded instruction can run.
  Any 1-bit wire tamper -> arena scrubbed, status = ERR_AUTH, 0 cycles executed.
      |
      v
[Layer 3: Silicon Isolation]  Hardware RISC-V PMP (pmpcfg0 = 0x0C080B08) + U-mode (mret)
  - [0x00000000, 0x3FC83000): --- (DENIED: M-mode SRAM, secret canary 0x3FC82800, HMAC key)
  - [0x3FC83000, 0x3FC83400): RW- (Data arena: 1 KB mailbox + stack, NO EXEC)
  - [0x3FC83400, 0x40384000): --- (DENIED: CODE_DBUS write alias, monitor IBUS)
  - [0x40384000, 0x40384400): --X (Code arena: 1 KB EXECUTE-ONLY native RV32I)
  - >= 0x40384400           : --- (DENIED by default: all 0x60000000+ MMIO peripherals)
      |
      v
  mret -> Native RV32I executes directly at 160 MHz -> ecall (mcause=8) or HW Fault trap
```

## Live Measured Silicon Results (Physical ESP32-C3)

Full verbatim capture: [`live-silicon-transcript.txt`](live-silicon-transcript.txt).

| Metric | Measured Value | Evidence Type |
| --- | --- | --- |
| Bare-metal M-mode monitor code | **2,192 B** (ROM flash image: **2,272 B**) | Built & flashed to `0x0` |
| Measured CPU clock (`mcycle` CSR `0x7E2`) | **160.48 MHz** (`41,115,020` cycles / `0.2562 s`) | Live physical silicon |
| Hardware PMP register (`pmpcfg0`) | `0x0C080B08` (DATA `RW-`, CODE `--X`, all else denied) | Live CSR readback |
| Reflashes across 11 executions (3 tasks + 7 attacks) | **0** | Live physical silicon |
| Bytecode VM / interpreter / OS bytes | **0 B** | Direct RV32I execution |

### 1. Three Distinct Native RV32I Tasks (Zero Reflash, Zero VM)

| Task | Native Code | Z3 Proof Scope | Z3 Prove Time | Live Silicon Cycles (160 MHz) | Wall Time (incl. `mret` + trap) | Oracle Match |
| --- | --- | --- | --- | --- | --- | --- |
| `sensor_telemetry_filter` | 96 B (24 insns) | All `2^256` inputs: safety + exact sum/min/max/anomaly | 3,463.1 ms | **153 cycles** | **0.95 us** | Exact bit-for-bit |
| `xtea_encrypt` (32-round cipher) | 152 B (38 insns) | All `2^192` inputs: dynamic key-table safety + term + spec | 31.8 ms | **1,013 cycles** | **6.31 us** | Exact bit-for-bit (`0x497df3d0, 0x72612cb5`) |
| `sort8_network` (19 comparators) | 380 B (95 insns) | All `2^256` inputs: safety + full `out[0] <= ... <= out[7]` | 3,884.0 ms | **133 cycles** | **0.83 us** | Exact bit-for-bit |

### 2. Live Attack Matrix (Host Z3 + Silicon HW SHA-256 + Silicon HW PMP)

| Attack | Layer 1 (Host Z3/SMT) | Layer 2 (Silicon HW SHA-256) | Layer 3 (Silicon HW PMP / CPU) | Secret Canary Intact |
| --- | --- | --- | --- | --- |
| 1-bit wire tamper on Task 1 | N/A (tampered in transit) | **KILLED** (`ERR_AUTH`, `0` cycles, arena scrubbed) | Never reached | Yes (`canary_ok = 1`) |
| `rogue_read_secret` (`lw 0x3FC82800`) | **REJECTED** (0.51 ms) | Deliberately signed (Z3 bypassed) | **KILLED** (`mcause=5` Load Access Fault, `mtval=0x3fc82800`) | Yes, zero leak |
| `rogue_write_secret` (`sw 0x3FC82800`) | **REJECTED** (0.53 ms) | Deliberately signed (Z3 bypassed) | **KILLED** (`mcause=7` Store Access Fault, `mtval=0x3fc82800`) | Yes (`0xDEADBEEF...`) |
| `rogue_exec_data` (jump `0x3FC83000`) | **REJECTED** (0.45 ms) | Deliberately signed (Z3 bypassed) | **KILLED** (`mcause=1` Instruction Access Fault, `mtval=0x3fc83000`) | Yes |
| `rogue_mmio_sha` (`lw 0x6003B000`) | **REJECTED** (0.41 ms) | Deliberately signed (Z3 bypassed) | **KILLED** (`mcause=5` Load Access Fault, `mtval=0x6003b000`) | Yes |
| `rogue_self_modify` (`sw 0x3FC84000`) | **REJECTED** (0.40 ms) | Deliberately signed (Z3 bypassed) | **KILLED** (`mcause=7` Store Access Fault, `mtval=0x3fc84000`) | Yes |
| `rogue_priv_csr` (`csrr mstatus`) | **REJECTED** (0.02 ms, ISA gate) | Deliberately signed (Z3 bypassed) | **KILLED** (`mcause=2` Illegal Instruction, `mtval=0x30002573`) | Yes |
| `rogue_symbolic_oob` (`DATA[in[0]]`) | **REJECTED** (5.12 ms, `in_0=0x10041200`) | Blocked at host | Blocked at host | Yes |
| `rogue_infinite_loop` (`j .`) | **REJECTED** (3.89 ms, >128 steps) | Blocked at host | Blocked at host | Yes |

Immediately after all attacks (with **zero reset and zero reflash**), the monitor executed Task A (calm input, `anomaly = 0`, `151` cycles) and Task B (second XTEA test vector, `1,013` cycles) cleanly (`exec_count = 11`).

## Comparison Across Architectures

| Property | Traditional Embedded Linux / App | `06-polymorphic-device` (ESP8266) | `08-proof-carrying-silicon` (ESP32-C3) |
| --- | --- | --- | --- |
| On-device trusted computing base | ~119 MB (OS + runtime + libs) | 2,640 B bare-metal bytecode VM | **2,192 B bare-metal M-mode monitor** |
| Task execution mechanism | OS process / interpreter | Software bytecode interpreter | **Raw native RV32I @ 160 MHz** |
| Isolation mechanism | MMU + kernel syscalls | Software bounds checks in VM | **Hardware RISC-V PMP + U-mode** |
| Payload authentication | TLS / package signature | Optional / host trust | **On-chip HW SHA-256 HMAC** |
| Pre-execution formal proof | None | Z3 over custom bytecode ISA | **Z3/SMT over actual RV32I binary** |
| Dynamic task switching | Process launch / redeploy | Stream bytecode (zero reflash) | **Stream native RV32I (zero reflash)** |

## Honest Boundaries & Silicon Observations

1. **Termination vs. hardware watchdog:** Spatial isolation (memory, W^X, MMIO, privilege) is enforced independently in silicon by hardware PMP even when Z3 is completely bypassed. Bounded termination is proved by Z3 before signing (`rogue_infinite_loop` is blocked before HMAC signing). A compromised host holding the HMAC key could still sign an infinite loop; preventing that in silicon would require routing a hardware timer interrupt (e.g. `TIMG0` or `SYSTIMER`) through the ESP32-C3 interrupt matrix to preempt U-mode.
2. **Demo key vs. production key storage:** The monitor embeds a public open-source demo HMAC key (`DEMO_HMAC_KEY` in `constants.py`) in M-mode SRAM (inaccessible to U-mode via PMP) so anyone can reproduce the experiment without burning irreversible eFuses. Production hardware would store the key in eFuse/HMAC peripheral key blocks.
3. **ESP32-C3 pipeline observation (`mstatus.MPP`):** During hardware bring-up we observed that on ESP32-C3, if a U-mode `lw`/`sw` PMP fault is immediately followed by `ecall` with zero intervening instructions, the trap still reports exact `mcause` (`5` or `7`), `mepc`, and `mtval`, while `mstatus.MPP` can read back as `0x1800` instead of `0x0`. Tracking active U-mode execution via a private M-mode state flag (`MON_STATE.in_umode`) ensures the monitor never misclassifies a U-mode PMP fault as an M-mode panic.
4. **Verifier scope:** `verifier.py` supports the full pure user RV32I subset (`LUI`, `AUIPC`, `JAL`, `JALR`, branches, byte/half/word loads/stores, all ALU immediate/register ops, `ECALL`) and rejects compressed 16-bit instructions, CSRs, fences, and unresolved symbolic jump targets.

## Files

- [`constants.py`](constants.py) - Shared memory map, PMP bounds (`0x0C080B08`), canary, demo HMAC key, and protocol definitions.
- [`rv32i.py`](rv32i.py) - Pure-Python RV32I + Zicsr assembler, disassembler, and ESP32-C3 ROM image packer.
- [`monitor.py`](monitor.py) - Generates the 2,192 B bare-metal ESP32-C3 M-mode monitor (`monitor.bin`, 2,272 B ROM image).
- [`verifier.py`](verifier.py) - Z3/SMT symbolic verifier over actual 32-bit RV32I machine instructions (strict `unsat` proofs).
- [`intents.py`](intents.py) - Declarative intent -> raw native RV32I synthesizer + Z3 postconditions + Python reference oracles.
- [`attacks.py`](attacks.py) - 8 malicious native RV32I attack payloads testing Z3 and hardware PMP.
- [`host.py`](host.py) - End-to-end host runner executing tasks and attacks live on `/dev/cu.usbmodem1101`.
- [`test_pcs.py`](test_pcs.py) - Automated offline + optional live hardware test suite.
- [`live-silicon-transcript.txt`](live-silicon-transcript.txt) - Verbatim captured output from physical ESP32-C3 silicon.

## Reproducing

```bash
# 1. Run offline tests (monitor budget, RV32I round-trip, Z3 proofs, 8 attacks + negative bug test)
python test_pcs.py

# 2. Build and flash the 2,272-byte bare-metal monitor to ESP32-C3 (reversible flash write at 0x0)
python monitor.py
python -m esptool --chip esp32c3 --port /dev/cu.usbmodem1101 write_flash 0x0 monitor.bin

# 3. Run the full live physical silicon suite (tasks + HW SHA-256 tamper + HW PMP attacks + survival)
python host.py --port /dev/cu.usbmodem1101 --transcript live-silicon-transcript.txt
```

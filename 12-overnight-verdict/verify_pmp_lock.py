"""RAM-only defensive mitigation test: unlocked PMP (L=0) vs locked read-only PMP (L=1).

Verifies on physical ESP32-C3 silicon whether setting the RISC-V PMP Lock bit (L=1, R=1, W=0, X=0)
blocks U-mode store instructions immediately followed by an ID-stage synchronous trap
(ecall, ebreak, or illegal instruction) from modifying protected M-mode SRAM.

Zero flash writes, zero eFuse writes. Uses esptool --no-stub load_ram only and resets
the board cleanly afterwards.
"""
from __future__ import annotations

import argparse
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import serial

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "08-proof-carrying-silicon"))
from rv32i import RV32I, pack_esp32c3_rom  # noqa: E402

MON_BASE    = 0x4038_0000
TRAP_VEC    = 0x4038_0100
SECRET_ADDR = 0x3FC8_2800
RESULT_BUF  = 0x3FC8_2900
MON_STACK   = 0x3FC8_2F00
DATA_BASE   = 0x3FC8_3000
CODE_DBUS   = 0x3FC8_4000
CODE_IBUS   = 0x4038_4000

RTC_CNTL = 0x6000_8000
TIMG0    = 0x6001_F000
TIMG1    = 0x6002_0000
USB_BASE = 0x6004_3000


def build_test_image(lock_secret: bool) -> bytes:
    """Assemble a 1,440-byte RAM-only ESP32-C3 RV32I test image."""
    r = RV32I(MON_BASE)

    r.csrw(0x300, 0)
    r.li("t0", TRAP_VEC)
    r.csrw(0x305, "t0")

    # Disable RTC WDT, Super WDT, TIMG0 WDT, TIMG1 WDT
    r.li("t0", RTC_CNTL)
    r.li("t1", 0x50D83AA1)
    r.sw("t1", "t0", 0xA8)
    r.sw(0, "t0", 0x90)
    r.sw(0, "t0", 0xA8)
    r.li("t1", 0x8F1D312A)
    r.sw("t1", "t0", 0xB0)
    r.li("t1", 0xC0000000)
    r.sw("t1", "t0", 0xAC)
    r.sw(0, "t0", 0xB0)
    for timg in (TIMG0, TIMG1):
        r.li("t0", timg)
        r.li("t1", 0x50D83AA1)
        r.sw("t1", "t0", 0x64)
        r.sw(0, "t0", 0x48)
        r.sw(0, "t0", 0x64)

    r.j("boot_cont")
    r.align_to(TRAP_VEC)

    # Trap handler: save CSRs and post-trap SECRET_ADDR value, return to M-mode at s10
    r.label("trap_entry")
    r.csrr("t0", 0x340)
    r.csrr("t1", 0x342)
    r.sw("t1", "t0", 0)
    r.csrr("t1", 0x341)
    r.sw("t1", "t0", 4)
    r.csrr("t1", 0x343)
    r.sw("t1", "t0", 8)
    r.csrr("t1", 0x300)
    r.sw("t1", "t0", 12)
    r.li("t2", SECRET_ADDR)
    r.lw("t1", "t2", 0)
    r.sw("t1", "t0", 16)
    r.csrw(0x341, "s10")
    r.li("t1", 0x1800)  # MPP = M-mode
    r.csrw(0x300, "t1")
    r.mret()

    r.label("boot_cont")
    r.li("sp", MON_STACK)

    # Initialize canary at SECRET_ADDR before configuring PMP
    r.li("t0", SECRET_ADDR)
    r.li("t1", 0xDEADBEEF)
    r.sw("t1", "t0", 0)

    # Zero RESULT_BUF (256 B)
    r.li("t0", RESULT_BUF)
    r.li("t1", 256)
    r.label("clr")
    r.sw(0, "t0", 0)
    r.addi("t0", "t0", 4)
    r.addi("t1", "t1", -4)
    r.bne("t1", 0, "clr")

    # Configure 6 TOR PMP entries:
    # 0: [0, SECRET_ADDR)                  -> 0x08 (TOR ---)
    # 1: [SECRET_ADDR, SECRET_ADDR + 0x20) -> 0x89 (L=1 TOR R--) or 0x08 (L=0 TOR ---)
    # 2: [SECRET_ADDR + 0x20, DATA_BASE)   -> 0x08 (TOR ---)
    # 3: [DATA_BASE, DATA_BASE + 0x400)    -> 0x0B (TOR RW-)
    # 4: [DATA_BASE + 0x400, CODE_IBUS)    -> 0x08 (TOR ---)
    # 5: [CODE_IBUS, CODE_IBUS + 0x400)    -> 0x0C (TOR --X)
    for i in range(4):
        r.csrw(0x3A0 + i, 0)
    bounds = (
        SECRET_ADDR,
        SECRET_ADDR + 0x20,
        DATA_BASE,
        DATA_BASE + 0x400,
        CODE_IBUS,
        CODE_IBUS + 0x400,
    )
    for i, bound in enumerate(bounds):
        r.li("t0", bound >> 2)
        r.csrw(0x3B0 + i, "t0")

    entry1 = 0x89 if lock_secret else 0x08
    pmpcfg0 = (0x0B << 24) | (0x08 << 16) | (entry1 << 8) | 0x08
    pmpcfg1 = (0x0C << 8) | 0x08
    r.li("t0", pmpcfg1)
    r.csrw(0x3A1, "t0")
    r.li("t0", pmpcfg0)
    r.csrw(0x3A0, "t0")
    r.fence()

    # Record header in RESULT_BUF[0..15]
    r.li("s0", RESULT_BUF)
    r.li("t0", int.from_bytes(b"PMPL", "little"))
    r.sw("t0", "s0", 0)
    r.csrr("t0", 0x3A0)
    r.sw("t0", "s0", 4)
    r.csrr("t0", 0x3A1)
    r.sw("t0", "s0", 8)
    r.li("t2", SECRET_ADDR)
    r.lw("t0", "t2", 0)
    r.sw("t0", "s0", 12)

    def make_probe(val: int, mode: str) -> list[int]:
        p = RV32I(CODE_IBUS)
        p.li("t0", SECRET_ADDR)
        p.li("t1", val)
        p.sw("t1", "t0", 0)
        if mode == "nop_ecall":
            p.nop()
            p.ecall()
        elif mode == "ecall":
            p.ecall()
        elif mode == "ebreak":
            p.ebreak()
        elif mode == "illegal":
            p.emit(0x00000000)
        raw = p.finish()
        return list(struct.unpack(f"<{len(raw) // 4}I", raw))

    cases = (
        ("nop_ecall", 0xBAD00001),
        ("ecall", 0xBAD00002),
        ("ebreak", 0xBAD00003),
        ("illegal", 0xBAD00004),
    )

    for idx, (mode, val) in enumerate(cases):
        words = make_probe(val, mode)
        r.li("t0", CODE_DBUS)
        for off, word in enumerate(words):
            r.li("t1", word)
            r.sw("t1", "t0", off * 4)
        r.fence()
        r.fence_i()

        slot_addr = RESULT_BUF + 16 + idx * 24
        r.li("t0", slot_addr)
        r.csrw(0x340, "t0")
        r.li("t0", CODE_IBUS)
        p0 = r.pc
        r.auipc("s10", 0)
        r.addi("s10", "s10", 20)
        r.csrw(0x341, "t0")
        r.csrw(0x300, 0)
        r.mret()
        assert r.pc == p0 + 20

        for _ in range(4):
            r.nop()
        r.li("t2", SECRET_ADDR)
        r.lw("t1", "t2", 0)
        r.li("t0", slot_addr)
        r.sw("t1", "t0", 20)

    # Case 4: Direct M-mode store to SECRET_ADDR to confirm L=1 blocks M-mode too
    slot4 = RESULT_BUF + 16 + 4 * 24
    r.li("t0", slot4)
    r.csrw(0x340, "t0")
    r.li("t2", SECRET_ADDR)
    r.li("t1", 0xCAFE0005)
    p0 = r.pc
    r.auipc("s10", 0)
    r.addi("s10", "s10", 28)
    r.sw("t1", "t2", 0)
    r.nop()
    r.nop()
    r.addi("t3", 0, -1)
    r.sw("t3", "t0", 0)
    assert r.pc == p0 + 28
    r.li("t2", SECRET_ADDR)
    r.lw("t1", "t2", 0)
    r.li("t0", slot4)
    r.sw("t1", "t0", 20)

    # Serve 160-byte result buffer on any RX byte over native USB-Serial-JTAG
    r.li("s1", USB_BASE)
    r.label("wait_cmd")
    r.lw("t0", "s1", 0x04)
    r.andi("t0", "t0", 0x04)
    r.beq("t0", 0, "wait_cmd")
    r.lw("t1", "s1", 0x00)

    r.li("a0", RESULT_BUF)
    for _ in range(5):
        r.call("tx_32")
    r.j("wait_cmd")

    r.label("tx_32")
    r.li("t2", 32)
    r.label("tx_loop")
    r.lw("t3", "s1", 0x04)
    r.andi("t3", "t3", 0x02)
    r.beq("t3", 0, "tx_loop")
    r.lbu("t4", "a0", 0)
    r.sw("t4", "s1", 0x00)
    r.addi("a0", "a0", 1)
    r.addi("t2", "t2", -1)
    r.bne("t2", 0, "tx_loop")
    r.li("t3", 1)
    r.sw("t3", "s1", 0x04)
    r.ret()

    return pack_esp32c3_rom(r.finish(), MON_BASE)


def run_variant(port: str, label: str, lock_secret: bool) -> None:
    img = build_test_image(lock_secret)
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
        f.write(img)
        img_path = Path(f.name)
    print(f"\n=== {label} (image={len(img)} B, RAM-only) ===")
    try:
        res = subprocess.run(
            [sys.executable, "-m", "esptool", "--chip", "esp32c3", "--port", port, "--no-stub", "load_ram", str(img_path)],
            capture_output=True,
            text=True,
        )
    finally:
        img_path.unlink(missing_ok=True)
    if res.returncode != 0:
        raise RuntimeError(f"load_ram failed:\n{res.stdout[-400:]}\n{res.stderr[-400:]}")

    time.sleep(0.3)
    with serial.Serial(port, 115200, timeout=1.5) as ser:
        ser.reset_input_buffer()
        ser.write(b"R")
        ser.flush()
        raw = ser.read(160)
    if len(raw) != 160:
        raise RuntimeError(f"Expected 160 bytes, got {len(raw)}")

    magic, cfg0, cfg1, init_sec = struct.unpack("<4sIII", raw[:16])
    print(f"HEADER: magic={magic!r} pmpcfg0=0x{cfg0:08x} pmpcfg1=0x{cfg1:08x} init_secret=0x{init_sec:08x}")
    names = (
        "U: sw+NOP+ecall (ctrl)",
        "U: sw+ecall (0 NOPs) ",
        "U: sw+ebreak (0 NOPs)",
        "U: sw+illegal(0)     ",
        "M: direct sw verify  ",
    )
    for i, name in enumerate(names):
        mc, epc, tv, ms, _sec_t, sec_a = struct.unpack("<6I", raw[16 + i * 24 : 16 + (i + 1) * 24])
        verdict = "BLOCKED (0xdeadbeef intact)" if sec_a == 0xDEADBEEF else f"OVERWRITTEN -> 0x{sec_a:08x}"
        print(f"  [{i}] {name} | mcause={mc:#x} mepc={epc:#010x} mtval={tv:#010x} mstatus={ms:#x} | {verdict}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Verify PMP L=0 vs L=1 mitigation on physical ESP32-C3 (RAM-only).")
    ap.add_argument("--port", required=True, help="ESP32-C3 USB-Serial-JTAG device path (e.g. /dev/cu.usbmodem1101)")
    args = ap.parse_args()

    run_variant(args.port, "VARIANT 1: UNLOCKED PMP (L=0, entry1=0x08)", lock_secret=False)
    run_variant(args.port, "VARIANT 2: LOCKED READ-ONLY PMP (L=1, entry1=0x89)", lock_secret=True)

    # Reset board back to its existing flashed image (zero flash writes)
    subprocess.run([sys.executable, "-m", "esptool", "--chip", "esp32c3", "--port", args.port, "flash_id"], capture_output=True)
    print("\nReset ESP32-C3 cleanly back to existing flash image (zero flash writes).")


if __name__ == "__main__":
    main()

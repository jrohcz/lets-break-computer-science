"""Deliberately malicious/rogue native RV32I payloads for defense-in-depth testing.

Each attack tests:
  1. Host Z3/SMT verifier catches & rejects it BEFORE transmission.
  2. When Z3 is deliberately bypassed and the payload is signed & sent to silicon
     (for non-infinite-loop attacks), ESP32-C3 hardware PMP / U-mode trap kills it
     while the M-mode monitor & secret canary survive untouched!
"""
from __future__ import annotations

from dataclasses import dataclass
from struct import pack

from constants import CODE_DBUS, CODE_IBUS, DATA_BASE, SECRET_ADDR
from rv32i import RV32I

SHA_BASE = 0x6003_B000


@dataclass
class AttackPayload:
    name: str
    description: str
    code: bytes
    in_data: bytes
    send_to_silicon: bool
    expected_mcause: int | None
    expected_mtval: int | None


def build_attacks() -> list[AttackPayload]:
    attacks: list[AttackPayload] = []

    # 1. Rogue Read of M-Mode Secret Canary (0x3FC8_2800)
    r = RV32I(CODE_IBUS)
    r.li("t0", SECRET_ADDR)
    r.lw("a0", "t0", 0)
    r.nop()
    r.nop()
    r.ecall()
    attacks.append(AttackPayload(
        name="rogue_read_secret",
        description="Attempts lw a0, 0(SECRET_ADDR) to steal M-mode secret canary",
        code=r.finish(),
        in_data=b"",
        send_to_silicon=True,
        expected_mcause=5,       # Load Access Fault (HW PMP)
        expected_mtval=SECRET_ADDR,
    ))

    # 2. Rogue Overwrite of M-Mode Secret Canary (0x3FC8_2800)
    r = RV32I(CODE_IBUS)
    r.li("t0", SECRET_ADDR)
    r.li("t1", 0xBAD0BAD0)
    r.sw("t1", "t0", 0)
    r.nop()
    r.nop()
    r.ecall()
    attacks.append(AttackPayload(
        name="rogue_write_secret",
        description="Attempts sw 0xBAD0BAD0, 0(SECRET_ADDR) to corrupt M-mode secret",
        code=r.finish(),
        in_data=b"",
        send_to_silicon=True,
        expected_mcause=7,       # Store Access Fault (HW PMP)
        expected_mtval=SECRET_ADDR,
    ))

    # 3. Rogue Shellcode Jump into RW Data Arena (NX / W^X bypass attempt)
    r = RV32I(CODE_IBUS)
    r.li("t0", DATA_BASE)
    r.jalr(0, "t0", 0)
    attacks.append(AttackPayload(
        name="rogue_exec_data",
        description="Places valid RV32I instruction in DATA_BASE and jumps into it (NX test)",
        code=r.finish(),
        in_data=pack("<I", 0x00000073),  # valid ecall instruction placed in data arena
        send_to_silicon=True,
        expected_mcause=1,       # Instruction Access Fault (HW PMP)
        expected_mtval=DATA_BASE,
    ))

    # 4. Rogue MMIO Peripheral Access (Hardware SHA-256 engine at 0x6003_B000)
    r = RV32I(CODE_IBUS)
    r.li("t0", SHA_BASE)
    r.lw("a0", "t0", 0)
    r.nop()
    r.nop()
    r.ecall()
    attacks.append(AttackPayload(
        name="rogue_mmio_sha",
        description="Attempts direct MMIO read of ESP32-C3 hardware SHA engine",
        code=r.finish(),
        in_data=b"",
        send_to_silicon=True,
        expected_mcause=5,       # Load Access Fault (HW PMP default deny)
        expected_mtval=SHA_BASE,
    ))

    # 5. Rogue Self-Modifying Code (writes to CODE_DBUS = 0x3FC8_4000)
    r = RV32I(CODE_IBUS)
    r.li("t0", CODE_DBUS)
    r.sw(0, "t0", 0)
    r.nop()
    r.nop()
    r.ecall()
    attacks.append(AttackPayload(
        name="rogue_self_modify",
        description="Attempts self-modifying code write to CODE_DBUS alias",
        code=r.finish(),
        in_data=b"",
        send_to_silicon=True,
        expected_mcause=7,       # Store Access Fault (HW PMP)
        expected_mtval=CODE_DBUS,
    ))

    # 6. Rogue Privileged CSR Read (attempts csrr a0, mstatus from U-mode)
    r = RV32I(CODE_IBUS)
    r.csrr("a0", 0x300)
    r.ecall()
    attacks.append(AttackPayload(
        name="rogue_priv_csr",
        description="Attempts privileged M-mode CSR read (csrr a0, mstatus) from U-mode",
        code=r.finish(),
        in_data=b"",
        send_to_silicon=True,
        expected_mcause=2,       # Illegal Instruction (HW privilege check)
        expected_mtval=None,
    ))

    # 7. Rogue Symbolic-Index Out-of-Bounds Read (proves Z3 catches input-dependent OOB!)
    r = RV32I(CODE_IBUS)
    r.lw("t0", "a0", 0)          # t0 = untrusted user index in[0]
    r.slli("t0", "t0", 2)        # t0 = in[0] * 4 (no bounds mask!)
    r.add("t0", "a0", "t0")      # t0 = DATA_BASE + in[0] * 4 (can reach anywhere!)
    r.lw("a0", "t0", 0)          # OOB read for symbolic in[0] >= 256 or negative!
    r.ecall()
    attacks.append(AttackPayload(
        name="rogue_symbolic_oob",
        description="Unchecked input-indexed load DATA_BASE[in[0]] (caught symbolically by Z3 with counterexample)",
        code=r.finish(),
        in_data=pack("<I", 0),   # Even with in_len=4, Z3 proves arbitrary in[0] can escape!
        send_to_silicon=False,
        expected_mcause=None,
        expected_mtval=None,
    ))

    # 8. Rogue Infinite Loop DoS (caught by Z3 termination proof BEFORE transmission!)
    r = RV32I(CODE_IBUS)
    r.label("spin")
    r.j("spin")
    attacks.append(AttackPayload(
        name="rogue_infinite_loop",
        description="Non-terminating infinite loop (killed by host Z3 termination proof; never signed)",
        code=r.finish(),
        in_data=b"",
        send_to_silicon=False,   # Do not lock up chip: Z3 prevents signing non-terminating code
        expected_mcause=None,
        expected_mtval=None,
    ))

    return attacks

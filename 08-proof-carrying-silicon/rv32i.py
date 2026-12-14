"""Pure-Python RV32I + Zicsr assembler, disassembler, and ESP32-C3 ROM image packer.

Zero external toolchain (no gcc, no clang, no binutils, no SDK).
Every instruction is a standard 32-bit little-endian RV32I word.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import reduce
from hashlib import sha256
from operator import xor
from struct import pack, unpack


# Standard ABI register names
ABI_NAMES = (
    "zero", "ra", "sp", "gp", "tp", "t0", "t1", "t2",
    "s0", "s1", "a0", "a1", "a2", "a3", "a4", "a5",
    "a6", "a7", "s2", "s3", "s4", "s5", "s6", "s7",
    "s8", "s9", "s10", "s11", "t3", "t4", "t5", "t6",
)

REG_MAP = {name: idx for idx, name in enumerate(ABI_NAMES)}
REG_MAP["fp"] = 8
for _i in range(32):
    REG_MAP[f"x{_i}"] = _i


def reg(r: int | str) -> int:
    if isinstance(r, str):
        if r not in REG_MAP:
            raise ValueError(f"unknown register: {r}")
        return REG_MAP[r]
    if not isinstance(r, int) or not 0 <= r < 32:
        raise ValueError(f"invalid register index: {r}")
    return r


def signed(n: int, bits: int) -> int:
    lo = -(1 << (bits - 1))
    hi = 1 << (bits - 1)
    if not lo <= n < hi:
        raise ValueError(f"immediate {n} out of signed {bits}-bit range [{lo}, {hi})")
    return n & ((1 << bits) - 1)


def sext(val: int, bits: int) -> int:
    sign = 1 << (bits - 1)
    return (val & (sign - 1)) - (val & sign)


class RV32I:
    """Minimal pure-Python RV32I + Zicsr assembler with symbolic labels."""

    def __init__(self, base: int = 0):
        self.base = base
        self.labels: dict[str, int] = {}
        self.words: list = []

    @property
    def pc(self) -> int:
        return self.base + 4 * len(self.words)

    def label(self, name: str) -> None:
        if name in self.labels:
            raise ValueError(f"duplicate label: {name}")
        self.labels[name] = self.pc

    def emit(self, word) -> None:
        self.words.append(word)

    def align_to(self, addr: int, fill: int = 0) -> None:
        if addr < self.pc or (addr - self.pc) % 4 != 0:
            raise ValueError(f"cannot align pc={hex(self.pc)} to {hex(addr)}")
        while self.pc < addr:
            self.emit(fill)

    def finish(self) -> bytes:
        out = []
        for w in self.words:
            val = w(self.labels) if callable(w) else w
            out.append(pack("<I", val & 0xFFFFFFFF))
        return b"".join(out)

    # --- Encoders ---
    def _r(self, f7: int, rs2: int | str, rs1: int | str, f3: int, rd: int | str, op: int = 0x33) -> None:
        self.emit((f7 << 25) | (reg(rs2) << 20) | (reg(rs1) << 15) | (f3 << 12) | (reg(rd) << 7) | op)

    def _i(self, imm: int, rs1: int | str, f3: int, rd: int | str, op: int) -> None:
        self.emit((signed(imm, 12) << 20) | (reg(rs1) << 15) | (f3 << 12) | (reg(rd) << 7) | op)

    def _s(self, imm: int, rs2: int | str, rs1: int | str, f3: int, op: int = 0x23) -> None:
        k = signed(imm, 12)
        self.emit(((k >> 5) << 25) | (reg(rs2) << 20) | (reg(rs1) << 15) | (f3 << 12) | ((k & 0x1F) << 7) | op)

    def _b(self, rs1: int | str, rs2: int | str, target: str | int, f3: int) -> None:
        pc = self.pc
        r1, r2 = reg(rs1), reg(rs2)

        def enc(labels: dict[str, int]) -> int:
            dst = labels[target] if isinstance(target, str) else target
            k = signed(dst - pc, 13)
            if k & 1:
                raise ValueError(f"misaligned branch offset {k}")
            return (
                (((k >> 12) & 1) << 31)
                | (((k >> 5) & 0x3F) << 25)
                | (r2 << 20)
                | (r1 << 15)
                | (f3 << 12)
                | (((k >> 1) & 0xF) << 8)
                | (((k >> 11) & 1) << 7)
                | 0x63
            )

        self.emit(enc)

    def _u(self, imm20: int, rd: int | str, op: int) -> None:
        self.emit(((imm20 & 0xFFFFF) << 12) | (reg(rd) << 7) | op)

    def _j(self, rd: int | str, target: str | int) -> None:
        pc = self.pc
        d = reg(rd)

        def enc(labels: dict[str, int]) -> int:
            dst = labels[target] if isinstance(target, str) else target
            k = signed(dst - pc, 21)
            if k & 1:
                raise ValueError(f"misaligned jal offset {k}")
            return (
                (((k >> 20) & 1) << 31)
                | (((k >> 1) & 0x3FF) << 21)
                | (((k >> 11) & 1) << 20)
                | (((k >> 12) & 0xFF) << 12)
                | (d << 7)
                | 0x6F
            )

        self.emit(enc)

    # --- U / J / Jump ---
    def lui(self, rd, imm20: int) -> None: self._u(imm20, rd, 0x37)
    def auipc(self, rd, imm20: int) -> None: self._u(imm20, rd, 0x17)
    def jal(self, rd, target: str | int) -> None: self._j(rd, target)
    def jalr(self, rd, rs1, imm: int = 0) -> None: self._i(imm, rs1, 0, rd, 0x67)
    def j(self, target: str | int) -> None: self.jal(0, target)
    def call(self, target: str | int) -> None: self.jal(1, target)
    def ret(self) -> None: self.jalr(0, 1, 0)

    # --- Branches ---
    def beq(self, rs1, rs2, target) -> None: self._b(rs1, rs2, target, 0)
    def bne(self, rs1, rs2, target) -> None: self._b(rs1, rs2, target, 1)
    def blt(self, rs1, rs2, target) -> None: self._b(rs1, rs2, target, 4)
    def bge(self, rs1, rs2, target) -> None: self._b(rs1, rs2, target, 5)
    def bltu(self, rs1, rs2, target) -> None: self._b(rs1, rs2, target, 6)
    def bgeu(self, rs1, rs2, target) -> None: self._b(rs1, rs2, target, 7)

    # --- Loads & Stores ---
    def lb(self, rd, rs1, imm: int = 0) -> None: self._i(imm, rs1, 0, rd, 0x03)
    def lh(self, rd, rs1, imm: int = 0) -> None: self._i(imm, rs1, 1, rd, 0x03)
    def lw(self, rd, rs1, imm: int = 0) -> None: self._i(imm, rs1, 2, rd, 0x03)
    def lbu(self, rd, rs1, imm: int = 0) -> None: self._i(imm, rs1, 4, rd, 0x03)
    def lhu(self, rd, rs1, imm: int = 0) -> None: self._i(imm, rs1, 5, rd, 0x03)

    def sb(self, rs2, rs1, imm: int = 0) -> None: self._s(imm, rs2, rs1, 0)
    def sh(self, rs2, rs1, imm: int = 0) -> None: self._s(imm, rs2, rs1, 1)
    def sw(self, rs2, rs1, imm: int = 0) -> None: self._s(imm, rs2, rs1, 2)

    # --- ALU Immediate ---
    def addi(self, rd, rs1, imm: int) -> None: self._i(imm, rs1, 0, rd, 0x13)
    def slti(self, rd, rs1, imm: int) -> None: self._i(imm, rs1, 2, rd, 0x13)
    def sltiu(self, rd, rs1, imm: int) -> None: self._i(imm, rs1, 3, rd, 0x13)
    def xori(self, rd, rs1, imm: int) -> None: self._i(imm, rs1, 4, rd, 0x13)
    def ori(self, rd, rs1, imm: int) -> None: self._i(imm, rs1, 6, rd, 0x13)
    def andi(self, rd, rs1, imm: int) -> None: self._i(imm, rs1, 7, rd, 0x13)

    def slli(self, rd, rs1, shamt: int) -> None:
        if not 0 <= shamt < 32:
            raise ValueError(shamt)
        self._r(0x00, shamt, rs1, 1, rd, 0x13)

    def srli(self, rd, rs1, shamt: int) -> None:
        if not 0 <= shamt < 32:
            raise ValueError(shamt)
        self._r(0x00, shamt, rs1, 5, rd, 0x13)

    def srai(self, rd, rs1, shamt: int) -> None:
        if not 0 <= shamt < 32:
            raise ValueError(shamt)
        self._r(0x20, shamt, rs1, 5, rd, 0x13)

    # --- ALU Register ---
    def add(self, rd, rs1, rs2) -> None: self._r(0x00, rs2, rs1, 0, rd)
    def sub(self, rd, rs1, rs2) -> None: self._r(0x20, rs2, rs1, 0, rd)
    def sll(self, rd, rs1, rs2) -> None: self._r(0x00, rs2, rs1, 1, rd)
    def slt(self, rd, rs1, rs2) -> None: self._r(0x00, rs2, rs1, 2, rd)
    def sltu(self, rd, rs1, rs2) -> None: self._r(0x00, rs2, rs1, 3, rd)
    def xor(self, rd, rs1, rs2) -> None: self._r(0x00, rs2, rs1, 4, rd)
    def srl(self, rd, rs1, rs2) -> None: self._r(0x00, rs2, rs1, 5, rd)
    def sra(self, rd, rs1, rs2) -> None: self._r(0x20, rs2, rs1, 5, rd)
    def or_(self, rd, rs1, rs2) -> None: self._r(0x00, rs2, rs1, 6, rd)
    def and_(self, rd, rs1, rs2) -> None: self._r(0x00, rs2, rs1, 7, rd)

    # --- Pseudo-instructions ---
    def nop(self) -> None: self.addi(0, 0, 0)
    def mv(self, rd, rs1) -> None: self.addi(rd, rs1, 0)

    def li(self, rd, n: int) -> None:
        if not -(1 << 31) <= n < (1 << 32):
            raise ValueError(f"32-bit immediate out of range: {n}")
        n32 = n & 0xFFFFFFFF
        lo = ((n32 + 2048) & 4095) - 2048
        hi = ((n32 - lo) & 0xFFFFFFFF) >> 12
        if hi:
            self.lui(rd, hi)
        if lo or not hi:
            self.addi(rd, rd if hi else 0, lo)

    # --- System & Fence ---
    def fence(self) -> None: self.emit(0x0FF0000F)
    def fence_i(self) -> None: self.emit(0x0000100F)
    def ecall(self) -> None: self.emit(0x00000073)
    def ebreak(self) -> None: self.emit(0x00100073)
    def mret(self) -> None: self.emit(0x30200073)

    def csrrw(self, rd, csr: int, rs1) -> None:
        if not 0 <= csr < 4096:
            raise ValueError(csr)
        self.emit((csr << 20) | (reg(rs1) << 15) | (1 << 12) | (reg(rd) << 7) | 0x73)

    def csrrs(self, rd, csr: int, rs1) -> None:
        if not 0 <= csr < 4096:
            raise ValueError(csr)
        self.emit((csr << 20) | (reg(rs1) << 15) | (2 << 12) | (reg(rd) << 7) | 0x73)

    def csrr(self, rd, csr: int) -> None: self.csrrs(rd, csr, 0)
    def csrw(self, csr: int, rs1) -> None: self.csrrw(0, csr, rs1)


@dataclass(frozen=True)
class DecodedInsn:
    pc: int
    word: int
    mnemonic: str
    rd: int = 0
    rs1: int = 0
    rs2: int = 0
    imm: int = 0

    def format(self) -> str:
        m = self.mnemonic
        if m == "ecall":
            return "ecall"
        if m in ("lui", "auipc"):
            return f"{m} {ABI_NAMES[self.rd]}, {hex(self.imm & 0xFFFFFFFF)}"
        if m == "jal":
            return f"jal {ABI_NAMES[self.rd]}, {hex((self.pc + self.imm) & 0xFFFFFFFF)}"
        if m == "jalr":
            return f"jalr {ABI_NAMES[self.rd]}, {self.imm}({ABI_NAMES[self.rs1]})"
        if m in ("beq", "bne", "blt", "bge", "bltu", "bgeu"):
            return f"{m} {ABI_NAMES[self.rs1]}, {ABI_NAMES[self.rs2]}, {hex((self.pc + self.imm) & 0xFFFFFFFF)}"
        if m in ("lb", "lh", "lw", "lbu", "lhu"):
            return f"{m} {ABI_NAMES[self.rd]}, {self.imm}({ABI_NAMES[self.rs1]})"
        if m in ("sb", "sh", "sw"):
            return f"{m} {ABI_NAMES[self.rs2]}, {self.imm}({ABI_NAMES[self.rs1]})"
        if m in ("addi", "slti", "sltiu", "xori", "ori", "andi", "slli", "srli", "srai"):
            return f"{m} {ABI_NAMES[self.rd]}, {ABI_NAMES[self.rs1]}, {self.imm}"
        return f"{m} {ABI_NAMES[self.rd]}, {ABI_NAMES[self.rs1]}, {ABI_NAMES[self.rs2]}"


def decode_insn(word: int, pc: int) -> DecodedInsn:
    """Decode one 32-bit RV32I user-space instruction. Raises ValueError on disallowed/illegal opcodes."""
    op = word & 0x7F
    rd = (word >> 7) & 0x1F
    f3 = (word >> 12) & 0x7
    rs1 = (word >> 15) & 0x1F
    rs2 = (word >> 20) & 0x1F
    f7 = (word >> 25) & 0x7F

    if op == 0x37:  # LUI
        return DecodedInsn(pc, word, "lui", rd=rd, imm=word & 0xFFFFF000)
    if op == 0x17:  # AUIPC
        return DecodedInsn(pc, word, "auipc", rd=rd, imm=word & 0xFFFFF000)
    if op == 0x6F:  # JAL
        imm = (
            (((word >> 31) & 1) << 20)
            | (((word >> 21) & 0x3FF) << 1)
            | (((word >> 20) & 1) << 11)
            | (((word >> 12) & 0xFF) << 12)
        )
        return DecodedInsn(pc, word, "jal", rd=rd, imm=sext(imm, 21))
    if op == 0x67 and f3 == 0:  # JALR
        imm = sext(word >> 20, 12)
        return DecodedInsn(pc, word, "jalr", rd=rd, rs1=rs1, imm=imm)
    if op == 0x63:  # BRANCH
        bmap = {0: "beq", 1: "bne", 4: "blt", 5: "bge", 6: "bltu", 7: "bgeu"}
        if f3 not in bmap:
            raise ValueError(f"illegal branch funct3={f3} at {hex(pc)}")
        imm = (
            (((word >> 31) & 1) << 12)
            | (((word >> 25) & 0x3F) << 5)
            | (((word >> 8) & 0xF) << 1)
            | (((word >> 7) & 1) << 11)
        )
        return DecodedInsn(pc, word, bmap[f3], rs1=rs1, rs2=rs2, imm=sext(imm, 13))
    if op == 0x03:  # LOAD
        lmap = {0: "lb", 1: "lh", 2: "lw", 4: "lbu", 5: "lhu"}
        if f3 not in lmap:
            raise ValueError(f"illegal load funct3={f3} at {hex(pc)}")
        return DecodedInsn(pc, word, lmap[f3], rd=rd, rs1=rs1, imm=sext(word >> 20, 12))
    if op == 0x23:  # STORE
        smap = {0: "sb", 1: "sh", 2: "sw"}
        if f3 not in smap:
            raise ValueError(f"illegal store funct3={f3} at {hex(pc)}")
        imm = (((word >> 25) & 0x7F) << 5) | ((word >> 7) & 0x1F)
        return DecodedInsn(pc, word, smap[f3], rs1=rs1, rs2=rs2, imm=sext(imm, 12))
    if op == 0x13:  # OP-IMM
        imap = {0: "addi", 2: "slti", 3: "sltiu", 4: "xori", 6: "ori", 7: "andi"}
        if f3 in imap:
            return DecodedInsn(pc, word, imap[f3], rd=rd, rs1=rs1, imm=sext(word >> 20, 12))
        if f3 == 1 and f7 == 0x00:
            return DecodedInsn(pc, word, "slli", rd=rd, rs1=rs1, imm=rs2)
        if f3 == 5 and f7 == 0x00:
            return DecodedInsn(pc, word, "srli", rd=rd, rs1=rs1, imm=rs2)
        if f3 == 5 and f7 == 0x20:
            return DecodedInsn(pc, word, "srai", rd=rd, rs1=rs1, imm=rs2)
        raise ValueError(f"illegal OP-IMM word={hex(word)} at {hex(pc)}")
    if op == 0x33:  # OP
        rmap = {
            (0, 0x00): "add", (0, 0x20): "sub",
            (1, 0x00): "sll", (2, 0x00): "slt", (3, 0x00): "sltu",
            (4, 0x00): "xor", (5, 0x00): "srl", (5, 0x20): "sra",
            (6, 0x00): "or", (7, 0x00): "and",
        }
        if (f3, f7) not in rmap:
            raise ValueError(f"illegal OP word={hex(word)} at {hex(pc)}")
        return DecodedInsn(pc, word, rmap[(f3, f7)], rd=rd, rs1=rs1, rs2=rs2)
    if word == 0x00000073:
        return DecodedInsn(pc, word, "ecall")
    raise ValueError(f"disallowed or privileged RV32I instruction {hex(word)} at {hex(pc)}")


def disassemble(code: bytes, base: int) -> list[DecodedInsn]:
    if not code or len(code) % 4 != 0:
        raise ValueError("code length must be a positive multiple of 4 bytes")
    insns = []
    for off in range(0, len(code), 4):
        (word,) = unpack("<I", code[off : off + 4])
        insns.append(decode_insn(word, base + off))
    return insns


def pack_esp32c3_rom(code: bytes, base: int) -> bytes:
    """Pack a single-segment bare-metal ESP32-C3 flash image (DIO, 4 MiB, 40 MHz, SHA256 trailer)."""
    if not code or len(code) % 4 != 0 or base % 4 != 0:
        raise ValueError("unaligned or empty segment")
    head = pack("<4BIB3xH3xH4xB", 0xE9, 1, 2, 0x20, base, 0xEE, 5, 65535, 1)
    body = head + pack("<II", base, len(code)) + code
    image = body + bytes((15 - len(body)) % 16) + bytes([reduce(xor, code, 0xEF)])
    return image + sha256(image).digest()

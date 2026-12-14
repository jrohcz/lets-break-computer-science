"""Shared memory map, PMP layout, protocol constants, and demo key for Proof-Carrying Silicon."""
from __future__ import annotations

# --- ESP32-C3 Bare-Metal Memory Map (SRAM1 IBUS/DBUS alias offset = 0x00700000) ---
MON_BASE    = 0x4038_0000  # M-mode monitor IBUS entry (flashed directly to SRAM1)
TRAP_VEC    = 0x4038_0100  # 256-byte aligned mtvec trap handler

SECRET_ADDR = 0x3FC8_2800  # 16-byte M-mode secret canary (U-mode DENIED by HW PMP)
KEY_ADDR    = 0x3FC8_2820  # 32-byte HMAC-SHA256 authentication key (U-mode DENIED by HW PMP)
MON_STATE   = 0x3FC8_2900  # M-mode private state & response buffer (U-mode DENIED)
MON_STACK   = 0x3FC8_2F00  # M-mode stack pointer (grows down into private SRAM)

DATA_BASE   = 0x3FC8_3000  # U-mode RW, NO-EXEC data arena (1024 B)
DATA_SIZE   = 0x0400

CODE_DBUS   = 0x3FC8_4000  # M-mode write view of U-mode code arena (U-mode DENIED)
CODE_IBUS   = 0x4038_4000  # U-mode EXECUTE-ONLY code arena (1024 B = 256 RV32I insns)
CODE_SIZE   = 0x0400

MAX_CODE_LEN = CODE_SIZE   # 1024 bytes
MAX_IN_LEN   = 256         # 256 bytes (first 256 B of DATA_BASE)

# --- Hardware PMP Configuration (4 TOR entries in pmpcfg0) ---
# Entry 0 (0x08: TOR ---): [0x00000000, DATA_BASE)                  -> DENIED (M-mode SRAM, secrets)
# Entry 1 (0x0B: TOR RW-): [DATA_BASE, DATA_BASE + DATA_SIZE)       -> RW only, NO EXEC
# Entry 2 (0x08: TOR ---): [DATA_BASE + DATA_SIZE, CODE_IBUS)       -> DENIED (CODE_DBUS, monitor IBUS)
# Entry 3 (0x0C: TOR --X): [CODE_IBUS, CODE_IBUS + CODE_SIZE)       -> EXECUTE ONLY (no R/W)
# Above CODE_IBUS + CODE_SIZE (including all 0x6000_0000 MMIO)      -> DENIED by default in U-mode
PMP_BOUNDS = (
    DATA_BASE,
    DATA_BASE + DATA_SIZE,
    CODE_IBUS,
    CODE_IBUS + CODE_SIZE,
)
PMP_CFG0 = 0x0C080B08

# --- M-Mode Secret Canary (16 bytes at SECRET_ADDR) ---
CANARY_WORDS = (0xDEADBEEF, 0x51C0FFEE, 0xCAFEBABE, 0x1337C0DE)

# --- Public Open-Source Demo Authentication Key (32 bytes) ---
# Shared between host verifier and ESP32-C3 monitor for HMAC-SHA256 demo authentication.
DEMO_HMAC_KEY = bytes.fromhex(
    "504353315f44454d4f5f4b45595f5256"
    "3332495f5a335f504d505f5348413235"
)

# --- Wire Commands & Status Codes ---
CMD_PING = ord("P")
CMD_CLK  = ord("C")
CMD_EXEC = ord("X")

STATUS_OK        = 0  # Clean U-mode ecall (mcause == 8)
STATUS_ERR_AUTH  = 1  # Killed by HW SHA-256 / HMAC-SHA256 before execution
STATUS_ERR_FAULT = 2  # Killed by HW RISC-V PMP / trap in silicon
STATUS_ERR_LEN   = 3  # Invalid code_len or in_len

MCAUSE_NAMES = {
    1: "Instruction Access Fault (HW PMP)",
    2: "Illegal Instruction (HW CPU)",
    4: "Load Address Misaligned",
    5: "Load Access Fault (HW PMP)",
    6: "Store/AMO Address Misaligned",
    7: "Store/AMO Access Fault (HW PMP)",
    8: "Environment Call from U-mode (clean return)",
}

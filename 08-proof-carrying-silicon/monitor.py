"""Build the < 3 KB bare-metal ESP32-C3 M-mode Proof-Carrying Silicon monitor.

Zero OS, zero SDK, zero C compiler, zero bytecode VM, zero interpreter.
Flashes directly to 0x0 on ESP32-C3 and runs out of SRAM1 at 160 MHz.
"""
from __future__ import annotations

from pathlib import Path
from struct import unpack

from constants import (
    CANARY_WORDS,
    CMD_CLK,
    CMD_EXEC,
    CMD_PING,
    CODE_DBUS,
    CODE_IBUS,
    CODE_SIZE,
    DATA_BASE,
    DATA_SIZE,
    DEMO_HMAC_KEY,
    KEY_ADDR,
    MAX_CODE_LEN,
    MAX_IN_LEN,
    MON_BASE,
    MON_STACK,
    MON_STATE,
    PMP_BOUNDS,
    PMP_CFG0,
    SECRET_ADDR,
    STATUS_ERR_AUTH,
    STATUS_ERR_FAULT,
    STATUS_ERR_LEN,
    STATUS_OK,
    TRAP_VEC,
)
from rv32i import RV32I, pack_esp32c3_rom

# ESP32-C3 hardware MMIO bases
RTC_CNTL   = 0x6000_8000
TIMG0      = 0x6001_F000
TIMG1      = 0x6002_0000
SHA_BASE   = 0x6003_B000
USB_BASE   = 0x6004_3000
SYS_BASE   = 0x600C_0000

# ESP32-C3 custom performance counter CSRs (machine cycle counter)
CSR_MPCER  = 0x7E0
CSR_MPCMR  = 0x7E1
CSR_MPCCR  = 0x7E2

# MON_STATE offsets (base = s0 = 0x3FC8_2900)
ST_IN_UMODE = 0x00
ST_T_START  = 0x04
ST_EXEC_CNT = 0x08
ST_CODE_LEN = 0x0C
ST_IN_LEN   = 0x10
ST_SHA_POS  = 0x14
ST_SHA_1ST  = 0x18
ST_SHA_LEN  = 0x1C
ST_EXP_MAC  = 0x20  # 32 bytes
ST_INNER    = 0x40  # 32 bytes
ST_RESP     = 0x60  # 96 bytes (3 x 32-byte USB packets)

# Response offsets relative to MON_STATE (ST_RESP + offset)
R_MAGIC     = ST_RESP + 0
R_STATUS    = ST_RESP + 4
R_MCAUSE    = ST_RESP + 8
R_MEPC      = ST_RESP + 12
R_MTVAL     = ST_RESP + 16
R_MSTATUS   = ST_RESP + 20
R_CYCLES    = ST_RESP + 24
R_RET_A0    = ST_RESP + 28
R_RET_A1    = ST_RESP + 32
R_CANARY_OK = ST_RESP + 36
R_OUT0      = ST_RESP + 40  # 16 bytes (4 words from DATA_BASE)
R_HW_MAC    = ST_RESP + 56  # 32 bytes (full hardware HMAC-SHA256)
R_EXEC_CNT  = ST_RESP + 88
R_PMPCFG0   = ST_RESP + 92


def build_monitor_code(reported_size: int = 0) -> bytes:
    r = RV32I(MON_BASE)

    # =========================================================================
    # 0x4038_0000 : Cold Boot Entry (M-mode)
    # =========================================================================
    r.csrw(0x300, 0)                  # mstatus = 0 (MIE = 0)
    r.li("t0", TRAP_VEC)
    r.csrw(0x305, "t0")               # mtvec = 0x4038_0100 (direct mode)

    # Disable RTC WDT, Super WDT, TIMG0 WDT, TIMG1 WDT
    r.li("t0", RTC_CNTL)
    r.li("t1", 0x50D83AA1)
    r.sw("t1", "t0", 0xA8)            # RTC_CNTL_WDTWPROTECT
    r.sw(0, "t0", 0x90)               # RTC_CNTL_WDTCONFIG0 = 0
    r.sw(0, "t0", 0xA8)
    r.li("t1", 0x8F1D312A)
    r.sw("t1", "t0", 0xB0)            # RTC_CNTL_SWD_WPROTECT
    r.li("t1", 0xC0000000)            # SWD_AUTO_FEED_EN | SWD_DISABLE
    r.sw("t1", "t0", 0xAC)            # RTC_CNTL_SWD_CONF
    r.sw(0, "t0", 0xB0)

    for timg in (TIMG0, TIMG1):
        r.li("t0", timg)
        r.li("t1", 0x50D83AA1)
        r.sw("t1", "t0", 0x64)
        r.sw(0, "t0", 0x48)
        r.sw(0, "t0", 0x64)

    # Switch CPU clock to 160 MHz PLL + enable SHA peripheral clock & release reset
    r.li("t0", SYS_BASE)
    r.lw("t1", "t0", 0x08)            # SYSTEM_CPU_PER_CONF_REG
    r.andi("t1", "t1", -8)
    r.ori("t1", "t1", 5)              # PLL_FREQ_SEL=1 (480M), CPUPERIOD_SEL=1 (160 MHz)
    r.sw("t1", "t0", 0x08)

    r.lw("t1", "t0", 0x58)            # SYSTEM_SYSCLK_CONF_REG
    r.li("t2", ~0xC00 & 0xFFFFFFFF)
    r.and_("t1", "t1", "t2")
    r.li("t2", 0x400)                 # SOC_CLK_SEL = 1 (PLL_CLK -> 160 MHz)
    r.or_("t1", "t1", "t2")
    r.sw("t1", "t0", 0x58)

    r.lw("t1", "t0", 0x14)            # SYSTEM_PERIP_CLK_EN1_REG
    r.ori("t1", "t1", 0x04)           # CRYPTO_SHA_CLK_EN
    r.sw("t1", "t0", 0x14)
    r.lw("t1", "t0", 0x1C)            # SYSTEM_PERIP_RST_EN1_REG
    r.ori("t1", "t1", 0x04)
    r.sw("t1", "t0", 0x1C)
    r.andi("t1", "t1", -53)           # release SHA, DS, HMAC resets (~0x34)
    r.sw("t1", "t0", 0x1C)

    # Enable machine cycle counter (mpcer=1, mpcmr=1)
    r.li("t0", 1)
    r.csrw(CSR_MPCER, "t0")
    r.csrw(CSR_MPCMR, "t0")

    r.j("boot_cont")

    # =========================================================================
    # 0x4038_0100 : Hardware Trap Vector (M-mode)
    # =========================================================================
    if r.pc > TRAP_VEC:
        raise ValueError(f"boot code overflowed TRAP_VEC: {hex(r.pc)} > {hex(TRAP_VEC)}")
    r.align_to(TRAP_VEC)

    r.label("trap_entry")
    # Capture cycle counter and U-mode return regs BEFORE touching a0/a1
    r.csrr("t0", 0x340)               # t0 = mscratch = MON_STATE
    r.csrr("t1", CSR_MPCCR)           # t1 = t_end
    r.sw("a0", "t0", R_RET_A0)
    r.sw("a1", "t0", R_RET_A1)

    # Verify trap came from active U-mode execution
    r.lw("t2", "t0", ST_IN_UMODE)
    r.beq("t2", 0, "m_fatal")
    r.sw(0, "t0", ST_IN_UMODE)

    # Restore monitor permanent registers & stack
    r.mv("s0", "t0")
    r.li("sp", MON_STACK)
    r.li("s1", USB_BASE)
    r.li("s2", SHA_BASE)

    # Record elapsed native silicon cycles + trap CSRs
    r.lw("t3", "s0", ST_T_START)
    r.sub("t1", "t1", "t3")
    r.sw("t1", "s0", R_CYCLES)

    r.csrr("t2", 0x342)               # mcause
    r.sw("t2", "s0", R_MCAUSE)
    r.csrr("t3", 0x341)               # mepc
    r.sw("t3", "s0", R_MEPC)
    r.csrr("t3", 0x343)               # mtval
    r.sw("t3", "s0", R_MTVAL)
    r.csrr("t3", 0x300)               # mstatus
    r.sw("t3", "s0", R_MSTATUS)

    # status = STATUS_OK if mcause == 8 (U-mode ecall) else STATUS_ERR_FAULT
    r.li("t3", 8)
    r.li("t4", STATUS_OK)
    r.beq("t2", "t3", "trap_status_set")
    r.li("t4", STATUS_ERR_FAULT)
    r.label("trap_status_set")
    r.sw("t4", "s0", R_STATUS)
    r.j("send_exec_resp")

    r.label("m_fatal")
    # Should never occur; spin safely without resetting USB
    r.j("m_fatal")

    # =========================================================================
    # Continuation of Cold Boot Init
    # =========================================================================
    r.label("boot_cont")
    r.li("sp", MON_STACK)
    r.li("s0", MON_STATE)
    r.li("s1", USB_BASE)
    r.li("s2", SHA_BASE)
    r.csrw(0x340, "s0")               # mscratch = MON_STATE

    # Zero MON_STATE (256 bytes)
    r.mv("t0", "s0")
    r.li("t1", 256)
    r.label("clr_state")
    r.sw(0, "t0")
    r.addi("t0", "t0", 4)
    r.addi("t1", "t1", -4)
    r.bne("t1", 0, "clr_state")

    # Initialize M-mode Secret Canary at SECRET_ADDR (16 bytes)
    r.li("t0", SECRET_ADDR)
    for idx, word in enumerate(CANARY_WORDS):
        r.li("t1", word)
        r.sw("t1", "t0", idx * 4)

    # Initialize Demo HMAC-SHA256 Key at KEY_ADDR (32 bytes)
    r.li("t0", KEY_ADDR)
    key_words = unpack("<8I", DEMO_HMAC_KEY)
    for idx, word in enumerate(key_words):
        r.li("t1", word)
        r.sw("t1", "t0", idx * 4)

    # Configure Hardware RISC-V PMP (4 TOR entries, zero-trust default deny)
    for i in range(4):
        r.csrw(0x3A0 + i, 0)          # clear pmpcfg0..3
    for i, bound in enumerate(PMP_BOUNDS):
        r.li("t0", bound >> 2)
        r.csrw(0x3B0 + i, "t0")       # pmpaddr0..3
    r.li("t0", PMP_CFG0)
    r.csrw(0x3A0, "t0")               # pmpcfg0 = 0x0C080B08
    r.fence()

    # =========================================================================
    # Main USB-Serial-JTAG Command Loop
    # =========================================================================
    r.label("listen")
    r.call("rx_byte")
    r.li("t0", CMD_PING)
    r.beq("a0", "t0", "cmd_ping")
    r.li("t0", CMD_CLK)
    r.beq("a0", "t0", "cmd_clk")
    r.li("t0", CMD_EXEC)
    r.beq("a0", "t0", "cmd_exec")
    r.j("listen")

    # --- CMD_PING ('P'): return 32-byte monitor info ---
    r.label("cmd_ping")
    r.li("t0", int.from_bytes(b"PCS1", "little"))
    r.sw("t0", "s0", R_MAGIC)
    r.sw(0, "s0", R_STATUS)
    r.lui("t0", ((reported_size + 2048) >> 12) & 0xFFFFF)
    r.addi("t0", "t0", ((reported_size + 2048) & 4095) - 2048)
    r.sw("t0", "s0", R_MCAUSE)        # word 2: exact monitor code bytes
    r.csrr("t0", 0x3A0)
    r.sw("t0", "s0", R_MEPC)          # word 3: live pmpcfg0 readback
    r.li("t0", CODE_IBUS)
    r.sw("t0", "s0", R_MTVAL)         # word 4: CODE_IBUS
    r.li("t0", DATA_BASE)
    r.sw("t0", "s0", R_MSTATUS)       # word 5: DATA_BASE
    r.li("t0", SECRET_ADDR)
    r.sw("t0", "s0", R_CYCLES)        # word 6: SECRET_ADDR
    r.lw("t0", "s0", ST_EXEC_CNT)
    r.sw("t0", "s0", R_RET_A0)        # word 7: exec_count
    r.addi("a0", "s0", ST_RESP)
    r.call("tx_chunk_32")
    r.j("listen")

    # --- CMD_CLK ('C'): return 8-byte mcycle sample (32-byte padded or 8-byte flushed) ---
    r.label("cmd_clk")
    r.csrr("t1", CSR_MPCCR)
    r.li("t0", int.from_bytes(b"CLK1", "little"))
    r.sw("t0", "s0", R_MAGIC)
    r.sw("t1", "s0", R_STATUS)
    r.addi("a0", "s0", ST_RESP)
    r.li("a1", 8)
    r.call("tx_n_bytes")
    r.j("listen")

    # --- CMD_EXEC ('X'): Receive raw RV32I code + input, HW HMAC-SHA256 verify, PMP U-mode run ---
    r.label("cmd_exec")
    # Read code_len (u16 LE) and in_len (u16 LE)
    r.call("rx_u16")
    r.sw("a0", "s0", ST_CODE_LEN)
    r.mv("s3", "a0")                  # s3 = code_len
    r.call("rx_u16")
    r.sw("a0", "s0", ST_IN_LEN)
    r.mv("s4", "a0")                  # s4 = in_len

    # Validate bounds: 4 <= code_len <= MAX_CODE_LEN, aligned 4; 0 <= in_len <= MAX_IN_LEN, aligned 4
    r.beq("s3", 0, "bad_len")
    r.li("t0", MAX_CODE_LEN)
    r.bltu("t0", "s3", "bad_len")
    r.andi("t0", "s3", 3)
    r.bne("t0", 0, "bad_len")
    r.li("t0", MAX_IN_LEN)
    r.bltu("t0", "s4", "bad_len")
    r.andi("t0", "s4", 3)
    r.bne("t0", 0, "bad_len")

    # Receive 32-byte expected HMAC-SHA256 into MON_STATE + ST_EXP_MAC
    r.addi("a0", "s0", ST_EXP_MAC)
    r.li("a1", 32)
    r.call("rx_bytes")

    # Zero entire CODE_DBUS (1024 B) and DATA_BASE (1024 B) before receiving
    r.li("a0", CODE_DBUS)
    r.li("a1", CODE_SIZE)
    r.call("zero_mem")
    r.li("a0", DATA_BASE)
    r.li("a1", DATA_SIZE)
    r.call("zero_mem")

    # Receive raw native RV32I machine instructions directly into CODE_DBUS
    r.li("a0", CODE_DBUS)
    r.mv("a1", "s3")
    r.call("rx_bytes")

    # Receive input data directly into DATA_BASE (if in_len > 0)
    r.beq("s4", 0, "skip_in_rx")
    r.li("a0", DATA_BASE)
    r.mv("a1", "s4")
    r.call("rx_bytes")
    r.label("skip_in_rx")

    # -------------------------------------------------------------------------
    # Hardware SHA-256 Engine: Compute HMAC-SHA256(KEY, header || code || in_data)
    # -------------------------------------------------------------------------
    # Pass 1 (Inner): SHA256( (KEY ^ 0x36) || header_4B || code || in_data )
    r.call("sha_init")
    r.li("a0", 0x36363636)
    r.call("sha_feed_key_block")

    # Feed header word = (in_len << 16) | code_len
    r.slli("t0", "s4", 16)
    r.or_("a0", "t0", "s3")
    r.call("sha_feed_word")

    # Feed code words from CODE_DBUS
    r.li("a0", CODE_DBUS)
    r.mv("a1", "s3")
    r.call("sha_feed_buf")

    # Feed input words from DATA_BASE
    r.beq("s4", 0, "skip_in_hash")
    r.li("a0", DATA_BASE)
    r.mv("a1", "s4")
    r.call("sha_feed_buf")
    r.label("skip_in_hash")

    r.call("sha_finish")

    # Save inner digest (8 words from SHA_H_0..7) to MON_STATE + ST_INNER
    r.addi("t0", "s0", ST_INNER)
    r.mv("t1", "s2")
    r.li("t2", 8)
    r.label("copy_inner")
    r.lw("t3", "t1", 0x40)
    r.sw("t3", "t0", 0)
    r.addi("t0", "t0", 4)
    r.addi("t1", "t1", 4)
    r.addi("t2", "t2", -1)
    r.bne("t2", 0, "copy_inner")

    # Pass 2 (Outer): SHA256( (KEY ^ 0x5C) || inner_digest )
    r.call("sha_init")
    r.li("a0", 0x5C5C5C5C)
    r.call("sha_feed_key_block")
    r.addi("a0", "s0", ST_INNER)
    r.li("a1", 32)
    r.call("sha_feed_buf")
    r.call("sha_finish")

    # Copy computed HW HMAC to resp.hw_mac AND constant-time compare with expected_mac
    r.addi("t0", "s0", R_HW_MAC)
    r.addi("t1", "s0", ST_EXP_MAC)
    r.mv("t2", "s2")
    r.li("t3", 8)
    r.li("t4", 0)                     # constant-time XOR accumulator
    r.label("cmp_mac")
    r.lw("t5", "t2", 0x40)            # hw_mac[i]
    r.sw("t5", "t0", 0)
    r.lw("t6", "t1", 0)               # exp_mac[i]
    r.xor("t5", "t5", "t6")
    r.or_("t4", "t4", "t5")
    r.addi("t0", "t0", 4)
    r.addi("t1", "t1", 4)
    r.addi("t2", "t2", 4)
    r.addi("t3", "t3", -1)
    r.bne("t3", 0, "cmp_mac")

    r.bne("t4", 0, "auth_fail")

    # -------------------------------------------------------------------------
    # AUTHENTICATED! Enter Hardware U-Mode & Execute Raw Native RV32I Silicon Code
    # -------------------------------------------------------------------------
    r.lw("t0", "s0", ST_EXEC_CNT)
    r.addi("t0", "t0", 1)
    r.sw("t0", "s0", ST_EXEC_CNT)

    r.li("t0", 1)
    r.sw("t0", "s0", ST_IN_UMODE)

    r.fence()
    r.fence_i()

    # Set mepc = CODE_IBUS, mstatus = 0 (MPP = 00 = U-mode)
    r.li("t0", CODE_IBUS)
    r.csrw(0x341, "t0")
    r.csrw(0x300, 0)

    # Record start cycle right before clearing regs & entering U-mode
    r.csrr("t0", CSR_MPCCR)
    r.sw("t0", "s0", ST_T_START)

    # Set U-mode ABI registers: sp = DATA_BASE + DATA_SIZE, a0 = DATA_BASE, a1 = in_len
    r.li("sp", DATA_BASE + DATA_SIZE)
    r.li("a0", DATA_BASE)
    r.mv("a1", "s4")

    # Scrub ALL other GPRs so zero M-mode pointers or secrets leak into U-mode
    for g in range(1, 32):
        if g not in (2, 10, 11):
            r.addi(g, 0, 0)

    # Drop privilege to U-mode and jump straight to raw native RV32I at 0x4038_4000!
    r.mret()

    # --- Error Paths (pre-execution) ---
    r.label("auth_fail")
    r.li("a0", CODE_DBUS)
    r.li("a1", CODE_SIZE)
    r.call("zero_mem")
    r.li("a0", DATA_BASE)
    r.li("a1", DATA_SIZE)
    r.call("zero_mem")
    r.li("t0", STATUS_ERR_AUTH)
    r.j("pre_exec_err")

    r.label("bad_len")
    r.li("t0", STATUS_ERR_LEN)

    r.label("pre_exec_err")
    r.sw("t0", "s0", R_STATUS)
    for off in (R_MCAUSE, R_MEPC, R_MTVAL, R_MSTATUS, R_CYCLES, R_RET_A0, R_RET_A1):
        r.sw(0, "s0", off)

    # -------------------------------------------------------------------------
    # Build & Transmit 96-Byte Response Packet (Monitor Survives Everything!)
    # -------------------------------------------------------------------------
    r.label("send_exec_resp")
    r.li("t0", int.from_bytes(b"RES1", "little"))
    r.sw("t0", "s0", R_MAGIC)

    # Check M-mode secret canary integrity (16 bytes at SECRET_ADDR)
    r.li("t0", SECRET_ADDR)
    r.li("t4", 0)
    for idx, word in enumerate(CANARY_WORDS):
        r.lw("t1", "t0", idx * 4)
        r.li("t2", word)
        r.xor("t1", "t1", "t2")
        r.or_("t4", "t4", "t1")
    r.sltiu("t4", "t4", 1)            # canary_ok = 1 if diff == 0 else 0
    r.sw("t4", "s0", R_CANARY_OK)

    # Copy first 4 words of DATA_BASE into response
    r.li("t0", DATA_BASE)
    for idx in range(4):
        r.lw("t1", "t0", idx * 4)
        r.sw("t1", "s0", R_OUT0 + idx * 4)

    r.lw("t0", "s0", ST_EXEC_CNT)
    r.sw("t0", "s0", R_EXEC_CNT)
    r.csrr("t0", 0x3A0)
    r.sw("t0", "s0", R_PMPCFG0)

    # Send 96 bytes as 3 x 32-byte flushed USB-Serial-JTAG packets
    r.addi("a0", "s0", ST_RESP)
    r.call("tx_chunk_32")
    r.call("tx_chunk_32")
    r.call("tx_chunk_32")
    r.j("listen")

    # =========================================================================
    # Leaf & Small Helper Routines
    # =========================================================================

    # rx_byte() -> a0 (blocking read 1 byte from USB-Serial-JTAG)
    r.label("rx_byte")
    r.lw("t0", "s1", 4)
    r.andi("t0", "t0", 4)             # SERIAL_OUT_EP_DATA_AVAIL
    r.beq("t0", 0, "rx_byte")
    r.lw("a0", "s1", 0)
    r.andi("a0", "a0", 0xFF)
    r.ret()

    # rx_u16() -> a0 (little-endian uint16)
    r.label("rx_u16")
    r.addi("sp", "sp", -8)
    r.sw("ra", "sp", 0)
    r.call("rx_byte")
    r.sw("a0", "sp", 4)
    r.call("rx_byte")
    r.slli("a0", "a0", 8)
    r.lw("t0", "sp", 4)
    r.or_("a0", "a0", "t0")
    r.lw("ra", "sp", 0)
    r.addi("sp", "sp", 8)
    r.ret()

    # rx_bytes(a0=dst, a1=len)
    r.label("rx_bytes")
    r.addi("sp", "sp", -12)
    r.sw("ra", "sp", 0)
    r.sw("s5", "sp", 4)
    r.sw("s6", "sp", 8)
    r.mv("s5", "a0")
    r.mv("s6", "a1")
    r.label("rx_bytes_lp")
    r.beq("s6", 0, "rx_bytes_done")
    r.call("rx_byte")
    r.sb("a0", "s5", 0)
    r.addi("s5", "s5", 1)
    r.addi("s6", "s6", -1)
    r.j("rx_bytes_lp")
    r.label("rx_bytes_done")
    r.lw("ra", "sp", 0)
    r.lw("s5", "sp", 4)
    r.lw("s6", "sp", 8)
    r.addi("sp", "sp", 12)
    r.ret()

    # tx_chunk_32(a0=src) -> advances a0 by 32
    r.label("tx_chunk_32")
    r.li("a1", 32)
    # fallthrough to tx_n_bytes

    # tx_n_bytes(a0=src, a1=len) -> advances a0 by len, flushes USB TX
    r.label("tx_n_bytes")
    r.label("tx_lp")
    r.beq("a1", 0, "tx_flush")
    r.label("tx_wait")
    r.lw("t0", "s1", 4)
    r.andi("t0", "t0", 2)             # SERIAL_IN_EP_DATA_FREE
    r.beq("t0", 0, "tx_wait")
    r.lbu("t0", "a0", 0)
    r.sw("t0", "s1", 0)
    r.addi("a0", "a0", 1)
    r.addi("a1", "a1", -1)
    r.j("tx_lp")
    r.label("tx_flush")
    r.li("t0", 1)
    r.sw("t0", "s1", 4)               # WR_DONE
    r.ret()

    # zero_mem(a0=dst, a1=byte_len multiple of 4)
    r.label("zero_mem")
    r.beq("a1", 0, "zero_done")
    r.sw(0, "a0", 0)
    r.addi("a0", "a0", 4)
    r.addi("a1", "a1", -4)
    r.j("zero_mem")
    r.label("zero_done")
    r.ret()

    # sha_init()
    r.label("sha_init")
    r.li("t0", 2)                     # SHA-256 mode
    r.sw("t0", "s2", 0)
    r.sw(0, "s0", ST_SHA_POS)
    r.li("t0", 1)
    r.sw("t0", "s0", ST_SHA_1ST)
    r.sw(0, "s0", ST_SHA_LEN)
    r.ret()

    # sha_feed_word(a0=word): streaming word feeder into HW SHA_M_MEM
    r.label("sha_feed_word")
    r.lw("t0", "s0", ST_SHA_POS)
    r.slli("t1", "t0", 2)
    r.add("t1", "t1", "s2")
    r.sw("a0", "t1", 0x80)            # SHA_M[pos]
    r.addi("t0", "t0", 1)
    r.sw("t0", "s0", ST_SHA_POS)
    r.lw("t1", "s0", ST_SHA_LEN)
    r.addi("t1", "t1", 4)
    r.sw("t1", "s0", ST_SHA_LEN)
    r.li("t2", 16)
    r.bne("t0", "t2", "sha_fw_ret")
    # Flush 64-byte block into ESP32-C3 hardware SHA accelerator
    r.sw(0, "s0", ST_SHA_POS)
    r.lw("t1", "s0", ST_SHA_1ST)
    r.li("t2", 1)
    r.beq("t1", 0, "sha_cont")
    r.sw(0, "s0", ST_SHA_1ST)
    r.sw("t2", "s2", 0x10)            # SHA_START_REG = 1
    r.j("sha_busy")
    r.label("sha_cont")
    r.sw("t2", "s2", 0x14)            # SHA_CONTINUE_REG = 1
    r.label("sha_busy")
    r.lw("t1", "s2", 0x18)            # SHA_BUSY_REG
    r.bne("t1", 0, "sha_busy")
    r.label("sha_fw_ret")
    r.ret()

    # sha_feed_buf(a0=src, a1=byte_len multiple of 4)
    r.label("sha_feed_buf")
    r.addi("sp", "sp", -12)
    r.sw("ra", "sp", 0)
    r.sw("s5", "sp", 4)
    r.sw("s6", "sp", 8)
    r.mv("s5", "a0")
    r.mv("s6", "a1")
    r.label("sfb_lp")
    r.beq("s6", 0, "sfb_done")
    r.lw("a0", "s5", 0)
    r.call("sha_feed_word")
    r.addi("s5", "s5", 4)
    r.addi("s6", "s6", -4)
    r.j("sfb_lp")
    r.label("sfb_done")
    r.lw("ra", "sp", 0)
    r.lw("s5", "sp", 4)
    r.lw("s6", "sp", 8)
    r.addi("sp", "sp", 12)
    r.ret()

    # sha_feed_key_block(a0=pad_word: 0x36363636 or 0x5C5C5C5C)
    r.label("sha_feed_key_block")
    r.addi("sp", "sp", -16)
    r.sw("ra", "sp", 0)
    r.sw("s5", "sp", 4)
    r.sw("s6", "sp", 8)
    r.sw("s7", "sp", 12)
    r.mv("s5", "a0")                  # pad_word
    r.li("s6", KEY_ADDR)
    r.li("s7", 8)
    r.label("sfk_lp1")
    r.lw("a0", "s6", 0)
    r.xor("a0", "a0", "s5")
    r.call("sha_feed_word")
    r.addi("s6", "s6", 4)
    r.addi("s7", "s7", -1)
    r.bne("s7", 0, "sfk_lp1")
    r.li("s7", 8)
    r.label("sfk_lp2")
    r.mv("a0", "s5")
    r.call("sha_feed_word")
    r.addi("s7", "s7", -1)
    r.bne("s7", 0, "sfk_lp2")
    r.lw("ra", "sp", 0)
    r.lw("s5", "sp", 4)
    r.lw("s6", "sp", 8)
    r.lw("s7", "sp", 12)
    r.addi("sp", "sp", 16)
    r.ret()

    # sha_finish(): FIPS 180-4 SHA-256 padding + final hardware block
    r.label("sha_finish")
    r.addi("sp", "sp", -8)
    r.sw("ra", "sp", 0)
    r.sw("s5", "sp", 4)
    r.lw("s5", "s0", ST_SHA_LEN)
    r.slli("s5", "s5", 3)             # s5 = total bit length (< 2^32)

    r.li("a0", 0x00000080)            # 0x80 byte followed by 3 zero bytes (LE word)
    r.call("sha_feed_word")

    r.label("sha_pad_lp")
    r.lw("t0", "s0", ST_SHA_POS)
    r.li("t1", 14)
    r.beq("t0", "t1", "sha_pad_len")
    r.li("a0", 0)
    r.call("sha_feed_word")
    r.j("sha_pad_lp")

    r.label("sha_pad_len")
    r.li("a0", 0)                     # upper 32 bits of 64-bit bit length
    r.call("sha_feed_word")

    # bswap32(s5) for big-endian bit length in LE memory order
    r.andi("t0", "s5", 0xFF)
    r.slli("t0", "t0", 24)
    r.srli("t1", "s5", 8)
    r.andi("t1", "t1", 0xFF)
    r.slli("t1", "t1", 16)
    r.or_("t0", "t0", "t1")
    r.srli("t1", "s5", 16)
    r.andi("t1", "t1", 0xFF)
    r.slli("t1", "t1", 8)
    r.or_("t0", "t0", "t1")
    r.srli("t1", "s5", 24)
    r.or_("a0", "t0", "t1")
    r.call("sha_feed_word")

    r.lw("ra", "sp", 0)
    r.lw("s5", "sp", 4)
    r.addi("sp", "sp", 8)
    r.ret()

    return r.finish()


def build_monitor_image(out_path: Path | None = None) -> tuple[bytes, int]:
    pass1 = build_monitor_code(0)
    code = build_monitor_code(len(pass1))
    assert len(code) == len(pass1)
    image = pack_esp32c3_rom(code, MON_BASE)
    if len(image) >= 3072:
        raise ValueError(f"monitor image too large: {len(image)} bytes (limit < 3072)")
    if out_path is not None:
        out_path.write_bytes(image)
    return image, len(code)


if __name__ == "__main__":
    out = Path(__file__).parent / "monitor.bin"
    image, code_len = build_monitor_image(out)
    print(f"Built {out.name}: code={code_len} B, total ROM image={len(image)} B (< 3072 B budget)")

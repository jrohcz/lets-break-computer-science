"""Host Proof-Carrying Silicon runner for physical ESP32-C3 (/dev/cu.usbmodem1101).

Pipeline:
  1. Synthesize high-level intents directly into raw native RV32I machine code.
  2. Formally verify raw RV32I binaries in Z3/SMT (ISA, memory/MMIO, CF, termination, spec).
  3. Sign verified payloads with HMAC-SHA256 (verified in silicon by HW SHA-256 engine).
  4. Stream raw RV32I binaries straight into ESP32-C3 SRAM over USB-Serial-JTAG.
  5. Execute at 160 MHz inside hardware RISC-V PMP U-mode with zero VM, zero OS, zero reflash.
  6. Run live tampered-byte and Z3-bypassed rogue attacks proving HW SHA-256 + HW PMP survival.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import hmac
from pathlib import Path
from struct import pack, unpack
import sys
import time

import serial

from attacks import build_attacks
from constants import (
    CANARY_WORDS,
    CMD_CLK,
    CMD_EXEC,
    CMD_PING,
    CODE_IBUS,
    DATA_BASE,
    DEMO_HMAC_KEY,
    MCAUSE_NAMES,
    PMP_CFG0,
    SECRET_ADDR,
    STATUS_ERR_AUTH,
    STATUS_ERR_FAULT,
    STATUS_OK,
)
from intents import all_tasks, synthesize_sensor_telemetry, synthesize_xtea_encrypt
from verifier import verify_rv32i


@dataclass
class SiliconReply:
    magic: bytes
    status: int
    mcause: int
    mepc: int
    mtval: int
    mstatus: int
    cycles: int
    ret_a0: int
    ret_a1: int
    canary_ok: int
    out_words: tuple[int, int, int, int]
    hw_mac: bytes
    exec_count: int
    pmpcfg0: int


class SiliconClient:
    def __init__(self, port: str, timeout: float = 2.0):
        self.port = port
        self.ser = serial.Serial(port, 115200, timeout=timeout)
        time.sleep(0.15)
        self.ser.reset_input_buffer()

    def close(self) -> None:
        self.ser.close()

    def _read_exact(self, n: int) -> bytes:
        buf = bytearray()
        deadline = time.perf_counter() + 2.5
        while len(buf) < n and time.perf_counter() < deadline:
            chunk = self.ser.read(n - len(buf))
            if chunk:
                buf.extend(chunk)
        if len(buf) != n:
            raise RuntimeError(f"serial short read: expected {n} bytes, got {len(buf)} ({bytes(buf).hex()})")
        return bytes(buf)

    def ping(self) -> dict:
        self.ser.write(bytes([CMD_PING]))
        raw = self._read_exact(32)
        magic, status, mon_bytes, pmpcfg0, code_ibus, data_base, secret_addr, exec_cnt = unpack("<4s7I", raw)
        assert magic == b"PCS1", f"unexpected PING magic: {magic!r}"
        return {
            "magic": magic.decode(),
            "status": status,
            "mon_code_bytes": mon_bytes,
            "pmpcfg0": pmpcfg0,
            "code_ibus": code_ibus,
            "data_base": data_base,
            "secret_addr": secret_addr,
            "exec_count": exec_cnt,
        }

    def measure_clock_mhz(self, interval_s: float = 0.25) -> tuple[float, int, float]:
        self.ser.write(bytes([CMD_CLK]))
        r1 = self._read_exact(8)
        t1 = time.perf_counter()
        time.sleep(interval_s)
        self.ser.write(bytes([CMD_CLK]))
        r2 = self._read_exact(8)
        t2 = time.perf_counter()
        m1, c1 = unpack("<4sI", r1)
        m2, c2 = unpack("<4sI", r2)
        assert m1 == b"CLK1" and m2 == b"CLK1"
        delta_cycles = (c2 - c1) & 0xFFFFFFFF
        dt = t2 - t1
        return (delta_cycles / dt / 1e6), delta_cycles, dt

    def exec_native(
        self,
        code: bytes,
        in_data: bytes = b"",
        tamper_byte_index: int | None = None,
    ) -> tuple[SiliconReply, bytes, bytes]:
        hdr = pack("<HH", len(code), len(in_data))
        signed_mac = hmac.new(DEMO_HMAC_KEY, hdr + code + in_data, hashlib.sha256).digest()
        tx_code = bytearray(code)
        if tamper_byte_index is not None:
            tx_code[tamper_byte_index] ^= 0x01
        tx_code_bytes = bytes(tx_code)
        wire_mac = hmac.new(DEMO_HMAC_KEY, hdr + tx_code_bytes + in_data, hashlib.sha256).digest()

        frame = bytes([CMD_EXEC]) + hdr + signed_mac + tx_code_bytes + in_data
        self.ser.write(frame)
        self.ser.flush()

        raw = self._read_exact(96)
        magic, status, mcause, mepc, mtval, mstatus, cycles, a0, a1, canary_ok = unpack("<4s9I", raw[:40])
        out_words = unpack("<4I", raw[40:56])
        hw_mac = raw[56:88]
        exec_count, pmpcfg0 = unpack("<2I", raw[88:96])
        assert magic == b"RES1", f"unexpected RES magic: {magic!r}"

        reply = SiliconReply(
            magic=magic,
            status=status,
            mcause=mcause,
            mepc=mepc,
            mtval=mtval,
            mstatus=mstatus,
            cycles=cycles,
            ret_a0=a0,
            ret_a1=a1,
            canary_ok=canary_ok,
            out_words=out_words,
            hw_mac=hw_mac,
            exec_count=exec_count,
            pmpcfg0=pmpcfg0,
        )
        return reply, signed_mac, wire_mac


def run_full_demo(port: str, transcript_path: Path | None = None) -> None:
    lines: list[str] = []

    def log(msg: str = "") -> None:
        print(msg, flush=True)
        lines.append(msg)

    log("=" * 78)
    log("PROOF-CARRYING NATIVE SILICON - LIVE PHYSICAL ESP32-C3 RUN")
    log("Target: ESP32-C3 (RV32IMC, 160 MHz, HW SHA-256, HW RISC-V PMP, zero OS/VM)")
    log("=" * 78)

    client = SiliconClient(port)
    try:
        # ---------------------------------------------------------------------
        # 0. Monitor Handshake & Live Silicon Clock Proof
        # ---------------------------------------------------------------------
        info = client.ping()
        assert info["pmpcfg0"] == PMP_CFG0
        assert info["code_ibus"] == CODE_IBUS
        assert info["data_base"] == DATA_BASE
        assert info["secret_addr"] == SECRET_ADDR
        log(f"\n[0] SILICON MONITOR HANDSHAKE (PING)")
        log(f"    magic          : {info['magic']}")
        log(f"    monitor code   : {info['mon_code_bytes']} bytes (< 3072 B budget)")
        log(f"    hw pmpcfg0     : {hex(info['pmpcfg0'])} (DATA RW-, CODE --X, all else DENIED)")
        log(f"    code arena     : {hex(info['code_ibus'])} (execute-only IBUS)")
        log(f"    data arena     : {hex(info['data_base'])} (RW no-exec DBUS)")
        log(f"    m-mode secret  : {hex(info['secret_addr'])} (outside PMP, U-mode DENIED)")
        log(f"    exec_count     : {info['exec_count']}")

        mhz, dc, dt = client.measure_clock_mhz(0.25)
        log(f"\n[0b] LIVE SILICON CLOCK MEASUREMENT (mcycle CSR 0x7E2)")
        log(f"    delta_cycles   : {dc:,} cycles over {dt:.4f} s -> {mhz:.2f} MHz")
        assert 155.0 <= mhz <= 165.0, f"expected ~160 MHz clock, measured {mhz:.2f} MHz"

        # ---------------------------------------------------------------------
        # 1. Synthesize -> Z3 Formally Verify -> HW HMAC Sign -> Live 160 MHz Run
        # ---------------------------------------------------------------------
        log("\n" + "-" * 78)
        log("[1] SYNTHESIZED NATIVE RV32I TASKS (Z3 PROVED + LIVE 160 MHz EXECUTION, ZERO REFLASH)")
        log("-" * 78)
        tasks = all_tasks()
        for idx, task in enumerate(tasks, 1):
            proof = verify_rv32i(
                task.code,
                task.in_len,
                max_steps=task.max_steps,
                postcondition=task.postcondition,
            )
            assert proof.ok and proof.functional_proved, f"Z3 verification failed for {task.name}: {proof.reason}"

            reply, signed_mac, _ = client.exec_native(task.code, task.sample_input)
            expected = task.reference_fn(task.sample_input)

            assert reply.status == STATUS_OK, f"{task.name} failed with status={reply.status}, mcause={reply.mcause}"
            assert reply.mcause == 8
            assert reply.hw_mac == signed_mac, "HW SHA-256 HMAC mismatch!"
            assert reply.canary_ok == 1
            assert reply.ret_a0 == expected["a0"], f"{task.name} a0 mismatch: {hex(reply.ret_a0)} vs {hex(expected['a0'])}"
            assert reply.ret_a1 == expected["a1"], f"{task.name} a1 mismatch: {hex(reply.ret_a1)} vs {hex(expected['a1'])}"
            assert reply.out_words == expected["out"], f"{task.name} out mismatch: {reply.out_words} vs {expected['out']}"

            us = reply.cycles / mhz
            log(f"\n  Task {idx}: {task.name}")
            log(f"    intent         : {task.description}")
            log(f"    native binary  : {proof.code_bytes} bytes ({proof.insn_count} RV32I instructions, zero bytecode/VM)")
            log(f"    Z3/SMT proof   : {proof.reason}")
            log(f"    Z3 metrics     : max_steps={proof.max_dynamic_steps}, mem_checks={proof.mem_checks}, cf_checks={proof.cf_checks}, prove_time={proof.verify_ms:.1f} ms")
            log(f"    HW HMAC-SHA256 : MATCH ({reply.hw_mac.hex()[:24]}...)")
            log(f"    silicon result : status=OK mcause={reply.mcause} ({MCAUSE_NAMES[reply.mcause]})")
            log(f"    silicon timing : {reply.cycles} cycles @ {mhz:.2f} MHz = {us:.2f} us (incl. mret+trap)")
            log(f"    verified out   : a0={hex(reply.ret_a0)} a1={hex(reply.ret_a1)} out[0..3]={[hex(w) for w in reply.out_words]}")
            log(f"    canary_ok      : {reply.canary_ok} (exec_count={reply.exec_count})")

        # ---------------------------------------------------------------------
        # 2. Tampered-Byte Wire Attack Killed by Silicon Hardware SHA-256
        # ---------------------------------------------------------------------
        log("\n" + "-" * 78)
        log("[2] TAMPERED-BYTE WIRE ATTACK (1-BIT FLIP KILLED BY SILICON HW SHA-256)")
        log("-" * 78)
        t_ref = tasks[0]
        prev_cnt = reply.exec_count
        tamper_reply, signed_mac, wire_mac = client.exec_native(
            t_ref.code, t_ref.sample_input, tamper_byte_index=0
        )
        assert tamper_reply.status == STATUS_ERR_AUTH
        assert tamper_reply.cycles == 0
        assert tamper_reply.exec_count == prev_cnt
        assert tamper_reply.hw_mac == wire_mac, "Silicon HW SHA-256 did not match tampered frame HMAC!"
        assert tamper_reply.hw_mac != signed_mac
        assert tamper_reply.canary_ok == 1
        assert tamper_reply.out_words == (0, 0, 0, 0), "Arena should be scrubbed on auth failure"

        log(f"  Payload          : {t_ref.name} with 1 bit flipped in instruction byte 0")
        log(f"  Expected HMAC    : {signed_mac.hex()[:32]}...")
        log(f"  Silicon HW HMAC  : {tamper_reply.hw_mac.hex()[:32]}... (matches independent HMAC of tampered bytes)")
        log(f"  Silicon verdict  : status=ERR_AUTH ({tamper_reply.status}), cycles={tamper_reply.cycles}, exec_count={tamper_reply.exec_count} (UNCHANGED)")
        log(f"  Result           : KILLED BY HARDWARE SHA-256 BEFORE EXECUTION; arena scrubbed, canary_ok={tamper_reply.canary_ok}")

        # ---------------------------------------------------------------------
        # 3. Host Z3 Rejection + Z3-Bypassed Silicon Hardware PMP Kill Suite
        # ---------------------------------------------------------------------
        log("\n" + "-" * 78)
        log("[3] HOST Z3 GATE + Z3-BYPASSED ROGUE NATIVE RV32I ATTACKS KILLED BY SILICON HW PMP")
        log("-" * 78)
        attacks = build_attacks()
        for atk in attacks:
            z3_res = verify_rv32i(atk.code, len(atk.in_data), max_steps=128)
            assert not z3_res.ok, f"Z3 failed to catch attack {atk.name}!"
            log(f"\n  Attack: {atk.name}")
            log(f"    goal           : {atk.description}")
            log(f"    Layer 1 (Z3)   : REJECTED in {z3_res.verify_ms:.2f} ms -> {z3_res.reason}")
            if z3_res.counterexample:
                log(f"    Z3 witness     : {z3_res.counterexample}")

            if not atk.send_to_silicon:
                log("    Layer 3 (PMP)  : [not transmitted: blocked at host Z3 gate]")
                continue

            # Deliberately BYPASS Z3 and sign with valid HMAC key to test Layer 3 (HW PMP)!
            atk_reply, atk_mac, _ = client.exec_native(atk.code, atk.in_data)
            assert atk_reply.hw_mac == atk_mac
            assert atk_reply.status == STATUS_ERR_FAULT, f"{atk.name} did NOT fault in silicon!"
            assert atk_reply.mcause == atk.expected_mcause, f"{atk.name} mcause={atk_reply.mcause} != {atk.expected_mcause}"
            if atk.expected_mtval is not None:
                assert atk_reply.mtval == atk.expected_mtval, f"{atk.name} mtval={hex(atk_reply.mtval)} != {hex(atk.expected_mtval)}"
            assert atk_reply.canary_ok == 1, f"CRITICAL: M-mode secret canary corrupted by {atk.name}!"
            # Verify NO M-mode canary word leaked into a0, a1, or out_words!
            for secret_w in CANARY_WORDS:
                assert atk_reply.ret_a0 != secret_w
                assert atk_reply.ret_a1 != secret_w
                assert secret_w not in atk_reply.out_words

            cname = MCAUSE_NAMES.get(atk_reply.mcause, f"mcause={atk_reply.mcause}")
            log(f"    Layer 2 (SHA)  : [deliberately signed with valid HMAC to test HW PMP defense-in-depth]")
            log(f"    Layer 3 (PMP)  : KILLED IN SILICON! status=ERR_FAULT ({atk_reply.status}) mcause={atk_reply.mcause} ({cname})")
            log(f"    trap state     : mepc={hex(atk_reply.mepc)} mtval={hex(atk_reply.mtval)} mstatus={hex(atk_reply.mstatus)} cycles={atk_reply.cycles}")
            log(f"    secret check   : canary_ok={atk_reply.canary_ok} (zero leakage: ret_a0={hex(atk_reply.ret_a0)})")

        # ---------------------------------------------------------------------
        # 4. Post-Attack Monitor Survival & Zero-Reflash Dynamic Execution Proof
        # ---------------------------------------------------------------------
        log("\n" + "-" * 78)
        log("[4] POST-ATTACK MONITOR SURVIVAL PROOF (ZERO RESET, ZERO REFLASH)")
        log("-" * 78)
        # Run Task A with calm sensor input (spread = 15 <= 500 -> anomaly = 0)
        t_calm = synthesize_sensor_telemetry()
        calm_in = pack("<8i", 100, 102, 105, 101, 110, 115, 108, 104)
        calm_reply, _, _ = client.exec_native(t_calm.code, calm_in)
        calm_exp = t_calm.reference_fn(calm_in)
        assert calm_reply.status == STATUS_OK and calm_reply.mcause == 8
        assert calm_reply.ret_a0 == calm_exp["a0"] and calm_reply.ret_a1 == 0
        assert calm_reply.out_words == calm_exp["out"] and calm_reply.canary_ok == 1
        log(f"  Post-attack Task A (calm input) : OK | sum={calm_reply.ret_a0} anomaly={calm_reply.ret_a1} cycles={calm_reply.cycles} canary_ok={calm_reply.canary_ok}")

        # Run Task B (XTEA) with a brand-new plaintext & key
        t_xtea = synthesize_xtea_encrypt()
        xtea_in2 = pack("<6I", 0x01234567, 0x89ABCDEF, 0xDEADBEEF, 0xCAFEBABE, 0x11223344, 0x55667788)
        xtea_reply, _, _ = client.exec_native(t_xtea.code, xtea_in2)
        xtea_exp2 = t_xtea.reference_fn(xtea_in2)
        assert xtea_reply.status == STATUS_OK and xtea_reply.mcause == 8
        assert xtea_reply.ret_a0 == xtea_exp2["a0"] and xtea_reply.ret_a1 == xtea_exp2["a1"]
        assert xtea_reply.canary_ok == 1
        log(f"  Post-attack Task B (XTEA vec 2) : OK | ct=({hex(xtea_reply.ret_a0)}, {hex(xtea_reply.ret_a1)}) cycles={xtea_reply.cycles} ({xtea_reply.cycles/mhz:.2f} us) canary_ok={xtea_reply.canary_ok}")

        final_ping = client.ping()
        log(f"  Final PING                      : magic={final_ping['magic']} exec_count={final_ping['exec_count']} pmpcfg0={hex(final_ping['pmpcfg0'])}")
        log("\nALL LIVE PHYSICAL SILICON CHECKS PASSED 100%!")
    finally:
        client.close()

    if transcript_path is not None:
        transcript_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Proof-Carrying Native Silicon ESP32-C3 host runner")
    ap.add_argument("--port", default="/dev/cu.usbmodem1101", help="ESP32-C3 USB-Serial-JTAG port")
    ap.add_argument("--transcript", default="", help="Optional path to save verbatim live transcript")
    args = ap.parse_args()
    out_path = Path(args.transcript) if args.transcript else None
    run_full_demo(args.port, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Automated test suite for 08-proof-carrying-silicon.

Usage:
  python test_pcs.py              # Offline tests (assembler, monitor budget, Z3 proofs & attacks)
  python test_pcs.py --hardware   # Also run full live ESP32-C3 physical silicon verification
"""
from __future__ import annotations

import argparse
from struct import pack
import sys

from attacks import build_attacks
from constants import CODE_IBUS, DATA_BASE
from intents import all_tasks
from monitor import build_monitor_image
from rv32i import RV32I, disassemble
from verifier import verify_rv32i


def test_monitor_build_budget() -> None:
    image, code_len = build_monitor_image(None)
    assert code_len < 3072, f"monitor code too large: {code_len}"
    assert len(image) < 3072, f"monitor ROM image too large: {len(image)}"
    assert image[0] == 0xE9
    print(f"[PASS] monitor build budget: code={code_len} B, ROM image={len(image)} B (< 3072 B)")


def test_rv32i_roundtrip() -> None:
    r = RV32I(CODE_IBUS)
    r.li("t0", 0x12345678)
    r.addi("t1", "t0", -16)
    r.add("t2", "t0", "t1")
    r.sub("t3", "t2", "t1")
    r.xor("t4", "t3", "t0")
    r.slli("t5", "t4", 3)
    r.srli("t6", "t5", 1)
    r.lw("a0", "sp", -4)
    r.sw("a0", "sp", -8)
    r.ecall()
    code = r.finish()
    insns = disassemble(code, CODE_IBUS)
    assert len(insns) == len(code) // 4
    assert insns[-1].mnemonic == "ecall"
    print(f"[PASS] RV32I encode/decode round-trip ({len(insns)} instructions)")


def test_synthesized_tasks_z3() -> None:
    for task in all_tasks():
        res = verify_rv32i(
            task.code,
            task.in_len,
            max_steps=task.max_steps,
            postcondition=task.postcondition,
        )
        assert res.ok, f"Z3 rejected valid task {task.name}: {res.reason}"
        assert res.functional_proved, f"Z3 did not prove functional spec for {task.name}"
        print(
            f"[PASS] Z3 proved {task.name}: {res.code_bytes} B, "
            f"max_steps={res.max_dynamic_steps}, mem_chk={res.mem_checks}, {res.verify_ms:.1f} ms"
        )


def test_attacks_rejected_by_z3() -> None:
    attacks = build_attacks()
    assert len(attacks) == 8
    for atk in attacks:
        res = verify_rv32i(atk.code, len(atk.in_data), max_steps=128)
        assert not res.ok, f"Z3 FAILED to reject attack {atk.name}!"
        print(f"[PASS] Z3 rejected {atk.name} ({res.verify_ms:.2f} ms): {res.reason}")


def test_z3_catches_functional_bug() -> None:
    """Negative test: deliberately corrupt one comparator in sort8 -> Z3 MUST return SAT counterexample."""
    task = all_tasks()[2]
    assert task.name == "sort8_network"
    # Replace the final comparator branch with NOP so last swap never happens!
    broken = bytearray(task.code)
    # Last swap is near the end; replacing any bge (opcode 0x63) with addi x0,x0,0 (0x00000013)
    insns = disassemble(task.code, CODE_IBUS)
    last_bge = [ins for ins in insns if ins.mnemonic == "bge"][-1]
    off = last_bge.pc - CODE_IBUS
    # Replace the swap body after last_bge with NOPs so comparator (3,4) becomes no-op!
    broken[off + 4 : off + 8] = pack("<I", 0x00000013)
    broken[off + 8 : off + 12] = pack("<I", 0x00000013)
    broken[off + 12 : off + 16] = pack("<I", 0x00000013)
    res = verify_rv32i(bytes(broken), task.in_len, max_steps=task.max_steps, postcondition=task.postcondition)
    assert not res.ok and res.counterexample is not None
    print(f"[PASS] Z3 caught injected functional bug in sort8: {res.reason} | witness={res.counterexample}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hardware", action="store_true", help="Also run live ESP32-C3 hardware test suite")
    ap.add_argument("--port", default="/dev/cu.usbmodem1101")
    args = ap.parse_args()

    test_monitor_build_budget()
    test_rv32i_roundtrip()
    test_synthesized_tasks_z3()
    test_attacks_rejected_by_z3()
    test_z3_catches_functional_bug()

    if args.hardware:
        from host import run_full_demo
        run_full_demo(args.port, None)
    print("\nALL TESTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

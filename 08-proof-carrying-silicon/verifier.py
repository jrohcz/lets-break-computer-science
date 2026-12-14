"""Z3/SMT Formal Verifier over actual 32-bit RV32I machine-instruction semantics.

Proves BEFORE transmission to silicon:
  1. Instruction-set confinement (pure user RV32I + ECALL only; zero CSR/privileged ops).
  2. Spatial memory & MMIO safety for ALL symbolic inputs:
     every load/store address stays inside [DATA_BASE, DATA_BASE + DATA_SIZE) and is aligned.
  3. Control-flow containment: every branch/jump target stays inside [CODE_IBUS, CODE_IBUS + len)
     and is 4-byte aligned.
  4. Strict termination / step bound: no feasible execution path exceeds `max_steps`.
  5. Optional full functional postcondition proof over all symbolic inputs (strict unsat).

Uses concrete fast-path evaluation + Z3 hash-consed DAG state merging at diamond
reconvergence points so deep loops (32-round XTEA) and branching networks
(19-comparator sort8) verify cleanly with zero solver pollution.
"""
from __future__ import annotations

from dataclasses import dataclass
import heapq
import time
from typing import Callable

import z3

from constants import CODE_IBUS, DATA_BASE, DATA_SIZE, MAX_CODE_LEN, MAX_IN_LEN
from rv32i import DecodedInsn, disassemble


@dataclass
class ProofResult:
    ok: bool
    reason: str
    code_bytes: int
    insn_count: int
    max_dynamic_steps: int
    mem_checks: int
    cf_checks: int
    functional_proved: bool
    verify_ms: float
    counterexample: dict | None = None


def _bv32(v: int) -> z3.BitVecRef:
    return z3.BitVecVal(v & 0xFFFFFFFF, 32)


def _u32(expr: z3.BitVecRef) -> int | None:
    if z3.is_bv_value(expr):
        return expr.as_long()
    return None


def _s32(v: int) -> int:
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v >= 0x80000000 else v


class ArenaMem:
    """Word-addressed model of [DATA_BASE, DATA_BASE + DATA_SIZE) with concrete fast-path."""

    def __init__(self, words: dict[int, z3.BitVecRef] | None = None, sym_arr: z3.ArrayRef | None = None):
        self.words: dict[int, z3.BitVecRef] = dict(words) if words else {}
        self.sym_arr: z3.ArrayRef | None = sym_arr

    def _to_array(self) -> z3.ArrayRef:
        arr = self.sym_arr if self.sym_arr is not None else z3.K(z3.BitVecSort(32), _bv32(0))
        for widx, val in self.words.items():
            arr = z3.Store(arr, _bv32(widx), val)
        return arr

    def read_word(self, widx_expr: z3.BitVecRef) -> z3.BitVecRef:
        c = _u32(widx_expr)
        if c is not None and self.sym_arr is None:
            return self.words.get(c, _bv32(0))
        return z3.Select(self._to_array(), widx_expr)

    def write_word(self, widx_expr: z3.BitVecRef, val: z3.BitVecRef) -> "ArenaMem":
        c = _u32(widx_expr)
        if c is not None and self.sym_arr is None:
            m = ArenaMem(self.words, None)
            m.words[c] = val
            return m
        arr = z3.Store(self._to_array(), widx_expr, val)
        return ArenaMem({}, arr)


@dataclass
class SymState:
    pc: int
    epoch: int
    max_steps: int
    path_cond: z3.BoolRef
    regs: list[z3.BitVecRef]
    mem: ArenaMem


def _extract_model(solver: z3.Solver, sym_inputs: list[z3.BitVecRef], extra: dict | None = None) -> dict:
    m = solver.model()
    out = {}
    for idx, v in enumerate(sym_inputs):
        val = m.evaluate(v, model_completion=True)
        out[f"in_{idx}"] = hex(val.as_long()) if z3.is_bv_value(val) else str(val)
    if extra:
        for k, expr in extra.items():
            if isinstance(expr, z3.ExprRef):
                val = m.evaluate(expr, model_completion=True)
                out[k] = hex(val.as_long()) if z3.is_bv_value(val) else str(val)
            else:
                out[k] = expr
    return out


def _is_tautology(cond: z3.BoolRef) -> bool:
    if z3.is_true(cond):
        return True
    s = z3.Solver()
    s.add(z3.Not(cond))
    return s.check() == z3.unsat


def _is_sat(cond: z3.BoolRef) -> bool:
    if z3.is_true(cond):
        return True
    if z3.is_false(cond):
        return False
    s = z3.Solver()
    s.add(cond)
    return s.check() == z3.sat


def _merge_states(a: SymState, b: SymState) -> SymState:
    """Merge two symbolic states at the same (epoch, pc) using exact Z3 DAG ITE."""
    assert a.pc == b.pc and a.epoch == b.epoch
    cond = a.path_cond
    new_regs = [_bv32(0)]
    for i in range(1, 32):
        if a.regs[i].eq(b.regs[i]):
            new_regs.append(a.regs[i])
        else:
            new_regs.append(z3.If(cond, a.regs[i], b.regs[i]))
    if a.mem.sym_arr is None and b.mem.sym_arr is None:
        merged_words: dict[int, z3.BitVecRef] = {}
        all_keys = set(a.mem.words.keys()) | set(b.mem.words.keys())
        for k in all_keys:
            va = a.mem.words.get(k, _bv32(0))
            vb = b.mem.words.get(k, _bv32(0))
            merged_words[k] = va if va.eq(vb) else z3.If(cond, va, vb)
        new_mem = ArenaMem(merged_words, None)
    else:
        new_mem = ArenaMem({}, z3.If(cond, a.mem._to_array(), b.mem._to_array()))

    if z3.is_true(a.path_cond) or z3.is_true(b.path_cond):
        new_cond = z3.BoolVal(True)
    else:
        cand = z3.Or(a.path_cond, b.path_cond)
        new_cond = z3.BoolVal(True) if _is_tautology(cand) else cand

    return SymState(
        pc=a.pc,
        epoch=a.epoch,
        max_steps=max(a.max_steps, b.max_steps),
        path_cond=new_cond,
        regs=new_regs,
        mem=new_mem,
    )


def verify_rv32i(
    code: bytes,
    in_len: int,
    max_steps: int = 1024,
    postcondition: Callable[[list[z3.BitVecRef], list[z3.BitVecRef], ArenaMem], list[tuple[str, z3.BoolRef]]] | None = None,
) -> ProofResult:
    """Formally verify raw native RV32I machine code over symbolic 32-bit inputs."""
    t0 = time.perf_counter()

    if not code or len(code) > MAX_CODE_LEN or len(code) % 4 != 0:
        return ProofResult(False, f"invalid code_len={len(code)}", len(code), 0, 0, 0, 0, False, 0.0)
    if in_len < 0 or in_len > MAX_IN_LEN or in_len % 4 != 0:
        return ProofResult(False, f"invalid in_len={in_len}", len(code), 0, 0, 0, 0, False, 0.0)

    # 1. Static ISA confinement gate
    try:
        insns = disassemble(code, CODE_IBUS)
    except ValueError as exc:
        return ProofResult(
            False,
            f"ISA gate rejected binary: {exc}",
            len(code),
            len(code) // 4,
            0,
            0,
            0,
            False,
            (time.perf_counter() - t0) * 1000.0,
        )

    code_end = CODE_IBUS + len(code)
    insn_map: dict[int, DecodedInsn] = {ins.pc: ins for ins in insns}

    # 2. Initial symbolic state matching ESP32-C3 monitor's U-mode entry
    in_words_cnt = in_len // 4
    sym_inputs = [z3.BitVec(f"in_{i}", 32) for i in range(in_words_cnt)]
    init_words = {(DATA_BASE >> 2) + i: sym_w for i, sym_w in enumerate(sym_inputs)}
    mem0 = ArenaMem(init_words, None)

    regs0 = [_bv32(0) for _ in range(32)]
    regs0[2] = _bv32(DATA_BASE + DATA_SIZE)  # sp
    regs0[10] = _bv32(DATA_BASE)             # a0
    regs0[11] = _bv32(in_len)                # a1

    init_state = SymState(
        pc=CODE_IBUS,
        epoch=0,
        max_steps=0,
        path_cond=z3.BoolVal(True),
        regs=regs0,
        mem=mem0,
    )

    pending: dict[tuple[int, int], SymState] = {(0, CODE_IBUS): init_state}
    heap: list[tuple[int, int]] = [(0, CODE_IBUS)]
    halted_states: list[SymState] = []

    mem_checks = 0
    cf_checks = 0

    def enqueue(st: SymState) -> None:
        key = (st.epoch, st.pc)
        if key in pending:
            pending[key] = _merge_states(pending[key], st)
        else:
            pending[key] = st
            heapq.heappush(heap, key)

    def check_mem_access(st: SymState, addr: z3.BitVecRef, width: int) -> ProofResult | None:
        nonlocal mem_checks
        mem_checks += 1
        c_addr = _u32(addr)
        if c_addr is not None:
            if (
                DATA_BASE <= c_addr <= (DATA_BASE + DATA_SIZE - width)
                and (c_addr & (width - 1)) == 0
            ):
                return None
            return ProofResult(
                False,
                f"MEMORY SAFETY VIOLATION at pc={hex(st.pc)}: concrete addr={hex(c_addr)} (width={width}) outside DATA arena [{hex(DATA_BASE)}, {hex(DATA_BASE + DATA_SIZE)})",
                len(code),
                len(insns),
                st.max_steps,
                mem_checks,
                cf_checks,
                False,
                (time.perf_counter() - t0) * 1000.0,
                counterexample={"pc": hex(st.pc), "addr": hex(c_addr)},
            )

        s = z3.Solver()
        s.add(st.path_cond)
        s.add(
            z3.Or(
                z3.ULT(addr, _bv32(DATA_BASE)),
                z3.UGT(addr, _bv32(DATA_BASE + DATA_SIZE - width)),
                (addr & _bv32(width - 1)) != _bv32(0),
            )
        )
        res = s.check()
        if res != z3.unsat:
            ce = _extract_model(s, sym_inputs, {"pc": hex(st.pc), "bad_addr": addr}) if res == z3.sat else {"status": str(res)}
            return ProofResult(
                False,
                f"MEMORY SAFETY VIOLATION ({res}) at pc={hex(st.pc)}: symbolic address can escape DATA arena or misalign",
                len(code),
                len(insns),
                st.max_steps,
                mem_checks,
                cf_checks,
                False,
                (time.perf_counter() - t0) * 1000.0,
                counterexample=ce,
            )
        return None

    def check_target_pc(st: SymState, target_expr: z3.BitVecRef) -> tuple[int | None, ProofResult | None]:
        nonlocal cf_checks
        cf_checks += 1
        c_dst = _u32(target_expr)
        if c_dst is not None:
            if CODE_IBUS <= c_dst < code_end and (c_dst & 3) == 0:
                return c_dst, None
            return None, ProofResult(
                False,
                f"CONTROL-FLOW VIOLATION at pc={hex(st.pc)}: target={hex(c_dst)} outside code arena [{hex(CODE_IBUS)}, {hex(code_end)})",
                len(code),
                len(insns),
                st.max_steps,
                mem_checks,
                cf_checks,
                False,
                (time.perf_counter() - t0) * 1000.0,
                counterexample={"pc": hex(st.pc), "target": hex(c_dst)},
            )
        return None, ProofResult(
            False,
            f"CONTROL-FLOW VIOLATION at pc={hex(st.pc)}: unresolved symbolic jump target",
            len(code),
            len(insns),
            st.max_steps,
            mem_checks,
            cf_checks,
            False,
            (time.perf_counter() - t0) * 1000.0,
        )

    # 3. Symbolic execution loop over exact RV32I semantics
    while heap:
        key = heapq.heappop(heap)
        if key not in pending:
            continue
        st = pending.pop(key)

        if st.max_steps >= max_steps:
            return ProofResult(
                False,
                f"TERMINATION VIOLATION: execution path still active at pc={hex(st.pc)} after max_steps={max_steps}",
                len(code),
                len(insns),
                st.max_steps,
                mem_checks,
                cf_checks,
                False,
                (time.perf_counter() - t0) * 1000.0,
                counterexample={"pc": hex(st.pc), "steps": st.max_steps},
            )

        if st.pc not in insn_map:
            return ProofResult(
                False,
                f"CONTROL-FLOW VIOLATION: fell off end of code arena at pc={hex(st.pc)}",
                len(code),
                len(insns),
                st.max_steps,
                mem_checks,
                cf_checks,
                False,
                (time.perf_counter() - t0) * 1000.0,
            )

        ins = insn_map[st.pc]
        m = ins.mnemonic
        regs = list(st.regs)
        mem = st.mem
        next_step = st.max_steps + 1

        def set_rd(val: z3.BitVecRef) -> None:
            if ins.rd != 0:
                regs[ins.rd] = val

        if m == "ecall":
            halted_states.append(SymState(st.pc, st.epoch, next_step, st.path_cond, regs, mem))
            continue

        if m == "lui":
            set_rd(_bv32(ins.imm))
            next_pc = st.pc + 4
        elif m == "auipc":
            set_rd(_bv32(st.pc + ins.imm))
            next_pc = st.pc + 4
        elif m in ("addi", "slti", "sltiu", "xori", "ori", "andi", "slli", "srli", "srai"):
            a = regs[ins.rs1]
            ca = _u32(a)
            imm = ins.imm
            if ca is not None:
                if m == "addi": res = (ca + imm) & 0xFFFFFFFF
                elif m == "slti": res = 1 if _s32(ca) < imm else 0
                elif m == "sltiu": res = 1 if ca < (imm & 0xFFFFFFFF) else 0
                elif m == "xori": res = ca ^ (imm & 0xFFFFFFFF)
                elif m == "ori": res = ca | (imm & 0xFFFFFFFF)
                elif m == "andi": res = ca & (imm & 0xFFFFFFFF)
                elif m == "slli": res = (ca << (imm & 31)) & 0xFFFFFFFF
                elif m == "srli": res = ca >> (imm & 31)
                elif m == "srai": res = (_s32(ca) >> (imm & 31)) & 0xFFFFFFFF
                set_rd(_bv32(res))
            else:
                if m == "addi": set_rd(a + _bv32(imm))
                elif m == "slti": set_rd(z3.If(a < _bv32(imm), _bv32(1), _bv32(0)))
                elif m == "sltiu": set_rd(z3.If(z3.ULT(a, _bv32(imm)), _bv32(1), _bv32(0)))
                elif m == "xori": set_rd(a ^ _bv32(imm))
                elif m == "ori": set_rd(a | _bv32(imm))
                elif m == "andi": set_rd(a & _bv32(imm))
                elif m == "slli": set_rd(a << _bv32(imm & 31))
                elif m == "srli": set_rd(z3.LShR(a, _bv32(imm & 31)))
                elif m == "srai": set_rd(a >> _bv32(imm & 31))
            next_pc = st.pc + 4

        elif m in ("add", "sub", "sll", "slt", "sltu", "xor", "srl", "sra", "or", "and"):
            a, b = regs[ins.rs1], regs[ins.rs2]
            ca, cb = _u32(a), _u32(b)
            if ca is not None and cb is not None:
                if m == "add": res = (ca + cb) & 0xFFFFFFFF
                elif m == "sub": res = (ca - cb) & 0xFFFFFFFF
                elif m == "sll": res = (ca << (cb & 31)) & 0xFFFFFFFF
                elif m == "slt": res = 1 if _s32(ca) < _s32(cb) else 0
                elif m == "sltu": res = 1 if ca < cb else 0
                elif m == "xor": res = ca ^ cb
                elif m == "srl": res = ca >> (cb & 31)
                elif m == "sra": res = (_s32(ca) >> (cb & 31)) & 0xFFFFFFFF
                elif m == "or": res = ca | cb
                elif m == "and": res = ca & cb
                set_rd(_bv32(res))
            else:
                if m == "add": set_rd(a + b)
                elif m == "sub": set_rd(a - b)
                elif m == "sll": set_rd(a << (b & _bv32(31)))
                elif m == "slt": set_rd(z3.If(a < b, _bv32(1), _bv32(0)))
                elif m == "sltu": set_rd(z3.If(z3.ULT(a, b), _bv32(1), _bv32(0)))
                elif m == "xor": set_rd(a ^ b)
                elif m == "srl": set_rd(z3.LShR(a, b & _bv32(31)))
                elif m == "sra": set_rd(a >> (b & _bv32(31)))
                elif m == "or": set_rd(a | b)
                elif m == "and": set_rd(a & b)
            next_pc = st.pc + 4

        elif m in ("lw", "lh", "lhu", "lb", "lbu"):
            width = {"lw": 4, "lh": 2, "lhu": 2, "lb": 1, "lbu": 1}[m]
            c_base = _u32(regs[ins.rs1])
            addr = _bv32(c_base + ins.imm) if c_base is not None else (regs[ins.rs1] + _bv32(ins.imm))
            fail = check_mem_access(st, addr, width)
            if fail is not None:
                return fail
            c_addr = _u32(addr)
            widx = _bv32(c_addr >> 2) if c_addr is not None else z3.LShR(addr, 2)
            word_val = mem.read_word(widx)
            if m == "lw":
                set_rd(word_val)
            else:
                sh = (addr & _bv32(3)) << _bv32(3)
                shifted = z3.LShR(word_val, sh)
                if m == "lbu":
                    set_rd(shifted & _bv32(0xFF))
                elif m == "lb":
                    set_rd(z3.SignExt(24, z3.Extract(7, 0, shifted)))
                elif m == "lhu":
                    set_rd(shifted & _bv32(0xFFFF))
                elif m == "lh":
                    set_rd(z3.SignExt(16, z3.Extract(15, 0, shifted)))
            next_pc = st.pc + 4

        elif m in ("sw", "sh", "sb"):
            width = {"sw": 4, "sh": 2, "sb": 1}[m]
            c_base = _u32(regs[ins.rs1])
            addr = _bv32(c_base + ins.imm) if c_base is not None else (regs[ins.rs1] + _bv32(ins.imm))
            fail = check_mem_access(st, addr, width)
            if fail is not None:
                return fail
            c_addr = _u32(addr)
            widx = _bv32(c_addr >> 2) if c_addr is not None else z3.LShR(addr, 2)
            if m == "sw":
                mem = mem.write_word(widx, regs[ins.rs2])
            else:
                old_w = mem.read_word(widx)
                sh = (addr & _bv32(3)) << _bv32(3)
                mask = _bv32(0xFF if m == "sb" else 0xFFFF) << sh
                new_w = (old_w & ~mask) | ((regs[ins.rs2] & _bv32(0xFF if m == "sb" else 0xFFFF)) << sh)
                mem = mem.write_word(widx, new_w)
            next_pc = st.pc + 4

        elif m == "jal":
            set_rd(_bv32(st.pc + 4))
            dst, fail = check_target_pc(st, _bv32(st.pc + ins.imm))
            if fail is not None:
                return fail
            assert dst is not None
            next_epoch = st.epoch + (1 if dst <= st.pc else 0)
            enqueue(SymState(dst, next_epoch, next_step, st.path_cond, regs, mem))
            continue

        elif m == "jalr":
            c_base = _u32(regs[ins.rs1])
            target_expr = (
                _bv32((c_base + ins.imm) & 0xFFFFFFFE)
                if c_base is not None
                else ((regs[ins.rs1] + _bv32(ins.imm)) & _bv32(0xFFFFFFFE))
            )
            set_rd(_bv32(st.pc + 4))
            dst, fail = check_target_pc(st, target_expr)
            if fail is not None:
                return fail
            assert dst is not None
            next_epoch = st.epoch + (1 if dst <= st.pc else 0)
            enqueue(SymState(dst, next_epoch, next_step, st.path_cond, regs, mem))
            continue

        elif m in ("beq", "bne", "blt", "bge", "bltu", "bgeu"):
            r1, r2 = regs[ins.rs1], regs[ins.rs2]
            c1, c2 = _u32(r1), _u32(r2)
            taken_pc = (st.pc + ins.imm) & 0xFFFFFFFF
            fall_pc = st.pc + 4

            if c1 is not None and c2 is not None:
                cond_val = {
                    "beq": c1 == c2,
                    "bne": c1 != c2,
                    "blt": _s32(c1) < _s32(c2),
                    "bge": _s32(c1) >= _s32(c2),
                    "bltu": c1 < c2,
                    "bgeu": c1 >= c2,
                }[m]
                chosen_pc = taken_pc if cond_val else fall_pc
                dst, fail = check_target_pc(st, _bv32(chosen_pc))
                if fail is not None:
                    return fail
                assert dst is not None
                next_epoch = st.epoch + (1 if (cond_val and dst <= st.pc) else 0)
                enqueue(SymState(dst, next_epoch, next_step, st.path_cond, regs, mem))
                continue

            bcond = {
                "beq": r1 == r2,
                "bne": r1 != r2,
                "blt": r1 < r2,
                "bge": r1 >= r2,
                "bltu": z3.ULT(r1, r2),
                "bgeu": z3.UGE(r1, r2),
            }[m]

            taken_cond = bcond if z3.is_true(st.path_cond) else z3.And(st.path_cond, bcond)
            fall_cond = z3.Not(bcond) if z3.is_true(st.path_cond) else z3.And(st.path_cond, z3.Not(bcond))

            if _is_sat(taken_cond):
                dst, fail = check_target_pc(st, _bv32(taken_pc))
                if fail is not None:
                    return fail
                assert dst is not None
                next_epoch = st.epoch + (1 if dst <= st.pc else 0)
                enqueue(SymState(dst, next_epoch, next_step, taken_cond, regs, mem))

            if _is_sat(fall_cond):
                dst, fail = check_target_pc(st, _bv32(fall_pc))
                if fail is not None:
                    return fail
                assert dst is not None
                enqueue(SymState(dst, st.epoch, next_step, fall_cond, regs, mem))
            continue
        else:
            return ProofResult(False, f"unsupported mnemonic: {m}", len(code), len(insns), st.max_steps, mem_checks, cf_checks, False, (time.perf_counter() - t0) * 1000.0)

        if next_pc >= code_end:
            return ProofResult(
                False,
                f"CONTROL-FLOW VIOLATION: execution falls off end of code arena at {hex(next_pc)}",
                len(code),
                len(insns),
                next_step,
                mem_checks,
                cf_checks,
                False,
                (time.perf_counter() - t0) * 1000.0,
            )
        enqueue(SymState(next_pc, st.epoch, next_step, st.path_cond, regs, mem))

    if not halted_states:
        return ProofResult(False, "no reachable ECALL termination state", len(code), len(insns), 0, mem_checks, cf_checks, False, (time.perf_counter() - t0) * 1000.0)

    max_dyn = max(s.max_steps for s in halted_states)

    # 4. One-shot strict unsat functional postcondition proof across ALL halted states
    func_ok = False
    if postcondition is not None:
        for h in halted_states:
            obligations = postcondition(sym_inputs, h.regs, h.mem)
            if not obligations:
                continue
            s = z3.Solver()
            s.add(h.path_cond)
            s.add(z3.Or([z3.Not(prop) for _, prop in obligations]))
            res = s.check()
            if res != z3.unsat:
                # Identify exact failing obligation
                failed_name = "combined"
                for name, prop in obligations:
                    s2 = z3.Solver()
                    s2.add(h.path_cond)
                    s2.add(z3.Not(prop))
                    if s2.check() != z3.unsat:
                        failed_name = name
                        s = s2
                        break
                ce = _extract_model(s, sym_inputs, {"failed_spec": failed_name}) if res == z3.sat else {"status": str(res)}
                return ProofResult(
                    False,
                    f"FUNCTIONAL SPEC VIOLATION ({failed_name}: {res})",
                    len(code),
                    len(insns),
                    max_dyn,
                    mem_checks,
                    cf_checks,
                    False,
                    (time.perf_counter() - t0) * 1000.0,
                    counterexample=ce,
                )
        func_ok = True

    return ProofResult(
        ok=True,
        reason="PROVED: ISA-safe, memory/MMIO-safe, CF-safe, terminating" + (" + functional spec" if func_ok else ""),
        code_bytes=len(code),
        insn_count=len(insns),
        max_dynamic_steps=max_dyn,
        mem_checks=mem_checks,
        cf_checks=cf_checks,
        functional_proved=func_ok,
        verify_ms=(time.perf_counter() - t0) * 1000.0,
    )

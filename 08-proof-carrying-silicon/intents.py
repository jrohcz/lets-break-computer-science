"""High-level Intent -> Raw Native RV32I Machine Code Synthesizer.

Compiles declarative intents directly into 32-bit RV32I machine instructions
with zero C compiler, zero bytecode VM, and zero runtime OS, paired with
Z3 formal postconditions and Python reference oracles.
"""
from __future__ import annotations

from dataclasses import dataclass
from struct import pack, unpack
from typing import Callable

import z3

from constants import CODE_IBUS, DATA_BASE
from rv32i import RV32I


@dataclass
class SynthesizedTask:
    name: str
    description: str
    code: bytes
    in_len: int
    max_steps: int
    postcondition: Callable | None
    sample_input: bytes
    reference_fn: Callable[[bytes], dict]


# =============================================================================
# Task A: Real-Time Sensor Telemetry Aggregator & Anomaly Detector
# =============================================================================
def synthesize_sensor_telemetry(n_samples: int = 8, threshold: int = 500) -> SynthesizedTask:
    """Synthesize native RV32I code computing (sum, min, max, anomaly) over n signed int32s.

    ABI:
      Input:  DATA_BASE[0 .. n_samples-1] = n_samples signed 32-bit readings
      Output: DATA_BASE[0] = sum (mod 2^32)
              DATA_BASE[1] = min (signed 32-bit)
              DATA_BASE[2] = max (signed 32-bit)
              DATA_BASE[3] = anomaly (1 if signed(max - min) > threshold else 0)
              a0 = sum, a1 = anomaly
    """
    r = RV32I(CODE_IBUS)
    # a0 = DATA_BASE
    r.lw("t0", "a0", 0)          # t0 = x[0]
    r.mv("t1", "t0")             # t1 = sum = x[0]
    r.mv("t2", "t0")             # t2 = min = x[0]
    r.mv("t3", "t0")             # t3 = max = x[0]
    r.addi("t4", "a0", 4)        # t4 = ptr = &x[1]
    r.li("t5", n_samples - 1)    # t5 = remaining count

    r.label("loop")
    r.lw("t0", "t4", 0)          # t0 = *ptr
    r.add("t1", "t1", "t0")      # sum += t0

    # if t0 < min: min = t0
    r.bge("t0", "t2", "skip_min")
    r.mv("t2", "t0")
    r.label("skip_min")

    # if t0 > max: max = t0 (i.e. skip if max >= t0)
    r.bge("t3", "t0", "skip_max")
    r.mv("t3", "t0")
    r.label("skip_max")

    r.addi("t4", "t4", 4)
    r.addi("t5", "t5", -1)
    r.bne("t5", 0, "loop")

    # anomaly = 1 if (max - min) > threshold else 0 (unsigned spread check handles full int32 range!)
    r.sub("t6", "t3", "t2")      # spread = max - min (unsigned >= 0 since max >= min)
    r.li("t0", threshold)
    r.sltu("a1", "t0", "t6")     # a1 = (threshold <u spread) ? 1 : 0

    # Store results to DATA_BASE[0..3]
    r.sw("t1", "a0", 0)          # out[0] = sum
    r.sw("t2", "a0", 4)          # out[1] = min
    r.sw("t3", "a0", 8)          # out[2] = max
    r.sw("a1", "a0", 12)         # out[3] = anomaly
    r.mv("a0", "t1")             # return a0 = sum, a1 = anomaly
    r.ecall()

    code = r.finish()

    def postcond(sym_inputs, regs, mem):
        wbase = DATA_BASE >> 2
        out_sum = mem.read_word(z3.BitVecVal(wbase + 0, 32))
        out_min = mem.read_word(z3.BitVecVal(wbase + 1, 32))
        out_max = mem.read_word(z3.BitVecVal(wbase + 2, 32))
        out_anom = mem.read_word(z3.BitVecVal(wbase + 3, 32))

        expected_sum = sym_inputs[0]
        for x in sym_inputs[1:]:
            expected_sum = expected_sum + x

        obligations = [
            ("sum_exact_mod32", out_sum == expected_sum),
            ("a0_matches_sum", regs[10] == expected_sum),
            ("a1_matches_out3", regs[11] == out_anom),
            ("min_le_max", out_min <= out_max),
            (
                "anomaly_exact",
                out_anom == z3.If(z3.UGT(out_max - out_min, z3.BitVecVal(threshold, 32)), z3.BitVecVal(1, 32), z3.BitVecVal(0, 32)),
            ),
        ]
        # Prove out_min <= x_i <= out_max for ALL i AND out_min/out_max belong to {x_i}
        obligations.append(("min_is_member", z3.Or([out_min == x for x in sym_inputs])))
        obligations.append(("max_is_member", z3.Or([out_max == x for x in sym_inputs])))
        for i, x in enumerate(sym_inputs):
            obligations.append((f"min_le_x{i}", out_min <= x))
            obligations.append((f"max_ge_x{i}", out_max >= x))
        return obligations

    def ref(in_bytes: bytes) -> dict:
        xs = list(unpack(f"<{n_samples}i", in_bytes))
        s = sum(xs) & 0xFFFFFFFF
        mn = min(xs) & 0xFFFFFFFF
        mx = max(xs) & 0xFFFFFFFF
        spread = (mx - mn) & 0xFFFFFFFF
        anom = 1 if spread > threshold else 0
        return {"a0": s, "a1": anom, "out": (s, mn, mx, anom)}

    # Sample: includes negative values & spread = 612 > 500 -> anomaly = 1
    sample_vals = (-42, 120, 88, 570, 15, -10, 210, 49)
    return SynthesizedTask(
        name="sensor_telemetry_filter",
        description=f"{n_samples}-sample signed telemetry aggregator (sum, min, max, spread>{threshold} anomaly)",
        code=code,
        in_len=n_samples * 4,
        max_steps=200,
        postcondition=postcond,
        sample_input=pack(f"<{n_samples}i", *sample_vals),
        reference_fn=ref,
    )


# =============================================================================
# Task B: 32-Round XTEA 64-Bit Block Cipher (Pure Native RV32I, Dynamic Key Index)
# =============================================================================
def synthesize_xtea_encrypt(rounds: int = 32) -> SynthesizedTask:
    """Synthesize standard 32-round XTEA block cipher in raw native RV32I.

    ABI:
      Input:  DATA_BASE[0..1] = 64-bit plaintext (v0, v1)
              DATA_BASE[2..5] = 128-bit key (k0, k1, k2, k3)
      Output: DATA_BASE[0..1] = 64-bit ciphertext (v0, v1)
              a0 = v0, a1 = v1

    Note: Uses dynamic memory indexing `DATA_BASE + 8 + ((sum & 3) << 2)` so Z3
    must formally prove symbolic-address memory safety across all 2^192 inputs.
    """
    r = RV32I(CODE_IBUS)
    # a0 = DATA_BASE
    r.lw("t0", "a0", 0)          # t0 = v0
    r.lw("t1", "a0", 4)          # t1 = v1
    r.li("t2", 0)                # t2 = sum = 0
    r.li("t3", 0x9E3779B9)       # t3 = delta
    r.li("t4", rounds)           # t4 = round counter
    r.addi("s0", "a0", 8)        # s0 = &key[0] (DATA_BASE + 8)

    r.label("xtea_round")
    # f(v1) = ((v1 << 4) ^ (v1 >> 5)) + v1
    r.slli("t5", "t1", 4)
    r.srli("t6", "t1", 5)
    r.xor("t5", "t5", "t6")
    r.add("t5", "t5", "t1")

    # key_word = key[sum & 3]  <-- dynamic address verified by Z3!
    r.andi("s1", "t2", 3)
    r.slli("s1", "s1", 2)
    r.add("s1", "s0", "s1")
    r.lw("s2", "s1", 0)
    r.add("s2", "t2", "s2")      # sum + key[sum & 3]
    r.xor("t5", "t5", "s2")
    r.add("t0", "t0", "t5")      # v0 += (((v1<<4)^(v1>>5))+v1) ^ (sum + key[sum&3])

    # sum += delta
    r.add("t2", "t2", "t3")

    # f(v0) = ((v0 << 4) ^ (v0 >> 5)) + v0
    r.slli("t5", "t0", 4)
    r.srli("t6", "t0", 5)
    r.xor("t5", "t5", "t6")
    r.add("t5", "t5", "t0")

    # key_word = key[(sum >> 11) & 3]  <-- dynamic address verified by Z3!
    r.srli("s1", "t2", 11)
    r.andi("s1", "s1", 3)
    r.slli("s1", "s1", 2)
    r.add("s1", "s0", "s1")
    r.lw("s2", "s1", 0)
    r.add("s2", "t2", "s2")
    r.xor("t5", "t5", "s2")
    r.add("t1", "t1", "t5")      # v1 += (((v0<<4)^(v0>>5))+v0) ^ (sum + key[(sum>>11)&3])

    r.addi("t4", "t4", -1)
    r.bne("t4", 0, "xtea_round")

    # Store ciphertext and return a0=v0, a1=v1
    r.sw("t0", "a0", 0)
    r.sw("t1", "a0", 4)
    r.mv("a0", "t0")
    r.mv("a1", "t1")
    r.ecall()

    code = r.finish()

    def postcond(sym_inputs, regs, mem):
        # Verify final sum/output consistency and key preservation in DATA_BASE[2..5]
        wbase = DATA_BASE >> 2
        obligations = [
            ("a0_matches_out0", regs[10] == mem.read_word(z3.BitVecVal(wbase + 0, 32))),
            ("a1_matches_out1", regs[11] == mem.read_word(z3.BitVecVal(wbase + 1, 32))),
        ]
        for k_i in range(4):
            obligations.append(
                (f"key{k_i}_preserved", mem.read_word(z3.BitVecVal(wbase + 2 + k_i, 32)) == sym_inputs[2 + k_i])
            )
        return obligations

    def ref(in_bytes: bytes) -> dict:
        v0, v1, k0, k1, k2, k3 = unpack("<6I", in_bytes)
        k = (k0, k1, k2, k3)
        s = 0
        delta = 0x9E3779B9
        mask = 0xFFFFFFFF
        for _ in range(rounds):
            v0 = (v0 + (((((v1 << 4) ^ (v1 >> 5)) + v1) & mask) ^ ((s + k[s & 3]) & mask))) & mask
            s = (s + delta) & mask
            v1 = (v1 + (((((v0 << 4) ^ (v0 >> 5)) + v0) & mask) ^ ((s + k[(s >> 11) & 3]) & mask))) & mask
        return {"a0": v0, "a1": v1, "out": (v0, v1, k0, k1)}

    # Classic XTEA test vector: plaintext = 0x41424344, 0x45464748; key = 0x00010203..0x0C0D0E0F
    sample_in = pack("<6I", 0x41424344, 0x45464748, 0x00010203, 0x04050607, 0x08090A0B, 0x0C0D0E0F)
    return SynthesizedTask(
        name="xtea_encrypt",
        description=f"{rounds}-round XTEA 64-bit block cipher with dynamic key-table indexing",
        code=code,
        in_len=24,
        max_steps=900,
        postcondition=postcond,
        sample_input=sample_in,
        reference_fn=ref,
    )


# =============================================================================
# Task C: Optimal 19-Comparator 8-Element Branching Sorting Network
# =============================================================================
def synthesize_sort8_network() -> SynthesizedTask:
    """Synthesize Green's optimal 19-comparator 8-wire sorting network in native RV32I.

    ABI:
      Input:  DATA_BASE[0..7] = 8 signed 32-bit integers
      Output: DATA_BASE[0..7] = sorted ascending (out[0] <= out[1] <= ... <= out[7])
              a0 = out[0] (min), a1 = out[7] (max)

    Z3 proves over ALL 2^256 possible 8-element arrays that the raw native RV32I
    binary is memory-safe, terminates, and leaves DATA_BASE[0..7] fully sorted!
    """
    # Optimal 19-comparator 8-input sorting network
    comparators = [
        (0, 1), (2, 3), (4, 5), (6, 7),
        (0, 2), (1, 3), (4, 6), (5, 7),
        (1, 2), (5, 6),
        (0, 4), (3, 7),
        (1, 5), (2, 6),
        (1, 4), (3, 6),
        (2, 4), (3, 5),
        (3, 4),
    ]
    # Keep all 8 wires in registers s0..s7 (x8, x9, x18..x23) for blistering native speed!
    wregs = ["s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7"]

    r = RV32I(CODE_IBUS)
    for i, wreg in enumerate(wregs):
        r.lw(wreg, "a0", i * 4)

    for idx, (i, j) in enumerate(comparators):
        ri, rj = wregs[i], wregs[j]
        lbl = f"ok_{idx}"
        r.bge(rj, ri, lbl)       # if wire[j] >= wire[i]: already ordered
        r.mv("t0", ri)
        r.mv(ri, rj)
        r.mv(rj, "t0")
        r.label(lbl)

    for i, wreg in enumerate(wregs):
        r.sw(wreg, "a0", i * 4)

    r.mv("a0", wregs[0])         # min
    r.mv("a1", wregs[7])         # max
    r.ecall()

    code = r.finish()

    def postcond(sym_inputs, regs, mem):
        wbase = DATA_BASE >> 2
        outs = [mem.read_word(z3.BitVecVal(wbase + i, 32)) for i in range(8)]
        obligations = [
            ("a0_is_min", regs[10] == outs[0]),
            ("a1_is_max", regs[11] == outs[7]),
        ]
        # Prove total sortedness: out[0] <= out[1] <= ... <= out[7] for ALL 2^256 inputs!
        for i in range(7):
            obligations.append((f"sorted_{i}_{i+1}", outs[i] <= outs[i + 1]))
        return obligations

    def ref(in_bytes: bytes) -> dict:
        xs = sorted(unpack("<8i", in_bytes))
        u = [x & 0xFFFFFFFF for x in xs]
        return {"a0": u[0], "a1": u[7], "out": tuple(u[:4]), "full_sorted": xs}

    sample_vals = (999, -500, 42, 0, -1, 1337, 42, -9999)
    return SynthesizedTask(
        name="sort8_network",
        description="19-comparator 8-element branching sorting network (Z3-proved sorted for all 2^256 inputs)",
        code=code,
        in_len=32,
        max_steps=160,
        postcondition=postcond,
        sample_input=pack("<8i", *sample_vals),
        reference_fn=ref,
    )


def all_tasks() -> list[SynthesizedTask]:
    return [
        synthesize_sensor_telemetry(),
        synthesize_xtea_encrypt(),
        synthesize_sort8_network(),
    ]

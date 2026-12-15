#!/usr/bin/env python3
"""Experiment 1: Real Silicon Noise Characterization & p-bit Ising Solver Kill-Test.

Runs bare-metal RV32I firmware in ESP32-C3 SRAM1 (RAM-only via esptool load_ram,
zero flash writes) to measure:
  1A. Physical hardware TRNG (0x600260B0) & raw un-whitened SAR ADC2 (0x60040030)
      across entropy-starved, CLK8M-only, SAR-ON burst, SAR-ON paced, and SW PRNG regimes.
  1B. Live 32-spin frustrated spin-glass Ising solver (Z3-certified E* = -78)
      racing real silicon noise against deterministic software xorshift32 and greedy search.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import struct
import time
from pathlib import Path
from types import SimpleNamespace

from esptool.cmds import load_ram
from esptool.targets.esp32c3 import ESP32C3ROM

from gen_instance import build_instance, certify_ground_state

C3_NOMINAL_HZ = 160_000_000.0


def read_exact(ser, n: int, timeout: float = 60.0) -> bytes:
    buf = bytearray()
    t0 = time.monotonic()
    while len(buf) < n and (time.monotonic() - t0) < timeout:
        chunk = ser.read(n - len(buf))
        if chunk:
            buf.extend(chunk)
    if len(buf) < n:
        raise TimeoutError(f"Expected {n} bytes, got {len(buf)}")
    return bytes(buf)


def chi2_upper_tail_approx(chi2: float, df: int) -> float:
    """Wilson-Hilferty normal approximation for upper-tail chi-square p-value."""
    if df <= 0:
        return 1.0
    if df == 1:
        # Exact for df=1: erfc(sqrt(chi2 / 2))
        return math.erfc(math.sqrt(max(0.0, chi2) / 2.0))
    z = ((chi2 / df) ** (1.0 / 3.0) - (1.0 - 2.0 / (9.0 * df))) / math.sqrt(2.0 / (9.0 * df))
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def gf2_rank_32(rows: tuple[int, ...]) -> int:
    basis: list[int] = []
    for r in rows:
        x = r
        for b in basis:
            if (x ^ b) < x:
                x ^= b
        if x:
            basis.append(x)
            basis.sort(reverse=True)
    return len(basis)


def gf2_global_nullspace(words: tuple[int, ...]) -> tuple[int, list[int]]:
    """Compute global GF(2) rank and exact nullspace parity masks over all 32-bit words."""
    basis: dict[int, int] = {}
    for w in words:
        x = w
        while x:
            msb = x.bit_length() - 1
            if msb in basis:
                x ^= basis[msb]
            else:
                basis[msb] = x
                break
    pivots = sorted(basis.keys(), reverse=True)
    rref = dict(basis)
    for p in reversed(pivots):
        for q in pivots:
            if q > p and ((rref[q] >> p) & 1):
                rref[q] ^= rref[p]
    free_cols = [c for c in range(32) if c not in rref]
    null_vecs: list[int] = []
    for fc in free_cols:
        v = 1 << fc
        for p, row in rref.items():
            if (row >> fc) & 1:
                v |= 1 << p
        null_vecs.append(v)
    return len(rref), null_vecs


def analyze_rng_stream(name: str, dt_cycles: int, data: bytes, is_raw_adc: bool = False) -> dict:
    n_bytes = len(data)
    n_words = n_bytes // 4
    words = struct.unpack(f"<{n_words}I", data)

    counts = [0] * 256
    ones = 0
    for b in data:
        counts[b] += 1
        ones += b.bit_count()

    n_bits = n_bytes * 8
    p1 = ones / n_bits
    h_bit = -(p1 * math.log2(p1) + (1.0 - p1) * math.log2(1.0 - p1)) if 0.0 < p1 < 1.0 else 0.0
    h_byte = -sum((c / n_bytes) * math.log2(c / n_bytes) for c in counts if c > 0)
    h_min_byte = -math.log2(max(counts) / n_bytes)

    exp_c = n_bytes / 256.0
    chi2_byte = sum((c - exp_c) ** 2 / exp_c for c in counts)
    p_chi2_byte = chi2_upper_tail_approx(chi2_byte, 255)
    chi2_bit = ((ones - n_bits / 2.0) ** 2) / (n_bits / 4.0)
    p_chi2_bit = chi2_upper_tail_approx(chi2_bit, 1)

    # Byte lag-1 Pearson autocorrelation
    mean_b = sum(data) / n_bytes
    num_b = sum((data[i] - mean_b) * (data[i + 1] - mean_b) for i in range(n_bytes - 1))
    den_b = sum((b - mean_b) ** 2 for b in data)
    r_byte_lag1 = (num_b / den_b) if den_b > 0.0 else 0.0

    # Bit lag-1 autocorrelation across consecutive bits in stream
    same_bit1 = 0
    total_bit1 = n_bits - 1
    prev_msb = None
    for b in data:
        if prev_msb is not None:
            if (b & 1) == prev_msb:
                same_bit1 += 1
        # 7 internal adjacent bit pairs per byte
        diff = (b ^ (b >> 1)) & 0x7F
        same_bit1 += 7 - diff.bit_count()
        prev_msb = (b >> 7) & 1
    r_bit_lag1 = 2.0 * (same_bit1 / total_bit1) - 1.0

    # Word lag-1 bit autocorrelation (lag-32 bit correlation)
    xor_pop = sum((words[i] ^ words[i + 1]).bit_count() for i in range(n_words - 1)) / (n_words - 1)
    r_bit_lag32 = 1.0 - 2.0 * (xor_pop / 32.0)

    # GF(2) rank of 100 disjoint 32x32 word blocks + global GF(2) rank & nullspace over all words
    n_blocks = min(100, n_words // 32)
    avg_gf2_rank = sum(gf2_rank_32(words[k * 32 : (k + 1) * 32]) for k in range(n_blocks)) / n_blocks
    global_gf2_rank, null_masks = gf2_global_nullspace(words)
    null_verified = (
        sum(1 for w in words if all(((w & v).bit_count() & 1) == 0 for v in null_masks))
        if null_masks
        else 0
    )

    uniq_words = len(set(words))
    adj_eq = sum(1 for i in range(n_words - 1) if words[i] == words[i + 1])
    cyc_per_word = dt_cycles / n_words
    words_per_sec = C3_NOMINAL_HZ / cyc_per_word
    mbps = (words_per_sec * 32.0) / 1e6

    res = {
        "name": name,
        "n_words": n_words,
        "dt_cycles": dt_cycles,
        "cycles_per_word": round(cyc_per_word, 3),
        "throughput_mbps": round(mbps, 3),
        "p_one": round(p1, 6),
        "h_bit": round(h_bit, 6),
        "h_byte": round(h_byte, 5),
        "h_min_byte": round(h_min_byte, 4),
        "chi2_byte": round(chi2_byte, 2),
        "p_chi2_byte": round(p_chi2_byte, 6),
        "chi2_bit": round(chi2_bit, 3),
        "p_chi2_bit": round(p_chi2_bit, 6),
        "r_bit_lag1": round(r_bit_lag1, 5),
        "r_bit_lag32": round(r_bit_lag32, 5),
        "r_byte_lag1": round(r_byte_lag1, 5),
        "avg_gf2_rank": round(avg_gf2_rank, 3),
        "global_gf2_rank": global_gf2_rank,
        "gf2_null_masks": [f"0x{v:08x}" for v in null_masks],
        "gf2_null_verified_words": null_verified,
        "unique_words": uniq_words,
        "adjacent_equal_words": adj_eq,
    }
    if is_raw_adc:
        adc12 = [w & 0xFFF for w in words]
        valid_ch9 = [w & 0xFFF for w in words if ((w >> 13) & 0xF) == 9]
        lsb_all = [v & 1 for v in adc12]
        lsb_p1 = sum(lsb_all) / len(lsb_all)
        lsb_h = -(lsb_p1 * math.log2(lsb_p1) + (1 - lsb_p1) * math.log2(1 - lsb_p1)) if 0 < lsb_p1 < 1 else 0.0
        res["raw_adc"] = {
            "all_mean": round(statistics.mean(adc12), 2),
            "all_std": round(statistics.pstdev(adc12), 2),
            "all_min": min(adc12),
            "all_max": max(adc12),
            "lsb_p1": round(lsb_p1, 5),
            "lsb_h_bit": round(lsb_h, 5),
            "ch9_count": len(valid_ch9),
            "ch9_mean": round(statistics.mean(valid_ch9), 2) if valid_ch9 else None,
            "ch9_std": round(statistics.pstdev(valid_ch9), 3) if valid_ch9 else None,
            "ch9_min": min(valid_ch9) if valid_ch9 else None,
            "ch9_max": max(valid_ch9) if valid_ch9 else None,
            "ch9_unique": len(set(valid_ch9)),
        }
    return res


def energy_py(edges: list[tuple[int, int, int]], mask: int) -> int:
    e = 0
    for u, v, w in edges:
        same = ((mask >> u) & 1) == ((mask >> v) & 1)
        e += -w if same else w
    return e


def compute_tts99(mean_cycles: float, p_opt: float) -> float | None:
    if p_opt <= 0.0:
        return None
    if p_opt >= 1.0:
        return mean_cycles
    runs = math.ceil(math.log(0.01) / math.log(1.0 - p_opt))
    return mean_cycles * runs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="/dev/cu.usbmodem1101")
    ap.add_argument("--fw", default="build/c3_lab.bin")
    ap.add_argument("--out-dir", default="results")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []

    def log(msg: str = "") -> None:
        print(msg, flush=True)
        lines.append(msg)

    edges, _ = build_instance()
    e_star, ground_mask = certify_ground_state(edges)
    log("=== Experiment 1: Real Silicon Noise & p-bit Ising Solver Kill-Test (ESP32-C3) ===")
    log(f"Z3-certified 32-spin frustrated spin glass: M={len(edges)} edges, E*={e_star}, ground_mask=0x{ground_mask:08x}")

    c3 = ESP32C3ROM(args.port, 115200)
    try:
        c3.connect()
        load_ram(c3, SimpleNamespace(filename=args.fw))
        ser = c3._port
        ser.timeout = 1.0
        time.sleep(0.15)
        ser.reset_input_buffer()

        ser.write(b"P")
        magic, cyc0, clk0, sar0 = struct.unpack("<4sIII", read_exact(ser, 16))
        assert magic == b"C310", f"bad ping: {magic!r}"
        log(f"C3 RAM-boot verified: magic={magic.decode()} mpccr={cyc0} clk_conf=0x{clk0:08x} sar_ctrl2=0x{sar0:08x}")

        # --- 1A: Physical TRNG & Raw SAR ADC Characterization ---
        log("\n--- 1A: Physical Hardware TRNG (0x600260B0) & Raw SAR ADC2 (0x60040030) ---")
        rng_configs = [
            # (name, mode_cmd, count, wait_cyc, src, is_raw_adc)
            ("ALL_OFF_UNROLLED",   b"X", 16384, 0,    3, False),
            ("ALL_OFF_BURST",      b"X", 16384, 0,    0, False),
            ("SAR_OFF_BURST",      b"0", 16384, 0,    0, False),
            ("CLK8M_ONLY_BURST",   b"1", 16384, 0,    0, False),
            ("SAR_ON_UNROLLED",    b"2", 16384, 0,    3, False),
            ("SAR_ON_BURST",       b"2", 16384, 0,    0, False),
            ("SAR_ON_PACED_500",   b"2", 16384, 500,  0, False),
            ("SAR_ON_PACED_4000",  b"2", 16384, 4000, 0, False),
            ("SW_XORSHIFT32",      b"0", 16384, 0,    1, False),
            ("RAW_SAR_OFF_4000",   b"0", 4096,  4000, 2, True),
            ("RAW_SAR_ON_4000",    b"2", 4096,  4000, 2, True),
        ]
        rng_results: list[dict] = []
        for name, cmd, cnt, wait_cyc, src, is_raw in rng_configs:
            ser.write(cmd)
            ack = read_exact(ser, 4)
            assert ack.startswith(b"OK"), f"bad ack {ack!r}"
            ser.write(b"R" + struct.pack("<IIB", cnt, wait_cyc, src))
            rmagic, dt_cyc, rcnt = struct.unpack("<4sII", read_exact(ser, 12))
            assert rmagic == b"RN10" and rcnt == cnt
            raw = read_exact(ser, rcnt * 4)
            stats = analyze_rng_stream(name, dt_cyc, raw, is_raw_adc=is_raw)
            rng_results.append(stats)
            line = (
                f"{name:18s} | {stats['cycles_per_word']:7.2f} cyc/w ({stats['throughput_mbps']:6.2f} Mbps) | "
                f"H_bit={stats['h_bit']:.6f} H_byte={stats['h_byte']:.4f} H_min={stats['h_min_byte']:.3f} | "
                f"chi2_b={stats['chi2_byte']:7.1f} (p={stats['p_chi2_byte']:.4f}) | "
                f"r_b1={stats['r_bit_lag1']:+.4f} r_32={stats['r_bit_lag32']:+.4f} | "
                f"gf2_blk={stats['avg_gf2_rank']:5.2f} gf2_all={stats['global_gf2_rank']:2d}/32 uniq={stats['unique_words']}/{cnt}"
            )
            log(line)
            if stats["gf2_null_masks"] and not is_raw:
                log(
                    f"   -> GF(2) SUBSPACE COLLAPSE: {len(stats['gf2_null_masks'])} exact parity invariants "
                    f"{stats['gf2_null_masks']} hold on {stats['gf2_null_verified_words']}/{cnt} words (100.00%)!"
                )
            if is_raw:
                ra = stats["raw_adc"]
                log(
                    f"   -> RAW ADC12: mean={ra['all_mean']} std={ra['all_std']} "
                    f"[{ra['all_min']}..{ra['all_max']}] lsb_p1={ra['lsb_p1']} lsb_H={ra['lsb_h_bit']} | "
                    f"ch9(n={ra['ch9_count']}): mean={ra['ch9_mean']} std={ra['ch9_std']} "
                    f"range=[{ra['ch9_min']}..{ra['ch9_max']}] uniq={ra['ch9_unique']}"
                )

        # --- 1B: Real Silicon 32-Spin Frustrated Ising / p-bit Solver Kill-Test ---
        log("\n--- 1B: 32-Spin Frustrated Ising Solver (64 paired trials x 128 sweeps, E* = -78) ---")
        N_TRIALS = 64
        N_SWEEPS = 128
        SEED = 0x20261215

        ising_configs = [
            # (name, entropy_cmd, mode, wait_cyc)
            ("DETERMINISTIC_GREEDY",     b"0", 3, 0),
            ("RAW_SAR_UNWHITENED_BURST", b"2", 4, 0),
            ("RAW_SAR_UNWHITENED_P100",  b"2", 4, 100),
            ("HW_TRNG_ALL_OFF_BURST",    b"X", 0, 0),
            ("HW_TRNG_SAR_ON_BURST",     b"2", 0, 0),
            ("HW_TRNG_SAR_ON_PACED_500", b"2", 0, 500),
            ("HW_TRNG_SAR_ON_PACED_4000",b"2", 0, 4000),
            ("HYBRID_HW_SEED_SW_PRNG",   b"2", 2, 4000),
            ("SW_PRNG_XORSHIFT32",       b"0", 1, 0),
        ]
        ising_results: list[dict] = []
        for name, ent_cmd, mode, wait_cyc in ising_configs:
            ser.write(ent_cmd)
            ack = read_exact(ser, 4)
            assert ack.startswith(b"OK")
            ser.write(b"I" + struct.pack("<BIHHI", mode, wait_cyc, N_TRIALS, N_SWEEPS, SEED))
            imagic, total_cyc, n_tr = struct.unpack("<4sII", read_exact(ser, 12, timeout=120.0))
            assert imagic == b"IS10" and n_tr == N_TRIALS
            blob = read_exact(ser, n_tr * 16, timeout=30.0)

            trials = []
            for k in range(n_tr):
                t_cyc, best_e, final_e, best_mask, reads = struct.unpack_from("<IhhII", blob, k * 16)
                # Independent host verification of every returned spin configuration!
                chk_e = energy_py(edges, best_mask)
                assert chk_e == best_e, f"Energy mismatch on trial {k}: chip={best_e}, host={chk_e}"
                trials.append({
                    "cycles": t_cyc,
                    "best_e": best_e,
                    "final_e": final_e,
                    "best_mask": best_mask,
                    "rng_reads": reads,
                })

            hits = sum(1 for t in trials if t["best_e"] == e_star)
            p_opt = hits / n_tr
            mean_cyc = statistics.mean(t["cycles"] for t in trials)
            med_cyc = statistics.median(t["cycles"] for t in trials)
            mean_e = statistics.mean(t["best_e"] for t in trials)
            best_e_all = min(t["best_e"] for t in trials)
            mean_reads = statistics.mean(t["rng_reads"] for t in trials)
            tts99_cyc = compute_tts99(mean_cyc, p_opt)
            tts99_us = (tts99_cyc / C3_NOMINAL_HZ) * 1e6 if tts99_cyc is not None else None
            trial_us = (mean_cyc / C3_NOMINAL_HZ) * 1e6

            rec = {
                "name": name,
                "mode": mode,
                "wait_cycles": wait_cyc,
                "n_trials": n_tr,
                "n_sweeps": N_SWEEPS,
                "hits_ground": hits,
                "p_opt": round(p_opt, 4),
                "mean_best_energy": round(mean_e, 3),
                "best_energy": best_e_all,
                "mean_trial_cycles": round(mean_cyc, 1),
                "median_trial_cycles": round(med_cyc, 1),
                "mean_trial_us": round(trial_us, 2),
                "cycles_per_spin_update": round(mean_cyc / (N_SWEEPS * 32), 2),
                "mean_rng_reads_per_trial": round(mean_reads, 1),
                "tts99_cycles": round(tts99_cyc, 1) if tts99_cyc is not None else None,
                "tts99_us": round(tts99_us, 2) if tts99_us is not None else None,
                "total_cycles": total_cyc,
            }
            ising_results.append(rec)
            tts_str = f"{tts99_cyc:11.0f} cyc ({tts99_us:8.1f} us)" if tts99_cyc is not None else "    INF (never hit E*)"
            log(
                f"{name:26s} | hits={hits:2d}/{n_tr} ({p_opt*100:5.1f}%) | "
                f"meanE={mean_e:6.2f} best={best_e_all:3d} | "
                f"{mean_cyc:9.0f} cyc/tr ({trial_us:7.1f} us) | TTS99={tts_str}"
            )

        # Compare SW_PRNG vs HW_TRNG_SAR_ON_PACED_4000 and BURST
        by_name = {r["name"]: r for r in ising_results}
        sw = by_name["SW_PRNG_XORSHIFT32"]
        hyb = by_name["HYBRID_HW_SEED_SW_PRNG"]
        hw_b = by_name["HW_TRNG_SAR_ON_BURST"]
        hw_p500 = by_name["HW_TRNG_SAR_ON_PACED_500"]
        hw_p4000 = by_name["HW_TRNG_SAR_ON_PACED_4000"]

        log("\n--- 1C: Direct Overhead Ratios (vs SW_PRNG_XORSHIFT32) ---")
        for label, r in [
            ("HYBRID_HW_SEED_SW_PRNG", hyb),
            ("HW_TRNG_SAR_ON_BURST", hw_b),
            ("HW_TRNG_SAR_ON_PACED_500", hw_p500),
            ("HW_TRNG_SAR_ON_PACED_4000", hw_p4000),
        ]:
            cyc_ratio = r["mean_trial_cycles"] / sw["mean_trial_cycles"]
            tts_ratio = (
                r["tts99_cycles"] / sw["tts99_cycles"]
                if (r["tts99_cycles"] and sw["tts99_cycles"])
                else None
            )
            log(
                f"  {label:26s}: {cyc_ratio:6.2f}x cycles/trial | "
                f"TTS99 ratio = {tts_ratio:6.2f}x | "
                f"hit rate = {r['p_opt']*100:.1f}% vs SW {sw['p_opt']*100:.1f}%"
            )

        # Save structured JSON + transcript
        payload = {
            "experiment": "exp1_silicon_noise",
            "chip": "ESP32-C3 (RV32I @ 160 MHz PLL, RAM-only)",
            "ground_state": {"N": 32, "M": len(edges), "E_star": e_star, "mask_hex": f"0x{ground_mask:08x}"},
            "rng_characterization": rng_results,
            "ising_benchmark": ising_results,
        }
        (out_dir / "exp1_silicon_noise.json").write_text(json.dumps(payload, indent=2) + "\n")
        (out_dir / "exp1_transcript.txt").write_text("\n".join(lines) + "\n")
        log(f"\nSaved {out_dir / 'exp1_silicon_noise.json'} and {out_dir / 'exp1_transcript.txt'}")
    finally:
        # Leave SAR entropy disabled and close cleanly
        try:
            c3._port.write(b"0")
        except Exception:
            pass
        c3._port.close()


if __name__ == "__main__":
    main()

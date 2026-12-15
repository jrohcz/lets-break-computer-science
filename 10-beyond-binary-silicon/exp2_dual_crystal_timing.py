#!/usr/bin/env python3
"""Experiment 2: Real Dual-Crystal Asynchronous Physics & Timing-Encoding Kill-Test.

Simultaneously boots bare-metal RAM-only firmware on BOTH physical boards sitting
side-by-side on the desk (zero flash writes):
  - ESP32-C3 (40 MHz XTAL -> 160 MHz PLL, native USB-Serial-JTAG)
  - ESP8266EX (26 MHz XTAL -> 80 MHz PLL, CH340 115200-baud UART)

Measures:
  2.1. Simultaneous 60 s dual-crystal drift (ppm vs host monotonic clock, relative
      crystal-to-crystal drift & phase slip, thermal slope, overlapping Allan deviation,
      external USB/UART transport jitter, plus on-chip C3 mpccr vs TIMG0 XTAL jitter).
  2.2. Non-binary analog pulse-interval / timing modulation vs classical binary framing
      across both physical links, both uncalibrated and ppm-calibrated, reporting exact
      SER, BER, empirical mutual information, and effective goodput (bps).
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import struct
import threading
import time
import zlib
from pathlib import Path
from types import SimpleNamespace

from esptool.cmds import load_ram
from esptool.targets.esp32c3 import ESP32C3ROM
from esptool.targets.esp8266 import ESP8266ROM

C3_NOMINAL_HZ = 160_000_000.0
ESP8266_NOMINAL_HZ = 80_000_000.0


def read_exact(ser, n: int, timeout: float = 15.0) -> bytes:
    buf = bytearray()
    t0 = time.monotonic()
    while len(buf) < n and (time.monotonic() - t0) < timeout:
        chunk = ser.read(n - len(buf))
        if chunk:
            buf.extend(chunk)
    if len(buf) < n:
        raise TimeoutError(f"Expected {n} bytes, got {len(buf)}")
    return bytes(buf)


def xorshift32_stream(seed: int, n: int) -> list[int]:
    st = seed & 0xFFFFFFFF
    if st == 0:
        st = 0x12345678
    out = []
    for _ in range(n):
        st ^= (st << 13) & 0xFFFFFFFF
        st ^= (st >> 17) & 0xFFFFFFFF
        st ^= (st << 5) & 0xFFFFFFFF
        out.append(st)
    return out


def ols_slope_ppm(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """Ordinary least squares fit of ys = a + b * xs; returns (ppm_offset, intercept_s)."""
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    # If chip runs slightly FASTER than nominal, chip_time > host_time, so slope = d(host)/d(chip) < 1
    # Actual frequency f_actual = f_nom / slope -> ppm = (f_actual / f_nom - 1) * 1e6 = (1/slope - 1) * 1e6
    ppm = (1.0 / slope - 1.0) * 1e6
    return ppm, intercept


def overlapping_adev(phase_s: list[float], tau0: float, m: int) -> float | None:
    """Overlapping Allan deviation of fractional frequency from phase residuals x(t)."""
    n = len(phase_s)
    if n < 2 * m + 1:
        return None
    tau = m * tau0
    acc = 0.0
    cnt = n - 2 * m
    for i in range(cnt):
        d2 = phase_s[i + 2 * m] - 2.0 * phase_s[i + m] + phase_s[i]
        acc += d2 * d2
    return math.sqrt(acc / (2.0 * tau * tau * cnt))


def percentile(vals: list[float], p: float) -> float:
    s = sorted(vals)
    idx = (len(s) - 1) * p
    lo = int(math.floor(idx))
    hi = min(len(s) - 1, lo + 1)
    frac = idx - lo
    return s[lo] * (1.0 - frac) + s[hi] * frac


def analyze_beacons(name: str, nominal_hz: float, interval_cyc: int, samples: list[tuple[int, int, int]]) -> dict:
    """Analyze [(seq, chip_cyc, host_ns), ...] beacons."""
    # Unwrap 32-bit cycle counter
    unwrapped_cyc = [0]
    for i in range(1, len(samples)):
        dc = (samples[i][1] - samples[i - 1][1]) & 0xFFFFFFFF
        unwrapped_cyc.append(unwrapped_cyc[-1] + dc)

    chip_s = [c / nominal_hz for c in unwrapped_cyc]
    t0_ns = samples[0][2]
    host_s = [(s[2] - t0_ns) * 1e-9 for s in samples]

    ppm_full, intercept = ols_slope_ppm(chip_s, host_s)
    # Warm-up check: first quarter vs last quarter
    q = len(samples) // 4
    ppm_first_q, _ = ols_slope_ppm(chip_s[:q], host_s[:q])
    ppm_last_q, _ = ols_slope_ppm(chip_s[-q:], host_s[-q:])

    # Residuals from linear frequency model (pure transport + clock jitter)
    slope = 1.0 / (1.0 + ppm_full * 1e-6)
    phase_err_s = [h - (intercept + slope * c) for c, h in zip(chip_s, host_s)]
    phase_err_us = [e * 1e6 for e in phase_err_s]

    # Inter-beacon arrival intervals on host vs expected nominal
    dt_host_us = [(samples[i][2] - samples[i - 1][2]) * 1e-3 for i in range(1, len(samples))]
    dt_chip_us = [((samples[i][1] - samples[i - 1][1]) & 0xFFFFFFFF) / nominal_hz * 1e6 for i in range(1, len(samples))]
    expected_dt_us = (interval_cyc / nominal_hz) * 1e6 * slope
    jitter_us = [d - expected_dt_us for d in dt_host_us]
    abs_jitter_us = [abs(j) for j in jitter_us]

    tau0 = interval_cyc / nominal_hz
    adevs = {}
    for m in (1, 2, 5, 10, 20, 50, 100):
        av = overlapping_adev(phase_err_s, tau0, m)
        if av is not None:
            adevs[f"{m * tau0:.1f}s"] = round(av * 1e6, 4)  # in ppm

    return {
        "board": name,
        "nominal_hz": nominal_hz,
        "n_beacons": len(samples),
        "duration_s": round(host_s[-1], 4),
        "freq_offset_ppm": round(ppm_full, 4),
        "actual_hz_est": round(nominal_hz * (1.0 + ppm_full * 1e-6), 2),
        "ppm_first_quarter": round(ppm_first_q, 4),
        "ppm_last_quarter": round(ppm_last_q, 4),
        "ppm_warmup_delta": round(ppm_last_q - ppm_first_q, 4),
        "chip_dt_mean_us": round(statistics.mean(dt_chip_us), 4),
        "chip_dt_std_us": round(statistics.pstdev(dt_chip_us), 5),
        "host_dt_std_us": round(statistics.pstdev(jitter_us), 2),
        "host_dt_iqr_us": round(percentile(jitter_us, 0.75) - percentile(jitter_us, 0.25), 2),
        "host_dt_p95_abs_us": round(percentile(abs_jitter_us, 0.95), 2),
        "host_dt_p99_abs_us": round(percentile(abs_jitter_us, 0.99), 2),
        "host_dt_max_abs_us": round(max(abs_jitter_us), 2),
        "phase_residual_std_us": round(statistics.pstdev(phase_err_us), 2),
        "allan_dev_ppm": adevs,
    }


def mutual_information_bits(tx: list[int], rx: list[int], alpha: int) -> float:
    n = len(tx)
    joint: dict[tuple[int, int], int] = {}
    px = [0] * alpha
    py = [0] * alpha
    for a, b in zip(tx, rx):
        joint[(a, b)] = joint.get((a, b), 0) + 1
        px[a] += 1
        py[b] += 1
    mi = 0.0
    for (a, b), c in joint.items():
        pab = c / n
        mi += pab * math.log2(pab / ((px[a] / n) * (py[b] / n)))
    return mi


def run_timing_trial(
    ser,
    nominal_hz: float,
    ppm_offset: float,
    n_syms: int,
    base_us: float,
    step_us: float,
    alpha: int,
    seed: int,
) -> dict:
    base_cyc = int(round(base_us * 1e-6 * nominal_hz))
    step_cyc = int(round(step_us * 1e-6 * nominal_hz))
    expected_syms = [w & (alpha - 1) for w in xorshift32_stream(seed, n_syms)]
    expected_crc = zlib.crc32(bytes(expected_syms)) & 0xFFFFFFFF

    ser.reset_input_buffer()
    ser.write(b"T" + struct.pack("<IIIBI", n_syms, base_cyc, step_cyc, alpha, seed))

    # Capture arrival timestamp of sync byte (0x55) + each pulse byte (0xAA)
    old_timeout = ser.timeout
    ser.timeout = 5.0
    timestamps_ns: list[int] = []
    # Wait for sync byte 0x55
    b = ser.read(1)
    t_sync = time.perf_counter_ns()
    if b != b"\x55":
        raise RuntimeError(f"Expected sync 0x55, got {b!r}")
    timestamps_ns.append(t_sync)

    for k in range(n_syms):
        b = ser.read(1)
        ts = time.perf_counter_ns()
        if b != b"\xAA":
            raise RuntimeError(f"Expected pulse 0xAA at sym {k}, got {b!r}")
        timestamps_ns.append(ts)

    # Read 12-byte trailer "TM10" + total_cyc + crc
    trl = read_exact(ser, 12, timeout=5.0)
    ser.timeout = old_timeout
    magic, total_cyc, chip_crc = struct.unpack("<4sII", trl)
    assert magic == b"TM10", f"bad timing trailer {magic!r}"
    assert chip_crc == expected_crc, f"PRBS CRC mismatch: chip=0x{chip_crc:08x}, host=0x{expected_crc:08x}"

    # Observed inter-pulse durations in microseconds
    gaps_us = [(timestamps_ns[k + 1] - timestamps_ns[k]) * 1e-3 for k in range(n_syms)]
    total_host_s = (timestamps_ns[-1] - timestamps_ns[0]) * 1e-9

    # Decode BOTH uncalibrated (nominal crystal) and ppm-calibrated
    def decode(cal_scale: float) -> dict:
        rx_syms: list[int] = []
        sym_errs = 0
        bit_errs = 0
        timing_errs_us: list[float] = []
        bits_per_sym = int(round(math.log2(alpha)))
        for exp_s, gap in zip(expected_syms, gaps_us):
            exp_gap = (base_us + exp_s * step_us) * cal_scale
            timing_errs_us.append(gap - exp_gap)
            # Nearest-bin ML decoder
            est = int(round((gap / cal_scale - base_us) / step_us))
            est = max(0, min(alpha - 1, est))
            rx_syms.append(est)
            if est != exp_s:
                sym_errs += 1
                bit_errs += (est ^ exp_s).bit_count()
        ser_rate = sym_errs / n_syms
        ber_rate = bit_errs / (n_syms * bits_per_sym)
        mi = mutual_information_bits(expected_syms, rx_syms, alpha)
        raw_bps = (n_syms * bits_per_sym) / total_host_s
        eff_bps = (n_syms * mi) / total_host_s
        return {
            "sym_errors": sym_errs,
            "ser": round(ser_rate, 5),
            "bit_errors": bit_errs,
            "ber": round(ber_rate, 5),
            "mutual_info_bits_per_pulse": round(mi, 4),
            "raw_bps": round(raw_bps, 2),
            "effective_goodput_bps": round(eff_bps, 2),
            "gap_err_std_us": round(statistics.pstdev(timing_errs_us), 2),
            "gap_err_max_abs_us": round(max(abs(e) for e in timing_errs_us), 2),
        }

    cal_scale = 1.0 / (1.0 + ppm_offset * 1e-6)
    return {
        "n_syms": n_syms,
        "alphabet": alpha,
        "bits_per_pulse": int(round(math.log2(alpha))),
        "base_us": base_us,
        "step_us": step_us,
        "wire_bytes_payload": n_syms + 1,
        "total_host_s": round(total_host_s, 5),
        "total_chip_cycles": total_cyc,
        "uncalibrated": decode(1.0),
        "ppm_calibrated": decode(cal_scale),
    }


def run_binary_trial(ser, nominal_hz: float, n_bytes: int, seed: int) -> dict:
    expected_bytes = bytes(w & 0xFF for w in xorshift32_stream(seed, n_bytes))
    expected_crc = zlib.crc32(expected_bytes) & 0xFFFFFFFF

    ser.reset_input_buffer()
    t0 = time.perf_counter_ns()
    ser.write(b"F" + struct.pack("<II", n_bytes, seed))
    hdr = read_exact(ser, 8, timeout=10.0)
    magic, rlen = struct.unpack("<4sI", hdr)
    assert magic == b"FR10" and rlen == n_bytes
    payload = read_exact(ser, n_bytes, timeout=15.0)
    trl = read_exact(ser, 8, timeout=5.0)
    t1 = time.perf_counter_ns()
    chip_crc, tx_cyc = struct.unpack("<II", trl)

    bit_errs = sum((a ^ b).bit_count() for a, b in zip(expected_bytes, payload))
    crc_ok = (chip_crc == expected_crc) and (payload == expected_bytes)
    host_s = (t1 - t0) * 1e-9
    chip_s = tx_cyc / nominal_hz
    return {
        "n_bytes": n_bytes,
        "n_bits": n_bytes * 8,
        "crc_ok": crc_ok,
        "bit_errors": bit_errs,
        "ber": round(bit_errs / (n_bytes * 8), 6),
        "host_s": round(host_s, 5),
        "chip_cycles": tx_cyc,
        "chip_s": round(chip_s, 5),
        "host_goodput_bps": round((n_bytes * 8) / host_s, 1),
        "chip_goodput_bps": round((n_bytes * 8) / chip_s, 1),
        "cycles_per_bit": round(tx_cyc / (n_bytes * 8), 2),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--c3-port", default="/dev/cu.usbmodem1101")
    ap.add_argument("--esp8266-port", default="/dev/cu.usbserial-3120")
    ap.add_argument("--c3-fw", default="build/c3_lab.bin")
    ap.add_argument("--esp8266-fw", default="build/esp8266_lab.bin")
    ap.add_argument("--beacon-seconds", type=int, default=60)
    ap.add_argument("--out-dir", default="results")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []

    def log(msg: str = "") -> None:
        print(msg, flush=True)
        lines.append(msg)

    log("=== Experiment 2: Real Dual-Crystal Asynchronous Physics & Timing-Encoding Kill-Test ===")

    # Boot BOTH boards RAM-only (zero flash writes)
    c3 = ESP32C3ROM(args.c3_port, 115200)
    esp = ESP8266ROM(args.esp8266_port, 115200)
    try:
        c3.connect()
        load_ram(c3, SimpleNamespace(filename=args.c3_fw))
        ser_c3 = c3._port
        ser_c3.timeout = 1.0

        esp.connect()
        load_ram(esp, SimpleNamespace(filename=args.esp8266_fw))
        ser_8266 = esp._port
        ser_8266.timeout = 1.0

        time.sleep(0.2)
        ser_c3.reset_input_buffer()
        ser_8266.reset_input_buffer()

        # Verify both boards live
        ser_c3.write(b"P")
        c3_magic, c3_cyc, _, _ = struct.unpack("<4sIII", read_exact(ser_c3, 16))
        assert c3_magic == b"C310"
        ser_8266.write(b"P")
        e8_tag, e8_cc = struct.unpack("<4sI", read_exact(ser_8266, 8))
        assert e8_tag == b"8266"
        log(f"Both boards RAM-booted cleanly: C3(mpccr={c3_cyc}), ESP8266(ccount={e8_cc})")

        # --- 2.0: On-chip C3 Intrinsic Timing Check (mpccr 160MHz PLL vs TIMG0 20MHz XTAL) ---
        log("\n--- 2.0: On-Chip Silicon Internal Stability (ESP32-C3 mpccr vs TIMG0 40MHz XTAL/2) ---")
        ser_c3.write(b"J" + struct.pack("<II", 256, 160_000))  # 256 x 1.000 ms intervals
        jmagic, jsamp = struct.unpack("<4sI", read_exact(ser_c3, 8))
        assert jmagic == b"JT10" and jsamp == 256
        jraw = struct.unpack(f"<{2 * jsamp}I", read_exact(ser_c3, 8 * jsamp))
        dc_list = [(jraw[2 * (i + 1)] - jraw[2 * i]) & 0xFFFFFFFF for i in range(jsamp - 1)]
        dt_list = [(jraw[2 * (i + 1) + 1] - jraw[2 * i + 1]) & 0xFFFFFFFF for i in range(jsamp - 1)]
        # Expected: dc = 160000 (1000.00 us), dt = 20000 (1000.00 us at 20 MHz) -> ratio = 8.000000
        ratio_list = [dc / dt for dc, dt in zip(dc_list, dt_list)]
        dt_err_ns = [(dt - 20000.0) * 50.0 for dt in dt_list]  # 50 ns per 20 MHz tick
        internal_check = {
            "n_intervals": jsamp - 1,
            "step_nominal_us": 1000.0,
            "mpccr_dt_mean_cycles": round(statistics.mean(dc_list), 3),
            "mpccr_dt_std_cycles": round(statistics.pstdev(dc_list), 3),
            "timg0_dt_mean_ticks": round(statistics.mean(dt_list), 4),
            "timg0_dt_std_ns": round(statistics.pstdev(dt_err_ns), 2),
            "timg0_dt_max_abs_ns": round(max(abs(x) for x in dt_err_ns), 2),
            "pll_to_xtal_ratio_mean": round(statistics.mean(ratio_list), 8),
        }
        log(
            f"Internal on-chip 1ms tick stability: TIMG0 std = {internal_check['timg0_dt_std_ns']:.2f} ns "
            f"(max {internal_check['timg0_dt_max_abs_ns']:.1f} ns), "
            f"PLL/TIMG0 ratio = {internal_check['pll_to_xtal_ratio_mean']:.8f} (exact 8.00000000)"
        )

        # --- 2.1: Simultaneous Dual-Crystal 60s Beacon Run ---
        n_beacons = args.beacon_seconds * 10  # 10 Hz -> 100 ms intervals
        c3_int_cyc = 16_000_000   # 100 ms @ 160 MHz
        e8_int_cyc = 8_000_000    # 100 ms @ 80 MHz
        log(f"\n--- 2.1: Simultaneous {args.beacon_seconds}s Dual-Crystal Drift Run ({n_beacons} beacons @ 100 ms each) ---")

        c3_samples: list[tuple[int, int, int]] = []
        e8_samples: list[tuple[int, int, int]] = []
        errors: list[str] = []
        barrier = threading.Barrier(2)

        def worker(label, ser, interval_cyc, out_list):
            try:
                ser.reset_input_buffer()
                barrier.wait()
                ser.write(b"B" + struct.pack("<II", n_beacons, interval_cyc))
                for expected_seq in range(n_beacons):
                    pkt = read_exact(ser, 12, timeout=5.0)
                    ts_ns = time.perf_counter_ns()
                    magic, seq, cyc = struct.unpack("<4sII", pkt)
                    if magic != b"BC10" or seq != expected_seq:
                        raise RuntimeError(f"{label} bad beacon magic={magic!r} seq={seq} != {expected_seq}")
                    out_list.append((seq, cyc, ts_ns))
            except Exception as exc:
                errors.append(f"{label}: {exc!r}")

        t_c3 = threading.Thread(target=worker, args=("ESP32-C3", ser_c3, c3_int_cyc, c3_samples))
        t_e8 = threading.Thread(target=worker, args=("ESP8266EX", ser_8266, e8_int_cyc, e8_samples))
        t_c3.start()
        t_e8.start()
        t_c3.join()
        t_e8.join()
        if errors:
            raise RuntimeError(f"Beacon capture failed: {errors}")

        c3_drift = analyze_beacons("ESP32-C3 (40 MHz XTAL -> 160 MHz PLL)", C3_NOMINAL_HZ, c3_int_cyc, c3_samples)
        e8_drift = analyze_beacons("ESP8266EX (26 MHz XTAL -> 80 MHz PLL)", ESP8266_NOMINAL_HZ, e8_int_cyc, e8_samples)

        rel_ppm = c3_drift["freq_offset_ppm"] - e8_drift["freq_offset_ppm"]
        slip_ms_per_min = abs(rel_ppm) * 1e-6 * 60_000.0
        slip_us_per_sec = abs(rel_ppm)

        for d in (c3_drift, e8_drift):
            log(
                f"{d['board']}: offset={d['freq_offset_ppm']:+.3f} ppm "
                f"(Q1={d['ppm_first_quarter']:+.3f} -> Q4={d['ppm_last_quarter']:+.3f}, "
                f"warmup={d['ppm_warmup_delta']:+.3f} ppm) | "
                f"link jitter std={d['host_dt_std_us']:.1f} us, p95={d['host_dt_p95_abs_us']:.1f} us, "
                f"p99={d['host_dt_p99_abs_us']:.1f} us, max={d['host_dt_max_abs_us']:.1f} us"
            )
            log(f"   Overlapping Allan dev (ppm): {d['allan_dev_ppm']}")
        log(
            f"Dual-Crystal Relative Drift (C3 - 8266): {rel_ppm:+.3f} ppm "
            f"-> autonomous phase slip = {slip_us_per_sec:.3f} us/s = {slip_ms_per_min:.3f} ms/min!"
        )

        # --- 2.2: Pulse-Interval / Timing Modulation vs Classical Binary Framing Kill-Test ---
        log("\n--- 2.2: Non-Binary Pulse-Interval Timing Encoding vs Classical Binary Framing ---")
        timing_sweep_specs = [
            # (label, n_syms, base_us, step_us, alpha)
            ("M16_step50us",   64, 500.0,   50.0,   16),
            ("M16_step100us",  64, 500.0,   100.0,  16),
            ("M16_step250us",  64, 500.0,   250.0,  16),
            ("M16_step500us",  64, 1000.0,  500.0,  16),
            ("M16_step1000us", 64, 1000.0,  1000.0, 16),
            ("M16_step2000us", 48, 2000.0,  2000.0, 16),
            ("M16_step4000us", 32, 2000.0,  4000.0, 16),
            ("M64_step250us",  32, 1000.0,  250.0,  64),
            ("M128_step250us", 32, 1000.0,  250.0,  128),
        ]

        link_results = {}
        for bname, ser, nom_hz, ppm_off in [
            ("ESP32-C3_USB_JTAG", ser_c3, C3_NOMINAL_HZ, c3_drift["freq_offset_ppm"]),
            ("ESP8266EX_CH340_UART", ser_8266, ESP8266_NOMINAL_HZ, e8_drift["freq_offset_ppm"]),
        ]:
            log(f"\n[{bname}] (measured crystal offset = {ppm_off:+.3f} ppm)")
            # Classical binary framing baseline (1024 bytes = 8192 bits)
            bin_res = run_binary_trial(ser, nom_hz, 1024, 0xCAFE1234)
            log(
                f"  CLASSICAL BINARY (1024 B + CRC32): crc_ok={bin_res['crc_ok']} BER={bin_res['ber']:.6f} | "
                f"host_goodput={bin_res['host_goodput_bps']:9.1f} bps | chip_goodput={bin_res['chip_goodput_bps']:9.1f} bps "
                f"({bin_res['cycles_per_bit']:.1f} cyc/bit)"
            )

            sweeps = []
            for idx, (slabel, n_syms, base_us, step_us, alpha) in enumerate(timing_sweep_specs):
                # Skip ultra-short steps on 115200 baud UART where 1 byte takes 86.8 us on wire!
                # Wait: DO NOT skip! Let physical 86.8 us byte-time actually kill M16_step50us honestly!
                # Only ensure base_us >= 500 us so bytes never physically overlap on UART (> 87 us).
                tr = run_timing_trial(ser, nom_hz, ppm_off, n_syms, base_us, step_us, alpha, 0x1000 + idx)
                tr["label"] = slabel
                sweeps.append(tr)
                u = tr["uncalibrated"]
                c = tr["ppm_calibrated"]
                ratio = bin_res["host_goodput_bps"] / max(1e-9, c["effective_goodput_bps"])
                log(
                    f"  TIMING {slabel:15s} | gap_std={c['gap_err_std_us']:6.1f} us max={c['gap_err_max_abs_us']:6.1f} us | "
                    f"SER(uncal={u['ser']*100:5.1f}%, cal={c['ser']*100:5.1f}%) BER(cal={c['ber']*100:5.2f}%) | "
                    f"MI={c['mutual_info_bits_per_pulse']:.2f}/{tr['bits_per_pulse']}b | "
                    f"goodput={c['effective_goodput_bps']:7.1f} bps ({ratio:7.1f}x slower than binary)"
                )

            link_results[bname] = {
                "binary_baseline": bin_res,
                "timing_sweeps": sweeps,
            }

        payload = {
            "experiment": "exp2_dual_crystal_timing",
            "c3_internal_stability": internal_check,
            "dual_crystal_drift": {
                "esp32c3": c3_drift,
                "esp8266ex": e8_drift,
                "relative_ppm_c3_minus_8266": round(rel_ppm, 4),
                "autonomous_phase_slip_us_per_s": round(slip_us_per_sec, 4),
                "autonomous_phase_slip_ms_per_min": round(slip_ms_per_min, 4),
            },
            "encoding_kill_tests": link_results,
        }
        (out_dir / "exp2_dual_crystal.json").write_text(json.dumps(payload, indent=2) + "\n")
        (out_dir / "exp2_transcript.txt").write_text("\n".join(lines) + "\n")
        log(f"\nSaved {out_dir / 'exp2_dual_crystal.json'} and {out_dir / 'exp2_transcript.txt'}")
    finally:
        c3._port.close()
        esp._port.close()


if __name__ == "__main__":
    main()

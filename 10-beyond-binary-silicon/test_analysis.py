#!/usr/bin/env python3
"""Offline verification tests for 10-beyond-binary-silicon math and recorded silicon data."""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path

from exp1_silicon_noise import analyze_rng_stream, compute_tts99, gf2_global_nullspace
from exp2_dual_crystal_timing import mutual_information_bits, ols_slope_ppm
from gen_instance import build_instance, certify_ground_state

ROOT = Path(__file__).parent


def test_z3_ground_state() -> None:
    edges, adj = build_instance()
    assert len(edges) == 80
    assert len(adj) == 32
    e_star, mask = certify_ground_state(edges)
    assert e_star == -78
    # Verify mask energy directly
    e = sum(-w if (((mask >> u) & 1) == ((mask >> v) & 1)) else w for u, v, w in edges)
    assert e == e_star


def test_gf2_nullspace_detector() -> None:
    # Construct 256 words trapped in a 29-bit subspace: force bits 0, 1, 2 to equal parities of other bits
    words = []
    for k in range(1, 257):
        w = (k * 0x9E3779B1) & 0xFFFFFFF8
        b0 = ((w >> 3) ^ (w >> 7) ^ (w >> 15)) & 1
        b1 = ((w >> 4) ^ (w >> 11) ^ (w >> 23)) & 1
        b2 = ((w >> 5) ^ (w >> 13) ^ (w >> 31)) & 1
        words.append(w | b0 | (b1 << 1) | (b2 << 2))
    rank, nvecs = gf2_global_nullspace(tuple(words))
    assert rank == 29, f"expected rank 29, got {rank}"
    assert len(nvecs) == 3
    for w in words:
        for v in nvecs:
            assert ((w & v).bit_count() & 1) == 0


def test_entropy_and_ols_ppm() -> None:
    # Constant stream -> H_byte == 0, H_bit == 0
    zeros = bytes(4096)
    st = analyze_rng_stream("zeros", 1024, zeros)
    assert st["h_bit"] == 0.0
    assert st["h_byte"] == 0.0
    assert st["global_gf2_rank"] == 0

    # Synthetic +25.0 ppm fast crystal: chip_s grows faster than host_s -> host_s = chip_s / (1 + 25e-6)
    chip_s = [i * 0.1 for i in range(600)]
    host_s = [c / (1.0 + 25e-6) for c in chip_s]
    ppm, intercept = ols_slope_ppm(chip_s, host_s)
    assert abs(ppm - 25.0) < 1e-6
    assert abs(intercept) < 1e-9

    # Mutual information of noiseless 16-symbol uniform sequence = 4.0 bits
    syms = list(range(16)) * 4
    assert abs(mutual_information_bits(syms, syms, 16) - 4.0) < 1e-9

    # TTS99 sanity
    assert compute_tts99(1000.0, 0.0) is None
    assert compute_tts99(1000.0, 1.0) == 1000.0
    assert compute_tts99(1000.0, 0.5) == 7000.0


def test_recorded_silicon_results() -> None:
    exp1 = json.loads((ROOT / "results" / "exp1_silicon_noise.json").read_text())
    assert exp1["ground_state"]["E_star"] == -78
    rng_by_name = {r["name"]: r for r in exp1["rng_characterization"]}
    assert rng_by_name["ALL_OFF_BURST"]["global_gf2_rank"] == 29
    assert rng_by_name["SAR_OFF_BURST"]["global_gf2_rank"] == 29
    assert rng_by_name["CLK8M_ONLY_BURST"]["global_gf2_rank"] == 32
    assert rng_by_name["SAR_ON_PACED_4000"]["global_gf2_rank"] == 32
    assert rng_by_name["RAW_SAR_OFF_4000"]["unique_words"] == 1
    assert rng_by_name["RAW_SAR_ON_4000"]["raw_adc"]["ch9_std"] > 0.0

    ising_by_name = {r["name"]: r for r in exp1["ising_benchmark"]}
    assert ising_by_name["DETERMINISTIC_GREEDY"]["hits_ground"] < 5
    assert ising_by_name["RAW_SAR_UNWHITENED_BURST"]["p_opt"] < 0.25
    assert ising_by_name["SW_PRNG_XORSHIFT32"]["mean_trial_cycles"] < ising_by_name["HW_TRNG_SAR_ON_PACED_4000"]["mean_trial_cycles"]

    exp2 = json.loads((ROOT / "results" / "exp2_dual_crystal.json").read_text())
    assert exp2["c3_internal_stability"]["timg0_dt_max_abs_ns"] <= 100.0
    drift = exp2["dual_crystal_drift"]
    assert drift["esp32c3"]["n_beacons"] == 600
    assert drift["esp8266ex"]["n_beacons"] == 600
    assert abs(drift["relative_ppm_c3_minus_8266"]) > 1.0
    for link in ("ESP32-C3_USB_JTAG", "ESP8266EX_CH340_UART"):
        rec = exp2["encoding_kill_tests"][link]
        assert rec["binary_baseline"]["crc_ok"] is True
        assert rec["binary_baseline"]["ber"] == 0.0
        for sw in rec["timing_sweeps"]:
            assert sw["ppm_calibrated"]["effective_goodput_bps"] < rec["binary_baseline"]["host_goodput_bps"]


if __name__ == "__main__":
    test_z3_ground_state()
    test_gf2_nullspace_detector()
    test_entropy_and_ols_ppm()
    test_recorded_silicon_results()
    print("ALL OFFLINE VERIFICATION TESTS PASSED.")

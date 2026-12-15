"""Recheck the archived measurements offline with Python 3.9+."""
import csv
import hashlib
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIRST = ROOT / "10-beyond-binary-silicon" / "results"
RACE = ROOT / "09-alien-synthesis"
SECOND = HERE / "repeat"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def near(value, expected, tolerance, label):
    check(abs(value - expected) <= tolerance,
          f"{label}: got {value}, expected {expected} +/- {tolerance}")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def integrity():
    rows = (HERE / "SHA256SUMS").read_text().splitlines()
    for row in rows:
        digest, name = row.split("  ", 1)
        check(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name)
    print(f"Matched {len(rows)} input files to SHA256SUMS")


def cycles(path):
    text = path.read_text()

    def count(label):
        return int(re.search(label + r" count (\d+)", text)[1])

    check(count("final") - count("initial") == 306, path)
    rows = {}
    pattern = r"^(\w+) (\w+) (\(\d+, \d+\)) (\[[\d, ]+\]) (\[[\d, ]+\]) ([\d.]+)$"
    for case, version, pair, short, long, reported in re.findall(pattern, text, re.M):
        key = case, version, pair
        a, b = json.loads(short), json.loads(long)
        check(len(a) == len(b) == 3 and key not in rows, key)
        check(all((y - x) / 1000 == float(reported) for x, y in zip(a, b)), key)
        rows[key] = (a, b)
    check(len(rows) == 16, path)
    return rows


def displays(path):
    rows = {}
    for line in path.read_text().splitlines():
        if line.startswith("ROW "):
            _, gap, frames, bus, ticks, status, unit, interval = line.split()
            check(status == "OK" and unit == "host_s" and float(interval) > 0, line)
            check(int(bus) < int(ticks) and int(gap) not in rows, line)
            rows[int(gap)] = int(frames), int(bus), int(ticks)
    check(set(rows) == {99, 32, 16, 8, 4, 2, 1, 0}, path)
    return rows


def race():
    rows = cycles(RACE / "race.txt")
    check(rows == cycles(SECOND / "race.txt"), "paired counter samples differ")

    def slope(case, version, pair="(7, 5)"):
        a, b = rows[case, version, pair]
        return (b[0] - a[0]) / 1000

    empty = slope("empty", "loop")
    check(empty == 6, "empty loop")
    for case, control in [("ahead", "signed_delta"), ("mid", "wide"), ("busy", "prefix")]:
        values = [slope(case, v) - empty for v in ("O3", "SMT", control)]
        check(values[0] > values[1] == values[2], case)
        print(f"{case} marginal cycles (original, synthesis, rewrite): {values}")
    check(slope("crc", "SMT") == slope("crc", "O3") == 11, "CRC")
    check(slope("clip", "SMT") == slope("clip", "O3") == 10, "clip 7")
    check(slope("clip", "O3", "(256, 257)") == 9, "clip 256, compiler")
    check(slope("clip", "SMT", "(256, 257)") == 10, "clip 256, synthesis")
    oled = displays(RACE / "oled.txt")
    check(oled == displays(SECOND / "oled.txt"), "OLED counters differ")
    frames, _, ticks = oled[0]
    print(f"OLED: {frames * 80_000_000 / ticks:.2f} acknowledged writes/s")


def ground_energy():
    # Read the graph directly from the header. Each factor maps the set of
    # positive spins in its scope (a bit mask) to an integer energy.
    text = (FIRST.parent / "fw_c3/ising_instance.h").read_text()

    def vector(axis):
        body = re.search(r"ISING_EDGE_" + axis + r"\[ISING_M\] = \{([^}]+)\}", text)[1]
        return [int(x) for x in body.split(",")]

    u, v, w = map(vector, "UVW")
    check(len(u) == len(v) == len(w) == len(set(zip(u, v))) == 80, "edge count")
    factors = []
    for i, j, weight in zip(u, v, w):
        check(0 <= i < j < 32 and abs(weight) in (1, 2), "edge bounds")
        a, b = 1 << i, 1 << j
        factors.append((a | b, {0: -weight, a: weight, b: weight, a | b: -weight}))

    def energy(mask):
        return sum(table[mask & scope] for scope, table in factors)

    for src in (FIRST / "exp1_silicon_noise.json", SECOND / "ising.json"):
        g = load(src)["ground_state"]
        check(energy(int(g["mask_hex"], 16)) == g["E_star"] == -78, src)

    # Eliminate a spin by minimizing its incident terms over its two signs
    # for every assignment to its neighbors. This is exact for this graph.
    spins = {1 << i for i in range(32)}
    while spins:
        groups = {s: [(m, t) for m, t in factors if m & s] for s in spins}
        scopes = {}
        for s, group in groups.items():
            joint = 0
            for m, _ in group:
                joint |= m
            scopes[s] = joint & ~s
        bit = min(spins, key=lambda s: (bin(scopes[s]).count("1"), s))
        spins.remove(bit)
        factors = [(m, t) for m, t in factors if not m & bit]
        neighbors = scopes[bit]
        result = {}
        mask = neighbors
        while True:
            result[mask] = min(sum(t[(mask | sign) & m] for m, t in groups[bit])
                               for sign in (0, bit))
            if mask == 0:
                break
            mask = (mask - 1) & neighbors
        factors.append((neighbors, result))
    optimum = energy(0)
    check(optimum == -78, "exact ground energy")
    print(f"Ising minimum by variable elimination: {optimum}")


def ising():
    cases = []
    for src in (FIRST / "exp1_silicon_noise.json", SECOND / "ising.json"):
        rows = load(src)["ising_benchmark"]
        by_name = {r["name"]: r for r in rows}
        check(len(by_name) == len(rows) == 9, src)
        for r in rows:
            label = r["name"]
            check((r["n_trials"], r["n_sweeps"], r["best_energy"]) == (64, 128, -78), label)
            p = r["hits_ground"] / r["n_trials"]
            near(p, r["p_opt"], 0.0000501, label)
            trials = math.ceil(math.log(0.01) / math.log1p(-p))
            cycles = r["mean_trial_cycles"]
            # Means are archived to 0.1 cycles. Propagate rounding before comparing.
            near(r["tts99_cycles"], trials * cycles, 0.051 * (1 + trials), label)
            near(r["tts99_us"], r["tts99_cycles"] / 160, 0.006, label)
            near(r["mean_trial_us"], cycles / 160, 0.006, label)
        cases.append(by_name)
    check(cases[0].keys() == cases[1].keys(), "solver names differ")
    with (SECOND / "sample-ranks.csv").open(newline="") as f:
        summary = list(csv.DictReader(f))
    samples = load(FIRST / "exp1_silicon_noise.json")["rng_characterization"]
    check(len(summary) == len(samples) == 11, "sample count")
    for i, (row, sample) in enumerate(zip(summary, samples), start=1):
        check(int(row["row_in_first_run"]) == i, "sample order")
        check(int(row["words_per_sample"]) == sample["n_words"], "sample size")
        check(int(row["first_rank"]) == sample["global_gf2_rank"], "first rank")
    for mode in cases[0]:
        print(mode, *(f"{data[mode]['hits_ground']}/64" for data in cases))


def timing():
    all_tests = {}
    for src in (FIRST, SECOND):
        data = load(src / "exp2_dual_crystal.json")
        drift = data["dual_crystal_drift"]
        a, b = drift["esp32c3"], drift["esp8266ex"]
        check(a["n_beacons"] == b["n_beacons"] == 600, "beacons")
        ppm = a["freq_offset_ppm"] - b["freq_offset_ppm"]
        near(ppm, drift["relative_ppm_c3_minus_8266"], 0.00016, "clock offsets")
        near(abs(ppm) * 0.06, drift["autonomous_phase_slip_ms_per_min"], 0.00051, "slip")
        print(f"Drift {ppm:.4f} ppm, 125 us in {125/abs(ppm):.2f} s at constant rate")
        tick = data["c3_internal_stability"]
        check(tick["n_intervals"] == 255 and tick["timg0_dt_max_abs_ns"] == 50, "tick")
        for board, stats in data["encoding_kill_tests"].items():
            base = stats["binary_baseline"]
            check(base["crc_ok"] and base["bit_errors"] == 0 and base["n_bits"] == 8192, board)
            rate = base["host_goodput_bps"]
            near(8192 / rate, base["host_s"], 0.0000051, board)
            rows = {}
            for row in stats["timing_sweeps"]:
                key = row["alphabet"], row["step_us"]
                check(key not in rows and row["alphabet"] == 2 ** row["bits_per_pulse"], key)
                n = row["n_syms"]
                bits = n * row["bits_per_pulse"]
                check(row["uncalibrated"]["sym_errors"] == row["ppm_calibrated"]["sym_errors"],
                      (board, key, "calibration changed symbol count"))
                for method in ("uncalibrated", "ppm_calibrated"):
                    m = row[method]
                    near(m["sym_errors"] / n, m["ser"], 0.0000051, key)
                    near(m["bit_errors"] / bits, m["ber"], 0.0000051, key)
                    near(bits / m["raw_bps"], row["total_host_s"], 0.0000051 + bits * 0.006 / m["raw_bps"]**2, key)
                    near(m["effective_goodput_bps"] / m["raw_bps"] * row["bits_per_pulse"],
                         m["mutual_info_bits_per_pulse"], 0.000051 + 0.011 * row["bits_per_pulse"] / m["raw_bps"], key)
                    check(rate > m["raw_bps"], (board, key, method))
                rows[key] = row
            check(len(rows) == 9, board)
            all_tests.setdefault(board, []).append((rows, rate))
    check(len(all_tests) == 2, "board count")
    for board, runs in all_tests.items():
        first, second = runs
        check(first[0].keys() == second[0].keys(), "timing configurations")
        raw_ratio = min(rate / r["ppm_calibrated"]["raw_bps"]
                        for rows, rate in runs for r in rows.values())
        print(f"{board}: smallest binary / nominal timing ratio = {raw_ratio:.2f}x")
        passing = []
        for key in sorted(first[0]):
            one, two = (rows[key] for rows, _ in runs)
            check(one["n_syms"] == two["n_syms"] and one["base_us"] == two["base_us"], key)
            errors = [r["ppm_calibrated"]["sym_errors"] for r in (one, two)]
            if key[0] == 16 and errors == [0, 0]:
                passing.append(key[1])
        step = min(passing)
        ratios = [rate / rows[16, step]["ppm_calibrated"]["effective_goodput_bps"]
                  for rows, rate in runs]
        print(f"{board}: first M16 step with no errors in both captures = {step:g} us, "
              f"binary / timing metric = {ratios[0]:.1f}x and {ratios[1]:.1f}x")


if __name__ == "__main__":
    integrity()
    race()
    ground_energy()
    ising()
    timing()

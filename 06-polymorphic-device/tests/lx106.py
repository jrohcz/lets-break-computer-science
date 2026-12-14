"""Optional instruction-level test: python tests/lx106.py (QEMU 10, LX106 GCC)."""
from collections import Counter
import os
from pathlib import Path
import re
import resource
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from emulator import emulate
from intents import INTENTS

CROSS = os.environ.get("CROSS", "xtensa-lx106-elf-")


def symbols(path):
    out = subprocess.check_output([CROSS + "nm", "-S", "--defined-only", path], text=True)
    symbols = {}
    for line in out.splitlines():
        cols = line.split()
        if len(cols) == 4 and cols[2] in ("t", "T"):
            address, length, _, name = cols
            symbols[name] = (int(address, 16), int(length, 16))
    return symbols


def limit_trace():
    # Bound a failed reset or wrong CPU model even if no instruction reaches exit.
    _, hard = resource.getrlimit(resource.RLIMIT_FSIZE)
    maximum = 96 * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_FSIZE,
                       (maximum if hard == resource.RLIM_INFINITY else min(maximum, hard), hard))


def run(directory, raw):
    expected = b"".join(struct.pack("<H???1024s", s.at_ms, s.on, s.led, s.asleep, s.ram)
                        for s in emulate(raw))
    (directory / "fixture.h").write_text(
        "static const unsigned char input[] = {" + ",".join(map(str, raw + b"G")) + "};\n")
    elf, trace = directory / "test.elf", directory / "trace.log"
    subprocess.run(["make", "-s", "-C", ROOT / "firmware", "BUILD=" + str(directory),
                    "CROSS=" + CROSS, elf], check=True)
    names = symbols(directory / "core.o")
    linked = symbols(elf)
    # Count only addresses belonging to receiver.c. Exclude all test I/O and ROM stubs.
    addresses = {}
    for name in names:
        addr, size = linked[name]
        for pc in range(addr, addr + size):
            addresses[pc] = name
    # This trusted test ELF uses only SIMCALL write(1) and exit. It cannot be flashed.
    result = subprocess.run([
        "qemu-system-xtensa", "-M", "sim", "-cpu", "lx106", "-display", "none",
        "-monitor", "none", "-serial", "none", "-nic", "none", "-semihosting",
        "-device", f"loader,file={elf},cpu-num=0", "-accel", "tcg,one-insn-per-tb=on",
        "-d", "exec,nochain", "-D", trace], check=True, stdout=subprocess.PIPE,
        timeout=30, preexec_fn=limit_trace)
    if result.stdout != expected:
        raise RuntimeError("LX106 trace differs in time, panel, LED, sleep or pixels")
    counts = Counter()
    with trace.open() as f:
        for line in f:
            match = re.search(r"\[[0-9a-f]+/([0-9a-f]+)/", line)
            if match:
                name = addresses.get(int(match.group(1), 16))
                if name:
                    counts[name] += 1
    if not {"pd_session", "pd_run", "pd_valid"} <= counts.keys():
        raise RuntimeError("no valid LX106 trace")
    return len(expected) // 1029, counts


if __name__ == "__main__":
    total = 0
    for intent, fn in INTENTS.items():
        with tempfile.TemporaryDirectory() as tmp:
            samples, count = run(Path(tmp), fn())
        total += sum(count.values())
        print(intent, samples, "matching samples", dict(count), sum(count.values()))
    print("receiver.c only, both jobs:", total)

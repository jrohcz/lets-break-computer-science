#!/usr/bin/env python3
"""
Unprivileged Mac mini client for M92p Zero-OS Bare-Metal Ethernet Compute Node ({HOST}:{PORT}).
Measures wire RTT, bare-metal CPU compute time, and hardware RAPL energy per RPC.
"""
import socket
import statistics
import struct
import sys
import time

HOST = "10.92.0.10"
PORT = 9292
REQ_MAGIC = 0x32424149  # "2BAI"
REP_MAGIC = 0x32424F4B  # "2BOK"

REQ_FMT = "<IIIIII"     # 24 bytes
REP_FMT = "<IIIIQQQQ"   # 48 bytes


def rpc(sock, seq, op, arg0=0, arg1=0, arg2=0):
    pkt = struct.pack(REQ_FMT, REQ_MAGIC, seq, op, arg0, arg1, arg2)
    t0 = time.perf_counter_ns()
    sock.sendto(pkt, (HOST, PORT))
    data, _ = sock.recvfrom(2048)
    t1 = time.perf_counter_ns()
    magic, rseq, rop, res, cyc, cns, pkg_nj, pp0_nj = struct.unpack(REP_FMT, data[:48])
    assert magic == REP_MAGIC and rseq == seq and rop == op, f"Bad reply: {magic:#x} {rseq} {rop}"
    return {
        "rtt_us": (t1 - t0) / 1000.0,
        "cpu_us": cns / 1000.0,
        "wire_us": (t1 - t0 - cns) / 1000.0,
        "cycles": cyc,
        "pkg_uj": pkg_nj / 1000.0,
        "pp0_uj": pp0_nj / 1000.0,
        "result": res,
    }


def summarize(title, rows, extra=""):
    rtts = sorted(r["rtt_us"] for r in rows)
    cpus = sorted(r["cpu_us"] for r in rows)
    wires = sorted(r["wire_us"] for r in rows)
    pkgs = [r["pkg_uj"] for r in rows]
    pp0s = [r["pp0_uj"] for r in rows]
    n = len(rows)
    print(f"\n[{title}] ({n} RPCs over Gigabit Ethernet -> Zero-OS M92p)")
    print(f"  End-to-end RTT (Mac->M92p->Mac): min={rtts[0]:.1f} us | med={rtts[n//2]:.1f} us | p99={rtts[int(n*0.99)]:.1f} us | max={rtts[-1]:.1f} us")
    print(f"  M92p Bare-Metal Compute:         min={cpus[0]:.1f} us | med={cpus[n//2]:.1f} us | p99={cpus[int(n*0.99)]:.1f} us")
    print(f"  Wire + macOS UDP Overhead:       med={wires[n//2]:.1f} us (min={wires[0]:.1f} us)")
    print(f"  M92p Hardware RAPL Energy:       avg PKG={statistics.mean(pkgs):.1f} uJ/RPC | Core={statistics.mean(pp0s):.1f} uJ/RPC")
    if extra:
        print(f"  {extra}")


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("10.92.0.1", 0))
    sock.settimeout(2.0)

    # Probe connectivity with retry
    seq = 1
    connected = False
    for attempt in range(15):
        try:
            r = rpc(sock, seq, 1, 0x12345678)
            assert r["result"] == (0x12345678 ^ 0x2B2B2B2B)
            print(f"[CONNECTED] First bare-metal Ethernet reply! RTT={r['rtt_us']:.1f} us | M92p CPU={r['cpu_us']:.2f} us | res=0x{r['result']:08x}")
            connected = True
            seq += 1
            break
        except (socket.timeout, OSError):
            time.sleep(0.5)
    if not connected:
        print(f"[ERROR] Timeout waiting for M92p Zero-OS Ethernet node on {HOST}:{PORT}")
        sys.exit(1)

    # 1. 200x Raw Wire PING
    pings = []
    for i in range(200):
        r = rpc(sock, seq, 1, i)
        assert r["result"] == (i ^ 0x2B2B2B2B)
        pings.append(r)
        seq += 1
    summarize("1. RAW ETHERNET PING (Zero-OS 82579LM)", pings)

    # 2. 100x 2048x2048 atg-radix GEMV over the wire
    # Warmup 2
    for _ in range(2):
        rpc(sock, seq, 2, 42); seq += 1
    gemvs = []
    t0 = time.perf_counter()
    for i in range(100):
        gemvs.append(rpc(sock, seq, 2, i))
        seq += 1
    dt = time.perf_counter() - t0
    gmac_wire = (100 * 2048 * 2048) / (dt * 1e9)
    summarize(
        "2. 2048x2048 atg-radix GEMV RPC (4.19M weights)",
        gemvs,
        f"Sustained wire throughput: {100/dt:.1f} RPC/s ({gmac_wire:.2f} GMAC/s over Ethernet!)",
    )

    # 3. 100x Autoregressive Token Generation on 10.49M-param 4-Layer Transformer over the wire!
    tok = 42
    # Warmup 5 tokens
    for i in range(5):
        tok = rpc(sock, seq, 3, tok, 1 if i == 0 else 0)["result"]
        seq += 1
    tfs = []
    toks = []
    t0 = time.perf_counter()
    for i in range(100):
        r = rpc(sock, seq, 3, tok, 1 if i == 0 else 0)
        tok = r["result"]
        toks.append(tok)
        tfs.append(r)
        seq += 1
    dt = time.perf_counter() - t0
    tps_wire = 100.0 / dt
    summarize(
        "3. 10.49M-PARAM 4-LAYER TRANSFORMER OVER ETHERNET (100 autoregressive tokens)",
        tfs,
        f"End-to-end wire generation: {tps_wire:.2f} tok/s | sample tokens={toks[:12]}",
    )

    if "--keep-alive" not in sys.argv:
        r = rpc(sock, seq, 99, 0)
        print(f"\n[HALT] Cleanly halted M92p node after {r['result']} RPCs.")
    else:
        print(f"\n[LIVE] M92p Zero-OS Ethernet Compute Node left RUNNING on {HOST}:{PORT}!")


if __name__ == "__main__":
    main()

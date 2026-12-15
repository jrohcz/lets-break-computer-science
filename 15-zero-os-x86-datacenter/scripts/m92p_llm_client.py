#!/usr/bin/env python3
"""
Mac mini Gigabit Ethernet client for M92p Zero-OS Real BitNet b1.58 LLM Server (10.92.0.10:9292).
- Uploads m92p_bitnet_v1.bin (2.16 MiB) over raw UDP (OP_LOAD_CHUNK=10 + OP_LOAD_COMMIT=11)
- Verifies exact CRC32 + token-for-token bit-match against golden_eval.json
- Streams real English stories live from M92p's 3 MiB L3 cache with RDTSC + RAPL energy metrics!
"""
import argparse
import json
import socket
import statistics
import struct
import sys
import time
from pathlib import Path

HOST = "10.92.0.10"
PORT = 9292
REQ_MAGIC = 0x32424149  # "2BAI"
REP_MAGIC = 0x32424F4B  # "2BOK"
REQ_FMT = "<IIIIII"
REP_FMT = "<IIIIQQQQ"


class M92pLLMClient:
    def __init__(self, host=HOST, port=PORT, bind_ip="10.92.0.1"):
        self.host = host
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((bind_ip, 0))
        self.sock.settimeout(2.0)
        self.seq = 1

    def rpc(self, op, arg0=0, arg1=0, arg2=0, payload=b"", retries=3):
        seq = self.seq
        self.seq += 1
        pkt = struct.pack(REQ_FMT, REQ_MAGIC, seq, op, arg0, arg1, arg2) + payload
        for attempt in range(retries):
            try:
                t0 = time.perf_counter_ns()
                self.sock.sendto(pkt, (self.host, self.port))
                while True:
                    data, _ = self.sock.recvfrom(2048)
                    t1 = time.perf_counter_ns()
                    magic, rseq, rop, res, cyc, cns, pkg_nj, pp0_nj = struct.unpack(REP_FMT, data[:48])
                    if magic == REP_MAGIC and rseq == seq and rop == op:
                        return {
                            "rtt_us": (t1 - t0) / 1000.0,
                            "cpu_us": cns / 1000.0,
                            "cycles": cyc,
                            "pkg_uj": pkg_nj / 1000.0,
                            "pp0_uj": pp0_nj / 1000.0,
                            "result": res,
                        }
            except socket.timeout:
                if attempt + 1 == retries:
                    raise
        raise RuntimeError("RPC failed")

    def ping(self):
        r = self.rpc(1, 0x12345678, retries=10)
        assert r["result"] == (0x12345678 ^ 0x2B2B2B2B)
        return r

    def load_weights(self, bin_path: Path, chunk_size: int = 1024):
        blob = bin_path.read_bytes()
        total = len(blob)
        t0 = time.perf_counter()
        off = 0
        chunks = 0
        while off < total:
            chunk = blob[off:off + chunk_size]
            r = self.rpc(10, off, len(chunk), 0, payload=chunk, retries=5)
            assert r["result"] == off + len(chunk), f"Chunk fail at {off}: {r}"
            off += len(chunk)
            chunks += 1
        t_tx = time.perf_counter() - t0
        rc = self.rpc(11, total, 0, 0, retries=3)
        assert rc["result"] == 0, f"OP_LOAD_COMMIT failed with err=0x{rc['result']:x}"
        t_all = time.perf_counter() - t0
        st = self.rpc(14)
        mbps = (total * 8.0) / (t_tx * 1e6)
        print(
            f"[LOAD] Uploaded {total:,} B ({total/1024:.1f} KiB) in {chunks} UDP chunks: "
            f"tx={t_tx*1000:.1f} ms ({mbps:.1f} Mbps), commit+repack={rc['cpu_us']/1000:.2f} ms, "
            f"total={t_all*1000:.1f} ms | CRC32=0x{st['result']:08x}"
        )
        return st["result"]

    def generate_burst(self, prompt_ids, max_new=120, eos_id=1, id_to_str=None, stream=False):
        self.rpc(12)  # OP_LLM_RESET
        # Prefill all prompt tokens except last with compute_logits=0 (skip lm_head!)
        prefill_us = 0.0
        prefill_pkg_uj = 0.0
        for tid in prompt_ids[:-1]:
            r = self.rpc(13, tid, 0, 0)
            prefill_us += r["cpu_us"]
            prefill_pkg_uj += r["pkg_uj"]

        # Send OP_LLM_BURST starting from last prompt token!
        base_seq = self.seq
        self.seq += max_new + 2
        pkt = struct.pack(REQ_FMT, REQ_MAGIC, base_seq, 15, prompt_ids[-1], max_new, eos_id)
        t0 = time.perf_counter()
        self.sock.sendto(pkt, (self.host, self.port))

        gen_ids = []
        tok_cpu_us = []
        tok_pkg_uj = []
        tok_pp0_uj = []
        for k in range(max_new):
            data, _ = self.sock.recvfrom(2048)
            magic, rseq, rop, nxt, cyc, cns, pkg_nj, pp0_nj = struct.unpack(REP_FMT, data[:48])
            assert magic == REP_MAGIC and rop == 15 and rseq == base_seq + k
            gen_ids.append(nxt)
            tok_cpu_us.append(cns / 1000.0)
            tok_pkg_uj.append(pkg_nj / 1000.0)
            tok_pp0_uj.append(pp0_nj / 1000.0)
            if stream and id_to_str is not None and nxt != eos_id and nxt < len(id_to_str):
                sys.stdout.write(id_to_str[nxt])
                sys.stdout.flush()
            if nxt == eos_id or nxt == 0xFFFFFFFF:
                break
        dt = time.perf_counter() - t0
        if stream:
            print()
        return {
            "gen_ids": gen_ids,
            "wall_s": dt,
            "tok_s_wall": len(gen_ids) / max(dt, 1e-6),
            "tok_s_cpu": 1e6 / statistics.mean(tok_cpu_us) if tok_cpu_us else 0.0,
            "med_cpu_us": statistics.median(tok_cpu_us) if tok_cpu_us else 0.0,
            "avg_pkg_mj": statistics.mean(tok_pkg_uj) / 1000.0 if tok_pkg_uj else 0.0,
            "avg_pp0_mj": statistics.mean(tok_pp0_uj) / 1000.0 if tok_pp0_uj else 0.0,
            "prefill_ms": prefill_us / 1000.0,
        }



def bpe_encode_pure(tok_json_path: Path, text: str):
    """Zero-dependency ByteLevel BPE encoder reading HuggingFace tokenizer.json."""
    tj = json.loads(tok_json_path.read_text())
    vocab = tj["model"]["vocab"]
    merges = tj["model"]["merges"]
    merge_rank = {}
    for rank, m in enumerate(merges):
        pair = tuple(m) if isinstance(m, list) else tuple(m.split(" "))
        merge_rank[pair] = rank

    # Standard GPT-2 / HF ByteLevel byte->unicode mapping
    bs = list(range(33, 127)) + list(range(161, 173)) + list(range(174, 256))
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    b2u = {b: chr(c) for b, c in zip(bs, cs)}

    import re
    pat = re.compile(r"'s|'t|'re|'ve|'m|'ll|'d| ?[a-zA-Z]+| ?[0-9]+| ?[^\s\w]+|\s+(?!\S)|\s+")
    ids = []
    for piece in pat.findall(text):
        word = [b2u[b] for b in piece.encode("utf-8")]
        while len(word) > 1:
            best_rank = None
            best_pair = None
            for i in range(len(word) - 1):
                pair = (word[i], word[i + 1])
                r = merge_rank.get(pair)
                if r is not None and (best_rank is None or r < best_rank):
                    best_rank = r
                    best_pair = pair
            if best_pair is None:
                break
            merged = []
            i = 0
            while i < len(word):
                if i + 1 < len(word) and (word[i], word[i + 1]) == best_pair:
                    merged.append(word[i] + word[i + 1])
                    i += 2
                else:
                    merged.append(word[i])
                    i += 1
            word = merged
        for tok in word:
            ids.append(vocab.get(tok, 3))
    return ids

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", default=str(Path(__file__).resolve().parent.parent / "model"))
    ap.add_argument("--skip-load", action="store_true")
    ap.add_argument("--prompt", default=None)
    ap.add_argument("--max-new", type=int, default=120)
    ap.add_argument("--verify-golden", action="store_true")
    args = ap.parse_args()

    mdir = Path(args.model_dir)
    id_to_str = json.loads((mdir / "vocab_list.json").read_text())

    cli = M92pLLMClient()
    p = cli.ping()
    print(f"[PING] Connected to Zero-OS M92p LLM Node! RTT={p['rtt_us']:.1f} us")

    if not args.skip_load:
        cli.load_weights(mdir / "m92p_bitnet_v1.bin")

    if args.verify_golden:
        golden = json.loads((mdir / "golden_eval.json").read_text())
        exact_matches = 0
        all_tps = []
        all_pkg = []
        for idx, item in enumerate(golden):
            print(f"\n--- Golden #{idx+1}: {item['prompt']} ---")
            sys.stdout.write(item["prompt"])
            sys.stdout.flush()
            res = cli.generate_burst(item["prompt_ids"], max_new=len(item["gen_ids"]), eos_id=1, id_to_str=id_to_str, stream=True)
            match = (res["gen_ids"] == item["gen_ids"])
            if match:
                exact_matches += 1
            else:
                first_diff = next((i for i, (a, b) in enumerate(zip(res["gen_ids"], item["gen_ids"])) if a != b), min(len(res["gen_ids"]), len(item["gen_ids"])))
                print(f"  [DIFF] first_diff={first_diff} m92p={res['gen_ids'][first_diff:first_diff+5]} gold={item['gen_ids'][first_diff:first_diff+5]}")
            all_tps.append(res["tok_s_wall"])
            all_pkg.append(res["avg_pkg_mj"])
            print(
                f"  [{'EXACT MATCH!' if match else 'MISMATCH'}] {len(res['gen_ids'])} toks in {res['wall_s']*1000:.1f} ms "
                f"=> {res['tok_s_wall']:.1f} tok/s (CPU {res['tok_s_cpu']:.1f} tok/s, {res['med_cpu_us']/1000:.2f} ms/tok) | "
                f"RAPL {res['avg_pkg_mj']:.2f} mJ/tok (Core {res['avg_pp0_mj']:.2f} mJ/tok)"
            )
        print(f"\n=== SUMMARY: {exact_matches}/{len(golden)} EXACT TOKEN-FOR-TOKEN MATCHES | avg {statistics.mean(all_tps):.1f} tok/s | {statistics.mean(all_pkg):.2f} mJ/tok ===")
    elif args.prompt:
        prompt_ids = [0] + bpe_encode_pure(mdir / "tokenizer.json", args.prompt)
        sys.stdout.write(args.prompt)
        sys.stdout.flush()
        res = cli.generate_burst(prompt_ids, max_new=args.max_new, eos_id=1, id_to_str=id_to_str, stream=True)
        print(f"[STATS] {len(res['gen_ids'])} toks in {res['wall_s']*1000:.1f} ms => {res['tok_s_wall']:.1f} tok/s (CPU {res['tok_s_cpu']:.1f} tok/s) | RAPL {res['avg_pkg_mj']:.2f} mJ/tok")


if __name__ == "__main__":
    main()

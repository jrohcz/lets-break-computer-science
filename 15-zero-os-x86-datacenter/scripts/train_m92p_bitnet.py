#!/usr/bin/env python3
"""
Train & export a 3 MiB L3-cache-resident BitNet b1.58 (W1.58A32, atg-radix 5t/B)
TinyStories LLM for the Zero-OS Lenovo M92p (i5-3470T, 3 MiB L3) bare-metal server.
"""
import os
import sys
import math
import time
import json
import zlib
import struct
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

# ============================================================
# Fixed Architecture Contract (M92P_BITNET_V1)
# Total binary size: ~2.14 MiB -> 100% resident in 3 MiB L3!
# ============================================================
MAGIC = 0x314E424D  # "MBN1"
VERSION = 1
VOCAB_SIZE = 2048
D_MODEL = 384
N_LAYERS = 6
N_HEADS = 6
N_KV_HEADS = 2
HEAD_DIM = D_MODEL // N_HEADS  # 64
KV_DIM = N_KV_HEADS * HEAD_DIM  # 128
D_FF = 1024
MAX_SEQ_LEN = 256
ROPE_THETA = 10000.0
RMS_EPS = 1e-5

OUT_DIR = Path(os.environ.get("OUT_DIR", "./m92p_out"))
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 1. Dataset + Custom 2048 BPE Tokenizer
# ============================================================
def prepare_data_and_tokenizer():
    from datasets import load_dataset
    from tokenizers import Tokenizer, models, pre_tokenizers, decoders, trainers

    tok_path = OUT_DIR / "tokenizer.json"
    train_bin = OUT_DIR / "train.bin"
    val_bin = OUT_DIR / "val.bin"

    if tok_path.exists() and train_bin.exists() and val_bin.exists():
        print(f"[DATA] Reusing cached tokenizer and memmap bins in {OUT_DIR}", flush=True)
        return Tokenizer.from_file(str(tok_path)), train_bin, val_bin

    t0 = time.time()
    print("[DATA] Downloading roneneldan/TinyStories...", flush=True)
    ds = load_dataset("roneneldan/TinyStories")
    train_texts = ds["train"]["text"]
    val_texts = ds["validation"]["text"]
    print(f"[DATA] Loaded {len(train_texts)} train / {len(val_texts)} val stories in {time.time()-t0:.1f}s", flush=True)

    # Train custom 2048-vocab byte-level BPE on a 200k-story sample (super fast & clean)
    t1 = time.time()
    print(f"[TOK] Training ByteLevel BPE (vocab={VOCAB_SIZE})...", flush=True)
    tokenizer = Tokenizer(models.BPE())
    tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tokenizer.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=VOCAB_SIZE,
        min_frequency=2,
        special_tokens=["<bos>", "<eos>", "<pad>", "<unk>"],
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
    )
    sample_n = min(50_000, len(train_texts))
    def batch_iter():
        for start in range(0, sample_n, 4096):
            yield train_texts[start:start + 4096]
    tokenizer.train_from_iterator(batch_iter(), trainer=trainer, length=sample_n)
    tokenizer.save(str(tok_path))
    assert tokenizer.get_vocab_size() == VOCAB_SIZE, f"Expected {VOCAB_SIZE}, got {tokenizer.get_vocab_size()}"
    bos_id = tokenizer.token_to_id("<bos>")
    eos_id = tokenizer.token_to_id("<eos>")
    print(f"[TOK] Trained in {time.time()-t1:.1f}s (bos={bos_id}, eos={eos_id})", flush=True)

    # Export simple id->bytes table for pure-Python Mac mini client (zero HF dependency needed!)
    id_to_str = [tokenizer.decode([i]) for i in range(VOCAB_SIZE)]
    (OUT_DIR / "vocab_list.json").write_text(json.dumps(id_to_str, ensure_ascii=False))

    def encode_split(texts, out_path, name):
        ts = time.time()
        all_chunks = []
        total_toks = 0
        batch_sz = 16384
        for start in range(0, len(texts), batch_sz):
            batch = texts[start:start + batch_sz]
            encs = tokenizer.encode_batch(batch)
            buf = []
            for e in encs:
                buf.append(bos_id)
                buf.extend(e.ids)
                buf.append(eos_id)
            arr = np.array(buf, dtype=np.uint16)
            all_chunks.append(arr)
            total_toks += len(arr)
        full = np.concatenate(all_chunks)
        full.tofile(out_path)
        print(f"[TOK] Encoded {name}: {total_toks/1e6:.2f}M tokens -> {out_path} in {time.time()-ts:.1f}s", flush=True)

    encode_split(train_texts, train_bin, "train")
    encode_split(val_texts, val_bin, "val")
    return tokenizer, train_bin, val_bin


# ============================================================
# 2. BitNet b1.58 (W1.58A32) + SubLN + ReLU^2 + GQA + RoPE
# ============================================================
class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = RMS_EPS):
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x_f = x.float()
        norm = torch.rsqrt(x_f.pow(2).mean(-1, keepdim=True) + self.eps)
        return (x_f * norm).to(x.dtype) * self.weight


class BitLinear(nn.Module):
    """BitNet b1.58 W1.58A32 linear layer (exact match to atg-radix 5t/B FP32 LUT)."""
    def __init__(self, in_features: int, out_features: int):
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.weight = nn.Parameter(torch.empty(out_features, in_features))
        nn.init.normal_(self.weight, mean=0.0, std=0.02)

    def quant_weight(self):
        w = self.weight
        gamma = w.abs().mean().clamp(min=1e-5)
        w_q = (w / gamma).round().clamp(-1.0, 1.0)
        return w_q, gamma

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        w = self.weight
        gamma = w.abs().mean().clamp(min=1e-5)
        w_q = (w / gamma).round().clamp(-1.0, 1.0)
        w_ste = w + (w_q * gamma - w).detach()
        return F.linear(x, w_ste)


def precompute_rope(max_seq_len: int, head_dim: int, theta: float = ROPE_THETA):
    inv_freq = 1.0 / (theta ** (torch.arange(0, head_dim, 2, dtype=torch.float32) / head_dim))
    t = torch.arange(max_seq_len, dtype=torch.float32)
    freqs = torch.outer(t, inv_freq)  # (T, head_dim/2)
    return torch.cos(freqs), torch.sin(freqs)


def apply_rope(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
    # x: (B, n_heads, T, head_dim), half-split (i, i + head_dim/2)
    half = x.shape[-1] // 2
    x1 = x[..., :half]
    x2 = x[..., half:]
    c = cos[:x.shape[2]].unsqueeze(0).unsqueeze(0).to(x.dtype)
    s = sin[:x.shape[2]].unsqueeze(0).unsqueeze(0).to(x.dtype)
    return torch.cat([x1 * c - x2 * s, x1 * s + x2 * c], dim=-1)


class BitNetBlock(nn.Module):
    def __init__(self):
        super().__init__()
        self.attn_norm = RMSNorm(D_MODEL)
        self.wq = BitLinear(D_MODEL, D_MODEL)
        self.wk = BitLinear(D_MODEL, KV_DIM)
        self.wv = BitLinear(D_MODEL, KV_DIM)
        self.attn_sub_norm = RMSNorm(D_MODEL)
        self.wo = BitLinear(D_MODEL, D_MODEL)

        self.ffn_norm = RMSNorm(D_MODEL)
        self.w_up = BitLinear(D_MODEL, D_FF)
        self.ffn_sub_norm = RMSNorm(D_FF)
        self.w_down = BitLinear(D_FF, D_MODEL)

    def forward(self, x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        h = self.attn_norm(x)
        q = self.wq(h).view(B, T, N_HEADS, HEAD_DIM).transpose(1, 2)
        k = self.wk(h).view(B, T, N_KV_HEADS, HEAD_DIM).transpose(1, 2)
        v = self.wv(h).view(B, T, N_KV_HEADS, HEAD_DIM).transpose(1, 2)

        q = apply_rope(q, cos, sin)
        k = apply_rope(k, cos, sin)

        # GQA repeat (6 Q heads, 2 KV heads -> repeat 3x)
        rep = N_HEADS // N_KV_HEADS
        k_rep = k.repeat_interleave(rep, dim=1)
        v_rep = v.repeat_interleave(rep, dim=1)

        y = F.scaled_dot_product_attention(q, k_rep, v_rep, is_causal=True)
        y = y.transpose(1, 2).contiguous().view(B, T, C)
        y = self.attn_sub_norm(y)
        x = x + self.wo(y)

        h2 = self.ffn_norm(x)
        ff = F.relu(self.w_up(h2)).square()  # ReLU^2 (Microsoft BitNet 2B4T)
        ff = self.ffn_sub_norm(ff)
        x = x + self.w_down(ff)
        return x


class M92pBitNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.Parameter(torch.empty(VOCAB_SIZE, D_MODEL))
        nn.init.normal_(self.emb, mean=0.0, std=0.02)
        self.layers = nn.ModuleList([BitNetBlock() for _ in range(N_LAYERS)])
        self.final_norm = RMSNorm(D_MODEL)
        cos, sin = precompute_rope(MAX_SEQ_LEN, HEAD_DIM, ROPE_THETA)
        self.register_buffer("rope_cos", cos, persistent=False)
        self.register_buffer("rope_sin", sin, persistent=False)

    def quant_emb_ste(self):
        # Per-row symmetric int8 QAT (exact match to M92p int8 tied emb/lm_head!)
        w = self.emb
        row_scale = (w.abs().amax(dim=-1, keepdim=True) / 127.0).clamp(min=1e-6)
        w_q = (w / row_scale).round().clamp(-127.0, 127.0)
        return w + (w_q * row_scale - w).detach()

    def forward(self, idx: torch.Tensor, targets: torch.Tensor = None):
        w_emb = self.quant_emb_ste()
        x = F.embedding(idx, w_emb)
        for layer in self.layers:
            x = layer(x, self.rope_cos, self.rope_sin)
        x = self.final_norm(x)
        logits = F.linear(x, w_emb)
        loss = None
        if targets is not None:
            loss = F.cross_entropy(logits.view(-1, VOCAB_SIZE), targets.view(-1))
        return logits, loss


# ============================================================
# 3. Packing to atg-radix 5t/B + Exact Binary Export
# ============================================================
def pack_atg_radix_5t(w_q_np: np.ndarray) -> bytes:
    """Pack ternary matrix (out, in) in {-1, 0, +1} into 5 trits/byte (0..242)."""
    out_f, in_f = w_q_np.shape
    n_groups = (in_f + 4) // 5
    pad_cols = n_groups * 5 - in_f
    if pad_cols > 0:
        w_pad = np.pad(w_q_np, ((0, 0), (0, pad_cols)), mode="constant", constant_values=0)
    else:
        w_pad = w_q_np
    # Map {-1, 0, +1} -> {0, 1, 2}
    d = (w_pad.astype(np.int32) + 1).reshape(out_f, n_groups, 5)
    packed = (d[:, :, 0] + 3 * d[:, :, 1] + 9 * d[:, :, 2] + 27 * d[:, :, 3] + 81 * d[:, :, 4]).astype(np.uint8)
    assert packed.min() >= 0 and packed.max() <= 242
    return packed.tobytes()


def export_m92p_binary(model: M92pBitNet, out_path: Path):
    model.eval()
    payload = bytearray()

    with torch.no_grad():
        # 1. Tied int8 embedding + per-row fp32 scales
        w_emb = model.emb.detach().float().cpu()
        row_scale = (w_emb.abs().amax(dim=-1) / 127.0).clamp(min=1e-6)  # (V,)
        emb_int8 = (w_emb / row_scale.unsqueeze(-1)).round().clamp(-127, 127).to(torch.int8).numpy()
        emb_scale = row_scale.numpy().astype(np.float32)
        payload.extend(emb_int8.tobytes())
        payload.extend(emb_scale.tobytes())

        # 2. Layers
        for layer in model.layers:
            for norm in [layer.attn_norm, layer.attn_sub_norm, layer.ffn_norm, layer.ffn_sub_norm]:
                payload.extend(norm.weight.detach().float().cpu().numpy().astype(np.float32).tobytes())
            linears = [layer.wq, layer.wk, layer.wv, layer.wo, layer.w_up, layer.w_down]
            gammas = []
            packed_mats = []
            for lin in linears:
                w_q, gamma = lin.quant_weight()
                gammas.append(float(gamma.detach().float().cpu().item()))
                packed_mats.append(pack_atg_radix_5t(w_q.detach().cpu().numpy()))
            payload.extend(np.array(gammas, dtype=np.float32).tobytes())
            for pm in packed_mats:
                payload.extend(pm)

        # 3. Final norm
        payload.extend(model.final_norm.weight.detach().float().cpu().numpy().astype(np.float32).tobytes())

    crc = zlib.crc32(payload) & 0xFFFFFFFF
    header = struct.pack(
        "<16I",
        MAGIC,
        VERSION,
        VOCAB_SIZE,
        D_MODEL,
        N_LAYERS,
        N_HEADS,
        N_KV_HEADS,
        D_FF,
        MAX_SEQ_LEN,
        struct.unpack("<I", struct.pack("<f", ROPE_THETA))[0],
        struct.unpack("<I", struct.pack("<f", RMS_EPS))[0],
        len(payload),
        crc,
        0, 0, 0,
    )
    assert len(header) == 64
    out_path.write_bytes(header + bytes(payload))
    print(f"[EXPORT] Wrote {out_path}: {len(header) + len(payload):,} bytes ({(len(header)+len(payload))/1024:.2f} KiB), crc32=0x{crc:08x}", flush=True)
    return len(header) + len(payload), crc


# ============================================================
# 4. Pure-NumPy Exact M92p Bit-Reference Verifier
#    (Reads m92p_bitnet_v1.bin from disk and runs exact M92p math!)
# ============================================================
def unpack_atg_radix_5t(buf: bytes, out_f: int, in_f: int) -> np.ndarray:
    n_groups = (in_f + 4) // 5
    raw = np.frombuffer(buf, dtype=np.uint8).reshape(out_f, n_groups).astype(np.int32)
    out = np.zeros((out_f, n_groups * 5), dtype=np.float32)
    rem = raw.copy()
    for k in range(5):
        out[:, k::5] = (rem % 3) - 1
        rem //= 3
    return out[:, :in_f]


def verify_exported_binary(bin_path: Path, tokenizer):
    data = bin_path.read_bytes()
    hdr = struct.unpack("<16I", data[:64])
    assert hdr[0] == MAGIC and hdr[1] == VERSION
    payload_len, crc = hdr[11], hdr[12]
    payload = data[64:]
    assert len(payload) == payload_len
    assert (zlib.crc32(payload) & 0xFFFFFFFF) == crc

    off = 0
    def take(n):
        nonlocal off
        chunk = payload[off:off+n]
        off += n
        return chunk

    emb_i8 = np.frombuffer(take(VOCAB_SIZE * D_MODEL), dtype=np.int8).reshape(VOCAB_SIZE, D_MODEL).astype(np.float32)
    emb_sc = np.frombuffer(take(VOCAB_SIZE * 4), dtype=np.float32).reshape(VOCAB_SIZE, 1)
    emb_f32 = emb_i8 * emb_sc

    g_d = (D_MODEL + 4) // 5
    g_ff = (D_FF + 4) // 5
    layers = []
    for _ in range(N_LAYERS):
        an = np.frombuffer(take(D_MODEL * 4), dtype=np.float32)
        asn = np.frombuffer(take(D_MODEL * 4), dtype=np.float32)
        fn = np.frombuffer(take(D_MODEL * 4), dtype=np.float32)
        fsn = np.frombuffer(take(D_FF * 4), dtype=np.float32)
        gammas = np.frombuffer(take(6 * 4), dtype=np.float32)
        wq = unpack_atg_radix_5t(take(D_MODEL * g_d), D_MODEL, D_MODEL) * gammas[0]
        wk = unpack_atg_radix_5t(take(KV_DIM * g_d), KV_DIM, D_MODEL) * gammas[1]
        wv = unpack_atg_radix_5t(take(KV_DIM * g_d), KV_DIM, D_MODEL) * gammas[2]
        wo = unpack_atg_radix_5t(take(D_MODEL * g_d), D_MODEL, D_MODEL) * gammas[3]
        wup = unpack_atg_radix_5t(take(D_FF * g_d), D_FF, D_MODEL) * gammas[4]
        wdown = unpack_atg_radix_5t(take(D_MODEL * g_ff), D_MODEL, D_FF) * gammas[5]
        layers.append((an, asn, fn, fsn, wq, wk, wv, wo, wup, wdown))
    final_norm = np.frombuffer(take(D_MODEL * 4), dtype=np.float32)
    assert off == len(payload), f"Unused payload bytes: {len(payload) - off}"

    inv_freq = 1.0 / (ROPE_THETA ** (np.arange(0, HEAD_DIM, 2, dtype=np.float32) / HEAD_DIM))

    def rms_norm(x, w):
        return x * (1.0 / np.sqrt(np.mean(x * x, dtype=np.float32) + RMS_EPS)) * w

    def rope_vec(v, n_h, pos):
        v = v.reshape(n_h, HEAD_DIM).copy()
        angles = pos * inv_freq
        c = np.cos(angles).astype(np.float32)
        s = np.sin(angles).astype(np.float32)
        half = HEAD_DIM // 2
        v1, v2 = v[:, :half].copy(), v[:, half:].copy()
        v[:, :half] = v1 * c - v2 * s
        v[:, half:] = v1 * s + v2 * c
        return v

    def generate_greedy(prompt_text: str, max_new: int = 120):
        bos_id = tokenizer.token_to_id("<bos>")
        eos_id = tokenizer.token_to_id("<eos>")
        prompt_ids = [bos_id] + tokenizer.encode(prompt_text).ids
        k_cache = np.zeros((N_LAYERS, MAX_SEQ_LEN, N_KV_HEADS, HEAD_DIM), dtype=np.float32)
        v_cache = np.zeros((N_LAYERS, MAX_SEQ_LEN, N_KV_HEADS, HEAD_DIM), dtype=np.float32)

        def step_token(tok_id: int, pos: int) -> np.ndarray:
            x = emb_f32[tok_id].copy()
            for l, (an, asn, fn, fsn, wq, wk, wv, wo, wup, wdown) in enumerate(layers):
                h = rms_norm(x, an)
                q = rope_vec(wq @ h, N_HEADS, pos)
                k = rope_vec(wk @ h, N_KV_HEADS, pos)
                v = (wv @ h).reshape(N_KV_HEADS, HEAD_DIM)
                k_cache[l, pos] = k
                v_cache[l, pos] = v
                attn_out = np.zeros((N_HEADS, HEAD_DIM), dtype=np.float32)
                scale = 1.0 / math.sqrt(HEAD_DIM)
                for hq in range(N_HEADS):
                    hkv = hq // (N_HEADS // N_KV_HEADS)
                    scores = (k_cache[l, :pos+1, hkv] @ q[hq]) * scale
                    scores -= scores.max()
                    probs = np.exp(scores)
                    probs /= probs.sum()
                    attn_out[hq] = probs @ v_cache[l, :pos+1, hkv]
                y = rms_norm(attn_out.reshape(-1), asn)
                x = x + (wo @ y)
                h2 = rms_norm(x, fn)
                ff = np.maximum(wup @ h2, 0.0)
                ff = ff * ff
                ff = rms_norm(ff, fsn)
                x = x + (wdown @ ff)
            x = rms_norm(x, final_norm)
            return emb_f32 @ x

        logits = None
        for pos, tid in enumerate(prompt_ids):
            logits = step_token(tid, pos)

        first_top5 = [(int(i), round(float(logits[i]), 4)) for i in np.argsort(logits)[-5:][::-1]]
        gen_ids = []
        pos = len(prompt_ids)
        for _ in range(max_new):
            nxt = int(np.argmax(logits))
            gen_ids.append(nxt)
            if nxt == eos_id or pos >= MAX_SEQ_LEN - 1:
                break
            logits = step_token(nxt, pos)
            pos += 1
        return {
            "prompt": prompt_text,
            "prompt_ids": prompt_ids,
            "gen_ids": gen_ids,
            "full_text": tokenizer.decode(prompt_ids[1:] + gen_ids),
            "first_top5": first_top5,
        }

    prompts = [
        "Once upon a time, there was a little girl named Lily.",
        "One day, a small dog found a shiny red ball in the park.",
        "Tom and his mom went to the forest to pick berries.",
        "Once upon a time, a tiny robot lived in a blue house.",
        "In a big green garden, there was a happy frog.",
    ]
    results = []
    print("\n================ EXPORTED M92p BINARY GOLDEN VERIFICATION ================", flush=True)
    for p in prompts:
        res = generate_greedy(p, max_new=120)
        results.append(res)
        print(f"\n[PROMPT] {p}", flush=True)
        print(f"[OUTPUT] {res['full_text']}", flush=True)
        print(f"[TOP5]   {res['first_top5']}", flush=True)
    (OUT_DIR / "golden_eval.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
    return results


# ============================================================
# 5. Main Training Loop
# ============================================================
def main():
    torch.manual_seed(42)
    np.random.seed(42)
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[INIT] Device: {device} ({torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'cpu'})", flush=True)

    tokenizer, train_bin, val_bin = prepare_data_and_tokenizer()
    train_np = np.fromfile(train_bin, dtype=np.uint16)
    val_np = np.fromfile(val_bin, dtype=np.uint16)
    print(f"[DATA] train={len(train_np)/1e6:.2f}M toks, val={len(val_np)/1e6:.2f}M toks", flush=True)
    # Keep entire dataset in GPU VRAM (~950 MB as int16) for zero-overhead batching!
    if device.type == "cuda":
        train_data = torch.from_numpy(train_np.astype(np.int16)).to(device)
        val_data = torch.from_numpy(val_np.astype(np.int16)).to(device)
    else:
        train_data = torch.from_numpy(train_np.astype(np.int16))
        val_data = torch.from_numpy(val_np.astype(np.int16))

    model = M92pBitNet().to(device)
    n_params = sum(p.numel() for p in model.parameters())
    n_tern = sum(m.weight.numel() for m in model.modules() if isinstance(m, BitLinear))
    print(f"[MODEL] Total params={n_params/1e6:.2f}M (ternary={n_tern/1e6:.2f}M, tied_emb={VOCAB_SIZE*D_MODEL/1e6:.2f}M)", flush=True)

    # Compile for blazing speed on 4090/H100
    train_model = torch.compile(model) if device.type == "cuda" else model

    batch_size = int(os.environ.get("BATCH_SIZE", "128"))
    seq_len = MAX_SEQ_LEN
    tokens_per_step = batch_size * seq_len  # 32,768
    total_steps = int(os.environ.get("TOTAL_STEPS", "12000"))  # ~393M tokens (~1 full epoch of TinyStories!)
    warmup_steps = 300
    peak_lr = 2.0e-3
    min_lr = 2.0e-4

    # Weight decay only on 2D matrices (BitLinear), not on 1D norms or embedding
    decay_params = [p for n, p in model.named_parameters() if p.ndim >= 2 and "emb" not in n]
    nodecay_params = [p for n, p in model.named_parameters() if p.ndim < 2 or "emb" in n]
    optimizer = torch.optim.AdamW(
        [{"params": decay_params, "weight_decay": 0.05}, {"params": nodecay_params, "weight_decay": 0.0}],
        lr=peak_lr,
        betas=(0.9, 0.95),
        fused=(device.type == "cuda"),
    )

    arange_seq = torch.arange(seq_len, device=device)
    def get_batch(split_t, bs):
        ix = torch.randint(0, split_t.numel() - seq_len - 1, (bs, 1), device=device)
        idx = ix + arange_seq
        x = split_t[idx].long()
        y = split_t[idx + 1].long()
        return x, y

    @torch.no_grad()
    def eval_val(n_batches=25):
        model.eval()
        losses = []
        for _ in range(n_batches):
            vx, vy = get_batch(val_data, batch_size)
            with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                _, vloss = train_model(vx, vy)
            losses.append(vloss.item())
        model.train()
        return float(np.mean(losses))

    print(f"[TRAIN] Starting {total_steps} steps ({total_steps*tokens_per_step/1e6:.1f}M tokens, bs={batch_size}, seq={seq_len})", flush=True)
    t_start = time.time()
    t_log = time.time()
    running_loss = 0.0
    log_every = 200

    model.train()
    for step in range(1, total_steps + 1):
        # Cosine LR schedule
        if step < warmup_steps:
            lr = peak_lr * step / warmup_steps
        else:
            prog = (step - warmup_steps) / max(1, total_steps - warmup_steps)
            lr = min_lr + 0.5 * (peak_lr - min_lr) * (1.0 + math.cos(math.pi * prog))
        for pg in optimizer.param_groups:
            pg["lr"] = lr

        xb, yb = get_batch(train_data, batch_size)
        optimizer.zero_grad(set_to_none=True)
        with torch.amp.autocast("cuda", dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            _, loss = train_model(xb, yb)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()

        running_loss += loss.item()
        if step % log_every == 0 or step == total_steps:
            dt = time.time() - t_log
            tok_s = (log_every * tokens_per_step) / max(dt, 1e-6)
            avg_loss = running_loss / log_every
            running_loss = 0.0
            t_log = time.time()
            val_str = ""
            if step % 2000 == 0 or step == total_steps:
                vloss = eval_val()
                val_str = f" | val_loss={vloss:.4f} (ppl={math.exp(vloss):.2f})"
            print(
                f"step {step:5d}/{total_steps} | loss={avg_loss:.4f} | lr={lr:.2e} | {tok_s/1e3:.1f}k tok/s | elapsed={time.time()-t_start:.0f}s{val_str}",
                flush=True,
            )

    total_time = time.time() - t_start
    final_val = eval_val(50)
    print(f"[TRAIN] DONE in {total_time:.1f}s! Final val_loss={final_val:.4f} (ppl={math.exp(final_val):.2f})", flush=True)

    # Save PyTorch checkpoint + export M92p binary + run exact golden verification
    torch.save(model.state_dict(), OUT_DIR / "m92p_bitnet_v1.pt")
    bin_path = OUT_DIR / "m92p_bitnet_v1.bin"
    size_bytes, crc = export_m92p_binary(model, bin_path)
    meta = {
        "model": "M92P_BITNET_V1",
        "params_total": n_params,
        "params_ternary": n_tern,
        "binary_bytes": size_bytes,
        "crc32": f"0x{crc:08x}",
        "train_steps": total_steps,
        "train_tokens": total_steps * tokens_per_step,
        "train_seconds": round(total_time, 1),
        "final_val_loss": round(final_val, 4),
        "final_val_ppl": round(math.exp(final_val), 2),
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
    }
    (OUT_DIR / "train_meta.json").write_text(json.dumps(meta, indent=2))
    verify_exported_binary(bin_path, tokenizer)
    print("[ALL DONE] Ready for scp download!", flush=True)


if __name__ == "__main__":
    main()

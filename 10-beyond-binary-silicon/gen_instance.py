#!/usr/bin/env python3
"""Generate and Z3-certify the 32-spin frustrated spin-glass Ising benchmark."""
from __future__ import annotations

import math
import random
from pathlib import Path

import z3

SEED = 20261215
N_SPINS = 32
N_STAGES = 16
BETA_MIN = 0.15
BETA_MAX = 2.00
FIELD_MAX = 12


def build_instance():
    rng = random.Random(SEED)
    edges_dict: dict[tuple[int, int], int] = {}

    def add_edge(u: int, v: int, w: int) -> None:
        if u == v:
            return
        if u > v:
            u, v = v, u
        if (u, v) not in edges_dict:
            edges_dict[(u, v)] = w

    # 4x8 periodic torus (64 edges)
    for r in range(4):
        for c in range(8):
            u = r * 8 + c
            add_edge(u, r * 8 + ((c + 1) % 8), rng.choice([-2, -1, 1, 2]))
            add_edge(u, ((r + 1) % 4) * 8 + c, rng.choice([-2, -1, 1, 2]))

    # 16 long-range frustrated chords (total 80 edges, degrees 4..6)
    for i in range(16):
        add_edge(i, (i + 11) % N_SPINS, rng.choice([-2, -1, 1, 2]))

    edges = sorted((u, v, w) for (u, v), w in edges_dict.items())
    adj: list[list[tuple[int, int]]] = [[] for _ in range(N_SPINS)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    return edges, adj


def certify_ground_state(edges: list[tuple[int, int, int]]) -> tuple[int, int]:
    opt = z3.Optimize()
    b = [z3.Bool(f"s_{i}") for i in range(N_SPINS)]
    opt.add(b[0] == True)  # break Z2 symmetry s -> -s
    H = z3.Sum([z3.If(b[u] == b[v], -w, w) for u, v, w in edges])
    opt.minimize(H)
    if opt.check() != z3.sat:
        raise RuntimeError("Z3 failed to certify ground state")
    m = opt.model()
    e_star = m.eval(H).as_long()
    mask = sum((1 << i) for i in range(N_SPINS) if z3.is_true(m.eval(b[i])))
    return e_star, mask


def emit_header(out_path: Path) -> None:
    edges, adj = build_instance()
    e_star, ground_mask = certify_ground_state(edges)

    max_deg = max(len(a) for a in adj)
    assert max_deg == 6
    for a in adj:
        assert sum(abs(w) for _, w in a) <= FIELD_MAX

    # Precompute exact 8-bit Glauber probability LUT:
    # P(s_i = +1 | field) = 1 / (1 + exp(-2 * beta * field)) mapped to 0..255
    lut: list[list[int]] = []
    for st in range(N_STAGES):
        beta = BETA_MIN + (BETA_MAX - BETA_MIN) * (st / float(N_STAGES - 1))
        row = []
        for f in range(-FIELD_MAX, FIELD_MAX + 1):
            x = max(-20.0, min(20.0, 2.0 * beta * f))
            p = 1.0 / (1.0 + math.exp(-x))
            row.append(int(round(p * 255.0)))
        lut.append(row)

    lines = [
        "#ifndef ISING_INSTANCE_H",
        "#define ISING_INSTANCE_H",
        "#include <stdint.h>",
        "",
        f"#define ISING_N {N_SPINS}",
        f"#define ISING_M {len(edges)}",
        f"#define ISING_MAX_DEG {max_deg}",
        f"#define ISING_STAGES {N_STAGES}",
        f"#define ISING_FIELD_MAX {FIELD_MAX}",
        f"#define ISING_GROUND_ENERGY ({e_star})",
        f"#define ISING_GROUND_MASK 0x{ground_mask:08x}u",
        "",
        f"static const uint8_t ISING_DEG[ISING_N] = {{",
        "    " + ", ".join(str(len(a)) for a in adj),
        "};",
        "",
        f"static const uint8_t ISING_NBR[ISING_N][ISING_MAX_DEG] = {{",
    ]
    for a in adj:
        padded = [nb for nb, _ in a] + [0] * (max_deg - len(a))
        lines.append("    {" + ", ".join(f"{x:2d}" for x in padded) + "},")
    lines.append("};")
    lines.append("")
    lines.append(f"static const int8_t ISING_W[ISING_N][ISING_MAX_DEG] = {{")
    for a in adj:
        padded = [w for _, w in a] + [0] * (max_deg - len(a))
        lines.append("    {" + ", ".join(f"{x:2d}" for x in padded) + "},")
    lines.append("};")
    lines.append("")
    lines.append(f"static const uint8_t ISING_EDGE_U[ISING_M] = {{")
    lines.append("    " + ", ".join(str(u) for u, _, _ in edges))
    lines.append("};")
    lines.append(f"static const uint8_t ISING_EDGE_V[ISING_M] = {{")
    lines.append("    " + ", ".join(str(v) for _, v, _ in edges))
    lines.append("};")
    lines.append(f"static const int8_t ISING_EDGE_W[ISING_M] = {{")
    lines.append("    " + ", ".join(str(w) for _, _, w in edges))
    lines.append("};")
    lines.append("")
    lines.append(
        f"static const uint8_t ISING_PROB_LUT[ISING_STAGES][{2 * FIELD_MAX + 1}] = {{"
    )
    for row in lut:
        lines.append("    {" + ", ".join(f"{x:3d}" for x in row) + "},")
    lines.append("};")
    lines.append("")
    lines.append("#endif")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n")
    print(
        f"Generated {out_path}: N={N_SPINS}, M={len(edges)}, "
        f"Z3-certified E*={e_star}, ground_mask=0x{ground_mask:08x}"
    )


if __name__ == "__main__":
    emit_header(Path(__file__).parent / "fw_c3" / "ising_instance.h")

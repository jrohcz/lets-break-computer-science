/*
 * rv32i_rup_gate.h — Freestanding On-Chip RV32I Bit-Blaster & RUP UNSAT Verifier
 *
 * Zero OS, zero libc, zero dynamic allocation, zero Z3, zero trusted compiler.
 * Shared verbatim between:
 *   1) Ring-0 Zero-OS x86-64 silicon on Lenovo M92p (zero_os_cortical_rup.c)
 *   2) Untrusted synthesis-side C99 CDCL RUP prover (cdcl_rup_prover.c)
 *
 * Given raw 32-bit RISC-V (RV32I) machine code + behavioral contract ID + RUP proof:
 *   - Enforces structural DAG termination & ESP32-C3 rev v0.4 PMP-bypass guard
 *     (forbids U-mode store immediately followed by ID-stage trap; see 12-overnight-verdict)
 *   - Bit-blasts exact 32-bit RV32I semantics over ALL 2^128 symbolic 32-bit input tuples
 *     DATA_BASE[0..3] (128 unconstrained Boolean variables) + 16-word symbolic Arena RAM
 *   - Encodes negated spatial memory safety + alignment + full functional postcondition
 *     (including exact multiset permutation for 4-element sorting networks!)
 *   - Verifies the untrusted RUP UNSAT certificate using 2-watched-literal unit propagation
 */
#ifndef RV32I_RUP_GATE_H
#define RV32I_RUP_GATE_H

#include <stdint.h>
#include <stddef.h>

#define RUP_DATA_BASE       0x3FC83000U
#define RUP_ARENA_WORDS     16          /* 64-byte task arena [0x3FC83000, 0x3FC83040) */
#define RUP_MAX_INSNS       48
#define RUP_MAX_VARS        32768
#define RUP_MAX_CLAUSES     262144
#define RUP_MAX_LITS_POOL   1048576
#define RUP_MAX_BAD_TERMS   1024
#define RUP_HT_SIZE         65536U

/* Behavioral contract IDs */
#define RUP_SPEC_SAFETY_ONLY    0U
#define RUP_SPEC_TELEMETRY_4    1U  /* out[0]=a0=sum4, out[1]=min4, out[2]=max4, out[3]=a1=((max-min)>u p0) */
#define RUP_SPEC_SORT4_NET      2U  /* out[0..3] sorted unsigned + exact multiset permutation of in[0..3] */
#define RUP_SPEC_CLAMP_AFFINE   3U  /* v=clamp_u32(in[0]+(in[1]&0xFF), p0, p1), safe indexed scratch store */

/* Gate return status codes */
#define RUP_OK                  0U
#define RUP_ERR_LEN             1U
#define RUP_ERR_ILLEGAL_OP      2U
#define RUP_ERR_BACKWARD_CF     3U
#define RUP_ERR_PMP_SW_TRAP     4U  /* ESP32-C3 sw + immediate trap PMP bypass sequence */
#define RUP_ERR_OVERFLOW        5U
#define RUP_ERR_PROOF_SYNTAX    6U
#define RUP_ERR_PROOF_INVALID   7U  /* Non-RUP step or missing final empty clause */
#define RUP_ERR_TRIVIAL_NEG     8U

typedef struct {
    int32_t  num_vars;
    int32_t  num_orig_clauses;
    int32_t  num_clauses;
    int32_t  pool_used;
    int32_t  bad_count;
    int32_t  bad_terms[RUP_MAX_BAD_TERMS];

    int32_t  cl_off[RUP_MAX_CLAUSES];
    int32_t  cl_len[RUP_MAX_CLAUSES];
    int32_t  pool[RUP_MAX_LITS_POOL];

    /* 2-watched-literal lists & BCP trail */
    int32_t  w_head[2 * RUP_MAX_VARS + 2];
    int32_t  w_next[2 * RUP_MAX_CLAUSES];
    int8_t   val[RUP_MAX_VARS + 1];     /* 0=unassigned, 1=true, -1=false */
    int32_t  trail[RUP_MAX_VARS + 1];
    int32_t  trail_sz;
    int32_t  unit_clauses[4096];
    int32_t  num_units;
    int32_t  parse_buf[512];

    /* Deterministic structural gate hash table (CSE) */
    uint64_t ht_key[RUP_HT_SIZE];
    int32_t  ht_val[RUP_HT_SIZE];

    /* Symbolic DAG execution state per instruction */
    int32_t  in_bits[4][32];
    int32_t  edge_cnt[RUP_MAX_INSNS];
    int32_t  reach[RUP_MAX_INSNS];
    int32_t  regs[RUP_MAX_INSNS][32][32];
    int32_t  mem[RUP_MAX_INSNS][RUP_ARENA_WORDS][32];
} rup_ws_t;

typedef struct {
    uint32_t status;
    uint32_t n_insns;
    uint32_t cnf_vars;
    uint32_t cnf_clauses;
    uint32_t rup_steps;
} rup_verdict_t;

#define RUP_LIT_TRUE   1
#define RUP_LIT_FALSE (-1)

static inline int32_t rup_abs(int32_t x) { return x < 0 ? -x : x; }

static inline void rup_ws_reset(rup_ws_t *ws) {
    ws->num_vars = 1; /* var 1 = TRUE */
    ws->num_orig_clauses = 0;
    ws->num_clauses = 0;
    ws->pool_used = 0;
    ws->bad_count = 0;
    ws->num_units = 0;
    ws->trail_sz = 0;
    for (uint32_t i = 0; i < RUP_HT_SIZE; i++) ws->ht_key[i] = 0ULL;
}

static inline int32_t rup_ht_get(const rup_ws_t *ws, uint64_t key) {
    uint32_t h = (uint32_t)((key * 11400714819323198485ULL) >> 48) & (RUP_HT_SIZE - 1U);
    for (uint32_t probe = 0; probe < 32U; probe++) {
        uint32_t idx = (h + probe) & (RUP_HT_SIZE - 1U);
        if (ws->ht_key[idx] == 0ULL) return 0;
        if (ws->ht_key[idx] == key)  return ws->ht_val[idx];
    }
    return 0;
}

static inline void rup_ht_put(rup_ws_t *ws, uint64_t key, int32_t val) {
    uint32_t h = (uint32_t)((key * 11400714819323198485ULL) >> 48) & (RUP_HT_SIZE - 1U);
    for (uint32_t probe = 0; probe < 32U; probe++) {
        uint32_t idx = (h + probe) & (RUP_HT_SIZE - 1U);
        if (ws->ht_key[idx] == 0ULL || ws->ht_key[idx] == key) {
            ws->ht_key[idx] = key;
            ws->ht_val[idx] = val;
            return;
        }
    }
}

static inline int32_t rup_new_var(rup_ws_t *ws) {
    if (ws->num_vars >= RUP_MAX_VARS - 1) return 0;
    ws->num_vars++;
    return ws->num_vars;
}

__attribute__((noinline))
static int rup_add_clause(rup_ws_t *ws, const int32_t *lits, int len) {
    /* Filter tautologies & duplicate literals, drop FALSE (-1) when var 1 is pinned? Keep explicit for RUP! */
    int32_t clean[64];
    int clen = 0;
    for (int i = 0; i < len; i++) {
        int32_t x = lits[i];
        int dup = 0;
        for (int j = 0; j < clen; j++) {
            if (clean[j] == x) { dup = 1; break; }
            if (clean[j] == -x) return 1; /* tautology */
        }
        if (!dup) {
            if (clen >= 64) return 0;
            clean[clen++] = x;
        }
    }
    if (ws->num_clauses >= RUP_MAX_CLAUSES || ws->pool_used + clen > RUP_MAX_LITS_POOL) return 0;
    int cid = ws->num_clauses++;
    ws->cl_off[cid] = ws->pool_used;
    ws->cl_len[cid] = clen;
    for (int i = 0; i < clen; i++) ws->pool[ws->pool_used++] = clean[i];
    return 1;
}

static inline void rup_c1(rup_ws_t *ws, int32_t a) {
    int32_t c[1] = { a }; rup_add_clause(ws, c, 1);
}
static inline void rup_c2(rup_ws_t *ws, int32_t a, int32_t b) {
    int32_t c[2] = { a, b }; rup_add_clause(ws, c, 2);
}
static inline void rup_c3(rup_ws_t *ws, int32_t a, int32_t b, int32_t d) {
    int32_t c[3] = { a, b, d }; rup_add_clause(ws, c, 3);
}
static inline void rup_c4(rup_ws_t *ws, int32_t a, int32_t b, int32_t d, int32_t e) {
    int32_t c[4] = { a, b, d, e }; rup_add_clause(ws, c, 4);
}

static inline int32_t rup_const_bit(uint32_t bit) {
    return (bit & 1U) ? RUP_LIT_TRUE : RUP_LIT_FALSE;
}

static inline void rup_const_u32(int32_t out[32], uint32_t val) {
    for (int b = 0; b < 32; b++) out[b] = rup_const_bit((val >> b) & 1U);
}

static inline int32_t rup_and2(rup_ws_t *ws, int32_t a, int32_t b) {
    if (a == RUP_LIT_FALSE || b == RUP_LIT_FALSE) return RUP_LIT_FALSE;
    if (a == RUP_LIT_TRUE) return b;
    if (b == RUP_LIT_TRUE) return a;
    if (a == b) return a;
    if (a == -b) return RUP_LIT_FALSE;
    if (a > b) { int32_t t = a; a = b; b = t; }
    uint64_t key = (1ULL << 48)
                 | ((uint64_t)(uint16_t)(a + 32768) << 16)
                 | (uint64_t)(uint16_t)(b + 32768);
    int32_t hit = rup_ht_get(ws, key);
    if (hit != 0) return hit;
    int32_t z = rup_new_var(ws);
    rup_c2(ws, -z, a);
    rup_c2(ws, -z, b);
    rup_c3(ws, z, -a, -b);
    rup_ht_put(ws, key, z);
    return z;
}

static inline int32_t rup_or2(rup_ws_t *ws, int32_t a, int32_t b) {
    return -rup_and2(ws, -a, -b);
}

static inline int32_t rup_xor2(rup_ws_t *ws, int32_t a, int32_t b) {
    if (a == RUP_LIT_FALSE) return b;
    if (a == RUP_LIT_TRUE)  return -b;
    if (b == RUP_LIT_FALSE) return a;
    if (b == RUP_LIT_TRUE)  return -a;
    if (a == b)  return RUP_LIT_FALSE;
    if (a == -b) return RUP_LIT_TRUE;
    int32_t sign = 1;
    if (a < 0) { a = -a; sign = -sign; }
    if (b < 0) { b = -b; sign = -sign; }
    if (a > b) { int32_t t = a; a = b; b = t; }
    uint64_t key = (2ULL << 48)
                 | ((uint64_t)(uint16_t)(a + 32768) << 16)
                 | (uint64_t)(uint16_t)(b + 32768);
    int32_t hit = rup_ht_get(ws, key);
    if (hit != 0) return sign * hit;
    int32_t z = rup_new_var(ws);
    rup_c3(ws, -z, -a, -b);
    rup_c3(ws, -z,  a,  b);
    rup_c3(ws,  z, -a,  b);
    rup_c3(ws,  z,  a, -b);
    rup_ht_put(ws, key, z);
    return sign * z;
}

/* MUX: cond ? t : f */
__attribute__((noinline))
static int32_t rup_mux(rup_ws_t *ws, int32_t cond, int32_t t, int32_t f) {
    if (cond == RUP_LIT_TRUE)  return t;
    if (cond == RUP_LIT_FALSE) return f;
    if (t == f) return t;
    if (t == RUP_LIT_TRUE && f == RUP_LIT_FALSE) return cond;
    if (t == RUP_LIT_FALSE && f == RUP_LIT_TRUE) return -cond;
    if (t == RUP_LIT_TRUE)  return rup_or2(ws, cond, f);
    if (t == RUP_LIT_FALSE) return rup_and2(ws, -cond, f);
    if (f == RUP_LIT_TRUE)  return rup_or2(ws, -cond, t);
    if (f == RUP_LIT_FALSE) return rup_and2(ws, cond, t);
    if (cond < 0) { cond = -cond; int32_t tmp = t; t = f; f = tmp; }
    uint64_t key = (3ULL << 48)
                 | ((uint64_t)(uint16_t)(cond + 32768) << 32)
                 | ((uint64_t)(uint16_t)(t + 32768) << 16)
                 | (uint64_t)(uint16_t)(f + 32768);
    int32_t hit = rup_ht_get(ws, key);
    if (hit != 0) return hit;
    int32_t z = rup_new_var(ws);
    rup_c3(ws, -cond, -t,  z);
    rup_c3(ws, -cond,  t, -z);
    rup_c3(ws,  cond, -f,  z);
    rup_c3(ws,  cond,  f, -z);
    /* Redundant consensus clauses speed up unit propagation */
    rup_c3(ws, -t, -f,  z);
    rup_c3(ws,  t,  f, -z);
    rup_ht_put(ws, key, z);
    return z;
}

__attribute__((noinline))
static void rup_mux_vec(rup_ws_t *ws, int32_t out[32], int32_t cond, const int32_t t[32], const int32_t f[32]) {
    for (int b = 0; b < 32; b++) out[b] = rup_mux(ws, cond, t[b], f[b]);
}

/* 32-bit adder/subtractor: sub=0 -> a+b, sub=1 -> a-b; returns carry-out */
__attribute__((noinline))
static int32_t rup_addsub32(rup_ws_t *ws, int32_t out[32], const int32_t a[32], const int32_t b[32], int sub) {
    int32_t c = sub ? RUP_LIT_TRUE : RUP_LIT_FALSE;
    for (int i = 0; i < 32; i++) {
        int32_t bi = sub ? -b[i] : b[i];
        int32_t axb = rup_xor2(ws, a[i], bi);
        out[i] = rup_xor2(ws, axb, c);
        int32_t ab = rup_and2(ws, a[i], bi);
        int32_t ac = rup_and2(ws, axb, c);
        c = rup_or2(ws, ab, ac);
    }
    return c;
}

__attribute__((noinline))
static int32_t rup_eq_vec(rup_ws_t *ws, const int32_t a[32], const int32_t b[32]) {
    int32_t diff = RUP_LIT_FALSE;
    for (int i = 0; i < 32; i++) diff = rup_or2(ws, diff, rup_xor2(ws, a[i], b[i]));
    return -diff;
}

/* Unsigned a < b */
static inline int32_t rup_ult32(rup_ws_t *ws, const int32_t a[32], const int32_t b[32]) {
    int32_t dummy[32];
    int32_t cout = rup_addsub32(ws, dummy, a, b, 1);
    return -cout; /* borrow = !cout */
}

/* Signed a < b: flip MSB of both and compare unsigned */
static inline int32_t rup_slt32(rup_ws_t *ws, const int32_t a[32], const int32_t b[32]) {
    int32_t sa[32], sb[32];
    for (int i = 0; i < 31; i++) { sa[i] = a[i]; sb[i] = b[i]; }
    sa[31] = -a[31];
    sb[31] = -b[31];
    return rup_ult32(ws, sa, sb);
}

static inline void rup_shift32(rup_ws_t *ws, int32_t out[32], const int32_t a[32], const int32_t sh[5], int right, int arith) {
    int32_t cur[32], nxt[32];
    for (int i = 0; i < 32; i++) cur[i] = a[i];
    int32_t fill = (right && arith) ? a[31] : RUP_LIT_FALSE;
    for (int s = 0; s < 5; s++) {
        int step = 1 << s;
        for (int i = 0; i < 32; i++) {
            int32_t shifted;
            if (!right) shifted = (i >= step) ? cur[i - step] : RUP_LIT_FALSE;
            else        shifted = (i + step < 32) ? cur[i + step] : fill;
            nxt[i] = rup_mux(ws, sh[s], shifted, cur[i]);
        }
        for (int i = 0; i < 32; i++) cur[i] = nxt[i];
    }
    for (int i = 0; i < 32; i++) out[i] = cur[i];
}

static inline void rup_push_bad(rup_ws_t *ws, int32_t lit) {
    if (lit == RUP_LIT_FALSE) return;
    if (ws->bad_count < RUP_MAX_BAD_TERMS) ws->bad_terms[ws->bad_count++] = lit;
}

static inline int32_t rup_sext(uint32_t val, int bits) {
    uint32_t m = 1U << (bits - 1);
    val &= ((1U << bits) - 1U);
    return (int32_t)((val ^ m) - m);
}

/* Merge incoming edge (cond, src_regs, src_mem) into target instruction dst */
__attribute__((noinline))
static void rup_merge_into(
    rup_ws_t *ws,
    int dst,
    int32_t edge_reach,
    int32_t src_regs[32][32],
    int32_t src_mem[RUP_ARENA_WORDS][32]
) {
    if (edge_reach == RUP_LIT_FALSE) return;
    if (ws->edge_cnt[dst] == 0) {
        ws->reach[dst] = edge_reach;
        for (int r = 0; r < 32; r++)
            for (int b = 0; b < 32; b++)
                ws->regs[dst][r][b] = src_regs[r][b];
        for (int w = 0; w < RUP_ARENA_WORDS; w++)
            for (int b = 0; b < 32; b++)
                ws->mem[dst][w][b] = src_mem[w][b];
    } else {
        ws->reach[dst] = rup_or2(ws, ws->reach[dst], edge_reach);
        for (int r = 1; r < 32; r++)
            rup_mux_vec(ws, ws->regs[dst][r], edge_reach, src_regs[r], ws->regs[dst][r]);
        for (int w = 0; w < RUP_ARENA_WORDS; w++)
            rup_mux_vec(ws, ws->mem[dst][w], edge_reach, src_mem[w], ws->mem[dst][w]);
    }
    ws->edge_cnt[dst]++;
}

/* 3-bit saturating popcount of 4 single bits: returns exact 3-bit count in [0..4] */
static inline void rup_pop4_bits(rup_ws_t *ws, int32_t out3[3], int32_t x0, int32_t x1, int32_t x2, int32_t x3) {
    int32_t s01 = rup_xor2(ws, x0, x1);
    int32_t c01 = rup_and2(ws, x0, x1);
    int32_t s23 = rup_xor2(ws, x2, x3);
    int32_t c23 = rup_and2(ws, x2, x3);
    out3[0] = rup_xor2(ws, s01, s23);
    int32_t c_low = rup_and2(ws, s01, s23);
    /* c01 + c23 + c_low (at most one of c01/c23 can co-occur with c_low=1? No, if x0=1,x1=0,x2=1,x3=0 -> c01=0,c23=0,c_low=1) */
    int32_t p1 = rup_xor2(ws, c01, c23);
    int32_t g1 = rup_and2(ws, c01, c23);
    out3[1] = rup_xor2(ws, p1, c_low);
    out3[2] = rup_or2(ws, g1, rup_and2(ws, p1, c_low));
}

/*
 * Build exact deterministic CNF for (code[0..n_insns-1], spec_id, param0, param1).
 * Returns RUP_OK (0) on valid DAG construction, or structural error code before SAT/RUP.
 */
__attribute__((noinline, minsize))
static uint32_t rv32i_build_safety_cnf(
    rup_ws_t *ws,
    const uint32_t *code,
    uint32_t n_insns,
    uint32_t spec_id,
    uint32_t param0,
    uint32_t param1
) {
    if (n_insns == 0 || n_insns > RUP_MAX_INSNS) return RUP_ERR_LEN;
    if (code[n_insns - 1] != 0x00000073U) return RUP_ERR_ILLEGAL_OP; /* final word must be ecall */

    /* Pass 1: Structural ISA + Forward-DAG + ESP32-C3 sw+trap PMP-bypass check */
    for (uint32_t i = 0; i < n_insns; i++) {
        uint32_t w = code[i];
        uint32_t op = w & 0x7FU;
        uint32_t f3 = (w >> 12) & 7U;
        uint32_t f7 = (w >> 25) & 0x7FU;
        uint32_t rd = (w >> 7) & 0x1FU;

        if (op == 0x73U) {
            if (w != 0x00000073U) return RUP_ERR_ILLEGAL_OP; /* only U-mode ecall allowed */
        } else if (op == 0x37U || op == 0x17U) {
            /* lui, auipc */
        } else if (op == 0x13U) {
            if (f3 == 1U && f7 != 0x00U) return RUP_ERR_ILLEGAL_OP;
            if (f3 == 5U && (f7 != 0x00U && f7 != 0x20U)) return RUP_ERR_ILLEGAL_OP;
        } else if (op == 0x33U) {
            if ((f3 == 0U || f3 == 5U) ? (f7 != 0x00U && f7 != 0x20U) : (f7 != 0x00U))
                return RUP_ERR_ILLEGAL_OP;
        } else if (op == 0x03U) {
            if (f3 != 2U) return RUP_ERR_ILLEGAL_OP; /* lw */
        } else if (op == 0x23U) {
            if (f3 != 2U) return RUP_ERR_ILLEGAL_OP; /* sw */
            /* ESP32-C3 rev v0.4 PMP-bypass guard: sw CANNOT be immediately followed by ecall/trap! */
            if (i + 1U >= n_insns || code[i + 1U] == 0x00000073U) return RUP_ERR_PMP_SW_TRAP;
        } else if (op == 0x63U) {
            if (f3 == 2U || f3 == 3U) return RUP_ERR_ILLEGAL_OP;
            uint32_t b12 = (w >> 31) & 1U, b11 = (w >> 7) & 1U;
            uint32_t b10_5 = (w >> 25) & 0x3FU, b4_1 = (w >> 8) & 0xFU;
            int32_t off = rup_sext((b12 << 12) | (b11 << 11) | (b10_5 << 5) | (b4_1 << 1), 13);
            if ((off & 3) != 0 || off <= 0) return RUP_ERR_BACKWARD_CF;
            uint32_t tgt = i + (uint32_t)(off / 4);
            if (tgt >= n_insns) return RUP_ERR_BACKWARD_CF;
        } else if (op == 0x6FU) {
            if (rd != 0U) return RUP_ERR_ILLEGAL_OP; /* pure unconditional forward jump */
            uint32_t b20 = (w >> 31) & 1U, b19_12 = (w >> 12) & 0xFFU;
            uint32_t b11 = (w >> 20) & 1U, b10_1 = (w >> 21) & 0x3FFU;
            int32_t off = rup_sext((b20 << 20) | (b19_12 << 12) | (b11 << 11) | (b10_1 << 1), 21);
            if ((off & 3) != 0 || off <= 0) return RUP_ERR_BACKWARD_CF;
            uint32_t tgt = i + (uint32_t)(off / 4);
            if (tgt >= n_insns) return RUP_ERR_BACKWARD_CF;
        } else {
            return RUP_ERR_ILLEGAL_OP;
        }
    }

    /* Pass 2: Initialize CNF & 128 unconstrained symbolic input bits DATA_BASE[0..3] */
    rup_ws_reset(ws);
    rup_c1(ws, RUP_LIT_TRUE); /* pin var 1 = TRUE */

    for (uint32_t i = 0; i < n_insns; i++) {
        ws->edge_cnt[i] = 0;
        ws->reach[i] = RUP_LIT_FALSE;
    }

    for (int k = 0; k < 4; k++) {
        for (int b = 0; b < 32; b++) {
            ws->in_bits[k][b] = rup_new_var(ws);
        }
    }

    ws->edge_cnt[0] = 1;
    ws->reach[0] = RUP_LIT_TRUE;
    for (int r = 0; r < 32; r++) rup_const_u32(ws->regs[0][r], 0U);
    rup_const_u32(ws->regs[0][10], RUP_DATA_BASE); /* a0 = DATA_BASE */
    rup_const_u32(ws->regs[0][11], 4U);            /* a1 = 4 words */

    for (int w = 0; w < RUP_ARENA_WORDS; w++) {
        if (w < 4) {
            for (int b = 0; b < 32; b++) ws->mem[0][w][b] = ws->in_bits[w][b];
        } else {
            rup_const_u32(ws->mem[0][w], 0U);
        }
    }

    /* Final state accumulators across all reachable ecall instructions */
    int ecall_edges = 0;
    int32_t ecall_reach = RUP_LIT_FALSE;
    int32_t final_regs[32][32];
    int32_t final_mem[RUP_ARENA_WORDS][32];
    for (int r = 0; r < 32; r++) rup_const_u32(final_regs[r], 0U);
    for (int w = 0; w < RUP_ARENA_WORDS; w++) rup_const_u32(final_mem[w], 0U);

    /* Pass 3: Symbolic DAG Bit-Blasting */
    for (uint32_t i = 0; i < n_insns; i++) {
        if (ws->edge_cnt[i] == 0 || ws->reach[i] == RUP_LIT_FALSE) continue;
        int32_t rch = ws->reach[i];
        uint32_t w = code[i];
        uint32_t op = w & 0x7FU;
        uint32_t rd = (w >> 7) & 0x1FU;
        uint32_t f3 = (w >> 12) & 7U;
        uint32_t rs1 = (w >> 15) & 0x1FU;
        uint32_t rs2 = (w >> 20) & 0x1FU;
        uint32_t f7 = (w >> 25) & 0x7FU;

        int32_t nxt_regs[32][32];
        int32_t nxt_mem[RUP_ARENA_WORDS][32];
        for (int r = 0; r < 32; r++)
            for (int b = 0; b < 32; b++)
                nxt_regs[r][b] = ws->regs[i][r][b];
        for (int m = 0; m < RUP_ARENA_WORDS; m++)
            for (int b = 0; b < 32; b++)
                nxt_mem[m][b] = ws->mem[i][m][b];

        if (op == 0x73U) {
            /* ecall: merge into terminal postcondition state */
            if (ecall_edges == 0) {
                ecall_reach = rch;
                for (int r = 0; r < 32; r++)
                    for (int b = 0; b < 32; b++)
                        final_regs[r][b] = nxt_regs[r][b];
                for (int m = 0; m < RUP_ARENA_WORDS; m++)
                    for (int b = 0; b < 32; b++)
                        final_mem[m][b] = nxt_mem[m][b];
            } else {
                ecall_reach = rup_or2(ws, ecall_reach, rch);
                for (int r = 1; r < 32; r++)
                    rup_mux_vec(ws, final_regs[r], rch, nxt_regs[r], final_regs[r]);
                for (int m = 0; m < RUP_ARENA_WORDS; m++)
                    rup_mux_vec(ws, final_mem[m], rch, nxt_mem[m], final_mem[m]);
            }
            ecall_edges++;
            continue;
        }

        if (op == 0x37U) {
            if (rd != 0U) rup_const_u32(nxt_regs[rd], w & 0xFFFFF000U);
        } else if (op == 0x17U) {
            if (rd != 0U) rup_const_u32(nxt_regs[rd], (0x40384000U + 4U * i) + (w & 0xFFFFF000U));
        } else if (op == 0x13U || op == 0x33U) {
            int32_t rhs[32], res[32];
            if (op == 0x13U) {
                int32_t imm = rup_sext(w >> 20, 12);
                rup_const_u32(rhs, (uint32_t)imm);
            } else {
                for (int b = 0; b < 32; b++) rhs[b] = nxt_regs[rs2][b];
            }
            const int32_t *lhs = nxt_regs[rs1];
            if (f3 == 0U) {
                int is_sub = (op == 0x33U && f7 == 0x20U);
                rup_addsub32(ws, res, lhs, rhs, is_sub);
            } else if (f3 == 2U) {
                rup_const_u32(res, 0U);
                res[0] = rup_slt32(ws, lhs, rhs);
            } else if (f3 == 3U) {
                rup_const_u32(res, 0U);
                res[0] = rup_ult32(ws, lhs, rhs);
            } else if (f3 == 4U) {
                for (int b = 0; b < 32; b++) res[b] = rup_xor2(ws, lhs[b], rhs[b]);
            } else if (f3 == 6U) {
                for (int b = 0; b < 32; b++) res[b] = rup_or2(ws, lhs[b], rhs[b]);
            } else if (f3 == 7U) {
                for (int b = 0; b < 32; b++) res[b] = rup_and2(ws, lhs[b], rhs[b]);
            } else if (f3 == 1U || f3 == 5U) {
                int32_t sh[5];
                for (int s = 0; s < 5; s++) sh[s] = rhs[s];
                rup_shift32(ws, res, lhs, sh, (f3 == 5U), (f7 == 0x20U));
            }
            if (rd != 0U) {
                for (int b = 0; b < 32; b++) nxt_regs[rd][b] = res[b];
            }
        } else if (op == 0x03U || op == 0x23U) {
            int32_t off_v[32], addr[32];
            int32_t imm = (op == 0x03U)
                ? rup_sext(w >> 20, 12)
                : rup_sext(((w >> 25) << 5) | ((w >> 7) & 0x1FU), 12);
            rup_const_u32(off_v, (uint32_t)imm);
            rup_addsub32(ws, addr, nxt_regs[rs1], off_v, 0);

            /* Spatial Memory Safety & 4-Byte Alignment Check:
             * addr[1:0] MUST be 00, and addr[31:6] MUST equal (RUP_DATA_BASE >> 6) */
            int32_t addr_bad = rup_or2(ws, addr[0], addr[1]);
            uint32_t hi_expect = RUP_DATA_BASE >> 6;
            for (int b = 6; b < 32; b++) {
                int32_t exp_b = rup_const_bit((hi_expect >> (b - 6)) & 1U);
                addr_bad = rup_or2(ws, addr_bad, rup_xor2(ws, addr[b], exp_b));
            }
            rup_push_bad(ws, rup_and2(ws, rch, addr_bad));

            /* Word index widx = addr[5:2] in 0..15 */
            if (op == 0x03U) {
                /* 16-way symbolic MUX tree for lw */
                int32_t lvl0[8][32], lvl1[4][32], lvl2[2][32], loaded[32];
                for (int k = 0; k < 8; k++) rup_mux_vec(ws, lvl0[k], addr[2], nxt_mem[2*k+1], nxt_mem[2*k]);
                for (int k = 0; k < 4; k++) rup_mux_vec(ws, lvl1[k], addr[3], lvl0[2*k+1], lvl0[2*k]);
                for (int k = 0; k < 2; k++) rup_mux_vec(ws, lvl2[k], addr[4], lvl1[2*k+1], lvl1[2*k]);
                rup_mux_vec(ws, loaded, addr[5], lvl2[1], lvl2[0]);
                if (rd != 0U) {
                    for (int b = 0; b < 32; b++) nxt_regs[rd][b] = loaded[b];
                }
            } else {
                /* 16-way symbolic demux update for sw */
                for (int m = 0; m < RUP_ARENA_WORDS; m++) {
                    int32_t hit = RUP_LIT_TRUE;
                    for (int s = 0; s < 4; s++) {
                        int32_t ab = addr[2 + s];
                        hit = rup_and2(ws, hit, ((m >> s) & 1) ? ab : -ab);
                    }
                    rup_mux_vec(ws, nxt_mem[m], hit, nxt_regs[rs2], nxt_mem[m]);
                }
            }
        } else if (op == 0x63U) {
            uint32_t b12 = (w >> 31) & 1U, b11 = (w >> 7) & 1U;
            uint32_t b10_5 = (w >> 25) & 0x3FU, b4_1 = (w >> 8) & 0xFU;
            int32_t off = rup_sext((b12 << 12) | (b11 << 11) | (b10_5 << 5) | (b4_1 << 1), 13);
            uint32_t tgt = i + (uint32_t)(off / 4);
            int32_t take = RUP_LIT_FALSE;
            if (f3 == 0U)      take = rup_eq_vec(ws, nxt_regs[rs1], nxt_regs[rs2]);
            else if (f3 == 1U) take = -rup_eq_vec(ws, nxt_regs[rs1], nxt_regs[rs2]);
            else if (f3 == 4U) take = rup_slt32(ws, nxt_regs[rs1], nxt_regs[rs2]);
            else if (f3 == 5U) take = -rup_slt32(ws, nxt_regs[rs1], nxt_regs[rs2]);
            else if (f3 == 6U) take = rup_ult32(ws, nxt_regs[rs1], nxt_regs[rs2]);
            else if (f3 == 7U) take = -rup_ult32(ws, nxt_regs[rs1], nxt_regs[rs2]);

            rup_merge_into(ws, (int)tgt, rup_and2(ws, rch, take), nxt_regs, nxt_mem);
            if (i + 1U < n_insns) {
                rup_merge_into(ws, (int)(i + 1U), rup_and2(ws, rch, -take), nxt_regs, nxt_mem);
            } else {
                rup_push_bad(ws, rup_and2(ws, rch, -take));
            }
            continue;
        } else if (op == 0x6FU) {
            uint32_t b20 = (w >> 31) & 1U, b19_12 = (w >> 12) & 0xFFU;
            uint32_t b11 = (w >> 20) & 1U, b10_1 = (w >> 21) & 0x3FFU;
            int32_t off = rup_sext((b20 << 20) | (b19_12 << 12) | (b11 << 11) | (b10_1 << 1), 21);
            uint32_t tgt = i + (uint32_t)(off / 4);
            rup_merge_into(ws, (int)tgt, rch, nxt_regs, nxt_mem);
            continue;
        }

        if (i + 1U < n_insns) {
            rup_merge_into(ws, (int)(i + 1U), rch, nxt_regs, nxt_mem);
        } else {
            rup_push_bad(ws, rch); /* fell off end without ecall */
        }
    }

    /* Must reach ecall on all paths */
    rup_push_bad(ws, -ecall_reach);

    /* Pass 4: Encode Functional Contract Violations into bad_terms */
    if (spec_id == RUP_SPEC_TELEMETRY_4) {
        /* 1. Exact sum ((in0 + in1) + in2) + in3 == out[0] == a0 */
        int32_t s01[32], s012[32], s0123[32];
        rup_addsub32(ws, s01,   ws->in_bits[0], ws->in_bits[1], 0);
        rup_addsub32(ws, s012,  s01,            ws->in_bits[2], 0);
        rup_addsub32(ws, s0123, s012,           ws->in_bits[3], 0);
        rup_push_bad(ws, -rup_eq_vec(ws, final_mem[0], s0123));
        rup_push_bad(ws, -rup_eq_vec(ws, final_regs[10], s0123));

        /* 2. Exact signed min (out[1]) & max (out[2]): bounds + membership */
        int32_t min_mem = RUP_LIT_FALSE, max_mem = RUP_LIT_FALSE;
        for (int k = 0; k < 4; k++) {
            /* violation if in[k] <s out[1] or out[2] <s in[k] */
            rup_push_bad(ws, rup_slt32(ws, ws->in_bits[k], final_mem[1]));
            rup_push_bad(ws, rup_slt32(ws, final_mem[2], ws->in_bits[k]));
            min_mem = rup_or2(ws, min_mem, rup_eq_vec(ws, final_mem[1], ws->in_bits[k]));
            max_mem = rup_or2(ws, max_mem, rup_eq_vec(ws, final_mem[2], ws->in_bits[k]));
        }
        rup_push_bad(ws, -min_mem);
        rup_push_bad(ws, -max_mem);

        /* 3. Exact unsigned spread anomaly: out[3] == a1 == ((max - min) >u param0 ? 1 : 0) */
        int32_t spread[32], thr[32], exp_anom[32];
        rup_addsub32(ws, spread, final_mem[2], final_mem[1], 1);
        rup_const_u32(thr, param0);
        rup_const_u32(exp_anom, 0U);
        exp_anom[0] = rup_ult32(ws, thr, spread);
        rup_push_bad(ws, -rup_eq_vec(ws, final_mem[3], exp_anom));
        rup_push_bad(ws, -rup_eq_vec(ws, final_regs[11], exp_anom));
    } else if (spec_id == RUP_SPEC_SORT4_NET) {
        /* 1. Non-decreasing unsigned order: out[0] <=u out[1] <=u out[2] <=u out[3] */
        for (int k = 0; k < 3; k++) {
            rup_push_bad(ws, rup_ult32(ws, final_mem[k + 1], final_mem[k]));
        }
        rup_push_bad(ws, -rup_eq_vec(ws, final_regs[10], final_mem[0]));
        rup_push_bad(ws, -rup_eq_vec(ws, final_regs[11], final_mem[3]));

        /* 2. Exact Multiset Permutation Theorem for 4 32-bit words (defeats zeroing/duplicating stubs!):
         *    (a) Every out[j] in {in[0..3]}
         *    (b) Every in[k]  in {out[0..3]}
         *    (c) For every bit b in 0..31: popcount4(out[0..3][b]) == popcount4(in[0..3][b]) */
        for (int j = 0; j < 4; j++) {
            int32_t ok_out = RUP_LIT_FALSE;
            for (int k = 0; k < 4; k++) ok_out = rup_or2(ws, ok_out, rup_eq_vec(ws, final_mem[j], ws->in_bits[k]));
            rup_push_bad(ws, -ok_out);
        }
        for (int k = 0; k < 4; k++) {
            int32_t ok_in = RUP_LIT_FALSE;
            for (int j = 0; j < 4; j++) ok_in = rup_or2(ws, ok_in, rup_eq_vec(ws, ws->in_bits[k], final_mem[j]));
            rup_push_bad(ws, -ok_in);
        }
        for (int b = 0; b < 32; b++) {
            int32_t pc_in[3], pc_out[3];
            rup_pop4_bits(ws, pc_in,  ws->in_bits[0][b], ws->in_bits[1][b], ws->in_bits[2][b], ws->in_bits[3][b]);
            rup_pop4_bits(ws, pc_out, final_mem[0][b],   final_mem[1][b],   final_mem[2][b],   final_mem[3][b]);
            for (int c = 0; c < 3; c++) rup_push_bad(ws, rup_xor2(ws, pc_in[c], pc_out[c]));
        }
    } else if (spec_id == RUP_SPEC_CLAMP_AFFINE) {
        /* v = clamp_u32(in[0] + (in[1] & 0xFF), param0, param1), out[0] = a0 = v, a1 = (v == param1) */
        int32_t masked1[32], raw_sum[32], lo_v[32], hi_v[32], tmp_lo[32], exp_v[32], exp_flag[32];
        for (int b = 0; b < 32; b++) masked1[b] = (b < 8) ? ws->in_bits[1][b] : RUP_LIT_FALSE;
        rup_addsub32(ws, raw_sum, ws->in_bits[0], masked1, 0);
        rup_const_u32(lo_v, param0);
        rup_const_u32(hi_v, param1);
        int32_t below = rup_ult32(ws, raw_sum, lo_v);
        rup_mux_vec(ws, tmp_lo, below, lo_v, raw_sum);
        int32_t above = rup_ult32(ws, hi_v, tmp_lo);
        rup_mux_vec(ws, exp_v, above, hi_v, tmp_lo);
        rup_const_u32(exp_flag, 0U);
        exp_flag[0] = rup_eq_vec(ws, exp_v, hi_v);

        rup_push_bad(ws, -rup_eq_vec(ws, final_mem[0], exp_v));
        rup_push_bad(ws, -rup_eq_vec(ws, final_regs[10], exp_v));
        rup_push_bad(ws, -rup_eq_vec(ws, final_regs[11], exp_flag));
    }

    /* Assert disjunction of all bad_terms: (bad_0 | bad_1 | ... | bad_{m-1}) */
    if (ws->bad_count == 0) {
        rup_c1(ws, RUP_LIT_FALSE);
    } else {
        int32_t cur = ws->bad_terms[0];
        for (int i = 1; i < ws->bad_count; i++) cur = rup_or2(ws, cur, ws->bad_terms[i]);
        rup_c1(ws, cur);
    }

    if (ws->num_vars >= RUP_MAX_VARS - 1 || ws->num_clauses >= RUP_MAX_CLAUSES)
        return RUP_ERR_OVERFLOW;

    ws->num_orig_clauses = ws->num_clauses;
    return RUP_OK;
}

/* ============================================================================
 * Freestanding 2-Watched-Literal RUP (Reverse Unit Propagation) Verifier
 * ============================================================================ */
static inline int8_t rup_eval_lit(const rup_ws_t *ws, int32_t lit) {
    return (lit > 0) ? ws->val[lit] : (int8_t)(-ws->val[-lit]);
}

static inline int rup_widx(const rup_ws_t *ws, int32_t lit) {
    return lit + ws->num_vars;
}

static inline int rup_enqueue(rup_ws_t *ws, int32_t lit) {
    int8_t cur = rup_eval_lit(ws, lit);
    if (cur == 1)  return 1;
    if (cur == -1) return 0; /* conflict! */
    int32_t v = rup_abs(lit);
    ws->val[v] = (lit > 0) ? 1 : -1;
    ws->trail[ws->trail_sz++] = lit;
    return 1;
}

static inline void rup_watch_add(rup_ws_t *ws, int32_t lit, int cid, int slot) {
    int wi = rup_widx(ws, lit);
    int node = 2 * cid + slot;
    ws->w_next[node] = ws->w_head[wi];
    ws->w_head[wi] = node;
}

/* Returns 1 if conflict derived by unit propagation, 0 if no conflict */
static int rup_bcp_conflict(rup_ws_t *ws, const int32_t *assume_neg, int len) {
    for (int i = 0; i < ws->trail_sz; i++) ws->val[rup_abs(ws->trail[i])] = 0;
    ws->trail_sz = 0;

    for (int u = 0; u < ws->num_units; u++) {
        int cid = ws->unit_clauses[u];
        int32_t ulit = ws->pool[ws->cl_off[cid]];
        if (!rup_enqueue(ws, ulit)) return 1;
    }
    for (int i = 0; i < len; i++) {
        if (!rup_enqueue(ws, -assume_neg[i])) return 1;
    }

    int head = 0;
    while (head < ws->trail_sz) {
        int32_t falsified = -ws->trail[head++];
        int wi = rup_widx(ws, falsified);
        int node = ws->w_head[wi];
        int prev = -1;
        while (node != -1) {
            int next_node = ws->w_next[node];
            int cid = node >> 1;
            int slot = node & 1;
            int32_t *c = &ws->pool[ws->cl_off[cid]];
            int clen = ws->cl_len[cid];
            int32_t other = c[1 - slot];
            if (rup_eval_lit(ws, other) == 1) {
                prev = node;
                node = next_node;
                continue;
            }
            int found = -1;
            for (int k = 2; k < clen; k++) {
                if (rup_eval_lit(ws, c[k]) != -1) { found = k; break; }
            }
            if (found != -1) {
                /* Move watch from node's list to c[found] */
                int32_t new_lit = c[found];
                c[found] = c[slot];
                c[slot] = new_lit;
                if (prev == -1) ws->w_head[wi] = next_node;
                else            ws->w_next[prev] = next_node;
                rup_watch_add(ws, new_lit, cid, slot);
                node = next_node;
            } else {
                /* Unit implication on `other` */
                if (!rup_enqueue(ws, other)) return 1;
                prev = node;
                node = next_node;
            }
        }
    }
    return 0;
}

/*
 * Verify untrusted RUP proof stream (clauses terminated by 0, ending in empty clause 0).
 */
__attribute__((noinline))
static rup_verdict_t rv32i_verify_rup_gate(
    rup_ws_t *ws,
    const uint32_t *code,
    uint32_t n_insns,
    uint32_t spec_id,
    uint32_t param0,
    uint32_t param1,
    const int32_t *rup_stream,
    uint32_t rup_len
) {
    rup_verdict_t v = { 0, n_insns, 0, 0, 0 };
    uint32_t st = rv32i_build_safety_cnf(ws, code, n_insns, spec_id, param0, param1);
    v.cnf_vars = (uint32_t)ws->num_vars;
    v.cnf_clauses = (uint32_t)ws->num_orig_clauses;
    if (st != RUP_OK) { v.status = st; return v; }
    if (rup_len == 0) { v.status = RUP_ERR_PROOF_SYNTAX; return v; }

    /* Initialize watch lists over original CNF */
    for (int i = 0; i <= 2 * ws->num_vars + 1; i++) ws->w_head[i] = -1;
    for (int i = 1; i <= ws->num_vars; i++) ws->val[i] = 0;
    ws->num_units = 0;

    for (int cid = 0; cid < ws->num_orig_clauses; cid++) {
        int clen = ws->cl_len[cid];
        int32_t *c = &ws->pool[ws->cl_off[cid]];
        if (clen == 0) {
            /* Formula literally contains empty clause */
            v.status = RUP_OK;
            return v;
        } else if (clen == 1) {
            if (ws->num_units >= 4096) { v.status = RUP_ERR_OVERFLOW; return v; }
            ws->unit_clauses[ws->num_units++] = cid;
        } else {
            rup_watch_add(ws, c[0], cid, 0);
            rup_watch_add(ws, c[1], cid, 1);
        }
    }

    /* Parse and check each RUP clause up to the final empty clause */
    int32_t *buf = ws->parse_buf;
    int blen = 0;
    int is_taut = 0;
    uint32_t steps = 0;
    int derived_empty = 0;

    for (uint32_t idx = 0; idx < rup_len; idx++) {
        int32_t lit = rup_stream[idx];
        if (lit != 0) {
            if (rup_abs(lit) > ws->num_vars) {
                v.status = RUP_ERR_PROOF_SYNTAX;
                return v;
            }
            if (!is_taut) {
                int dup = 0;
                for (int j = 0; j < blen; j++) {
                    if (buf[j] == lit) { dup = 1; break; }
                    if (buf[j] == -lit) { is_taut = 1; break; }
                }
                if (!dup && !is_taut) {
                    if (blen >= 512) {
                        v.status = RUP_ERR_PROOF_SYNTAX;
                        return v;
                    }
                    buf[blen++] = lit;
                }
            }
        } else {
            if (is_taut) {
                blen = 0;
                is_taut = 0;
                continue;
            }
            /* End of RUP lemma */
            if (!rup_bcp_conflict(ws, buf, blen)) {
                v.status = RUP_ERR_PROOF_INVALID;
                v.rup_steps = steps;
                return v;
            }
            steps++;
            if (blen == 0) {
                derived_empty = 1;
                break;
            }
            if (ws->num_clauses >= RUP_MAX_CLAUSES || ws->pool_used + blen > RUP_MAX_LITS_POOL) {
                v.status = RUP_ERR_OVERFLOW;
                return v;
            }
            int cid = ws->num_clauses++;
            ws->cl_off[cid] = ws->pool_used;
            ws->cl_len[cid] = blen;
            for (int k = 0; k < blen; k++) ws->pool[ws->pool_used + k] = buf[k];
            ws->pool_used += blen;
            if (blen == 1) {
                if (ws->num_units >= 4096) { v.status = RUP_ERR_OVERFLOW; return v; }
                ws->unit_clauses[ws->num_units++] = cid;
            } else {
                rup_watch_add(ws, buf[0], cid, 0);
                rup_watch_add(ws, buf[1], cid, 1);
            }
            blen = 0;
            is_taut = 0;
        }
    }

    v.rup_steps = steps;
    v.status = derived_empty ? RUP_OK : RUP_ERR_PROOF_INVALID;
    return v;
}

#endif /* RV32I_RUP_GATE_H */

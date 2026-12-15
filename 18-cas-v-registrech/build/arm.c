/* Clang vectors mirror the explicit AVX1 reduction order in 15C.
   Only the math is used on the host. No hardware ports or ring-0 code. */
#include <stdint.h>
#include <stddef.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <math.h>
#define HOST18 1
typedef float __m128 __attribute__((vector_size(16)));
typedef float __m256 __attribute__((vector_size(32)));
static inline __m256 _mm256_loadu_ps(const float *p){ __m256 r;memcpy(&r,p,32);return r; }
static inline void _mm256_storeu_ps(float *p,__m256 r){ memcpy(p,&r,32); }
static inline __m256 _mm256_set1_ps(float a){ return (__m256){a,a,a,a,a,a,a,a}; }
#define _mm256_setzero_ps() ((__m256){0})
#define _mm256_add_ps(a,b) ((a)+(b))
#define _mm256_sub_ps(a,b) ((a)-(b))
#define _mm256_mul_ps(a,b) ((a)*(b))
#define _mm_add_ps(a,b) ((a)+(b))
#define _mm256_extractf128_ps(a,n) __builtin_shufflevector(a,a,4,5,6,7)
#define _mm256_castps256_ps128(a) __builtin_shufflevector(a,a,0,1,2,3)
#define _mm_movehl_ps(a,b) __builtin_shufflevector(b,a,2,3,6,7)
#define _mm_shuffle_ps(a,b,n) __builtin_shufflevector(a,b,1,0,4,4)
static inline __m128 _mm_add_ss(__m128 a,__m128 b){ a[0]+=b[0];return a; }
#define _mm_cvtss_f32(a) ((a)[0])
static inline float hw_sqrtf(float x){return sqrtf(x);}
static inline uint64_t host_ticks(void) {
    struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
    return 1000000000ULL*t.tv_sec+t.tv_nsec;
}
static void *arena_alloc(uint64_t bytes,uint64_t align) {
    void *p=NULL;if(posix_memalign(&p,align,bytes))abort();return p;
}
#define puts_raw(x) ((void)0)
#define put_hex(x,n) ((void)0)
#define put_dec(n) ((void)0)

static uint32_t crc32_ieee(const uint8_t *data, uint32_t len) {
    uint32_t crc = 0xFFFFFFFFU;
    for (uint32_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int b = 0; b < 8; b++) {
            uint32_t mask = (uint32_t)(-(int32_t)(crc & 1U));
            crc = (crc >> 1) ^ (0xEDB88320U & mask);
        }
    }
    return ~crc;
}

static inline float fast_expf(float x) {
    if (x < -88.0f) return 0.0f;
    if (x > 88.0f) x = 88.0f;
    const float LOG2E = 1.44269504088896341f;
    const float LN2_HI = 0.693145751953125f;
    const float LN2_LO = 1.42860682030941723e-6f;
    float kf = x * LOG2E;
    int k = (kf >= 0.0f) ? (int)(kf + 0.5f) : (int)(kf - 0.5f);
    float r = (x - (float)k * LN2_HI) - (float)k * LN2_LO;
    /* Degree-6 Taylor polynomial on |r| <= 0.347 -> < 1e-7 relative error */
    float p = 1.0f + r * (1.0f + r * (0.5f + r * (0.16666667f +
              r * (0.041666668f + r * (0.0083333338f + r * 0.0013888889f)))));
    union { uint32_t u; float f; } s;
    s.u = (uint32_t)(k + 127) << 23;
    return p * s.f;
}

static double my_exp_d(double x) {
    const double LN2 = 0.693147180559945309417232121458;
    int k = (int)(x / LN2 + (x >= 0.0 ? 0.5 : -0.5));
    double r = x - (double)k * LN2;
    double term = 1.0, sum = 1.0;
    for (int i = 1; i <= 14; i++) {
        term *= r / (double)i;
        sum += term;
    }
    union { uint64_t u; double d; } sc;
    sc.u = (uint64_t)(k + 1023) << 52;
    return sum * sc.d;
}

static double my_ln_d(double x) {
    /* Range reduce x = m * 2^e, m in [0.707, 1.414], atanh series */
    union { double d; uint64_t u; } v;
    v.d = x;
    int e = (int)((v.u >> 52) & 0x7FFULL) - 1023;
    v.u = (v.u & 0x000FFFFFFFFFFFFFULL) | (1023ULL << 52);
    double m = v.d;
    if (m > 1.4142135623730951) { m *= 0.5; e += 1; }
    double t = (m - 1.0) / (m + 1.0);
    double t2 = t * t, p = t, sum = 0.0;
    for (int i = 1; i <= 19; i += 2) {
        sum += p / (double)i;
        p *= t2;
    }
    return 2.0 * sum + (double)e * 0.693147180559945309417232121458;
}

static void my_sincos_d(double x, double *out_s, double *out_c) {
    const double TWO_PI = 6.283185307179586476925286766559;
    const double PI     = 3.141592653589793238462643383279;
    int64_t q = (int64_t)(x / TWO_PI + (x >= 0.0 ? 0.5 : -0.5));
    x -= (double)q * TWO_PI;
    if (x > PI) x -= TWO_PI;
    if (x < -PI) x += TWO_PI;
    double x2 = x * x;
    double s = x, st = x;
    double c = 1.0, ct = 1.0;
    for (int i = 1; i <= 11; i++) {
        st *= -x2 / (double)((2 * i) * (2 * i + 1));
        s += st;
        ct *= -x2 / (double)((2 * i - 1) * (2 * i));
        c += ct;
    }
    *out_s = s;
    *out_c = c;
}

#define MBN_MAGIC       0x314E424DU
#define LLM_VOCAB       2048
#define LLM_D           384
#define LLM_NL          6
#define LLM_NH          6
#define LLM_NKV         2
#define LLM_HD          64
#define LLM_KVDIM       128
#define LLM_DFF         1024
#define LLM_MAX_SEQ     256
#define LLM_MAX_RAW     (4U * 1024U * 1024U)

typedef struct {
    const float *attn_norm;
    const float *attn_sub_norm;
    const float *ffn_norm;
    const float *ffn_sub_norm;
    float gamma_q, gamma_k, gamma_v, gamma_o, gamma_up, gamma_dn;
    uint8_t *wq;   /* [ng4(384)=20, 384, 4] */
    uint8_t *wk;   /* [20, 128, 4] */
    uint8_t *wv;   /* [20, 128, 4] */
    uint8_t *wo;   /* [20, 384, 4] */
    uint8_t *wup;  /* [20, 1024, 4] */
    uint8_t *wdn;  /* [ng4(1024)=52, 384, 4] */
} llm_layer_t;

static uint8_t      *g_raw_buf = NULL;
static uint32_t      g_raw_bytes = 0;
static int           g_model_ready = 0;
static uint32_t      g_model_crc = 0;

static const int8_t *g_emb_i8 = NULL;
static const float  *g_emb_sc = NULL;
static const float  *g_final_norm = NULL;
static llm_layer_t   g_layers[LLM_NL];
static float         g_rms_eps = 1e-5f;

static float        *g_rope_cos = NULL; /* [256 * 32] */
static float        *g_rope_sin = NULL; /* [256 * 32] */
static float        *g_k_cache  = NULL; /* [6 * 256 * 128] */
static float        *g_v_cache  = NULL; /* [6 * 256 * 128] */

static float        *g_x, *g_h, *g_q, *g_att, *g_o, *g_ff;
static uint32_t      g_pos = 0;

/* Build 5-trit LUT for Python packing d = t + 1 (0 -> -a, 1 -> 0, 2 -> +a) */
__attribute__((noinline))
static void build_trit5_lut_m101(float T[256], float a0, float a1, float a2, float a3, float a4) {
    T[0] = -a0; T[1] = 0.0f; T[2] = a0;
    for (int i = 2; i >= 0; i--)  { float v = T[i]; T[i + 6]   = v + a1; T[i + 3]  = v; T[i] = v - a1; }
    for (int i = 8; i >= 0; i--)  { float v = T[i]; T[i + 18]  = v + a2; T[i + 9]  = v; T[i] = v - a2; }
    for (int i = 26; i >= 0; i--) { float v = T[i]; T[i + 54]  = v + a3; T[i + 27] = v; T[i] = v - a3; }
    for (int i = 80; i >= 0; i--) { float v = T[i]; T[i + 162] = v + a4; T[i + 81] = v; T[i] = v - a4; }
}

__attribute__((noinline))
static void gemv_atg_5trit_scaled(const uint8_t *W_atg, const float *x, float *y, int M, int K, float gamma) {
    for (int r = 0; r < M; r++) y[r] = 0.0f;
    int ng4 = (K + 19) / 20;
    float T0[256] __attribute__((aligned(64)));
    float T1[256] __attribute__((aligned(64)));
    float T2[256] __attribute__((aligned(64)));
    float T3[256] __attribute__((aligned(64)));

    for (int g4 = 0; g4 < ng4; g4++) {
        int base = g4 * 20;
        float xv[20];
        for (int j = 0; j < 20; j++) xv[j] = (base + j < K) ? (x[base + j] * gamma) : 0.0f;
        build_trit5_lut_m101(T0, xv[0],  xv[1],  xv[2],  xv[3],  xv[4]);
        build_trit5_lut_m101(T1, xv[5],  xv[6],  xv[7],  xv[8],  xv[9]);
        build_trit5_lut_m101(T2, xv[10], xv[11], xv[12], xv[13], xv[14]);
        build_trit5_lut_m101(T3, xv[15], xv[16], xv[17], xv[18], xv[19]);

        const uint32_t *wp = (const uint32_t *)(W_atg + (size_t)g4 * (size_t)M * 4ULL);
        for (int r = 0; r < M; r += 4) {
            uint32_t w0 = wp[r + 0], w1 = wp[r + 1], w2 = wp[r + 2], w3 = wp[r + 3];
            y[r + 0] += (T0[w0 & 0xFFU] + T1[(w0 >> 8) & 0xFFU]) + (T2[(w0 >> 16) & 0xFFU] + T3[w0 >> 24]);
            y[r + 1] += (T0[w1 & 0xFFU] + T1[(w1 >> 8) & 0xFFU]) + (T2[(w1 >> 16) & 0xFFU] + T3[w1 >> 24]);
            y[r + 2] += (T0[w2 & 0xFFU] + T1[(w2 >> 8) & 0xFFU]) + (T2[(w2 >> 16) & 0xFFU] + T3[w2 >> 24]);
            y[r + 3] += (T0[w3 & 0xFFU] + T1[(w3 >> 8) & 0xFFU]) + (T2[(w3 >> 16) & 0xFFU] + T3[w3 >> 24]);
        }
    }
}

/* Repack row-major [M, ceil(K/5)] -> L3-optimal group-major [ceil(K/20), M, 4] */
static void repack_atg_matrix(uint8_t *dst, const uint8_t *src, int M, int K) {
    int ng = (K + 4) / 5;
    int ng4 = (K + 19) / 20;
    for (int g4 = 0; g4 < ng4; g4++) {
        uint8_t *dp = dst + (size_t)g4 * (size_t)M * 4ULL;
        for (int r = 0; r < M; r++) {
            const uint8_t *sp = src + (size_t)r * (size_t)ng;
            for (int q = 0; q < 4; q++) {
                int g = g4 * 4 + q;
                /* 121 = 1 + 3 + 9 + 27 + 81 => all-zero trits (t=0, d=1) */
                dp[r * 4 + q] = (g < ng) ? sp[g] : 121U;
            }
        }
    }
}

static void rmsnorm_w(float *out, const float *x, const float *w, int d) {
    __m256 acc = _mm256_setzero_ps();
    for (int i = 0; i < d; i += 8) {
        __m256 vx = _mm256_loadu_ps(x + i);
        acc = _mm256_add_ps(acc, _mm256_mul_ps(vx, vx));
    }
    __m128 hi = _mm256_extractf128_ps(acc, 1);
    __m128 lo = _mm256_castps256_ps128(acc);
    __m128 s = _mm_add_ps(lo, hi);
    s = _mm_add_ps(s, _mm_movehl_ps(s, s));
    s = _mm_add_ss(s, _mm_shuffle_ps(s, s, 1));
    float ss = _mm_cvtss_f32(s);
    float inv = 1.0f / hw_sqrtf(ss / (float)d + g_rms_eps);
    __m256 vinv = _mm256_set1_ps(inv);
    for (int i = 0; i < d; i += 8) {
        __m256 vx = _mm256_loadu_ps(x + i);
        __m256 vw = _mm256_loadu_ps(w + i);
        _mm256_storeu_ps(out + i, _mm256_mul_ps(_mm256_mul_ps(vx, vinv), vw));
    }
}

static void apply_rope_vec(float *vec, int n_heads, uint32_t pos) {
    const float *c = g_rope_cos + (size_t)pos * (LLM_HD / 2);
    const float *s = g_rope_sin + (size_t)pos * (LLM_HD / 2);
    for (int h = 0; h < n_heads; h++) {
        float *v1 = vec + h * LLM_HD;
        float *v2 = v1 + (LLM_HD / 2);
        for (int i = 0; i < LLM_HD / 2; i += 8) {
            __m256 a = _mm256_loadu_ps(v1 + i);
            __m256 b = _mm256_loadu_ps(v2 + i);
            __m256 vc = _mm256_loadu_ps(c + i);
            __m256 vs = _mm256_loadu_ps(s + i);
            __m256 r1 = _mm256_sub_ps(_mm256_mul_ps(a, vc), _mm256_mul_ps(b, vs));
            __m256 r2 = _mm256_add_ps(_mm256_mul_ps(a, vs), _mm256_mul_ps(b, vc));
            _mm256_storeu_ps(v1 + i, r1);
            _mm256_storeu_ps(v2 + i, r2);
        }
    }
}

/* AVX1 int8 x fp32 dot product for tied lm_head (384 dims = 48x8) */
static inline float dot_i8_f32_384(const int8_t *w, const float *x) {
    __m256 acc0 = _mm256_setzero_ps();
    __m256 acc1 = _mm256_setzero_ps();
    for (int i = 0; i < LLM_D; i += 16) {

        __m256 wf0,wf1;
        for(int j=0;j<8;j++){wf0[j]=(float)w[i+j];wf1[j]=(float)w[i+8+j];}
        acc0=acc0+wf0*_mm256_loadu_ps(x+i);
        acc1=acc1+wf1*_mm256_loadu_ps(x+i+8);
    }
    __m256 acc = _mm256_add_ps(acc0, acc1);
    __m128 hi = _mm256_extractf128_ps(acc, 1);
    __m128 lo = _mm256_castps256_ps128(acc);
    __m128 s = _mm_add_ps(lo, hi);
    s = _mm_add_ps(s, _mm_movehl_ps(s, s));
    s = _mm_add_ss(s, _mm_shuffle_ps(s, s, 1));
    return _mm_cvtss_f32(s);
}

static void init_llm_buffers(void) {
    g_raw_buf  = (uint8_t *)arena_alloc(LLM_MAX_RAW, 4096);
    g_rope_cos = (float *)arena_alloc((uint64_t)LLM_MAX_SEQ * (LLM_HD / 2) * 4ULL, 64);
    g_rope_sin = (float *)arena_alloc((uint64_t)LLM_MAX_SEQ * (LLM_HD / 2) * 4ULL, 64);
    g_k_cache  = (float *)arena_alloc((uint64_t)LLM_NL * LLM_MAX_SEQ * LLM_KVDIM * 4ULL, 64);
    g_v_cache  = (float *)arena_alloc((uint64_t)LLM_NL * LLM_MAX_SEQ * LLM_KVDIM * 4ULL, 64);
    g_x        = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_h        = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_q        = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_att      = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_o        = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_ff       = (float *)arena_alloc(LLM_DFF * 4ULL, 64);

    int ng4_d  = (LLM_D + 19) / 20;
    int ng4_ff = (LLM_DFF + 19) / 20;
    for (int l = 0; l < LLM_NL; l++) {
        g_layers[l].wq  = (uint8_t *)arena_alloc((uint64_t)ng4_d  * LLM_D     * 4ULL, 64);
        g_layers[l].wk  = (uint8_t *)arena_alloc((uint64_t)ng4_d  * LLM_KVDIM * 4ULL, 64);
        g_layers[l].wv  = (uint8_t *)arena_alloc((uint64_t)ng4_d  * LLM_KVDIM * 4ULL, 64);
        g_layers[l].wo  = (uint8_t *)arena_alloc((uint64_t)ng4_d  * LLM_D     * 4ULL, 64);
        g_layers[l].wup = (uint8_t *)arena_alloc((uint64_t)ng4_d  * LLM_DFF   * 4ULL, 64);
        g_layers[l].wdn = (uint8_t *)arena_alloc((uint64_t)ng4_ff * LLM_D     * 4ULL, 64);
    }
    puts_raw("[LLM] Arena ready (awaiting M92P_BITNET_V1 weights via UDP OP=10/11)\n");
}

static uint32_t commit_loaded_model(uint32_t total_len) {
    if (total_len < 64 || total_len > LLM_MAX_RAW) return 0xE001U;
    const uint32_t *hdr = (const uint32_t *)g_raw_buf;
    if (hdr[0] != MBN_MAGIC || hdr[1] != 1U) return 0xE002U;
    if (hdr[2] != LLM_VOCAB || hdr[3] != LLM_D || hdr[4] != LLM_NL ||
        hdr[5] != LLM_NH || hdr[6] != LLM_NKV || hdr[7] != LLM_DFF ||
        hdr[8] != LLM_MAX_SEQ) return 0xE003U;

    uint32_t payload_len = hdr[11];
    uint32_t expected_crc = hdr[12];
    if (64U + payload_len != total_len) return 0xE004U;

    uint32_t actual_crc = crc32_ieee(g_raw_buf + 64, payload_len);
    if (actual_crc != expected_crc) return 0xE005U;

    union { uint32_t u; float f; } rt, re;
    rt.u = hdr[9];
    re.u = hdr[10];
    double rope_theta = (double)rt.f;
    g_rms_eps = re.f;

    /* Precompute exact RoPE cos/sin table */
    double ln_theta = my_ln_d(rope_theta);
    double inv_freq[LLM_HD / 2];
    for (int i = 0; i < LLM_HD / 2; i++) {
        inv_freq[i] = my_exp_d(-ln_theta * (double)(2 * i) / (double)LLM_HD);
    }
    for (int pos = 0; pos < LLM_MAX_SEQ; pos++) {
        for (int i = 0; i < LLM_HD / 2; i++) {
            double s, c;
            my_sincos_d((double)pos * inv_freq[i], &s, &c);
            g_rope_sin[pos * (LLM_HD / 2) + i] = (float)s;
            g_rope_cos[pos * (LLM_HD / 2) + i] = (float)c;
        }
    }

    const uint8_t *p = g_raw_buf + 64;
    g_emb_i8 = (const int8_t *)p; p += (size_t)LLM_VOCAB * LLM_D;
    g_emb_sc = (const float *)p;  p += (size_t)LLM_VOCAB * 4U;

    int ng_d  = (LLM_D + 4) / 5;
    int ng_ff = (LLM_DFF + 4) / 5;
    for (int l = 0; l < LLM_NL; l++) {
        g_layers[l].attn_norm     = (const float *)p; p += LLM_D * 4U;
        g_layers[l].attn_sub_norm = (const float *)p; p += LLM_D * 4U;
        g_layers[l].ffn_norm      = (const float *)p; p += LLM_D * 4U;
        g_layers[l].ffn_sub_norm  = (const float *)p; p += LLM_DFF * 4U;
        const float *gammas = (const float *)p; p += 6U * 4U;
        g_layers[l].gamma_q  = gammas[0];
        g_layers[l].gamma_k  = gammas[1];
        g_layers[l].gamma_v  = gammas[2];
        g_layers[l].gamma_o  = gammas[3];
        g_layers[l].gamma_up = gammas[4];
        g_layers[l].gamma_dn = gammas[5];

        repack_atg_matrix(g_layers[l].wq,  p, LLM_D,     LLM_D);   p += (size_t)LLM_D * ng_d;
        repack_atg_matrix(g_layers[l].wk,  p, LLM_KVDIM, LLM_D);   p += (size_t)LLM_KVDIM * ng_d;
        repack_atg_matrix(g_layers[l].wv,  p, LLM_KVDIM, LLM_D);   p += (size_t)LLM_KVDIM * ng_d;
        repack_atg_matrix(g_layers[l].wo,  p, LLM_D,     LLM_D);   p += (size_t)LLM_D * ng_d;
        repack_atg_matrix(g_layers[l].wup, p, LLM_DFF,   LLM_D);   p += (size_t)LLM_DFF * ng_d;
        repack_atg_matrix(g_layers[l].wdn, p, LLM_D,     LLM_DFF); p += (size_t)LLM_D * ng_ff;
    }
    g_final_norm = (const float *)p; p += LLM_D * 4U;

    if ((uint32_t)(p - (g_raw_buf + 64)) != payload_len) return 0xE006U;

    g_raw_bytes = total_len;
    g_model_crc = actual_crc;
    g_model_ready = 1;
    g_pos = 0;

    puts_raw("[LLM] LOADED M92P_BITNET_V1 bytes="); put_dec(total_len);
    puts_raw(" crc32=0x"); put_hex(actual_crc, 8);
    puts_raw(" (L3-resident!)\n");
    return 0;
}

__attribute__((noinline))
static uint32_t llm_forward_step(uint32_t tok_id, int compute_logits) {
    if (!g_model_ready || tok_id >= LLM_VOCAB) return 0xFFFFFFFFU;
    uint32_t pos = g_pos;
    if (pos >= LLM_MAX_SEQ) pos = LLM_MAX_SEQ - 1U;

    /* 1. Embedding lookup (per-row int8 dequant) */
    const int8_t *erow = g_emb_i8 + (size_t)tok_id * LLM_D;
    float esc = g_emb_sc[tok_id];
    for (int i = 0; i < LLM_D; i++) g_x[i] = (float)erow[i] * esc;

    /* 2. 6 BitNet b1.58 Transformer layers */
    for (int l = 0; l < LLM_NL; l++) {
        const llm_layer_t *L = &g_layers[l];
        rmsnorm_w(g_h, g_x, L->attn_norm, LLM_D);

        float *kc = g_k_cache + ((size_t)l * LLM_MAX_SEQ + pos) * LLM_KVDIM;
        float *vc = g_v_cache + ((size_t)l * LLM_MAX_SEQ + pos) * LLM_KVDIM;

        gemv_atg_5trit_scaled(L->wq, g_h, g_q, LLM_D,     LLM_D, L->gamma_q);
        gemv_atg_5trit_scaled(L->wk, g_h, kc,  LLM_KVDIM, LLM_D, L->gamma_k);
        gemv_atg_5trit_scaled(L->wv, g_h, vc,  LLM_KVDIM, LLM_D, L->gamma_v);

        apply_rope_vec(g_q, LLM_NH,  pos);
        apply_rope_vec(kc,  LLM_NKV, pos);

        /* GQA Attention (6 Q heads, 2 KV heads -> 3:1) */
        const float scale = 0.125f; /* 1 / sqrt(64) */
        float scores[LLM_MAX_SEQ];
        for (int hq = 0; hq < LLM_NH; hq++) {
            int hkv = hq / (LLM_NH / LLM_NKV);
            const float *qh = g_q + hq * LLM_HD;
            float maxs = -1e30f;
            for (uint32_t t = 0; t <= pos; t++) {
                const float *kh = g_k_cache + ((size_t)l * LLM_MAX_SEQ + t) * LLM_KVDIM + hkv * LLM_HD;
                __m256 dotv = _mm256_setzero_ps();
                for (int i = 0; i < LLM_HD; i += 8) {
                    dotv = _mm256_add_ps(dotv, _mm256_mul_ps(_mm256_loadu_ps(qh + i), _mm256_loadu_ps(kh + i)));
                }
                __m128 hi = _mm256_extractf128_ps(dotv, 1);
                __m128 lo = _mm256_castps256_ps128(dotv);
                __m128 s = _mm_add_ps(lo, hi);
                s = _mm_add_ps(s, _mm_movehl_ps(s, s));
                s = _mm_add_ss(s, _mm_shuffle_ps(s, s, 1));
                float sc = _mm_cvtss_f32(s) * scale;
                scores[t] = sc;
                if (sc > maxs) maxs = sc;
            }
            float wsum = 0.0f;
            for (uint32_t t = 0; t <= pos; t++) {
                float p = fast_expf(scores[t] - maxs);
                scores[t] = p;
                wsum += p;
            }
            float invw = 1.0f / wsum;
            float *oh = g_att + hq * LLM_HD;
            for (int i = 0; i < LLM_HD; i++) oh[i] = 0.0f;
            for (uint32_t t = 0; t <= pos; t++) {
                __m256 vw = _mm256_set1_ps(scores[t] * invw);
                const float *vh = g_v_cache + ((size_t)l * LLM_MAX_SEQ + t) * LLM_KVDIM + hkv * LLM_HD;
                for (int i = 0; i < LLM_HD; i += 8) {
                    __m256 cur = _mm256_loadu_ps(oh + i);
                    __m256 vv  = _mm256_loadu_ps(vh + i);
                    _mm256_storeu_ps(oh + i, _mm256_add_ps(cur, _mm256_mul_ps(vw, vv)));
                }
            }
        }

        rmsnorm_w(g_h, g_att, L->attn_sub_norm, LLM_D);
        gemv_atg_5trit_scaled(L->wo, g_h, g_o, LLM_D, LLM_D, L->gamma_o);
        for (int i = 0; i < LLM_D; i++) g_x[i] += g_o[i];

        rmsnorm_w(g_h, g_x, L->ffn_norm, LLM_D);
        gemv_atg_5trit_scaled(L->wup, g_h, g_ff, LLM_DFF, LLM_D, L->gamma_up);
        for (int i = 0; i < LLM_DFF; i++) {
            float v = (g_ff[i] > 0.0f) ? g_ff[i] : 0.0f;
            g_ff[i] = v * v;
        }
        rmsnorm_w(g_ff, g_ff, L->ffn_sub_norm, LLM_DFF);
        gemv_atg_5trit_scaled(L->wdn, g_ff, g_o, LLM_D, LLM_DFF, L->gamma_dn);
        for (int i = 0; i < LLM_D; i++) g_x[i] += g_o[i];
    }

    if (g_pos + 1U < LLM_MAX_SEQ) g_pos++;
    if (!compute_logits) return 0;

    /* 3. Final RMSNorm + tied int8 lm_head argmax */
    rmsnorm_w(g_h, g_x, g_final_norm, LLM_D);
    int best_id = 0;
    float best_val = -1e30f;
    for (int v = 0; v < LLM_VOCAB; v++) {
        float logit = dot_i8_f32_384(g_emb_i8 + (size_t)v * LLM_D, g_h) * g_emb_sc[v];
        if (logit > best_val) {
            best_val = logit;
            best_id = v;
        }
    }
    return (uint32_t)best_id;
}

static void attend18(int l,uint32_t pos, const float *q18, float *att18){
        /* GQA Attention (6 Q heads, 2 KV heads -> 3:1) */
        const float scale = 0.125f; /* 1 / sqrt(64) */
        float scores[LLM_MAX_SEQ];
        for (int hq = 0; hq < LLM_NH; hq++) {
            int hkv = hq / (LLM_NH / LLM_NKV);
            const float *qh = q18 + hq * LLM_HD;
            float maxs = -1e30f;
            for (uint32_t t = 0; t <= pos; t++) {
                const float *kh = g_k_cache + ((size_t)l * LLM_MAX_SEQ + t) * LLM_KVDIM + hkv * LLM_HD;
                __m256 dotv = _mm256_setzero_ps();
                for (int i = 0; i < LLM_HD; i += 8) {
                    dotv = _mm256_add_ps(dotv, _mm256_mul_ps(_mm256_loadu_ps(qh + i), _mm256_loadu_ps(kh + i)));
                }
                __m128 hi = _mm256_extractf128_ps(dotv, 1);
                __m128 lo = _mm256_castps256_ps128(dotv);
                __m128 s = _mm_add_ps(lo, hi);
                s = _mm_add_ps(s, _mm_movehl_ps(s, s));
                s = _mm_add_ss(s, _mm_shuffle_ps(s, s, 1));
                float sc = _mm_cvtss_f32(s) * scale;
                scores[t] = sc;
                if (sc > maxs) maxs = sc;
            }
            float wsum = 0.0f;
            for (uint32_t t = 0; t <= pos; t++) {
                float p = fast_expf(scores[t] - maxs);
                scores[t] = p;
                wsum += p;
            }
            float invw = 1.0f / wsum;
            float *oh = att18 + hq * LLM_HD;
            for (int i = 0; i < LLM_HD; i++) oh[i] = 0.0f;
            for (uint32_t t = 0; t <= pos; t++) {
                __m256 vw = _mm256_set1_ps(scores[t] * invw);
                const float *vh = g_v_cache + ((size_t)l * LLM_MAX_SEQ + t) * LLM_KVDIM + hkv * LLM_HD;
                for (int i = 0; i < LLM_HD; i += 8) {
                    __m256 cur = _mm256_loadu_ps(oh + i);
                    __m256 vv  = _mm256_loadu_ps(vh + i);
                    _mm256_storeu_ps(oh + i, _mm256_add_ps(cur, _mm256_mul_ps(vw, vv)));
                }
            }
        }

}
/* Instantiated twice, for 4 and 8 time coordinates. 
   A lookup returns one vector. Each lane keeps the scalar summation order. */
typedef float lanes4 __attribute__((vector_size(4 * sizeof(float))));
static inline void lookup4(lanes4 *t, lanes4 a, lanes4 b, lanes4 c, lanes4 d, lanes4 e) {
    t[0]=-a; t[1]=(lanes4){0}; t[2]=a;
#define EXTEND(N,X) for(int i=0;i<N;i++){lanes4 u=t[i]; t[i+2*N]=u+(X);t[i+N]=u;t[i]=u-(X);}
    EXTEND(3,b)
    EXTEND(9,c)
    EXTEND(27,d)
    EXTEND(81,e)
#undef EXTEND
}

__attribute__((noinline))
static void project4(const uint8_t *weights, float *input, int stride, float *output,
                    int outstride, int M, int K, float gamma, int count) {
    lanes4 tab[4][256] __attribute__((aligned(64)));
    lanes4 sums[LLM_DFF] __attribute__((aligned(64)));
    for(int r=0;r<M;r++) sums[r]=(lanes4){0};
    for(int k=0;k<K;k+=20) {
        lanes4 a[20];
        for(int j=0;j<20;j++) {
            lanes4 v={0};
            if (k+j<K) {
                for(int s=0;s<4;s++) v[s]=input[stride*(s<count?s:0)+k+j];
            }
            a[j]=v*gamma;
        }
        for(int j=0;j<4;j++) lookup4(tab[j],a[5*j],a[5*j+1],a[5*j+2],a[5*j+3],a[5*j+4]);
        const uint8_t *p=weights+(k/20)*M*4;
        for(int r=0;r<M;r++,p+=4) {
            sums[r]+=(tab[0][p[0]]+tab[1][p[1]])+(tab[2][p[2]]+tab[3][p[3]]);
        }
    }
    for(int r=0;r<M;r++)
        for(int s=0;s<4;s++) if(s<count) output[s*outstride+r]=sums[r][s];
}
/* Instantiated twice, for 4 and 8 time coordinates. 
   A lookup returns one vector. Each lane keeps the scalar summation order. */
typedef float lanes8 __attribute__((vector_size(8 * sizeof(float))));
static inline void lookup8(lanes8 *t, lanes8 a, lanes8 b, lanes8 c, lanes8 d, lanes8 e) {
    t[0]=-a; t[1]=(lanes8){0}; t[2]=a;
#define EXTEND(N,X) for(int i=0;i<N;i++){lanes8 u=t[i]; t[i+2*N]=u+(X);t[i+N]=u;t[i]=u-(X);}
    EXTEND(3,b)
    EXTEND(9,c)
    EXTEND(27,d)
    EXTEND(81,e)
#undef EXTEND
}

__attribute__((noinline))
static void project8(const uint8_t *weights, float *input, int stride, float *output,
                    int outstride, int M, int K, float gamma, int count) {
    lanes8 tab[4][256] __attribute__((aligned(64)));
    lanes8 sums[LLM_DFF] __attribute__((aligned(64)));
    for(int r=0;r<M;r++) sums[r]=(lanes8){0};
    for(int k=0;k<K;k+=20) {
        lanes8 a[20];
        for(int j=0;j<20;j++) {
            lanes8 v={0};
            if (k+j<K) {
                for(int s=0;s<8;s++) v[s]=input[stride*(s<count?s:0)+k+j];
            }
            a[j]=v*gamma;
        }
        for(int j=0;j<4;j++) lookup8(tab[j],a[5*j],a[5*j+1],a[5*j+2],a[5*j+3],a[5*j+4]);
        const uint8_t *p=weights+(k/20)*M*4;
        for(int r=0;r<M;r++,p+=4) {
            sums[r]+=(tab[0][p[0]]+tab[1][p[1]])+(tab[2][p[2]]+tab[3][p[3]]);
        }
    }
    for(int r=0;r<M;r++)
        for(int s=0;s<8;s++) if(s<count) output[s*outstride+r]=sums[r][s];
}
/* Experiment 18. All packet inputs to replay are consumed tokens.
   No control ever emits a logit for an already-known token. */
#define D LLM_D
#define F LLM_DFF
#define KV LLM_KVDIM
#define SEQ LLM_MAX_SEQ
#define NL LLM_NL
#define E18_ID 0x183A0001U
#define BAD18 0xffffffffU
typedef struct {
    float x[8*D],h[8*D],q[8*D],att[8*D],out[8*D],ff[8*F];
    float ks[NL*SEQ*KV],vs[NL*SEQ*KV];
    uint32_t saved_n;
    uint32_t costs[2][9][9], calibrated;
    uint8_t pick[SEQ+1], take[SEQ+1];
    uint32_t last[9];
} replay_space;
static replay_space *ws;
static void init_replay(void) {
    ws=arena_alloc(sizeof(replay_space),64);
    memset(ws,0,sizeof(*ws));
    ws->saved_n=BAD18;
}

/* Return only causal state. No query, attention read, output projection
   or feed-forward of layer 6 can affect a later token's K or V. */
static void cut_last(const uint16_t *ids, int base, int n) {
    for(int t=0;t<n;t++) {
        const int8_t *row=g_emb_i8+(size_t)ids[t]*D;
        for(int j=0;j<D;j++) ws->x[t*D+j]=(float)row[j]*g_emb_sc[ids[t]];
    }
    for(int l=0;l<NL;l++) {
        const llm_layer_t *L=g_layers+l;
        float *keys=g_k_cache+(l*SEQ+base)*KV, *vals=g_v_cache+(l*SEQ+base)*KV;
        for(int t=0;t<n;t++) {
            float *x=ws->x+t*D,*h=ws->h+t*D;
            rmsnorm_w(h,x,L->attn_norm,D);
            gemv_atg_5trit_scaled(L->wk,h,keys+t*KV,KV,D,L->gamma_k);
            gemv_atg_5trit_scaled(L->wv,h,vals+t*KV,KV,D,L->gamma_v);
            apply_rope_vec(keys+t*KV,LLM_NKV,base+t);
            if(l==NL-1) continue;
            gemv_atg_5trit_scaled(L->wq,h,ws->q+t*D,D,D,L->gamma_q);
            apply_rope_vec(ws->q+t*D,LLM_NH,base+t);
            attend18(l,base+t,ws->q+t*D,ws->att+t*D);
            rmsnorm_w(h,ws->att+t*D,L->attn_sub_norm,D);
            gemv_atg_5trit_scaled(L->wo,h,ws->out+t*D,D,D,L->gamma_o);
            for(int j=0;j<D;j++) x[j]+=ws->out[t*D+j];
            rmsnorm_w(h,x,L->ffn_norm,D);
            float *ff=ws->ff+t*F;
            gemv_atg_5trit_scaled(L->wup,h,ff,F,D,L->gamma_up);
            for(int j=0;j<F;j++){ float z=ff[j]>0.0f?ff[j]:0.0f; ff[j]=z*z; }
            rmsnorm_w(ff,ff,L->ffn_sub_norm,F);
            gemv_atg_5trit_scaled(L->wdn,ff,ws->out+t*D,D,F,L->gamma_dn);
            for(int j=0;j<D;j++) x[j]+=ws->out[t*D+j];
        }
    }
}

typedef void (*project18)(const uint8_t *,float *,int,float *,int,int,int,float,int);
static void lanes18(const uint16_t *ids,int base,int n,project18 proj) {
    for(int t=0;t<n;t++) {
        const int8_t *row=g_emb_i8+(size_t)ids[t]*D;
        for(int j=0;j<D;j++) ws->x[t*D+j]=(float)row[j]*g_emb_sc[ids[t]];
    }
    for(int l=0;l<NL;l++) {
        const llm_layer_t *L=g_layers+l;
        float *keys=g_k_cache+(l*SEQ+base)*KV, *vals=g_v_cache+(l*SEQ+base)*KV;
        for(int t=0;t<n;t++) rmsnorm_w(ws->h+t*D,ws->x+t*D,L->attn_norm,D);
        proj(L->wk,ws->h,D,keys,KV,KV,D,L->gamma_k,n);
        proj(L->wv,ws->h,D,vals,KV,KV,D,L->gamma_v,n);
        for(int t=0;t<n;t++) apply_rope_vec(keys+t*KV,LLM_NKV,base+t);
        if(l==NL-1) break;
        proj(L->wq,ws->h,D,ws->q,D,D,D,L->gamma_q,n);
        for(int t=0;t<n;t++) {
            apply_rope_vec(ws->q+t*D,LLM_NH,base+t);
            /* Future keys can already exist but never enter the reduction. */
            attend18(l,base+t,ws->q+t*D,ws->att+t*D);
            rmsnorm_w(ws->h+t*D,ws->att+t*D,L->attn_sub_norm,D);
        }
        proj(L->wo,ws->h,D,ws->out,D,D,D,L->gamma_o,n);
        for(int j=0;j<n*D;j++) ws->x[j]+=ws->out[j];
        for(int t=0;t<n;t++) rmsnorm_w(ws->h+t*D,ws->x+t*D,L->ffn_norm,D);
        proj(L->wup,ws->h,D,ws->ff,F,F,D,L->gamma_up,n);
        for(int j=0;j<n*F;j++){ float z=ws->ff[j]>0.0f?ws->ff[j]:0.0f;ws->ff[j]=z*z; }
        for(int t=0;t<n;t++) rmsnorm_w(ws->ff+t*F,ws->ff+t*F,L->ffn_sub_norm,F);
        proj(L->wdn,ws->ff,F,ws->out,D,D,F,L->gamma_dn,n);
        for(int j=0;j<n*D;j++) ws->x[j]+=ws->out[j];
    }
}
static void block18(const uint16_t *ids,int p,int n,int w) {
    if(w==1) cut_last(ids,p,1);
    else lanes18(ids,p,n,w==4 ? project4:project8);
}
static uint64_t ticks18(void) {
#ifdef HOST18
    return host_ticks();
#else
    uint32_t lo,hi;
    __asm__ volatile ("lfence; rdtsc; lfence":"=a"(lo),"=d"(hi)::"memory");
    return ((uint64_t)hi<<32)|lo;
#endif
}
/* Independent calibration stream. Median of three timed trials after a warmup.
   Measure all valid occupancies, allowing a partially-filled last register. */
static uint32_t tune18(void) {
    if(!g_model_ready) return BAD18;
    uint16_t ids[SEQ];
    uint32_t x=0x18ad5e2b;
    for(int i=0;i<SEQ;i++){x=x*1664525u+1013904223u; ids[i]=(x>>12)&2047;}
    for(int b=0;b<=1;b++) {
        int p=b*192;
        if(p) for(int i=0;i<p;i+=8) block18(ids+i,i,8,8);
        for(int w=1;w<=8;w=w==1?4:w*2) for(int k=1;k<=w;k++) {
            uint32_t a[3];
            block18(ids+p,p,k,w);
            for(int j=0;j<3;j++) {
                uint64_t t0=ticks18();
                block18(ids+p+j*8,p,k,w);
                a[j]=(uint32_t)(ticks18()-t0);
            }
            for(int i=0;i<2;i++) for(int j=i+1;j<3;j++) if(a[j]<a[i]){
                uint32_t s=a[i];a[i]=a[j];a[j]=s;
            }
            ws->costs[b][w][k]=a[1];
        }
    }
    g_pos=0;
    ws->calibrated=1;
    return E18_ID;
}
/* Shortest path through known time. Edge cost interpolated from two positions. */
static void plan18(int n) {
    uint64_t dist[SEQ+1];
    dist[n]=0;
    for(int p=n-1;p>=0;p--) {
        dist[p]=UINT64_MAX;
        uint32_t q=p<192?p:192;
        for(int w=1;w<=8;w=w==1?4:w*2) for(int k=1;k<=w && p+k<=n;k++) {
            uint64_t edge=(uint64_t)(192-q)*ws->costs[0][w][k]+(uint64_t)q*ws->costs[1][w][k];
            if(edge+dist[p+k]<dist[p]) {
                dist[p]=edge+dist[p+k];ws->pick[p]=w;ws->take[p]=k;
            }
        }
    }
}
static uint32_t replay18(const uint16_t *ids, int n,int mode) {
    if(!g_model_ready||n<0||n>255||
       !(mode==0||mode==1||mode==4||mode==8||(mode==9&&ws->calibrated))) return BAD18;
    g_pos=0;
    memset(ws->last,0,sizeof(ws->last));
    if(mode==0) {
        for(int i=0;i<n;i++) llm_forward_step(ids[i],0);
        ws->last[0]=n;
    } else {
        if(mode==9) plan18(n);
        for(int p=0;p<n;) {
            int w=mode==9?ws->pick[p]:mode;
            int k=mode==9?ws->take[p]:(n-p<w?n-p:w);
            block18(ids+p,p,k,w);
            ws->last[w]++;
            p+=k;
        }
        g_pos=n;
    }
    return g_pos;
}
/* Only live entries participate. Poison both arrays between trials.
   The comparison copy is inaccessible to the projection and attention code. */
static uint32_t memory18(uint32_t what) {
    uint32_t n=g_pos, diff=0;
    if(what==2||what==3) {
        uint32_t bytes=NL*SEQ*KV*4;
        memset(g_k_cache,0xa5,bytes);memset(g_v_cache,0x5a,bytes);
        if(what==3) {
            memset(ws->ks,0,bytes);memset(ws->vs,0,bytes);ws->saved_n=BAD18;
            memset(ws->x,0,offsetof(replay_space,ks));
        }
        g_pos=0;
        return 0;
    }
    if(what>1 || (what==1 && ws->saved_n!=n)) return BAD18;
    for(int b=0;b<2;b++) for(int l=0;l<NL;l++) {
        size_t off=(size_t)l*SEQ*KV;
        uint8_t *a=(uint8_t*)((b?g_v_cache:g_k_cache)+off);
        uint8_t *ref=(uint8_t*)((b?ws->vs:ws->ks)+off);
        if(!what) memcpy(ref,a,n*KV*4);
        else for(uint32_t j=0;j<n*KV*4;j++) diff+=(a[j]!=ref[j]);
    }
    if(!what)ws->saved_n=n;
    return diff;
}

static uint32_t dispatch18(unsigned op,unsigned a,unsigned b,unsigned c,const uint8_t *buf,unsigned available) {
    if(op==24) return E18_ID;
    if(!g_model_ready) return BAD18;
    if(op==20) {
        if(a>255 || c!=(11*a+7)/8 || c>available) return BAD18;
        uint16_t ids[SEQ];uint32_t queue=0,bits=0,j=0;
        for(unsigned i=0;i<a;i++){
            while(bits<11){queue|=(uint32_t)buf[j++]<<bits;bits+=8;}
            ids[i]=queue&2047;queue>>=11;bits-=11;
        }
        if(queue) return BAD18;
        return replay18(ids,(int)a,(int)b);
    }
    if(op==21) return memory18(a);
    if(op==22) return tune18();
    if(op==23 && a<2 && b<=8 && c<=8) return ws->costs[a][b][c];
    if(op==25) return ws->last[1]|(ws->last[4]<<8)|(ws->last[8]<<16);
    if(op==26 && a<NL && b<2) return crc32_ieee((const uint8_t*)((b?g_v_cache:g_k_cache)+a*SEQ*KV),g_pos*KV*4);
    if(op==27) return g_pos;
    return BAD18;
}
#undef D
#undef F
#undef KV
#undef SEQ
#undef NL

/* Source process. Consume a prompt, then feed the greedy output back.
   The final returned prediction has not yet been consumed. */
static int emit(unsigned n,int more) {
    if(!n || n>255 || more<0 || n+more>255) return 9;
    uint32_t id=0;
    for(unsigned i=0;i<n;i++) {
        unsigned v;
        if(scanf("%u",&v)!=1||v>=2048) return 10;
        id=llm_forward_step(v,i==n-1);
    }
    printf("%u",id);
    for(int j=0;j<more;j++){
        id=llm_forward_step(id,1);
        printf(" %u",id);
    }
    printf("\n");
    for(int b=0;b<2;b++)for(int l=0;l<LLM_NL;l++)
        printf("%u ",dispatch18(26,l,b,0,NULL,0));
    printf("\n");
    return 0;
}
static int selftest(void) {
    uint16_t ids[256];
    for(int k=0;k<256;k++)ids[k]=(k*k+31*k+123)%2048;
    if(tune18()!=E18_ID) return 12;
    int ns[]={1,2,3,4,5,6,7,8,9,13,16,31,32,63,64,96,128,136,160,192,224,254,255};
    int modes[]={1,4,8,9};
    unsigned long bytes=0;
    for(unsigned i=0;i<sizeof(ns)/sizeof(ns[0]);i++) {
        int n=ns[i];memory18(3);
        if(replay18(ids,n,0)!=n || memory18(0)!=0) return 13;
        for(int j=0;j<4;j++) {
            memory18(2);
            if(replay18(ids,n,modes[j])!=n)return 14;
            unsigned bad=memory18(1);
            if(bad){fprintf(stderr,"Mismatch n=%d mode=%d bytes=%u\n",n,modes[j],bad);return 15;}
            bytes+=(unsigned long)n*6144;
        }
    }
    ids[0]^=1;replay18(ids,255,9);
    unsigned bad=memory18(1);
    if(!bad)return 16;
    printf("Correct: %lu KV bytes, negative control %u different bytes.\n",bytes,bad);
    return 0;
}
int main(int argc,char **argv){
    if(argc<3)return 1;
    FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    init_llm_buffers();init_replay();
    size_t sz=fread(g_raw_buf,1,LLM_MAX_RAW,f);fclose(f);
    if(commit_loaded_model((uint32_t)sz)||g_model_crc!=0x2a9820a4U)return 3;
    if(!strcmp(argv[2],"check"))return selftest();
    if(argc!=4)return 4;
    return emit(atoi(argv[2]),atoi(argv[3]));
}

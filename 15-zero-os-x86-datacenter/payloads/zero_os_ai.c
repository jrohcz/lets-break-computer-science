/*
 * zero_os_ai.c — Experiment 1: Zero-OS Bare-Metal x86-64 AVX AI + atg-radix 5-trit/byte + RAPL Energy X-Ray
 * Runs directly on Lenovo ThinkCentre M92p (Intel Core i5-3470T, Ivy Bridge, 4 GiB DDR3)
 * with ZERO OS, ZERO libc, ZERO interrupts (cli), ZERO disk, ZERO virtualization.
 */
#include <stdint.h>
#include <stddef.h>

typedef float    v8f __attribute__((vector_size(32), aligned(32)));
typedef uint32_t v8u __attribute__((vector_size(32), aligned(32)));

static uint16_t g_uart_port = 0;
static uint64_t g_arena_ptr = 0x04000000ULL; /* Start physical allocations at 64 MiB */

/* Freestanding memcpy/memset in case clang -O3 lowers loops */
void *memset(void *dst, int c, size_t n) {
    uint8_t *p = (uint8_t *)dst;
    uint8_t v = (uint8_t)c;
    for (size_t i = 0; i < n; i++) p[i] = v;
    return dst;
}
void *memcpy(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
    for (size_t i = 0; i < n; i++) d[i] = s[i];
    return dst;
}

static void *arena_alloc(uint64_t bytes, uint64_t align) {
    if (align < 64) align = 64;
    uint64_t p = (g_arena_ptr + align - 1ULL) & ~(align - 1ULL);
    g_arena_ptr = p + bytes;
    return (void *)p;
}

/* Low-level I/O, PCI, TSC, MSR */
static inline void outb(uint16_t port, uint8_t val) {
    __asm__ volatile ("outb %0, %1" : : "a"(val), "Nd"(port));
}
static inline uint8_t inb(uint16_t port) {
    uint8_t v;
    __asm__ volatile ("inb %1, %0" : "=a"(v) : "Nd"(port));
    return v;
}
static inline void outl(uint16_t port, uint32_t val) {
    __asm__ volatile ("outl %0, %1" : : "a"(val), "Nd"(port));
}
static inline uint32_t inl(uint16_t port) {
    uint32_t v;
    __asm__ volatile ("inl %1, %0" : "=a"(v) : "Nd"(port));
    return v;
}
static inline uint32_t pci_read32(uint8_t bus, uint8_t dev, uint8_t fn, uint8_t reg) {
    uint32_t addr = 0x80000000U | ((uint32_t)bus << 16) | ((uint32_t)dev << 11) |
                    ((uint32_t)fn << 8) | (reg & 0xFCU);
    outl(0x0CF8, addr);
    return inl(0x0CFC);
}
static inline uint64_t rdtsc_serial(void) {
    uint32_t lo, hi;
    __asm__ volatile ("xor %%eax, %%eax; cpuid; rdtsc" : "=a"(lo), "=d"(hi) : : "rbx", "rcx");
    return ((uint64_t)hi << 32) | lo;
}
static inline uint64_t rdmsr(uint32_t msr) {
    uint32_t lo, hi;
    __asm__ volatile ("rdmsr" : "=a"(lo), "=d"(hi) : "c"(msr));
    return ((uint64_t)hi << 32) | lo;
}
static inline uint64_t xgetbv0(void) {
    uint32_t lo, hi;
    __asm__ volatile ("xor %%ecx, %%ecx; xgetbv" : "=a"(lo), "=d"(hi) : : "ecx");
    return ((uint64_t)hi << 32) | lo;
}
static inline float hw_sqrtf(float x) {
    float r;
    __asm__ ("sqrtss %1, %0" : "=x"(r) : "x"(x));
    return r;
}

/* UART output helpers */
__attribute__((noinline)) static void uart_putc(char c) {
    if (!g_uart_port) return;
    for (int i = 0; i < 60000; i++) {
        if (inb(g_uart_port + 5) & 0x20) break;
    }
    outb(g_uart_port, (uint8_t)c);
}
__attribute__((noinline)) static void puts_raw(const char *s) {
    while (*s) {
        if (*s == '\n') uart_putc('\r');
        uart_putc(*s++);
    }
}
static void put_hex(uint64_t v, int digits) {
    static const char hx[] = "0123456789ABCDEF";
    for (int i = (digits - 1) * 4; i >= 0; i -= 4) uart_putc(hx[(v >> i) & 0xF]);
}
__attribute__((noinline)) static void put_dec(uint64_t v) {
    char buf[24];
    int n = 0;
    if (v == 0) { uart_putc('0'); return; }
    while (v > 0) { buf[n++] = (char)('0' + (v % 10)); v /= 10; }
    while (n--) uart_putc(buf[n]);
}
/* Print fixed-point value v/100 as X.YY */
__attribute__((noinline)) static void put_fix2(uint64_t v100) {
    put_dec(v100 / 100ULL);
    uart_putc('.');
    uint64_t frac = v100 % 100ULL;
    uart_putc((char)('0' + (frac / 10ULL)));
    uart_putc((char)('0' + (frac % 10ULL)));
}
/* Print fixed-point value v/1000 as X.YYY */
__attribute__((noinline)) static void put_fix3(uint64_t v1000) {
    put_dec(v1000 / 1000ULL);
    uart_putc('.');
    uint64_t f = v1000 % 1000ULL;
    uart_putc((char)('0' + (f / 100ULL)));
    uart_putc((char)('0' + ((f / 10ULL) % 10ULL)));
    uart_putc((char)('0' + (f % 10ULL)));
}

/* Deterministic PRNG */
static uint64_t g_rng = 0x2B20261215CAFEULL;
static inline uint64_t xorshift64(void) {
    uint64_t x = g_rng;
    x ^= x << 13;
    x ^= x >> 7;
    x ^= x << 17;
    g_rng = x;
    return x;
}

/* RAPL & timing snapshot */
typedef struct {
    uint64_t tsc;
    uint64_t pkg_e;
    uint64_t pp0_e;
    uint64_t aperf;
    uint64_t mperf;
} snap_t;

static inline snap_t snap_now(void) {
    snap_t s;
    s.tsc   = rdtsc_serial();
    s.pkg_e = rdmsr(0x611) & 0xFFFFFFFFULL;
    s.pp0_e = rdmsr(0x639) & 0xFFFFFFFFULL;
    s.aperf = rdmsr(0xE8);
    s.mperf = rdmsr(0xE7);
    return s;
}

typedef struct {
    uint64_t dt_tsc;
    uint64_t dt_us;
    uint64_t pkg_uj;
    uint64_t pp0_uj;
    uint64_t pkg_mw;
    uint64_t pp0_mw;
    uint64_t eff_mhz;
} meas_t;

static uint64_t g_tsc_mhz = 2900;
static uint32_t g_rapl_esu = 16;

static meas_t snap_diff(snap_t a, snap_t b) {
    meas_t m;
    m.dt_tsc = b.tsc - a.tsc;
    m.dt_us  = m.dt_tsc / g_tsc_mhz;
    if (m.dt_us == 0) m.dt_us = 1;
    uint64_t dpkg = (b.pkg_e - a.pkg_e) & 0xFFFFFFFFULL;
    uint64_t dpp0 = (b.pp0_e - a.pp0_e) & 0xFFFFFFFFULL;
    /* Energy in microjoules: ticks * 1,000,000 / 2^esu */
    m.pkg_uj = (dpkg * 1000000ULL) >> g_rapl_esu;
    m.pp0_uj = (dpp0 * 1000000ULL) >> g_rapl_esu;
    /* Power in mW: uJ * 1000 / us */
    m.pkg_mw = (m.pkg_uj * 1000ULL) / m.dt_us;
    m.pp0_mw = (m.pp0_uj * 1000ULL) / m.dt_us;
    uint64_t da = b.aperf - a.aperf;
    uint64_t dm = b.mperf - a.mperf;
    m.eff_mhz = (dm > 0) ? (g_tsc_mhz * da) / dm : g_tsc_mhz;
    return m;
}

/* ============================================================================
 * TEST A: Physical Memory Wall (L1D -> L2 -> L3 -> DDR3) via 256-bit AVX reads
 * ============================================================================ */
__attribute__((noinline)) static void test_memory_wall(void) {
    puts_raw("\n[TEST A] Physical Memory Wall (AVX 256-bit Sequential Read + RAPL pJ/byte)\n");
    const uint64_t sizes[4]  = { 16ULL << 10, 128ULL << 10, 1536ULL << 10, 64ULL << 20 };
    const char    *labels[4] = { "16 KiB (L1D) ", "128 KiB (L2) ", "1.5 MiB (L3) ", "64 MiB (DDR3)" };
    const uint64_t target_bytes = 2ULL << 30; /* Read 2 GiB total per level for clean RAPL */

    v8f *buf = (v8f *)arena_alloc(64ULL << 20, 64);
    /* Touch buffer so RAM is initialized */
    v8f initv = {1.0f, 2.0f, 3.0f, 4.0f, 5.0f, 6.0f, 7.0f, 8.0f};
    for (uint64_t i = 0; i < (64ULL << 20) / 32ULL; i++) buf[i] = initv;

    for (int s = 0; s < 4; s++) {
        uint64_t sz = sizes[s];
        uint64_t nvec = sz / 32ULL;
        uint64_t passes = target_bytes / sz;
        if (passes < 8) passes = 8;
        uint64_t total_b = passes * sz;

        v8f a0 = {0}, a1 = {0}, a2 = {0}, a3 = {0};
        /* Warmup */
        for (uint64_t i = 0; i < nvec; i += 4) {
            a0 += buf[i]; a1 += buf[i+1]; a2 += buf[i+2]; a3 += buf[i+3];
        }

        snap_t t0 = snap_now();
        for (uint64_t p = 0; p < passes; p++) {
            const v8f *ptr = buf;
            for (uint64_t i = 0; i < nvec; i += 4) {
                a0 += ptr[i];
                a1 += ptr[i + 1];
                a2 += ptr[i + 2];
                a3 += ptr[i + 3];
            }
        }
        snap_t t1 = snap_now();
        meas_t m = snap_diff(t0, t1);

        v8f sum = (a0 + a1) + (a2 + a3);
        volatile float sink = sum[0] + sum[7];
        if (sink == -123456.789f) uart_putc(' ');

        /* GB/s * 100 = (total_b * 100) / (dt_us * 1000) = total_b / (dt_us * 10) */
        uint64_t gbps100 = total_b / (m.dt_us * 10ULL);
        /* pJ/byte * 100 = (pkg_uj * 1e6 * 100) / total_b */
        uint64_t pj_pkg100 = (m.pkg_uj * 100000000ULL) / total_b;
        uint64_t pj_pp0100 = (m.pp0_uj * 100000000ULL) / total_b;

        puts_raw("  "); puts_raw(labels[s]);
        puts_raw(" | BW="); put_fix2(gbps100); puts_raw(" GB/s");
        puts_raw(" | PKG="); put_fix2(m.pkg_mw / 10ULL); puts_raw(" W (");
        put_fix2(pj_pkg100); puts_raw(" pJ/B)");
        puts_raw(" | Core="); put_fix2(pj_pp0100); puts_raw(" pJ/B");
        puts_raw(" | "); put_dec(m.eff_mhz); puts_raw(" MHz\n");
    }
}

/* ============================================================================
 * GEMV Kernels: Identical Ternary Matrix W[M x K] in {-1, 0, +1}
 *   1) FP32 Scalar (naive)
 *   2) FP32 AVX 256-bit (8-wide vector)
 *   3) 1.58-bit Bitplane AVX (2 bits/weight, 4 trits/byte, ZERO multiplies)
 *   4) atg-radix Coupled 5-trit/byte (1.6 bits/weight, 3^5=243 L1 LUT, ZERO multiplies)
 * ============================================================================ */

static v8u *g_mask8_lut = NULL; /* 256 x 32B = 8 KiB L1-resident bitmask LUT */

static void init_mask8_lut(void) {
    g_mask8_lut = (v8u *)arena_alloc(256ULL * 32ULL, 64);
    for (int b = 0; b < 256; b++) {
        v8u v;
        for (int i = 0; i < 8; i++) {
            v[i] = ((b >> i) & 1) ? 0xFFFFFFFFU : 0U;
        }
        g_mask8_lut[b] = v;
    }
}

static inline v8f avx_mask_f32(v8f x, v8u m) {
    v8u xu = (v8u)x;
    return (v8f)(xu & m);
}

/* 1) Naive FP32 Scalar */
__attribute__((noinline))
static void gemv_fp32_scalar(const float *W, const float *x, float *y, int M, int K) {
    for (int r = 0; r < M; r++) {
        const float *wr = W + (size_t)r * (size_t)K;
        float s = 0.0f;
        /* Prevent auto-vectorization so this truly measures uncoupled scalar code */
        for (int k = 0; k < K; k++) {
            s += wr[k] * x[k];
            __asm__ volatile ("" : "+x"(s));
        }
        y[r] = s;
    }
}

/* 2) Coupled FP32 AVX 256-bit (4 rows in parallel, 8-wide SIMD, unrolled) */
__attribute__((noinline))
static void gemv_fp32_avx(const float *W, const float *x, float *y, int M, int K) {
    const int Kv = K >> 3;
    const v8f *xv = (const v8f *)x;
    for (int r = 0; r < M; r += 4) {
        const v8f *w0 = (const v8f *)(W + (size_t)(r + 0) * (size_t)K);
        const v8f *w1 = (const v8f *)(W + (size_t)(r + 1) * (size_t)K);
        const v8f *w2 = (const v8f *)(W + (size_t)(r + 2) * (size_t)K);
        const v8f *w3 = (const v8f *)(W + (size_t)(r + 3) * (size_t)K);
        v8f a0 = {0}, a1 = {0}, a2 = {0}, a3 = {0};
        for (int k = 0; k < Kv; k++) {
            v8f vx = xv[k];
            a0 += w0[k] * vx;
            a1 += w1[k] * vx;
            a2 += w2[k] * vx;
            a3 += w3[k] * vx;
        }
        y[r + 0] = (a0[0]+a0[1])+(a0[2]+a0[3])+(a0[4]+a0[5])+(a0[6]+a0[7]);
        y[r + 1] = (a1[0]+a1[1])+(a1[2]+a1[3])+(a1[4]+a1[5])+(a1[6]+a1[7]);
        y[r + 2] = (a2[0]+a2[1])+(a2[2]+a2[3])+(a2[4]+a2[5])+(a2[6]+a2[7]);
        y[r + 3] = (a3[0]+a3[1])+(a3[2]+a3[3])+(a3[4]+a3[5])+(a3[6]+a3[7]);
    }
}

/* 3) 1.58-bit Ternary Bitplane AVX (2 bits/weight, 8 rows x 1 col -> 2 bytes = pos_mask, neg_mask) */
__attribute__((noinline))
static void gemv_ternary_bitplane_avx(const uint8_t *W_bp, const float *x, float *y, int M, int K) {
    const int nblk = M >> 3;
    const v8u *lut = g_mask8_lut;
    v8f *yv = (v8f *)y;
    for (int b = 0; b < nblk; b++) {
        v8f acc = {0};
        const uint8_t *wp = W_bp + (size_t)b * (size_t)K * 2ULL;
        for (int k = 0; k < K; k++) {
            float xk = x[k];
            v8f vx = {xk, xk, xk, xk, xk, xk, xk, xk};
            uint8_t pm = wp[2 * k];
            uint8_t nm = wp[2 * k + 1];
            acc += avx_mask_f32(vx, lut[pm]);
            acc -= avx_mask_f32(vx, lut[nm]);
        }
        yv[b] = acc;
    }
}

/* 4) atg-radix Coupled 5-trit/byte (3^5 = 243 <= 256, 1.6 bits/weight = 20x smaller than FP32!)
 *    Zero multiplications! Precomputes 4 x 243-entry L1 tables (4 KiB total) per 20 inputs,
 *    then streams 4 packed bytes (= 20 ternary weights!) per row update.
 */
__attribute__((noinline)) static void build_trit5_lut(float T[256], float a0, float a1, float a2, float a3, float a4) {
    T[0] = 0.0f;
    /* j=0, stride=1 */
    T[1] = a0;
    T[2] = -a0;
    /* j=1, stride=3 */
    for (int i = 0; i < 3; i++) {
        float v = T[i];
        T[i + 3] = v + a1;
        T[i + 6] = v - a1;
    }
    /* j=2, stride=9 */
    for (int i = 0; i < 9; i++) {
        float v = T[i];
        T[i + 9]  = v + a2;
        T[i + 18] = v - a2;
    }
    /* j=3, stride=27 */
    for (int i = 0; i < 27; i++) {
        float v = T[i];
        T[i + 27] = v + a3;
        T[i + 54] = v - a3;
    }
    /* j=4, stride=81 */
    for (int i = 0; i < 81; i++) {
        float v = T[i];
        T[i + 81]  = v + a4;
        T[i + 162] = v - a4;
    }
}

__attribute__((noinline))
static void gemv_atg_5trit(const uint8_t *W_atg, const float *x, float *y, int M, int K) {
    /* Zero y */
    for (int r = 0; r < M; r++) y[r] = 0.0f;

    /* Number of 5-trit groups, rounded up to multiple of 4 (= 20 inputs per macro-group) */
    int ng4 = (K + 19) / 20;
    float T0[256] __attribute__((aligned(64)));
    float T1[256] __attribute__((aligned(64)));
    float T2[256] __attribute__((aligned(64)));
    float T3[256] __attribute__((aligned(64)));

    for (int g4 = 0; g4 < ng4; g4++) {
        int base = g4 * 20;
        float xv[20];
        for (int j = 0; j < 20; j++) {
            xv[j] = (base + j < K) ? x[base + j] : 0.0f;
        }
        build_trit5_lut(T0, xv[0],  xv[1],  xv[2],  xv[3],  xv[4]);
        build_trit5_lut(T1, xv[5],  xv[6],  xv[7],  xv[8],  xv[9]);
        build_trit5_lut(T2, xv[10], xv[11], xv[12], xv[13], xv[14]);
        build_trit5_lut(T3, xv[15], xv[16], xv[17], xv[18], xv[19]);

        /* Stream 4 bytes/row = 20 ternary weights per uint32_t load! */
        const uint32_t *wp = (const uint32_t *)(W_atg + (size_t)g4 * (size_t)M * 4ULL);
        for (int r = 0; r < M; r += 4) {
            uint32_t w0 = wp[r + 0];
            uint32_t w1 = wp[r + 1];
            uint32_t w2 = wp[r + 2];
            uint32_t w3 = wp[r + 3];
            y[r + 0] += (T0[w0 & 0xFFU] + T1[(w0 >> 8) & 0xFFU]) + (T2[(w0 >> 16) & 0xFFU] + T3[w0 >> 24]);
            y[r + 1] += (T0[w1 & 0xFFU] + T1[(w1 >> 8) & 0xFFU]) + (T2[(w1 >> 16) & 0xFFU] + T3[w1 >> 24]);
            y[r + 2] += (T0[w2 & 0xFFU] + T1[(w2 >> 8) & 0xFFU]) + (T2[(w2 >> 16) & 0xFFU] + T3[w2 >> 24]);
            y[r + 3] += (T0[w3 & 0xFFU] + T1[(w3 >> 8) & 0xFFU]) + (T2[(w3 >> 16) & 0xFFU] + T3[w3 >> 24]);
        }
    }
}

/* Pack ternary weights int8_t W_raw[M*K] in {-1,0,+1} into FP32, Bitplane, and atg-5trit */
static inline uint8_t trit_digit(int8_t t) {
    return (t > 0) ? 1U : ((t < 0) ? 2U : 0U);
}

static void pack_weights(const int8_t *W_raw, float *W_fp32, uint8_t *W_bp, uint8_t *W_atg, int M, int K) {
    if (W_fp32) {
        for (size_t i = 0; i < (size_t)M * (size_t)K; i++) {
            W_fp32[i] = (float)W_raw[i];
        }
    }
    if (W_bp) {
        int nblk = M >> 3;
        for (int b = 0; b < nblk; b++) {
            uint8_t *wp = W_bp + (size_t)b * (size_t)K * 2ULL;
            for (int k = 0; k < K; k++) {
                uint8_t pm = 0, nm = 0;
                for (int i = 0; i < 8; i++) {
                    int8_t t = W_raw[(size_t)(b * 8 + i) * (size_t)K + (size_t)k];
                    if (t > 0) pm |= (uint8_t)(1U << i);
                    else if (t < 0) nm |= (uint8_t)(1U << i);
                }
                wp[2 * k]     = pm;
                wp[2 * k + 1] = nm;
            }
        }
    }
    if (W_atg) {
        int ng4 = (K + 19) / 20;
        for (int g4 = 0; g4 < ng4; g4++) {
            int base = g4 * 20;
            uint8_t *wp = W_atg + (size_t)g4 * (size_t)M * 4ULL;
            for (int r = 0; r < M; r++) {
                const int8_t *wr = W_raw + (size_t)r * (size_t)K;
                for (int q = 0; q < 4; q++) {
                    int kb = base + q * 5;
                    uint8_t d0 = (kb + 0 < K) ? trit_digit(wr[kb + 0]) : 0;
                    uint8_t d1 = (kb + 1 < K) ? trit_digit(wr[kb + 1]) : 0;
                    uint8_t d2 = (kb + 2 < K) ? trit_digit(wr[kb + 2]) : 0;
                    uint8_t d3 = (kb + 3 < K) ? trit_digit(wr[kb + 3]) : 0;
                    uint8_t d4 = (kb + 4 < K) ? trit_digit(wr[kb + 4]) : 0;
                    wp[r * 4 + q] = (uint8_t)(d0 + 3U * d1 + 9U * d2 + 27U * d3 + 81U * d4);
                }
            }
        }
    }
}

static uint64_t check_exact(const float *ref, const float *got, int M) {
    uint64_t errs = 0;
    for (int i = 0; i < M; i++) {
        if (ref[i] != got[i]) errs++;
    }
    return errs;
}

static void print_gemv_row(const char *name, uint64_t mem_kib, uint64_t macs_per_call,
                           int iters, meas_t m, uint64_t errs) {
    uint64_t total_macs = macs_per_call * (uint64_t)iters;
    /* us per call * 100 = (dt_us * 100) / iters */
    uint64_t us_call100 = (m.dt_us * 100ULL) / (uint64_t)iters;
    /* GMAC/s * 100 = (total_macs * 100) / (dt_us * 1000) = total_macs / (dt_us * 10) */
    uint64_t gmac100 = total_macs / (m.dt_us * 10ULL);
    /* pJ/MAC * 100 = (pkg_uj * 1e6 * 100) / total_macs */
    uint64_t pj_pkg100 = (m.pkg_uj * 100000000ULL) / total_macs;
    uint64_t pj_pp0100 = (m.pp0_uj * 100000000ULL) / total_macs;
    /* uJ per matvec * 100 = (pkg_uj * 100) / iters */
    uint64_t uj_call100 = (m.pkg_uj * 100ULL) / (uint64_t)iters;

    puts_raw("  "); puts_raw(name);
    puts_raw(" | RAM="); put_dec(mem_kib); puts_raw(" KiB");
    puts_raw(" | "); put_fix2(us_call100); puts_raw(" us");
    puts_raw(" | "); put_fix2(gmac100); puts_raw(" GMAC/s");
    puts_raw(" | PKG="); put_fix2(pj_pkg100); puts_raw(" pJ/MAC (");
    put_fix2(uj_call100); puts_raw(" uJ/op)");
    puts_raw(" | Core="); put_fix2(pj_pp0100); puts_raw(" pJ/MAC");
    puts_raw(" | err="); put_dec(errs);
    puts_raw("\n");
}

__attribute__((noinline)) static void test_gemv_showdown(int M, int K, int iters_scalar, int iters_fast) {
    puts_raw("\n[TEST B] Zero-OS GEMV Showdown ");
    put_dec((uint64_t)M); puts_raw("x"); put_dec((uint64_t)K);
    puts_raw(" ("); put_dec(((uint64_t)M * (uint64_t)K) / 1000000ULL);
    puts_raw("."); put_dec((((uint64_t)M * (uint64_t)K) / 10000ULL) % 100ULL);
    puts_raw("M weights — L3 is 3072 KiB)\n");

    uint64_t saved_arena = g_arena_ptr;
    int ng4 = (K + 19) / 20;
    uint64_t sz_fp32 = (uint64_t)M * (uint64_t)K * 4ULL;
    uint64_t sz_bp   = (uint64_t)(M >> 3) * (uint64_t)K * 2ULL;
    uint64_t sz_atg  = (uint64_t)ng4 * (uint64_t)M * 4ULL;

    int8_t  *W_raw  = (int8_t  *)arena_alloc((uint64_t)M * (uint64_t)K, 64);
    float   *W_fp32 = (float   *)arena_alloc(sz_fp32, 64);
    uint8_t *W_bp   = (uint8_t *)arena_alloc(sz_bp, 64);
    uint8_t *W_atg  = (uint8_t *)arena_alloc(sz_atg, 64);
    float   *x      = (float   *)arena_alloc((uint64_t)K * 4ULL, 64);
    float   *y_ref  = (float   *)arena_alloc((uint64_t)M * 4ULL, 64);
    float   *y_tmp  = (float   *)arena_alloc((uint64_t)M * 4ULL, 64);

    /* Fill exact ternary weights and exact integer-valued float activations */
    for (size_t i = 0; i < (size_t)M * (size_t)K; i++) {
        uint64_t r = xorshift64() % 3ULL;
        W_raw[i] = (r == 0) ? -1 : ((r == 1) ? 0 : 1);
    }
    for (int k = 0; k < K; k++) {
        int v = (int)(xorshift64() % 9ULL) - 4; /* -4..+4 -> exact in FP32 */
        x[k] = (float)v;
    }
    pack_weights(W_raw, W_fp32, W_bp, W_atg, M, K);

    uint64_t macs = (uint64_t)M * (uint64_t)K;

    /* 1. FP32 Scalar */
    gemv_fp32_scalar(W_fp32, x, y_ref, M, K);
    snap_t s0 = snap_now();
    for (int i = 0; i < iters_scalar; i++) gemv_fp32_scalar(W_fp32, x, y_ref, M, K);
    snap_t s1 = snap_now();
    print_gemv_row("1. FP32 Scalar    ", sz_fp32 >> 10, macs, iters_scalar, snap_diff(s0, s1), 0);

    /* 2. FP32 AVX 256-bit */
    gemv_fp32_avx(W_fp32, x, y_tmp, M, K);
    uint64_t err_avx = check_exact(y_ref, y_tmp, M);
    s0 = snap_now();
    for (int i = 0; i < iters_fast; i++) gemv_fp32_avx(W_fp32, x, y_tmp, M, K);
    s1 = snap_now();
    print_gemv_row("2. FP32 AVX-256   ", sz_fp32 >> 10, macs, iters_fast, snap_diff(s0, s1), err_avx);

    /* 3. Ternary Bitplane AVX (2 bits/weight) */
    gemv_ternary_bitplane_avx(W_bp, x, y_tmp, M, K);
    uint64_t err_bp = check_exact(y_ref, y_tmp, M);
    s0 = snap_now();
    for (int i = 0; i < iters_fast; i++) gemv_ternary_bitplane_avx(W_bp, x, y_tmp, M, K);
    s1 = snap_now();
    print_gemv_row("3. Ternary 2b AVX ", sz_bp >> 10, macs, iters_fast, snap_diff(s0, s1), err_bp);

    /* 4. atg-radix Coupled 5-trit/byte (1.6 bits/weight, 0 multiplies) */
    gemv_atg_5trit(W_atg, x, y_tmp, M, K);
    uint64_t err_atg = check_exact(y_ref, y_tmp, M);
    s0 = snap_now();
    for (int i = 0; i < iters_fast * 2; i++) gemv_atg_5trit(W_atg, x, y_tmp, M, K);
    s1 = snap_now();
    print_gemv_row("4. atg-radix 5t/B ", sz_atg >> 10, macs, iters_fast * 2, snap_diff(s0, s1), err_atg);

    g_arena_ptr = saved_arena;
}

/* ============================================================================
 * TEST C: Peak Bare-Metal Compute — Cache-Blocked AVX-256 FP32 GEMM (512x512)
 * ============================================================================ */
__attribute__((noinline))
static void gemm_fp32_avx_512(const float *A, const float *B, float *C) {
    const int N = 512;
    const int Nv = N >> 3; /* 64 v8f per row */
    v8f *Cv = (v8f *)C;
    const v8f *Bv = (const v8f *)B;
    for (int i = 0; i < N * Nv; i++) Cv[i] = (v8f){0};

    /* Register-blocked 4x24 (4 rows x 3 YMM = 12 accumulators -> saturates Ivy Bridge AVX) */
    for (int kb = 0; kb < N; kb += 64) {
        for (int ib = 0; ib < N; ib += 4) {
            for (int jv = 0; jv < Nv; jv += 3) {
                if (jv + 2 >= Nv) {
                    /* Remainder single v8f column */
                    v8f c0 = Cv[(ib+0)*Nv + jv], c1 = Cv[(ib+1)*Nv + jv];
                    v8f c2 = Cv[(ib+2)*Nv + jv], c3 = Cv[(ib+3)*Nv + jv];
                    for (int k = kb; k < kb + 64; k++) {
                        v8f b0 = Bv[k * Nv + jv];
                        float a0 = A[(ib+0)*N + k], a1 = A[(ib+1)*N + k];
                        float a2 = A[(ib+2)*N + k], a3 = A[(ib+3)*N + k];
                        c0 += (v8f){a0,a0,a0,a0,a0,a0,a0,a0} * b0;
                        c1 += (v8f){a1,a1,a1,a1,a1,a1,a1,a1} * b0;
                        c2 += (v8f){a2,a2,a2,a2,a2,a2,a2,a2} * b0;
                        c3 += (v8f){a3,a3,a3,a3,a3,a3,a3,a3} * b0;
                    }
                    Cv[(ib+0)*Nv + jv] = c0; Cv[(ib+1)*Nv + jv] = c1;
                    Cv[(ib+2)*Nv + jv] = c2; Cv[(ib+3)*Nv + jv] = c3;
                    continue;
                }
                v8f c00 = Cv[(ib+0)*Nv + jv+0], c01 = Cv[(ib+0)*Nv + jv+1], c02 = Cv[(ib+0)*Nv + jv+2];
                v8f c10 = Cv[(ib+1)*Nv + jv+0], c11 = Cv[(ib+1)*Nv + jv+1], c12 = Cv[(ib+1)*Nv + jv+2];
                v8f c20 = Cv[(ib+2)*Nv + jv+0], c21 = Cv[(ib+2)*Nv + jv+1], c22 = Cv[(ib+2)*Nv + jv+2];
                v8f c30 = Cv[(ib+3)*Nv + jv+0], c31 = Cv[(ib+3)*Nv + jv+1], c32 = Cv[(ib+3)*Nv + jv+2];

                for (int k = kb; k < kb + 64; k++) {
                    const v8f *bk = Bv + k * Nv + jv;
                    v8f b0 = bk[0], b1 = bk[1], b2 = bk[2];
                    float a0 = A[(ib+0)*N + k]; v8f va0 = {a0,a0,a0,a0,a0,a0,a0,a0};
                    c00 += va0 * b0; c01 += va0 * b1; c02 += va0 * b2;
                    float a1 = A[(ib+1)*N + k]; v8f va1 = {a1,a1,a1,a1,a1,a1,a1,a1};
                    c10 += va1 * b0; c11 += va1 * b1; c12 += va1 * b2;
                    float a2 = A[(ib+2)*N + k]; v8f va2 = {a2,a2,a2,a2,a2,a2,a2,a2};
                    c20 += va2 * b0; c21 += va2 * b1; c22 += va2 * b2;
                    float a3 = A[(ib+3)*N + k]; v8f va3 = {a3,a3,a3,a3,a3,a3,a3,a3};
                    c30 += va3 * b0; c31 += va3 * b1; c32 += va3 * b2;
                }
                Cv[(ib+0)*Nv + jv+0] = c00; Cv[(ib+0)*Nv + jv+1] = c01; Cv[(ib+0)*Nv + jv+2] = c02;
                Cv[(ib+1)*Nv + jv+0] = c10; Cv[(ib+1)*Nv + jv+1] = c11; Cv[(ib+1)*Nv + jv+2] = c12;
                Cv[(ib+2)*Nv + jv+0] = c20; Cv[(ib+2)*Nv + jv+1] = c21; Cv[(ib+2)*Nv + jv+2] = c22;
                Cv[(ib+3)*Nv + jv+0] = c30; Cv[(ib+3)*Nv + jv+1] = c31; Cv[(ib+3)*Nv + jv+2] = c32;
            }
        }
    }
}

__attribute__((noinline)) static void test_peak_gemm(void) {
    puts_raw("\n[TEST C] Bare-Metal Peak Compute: Blocked FP32 AVX-256 GEMM (512x512, 1 core)\n");
    uint64_t saved_arena = g_arena_ptr;
    const int N = 512;
    float *A = (float *)arena_alloc((uint64_t)N * N * 4ULL, 64);
    float *B = (float *)arena_alloc((uint64_t)N * N * 4ULL, 64);
    float *C = (float *)arena_alloc((uint64_t)N * N * 4ULL, 64);
    for (int i = 0; i < N * N; i++) {
        A[i] = (float)((int)(xorshift64() % 5ULL) - 2) * 0.25f;
        B[i] = (float)((int)(xorshift64() % 5ULL) - 2) * 0.25f;
    }
    gemm_fp32_avx_512(A, B, C); /* warmup */
    const int iters = 160;
    snap_t s0 = snap_now();
    for (int it = 0; it < iters; it++) gemm_fp32_avx_512(A, B, C);
    snap_t s1 = snap_now();
    meas_t m = snap_diff(s0, s1);

    uint64_t flops_per = 2ULL * (uint64_t)N * (uint64_t)N * (uint64_t)N; /* 268,435,456 */
    uint64_t total_flops = flops_per * (uint64_t)iters;
    uint64_t gflops100 = total_flops / (m.dt_us * 10ULL);
    uint64_t pj_pkg100 = (m.pkg_uj * 100000000ULL) / total_flops;
    uint64_t pj_pp0100 = (m.pp0_uj * 100000000ULL) / total_flops;
    /* FLOP/cycle * 100 = (total_flops * 100) / actual_cycles */
    uint64_t act_cyc = (m.dt_us * m.eff_mhz);
    uint64_t fpc100 = (total_flops * 100ULL) / act_cyc;

    puts_raw("  512x512 GEMM x160 | "); put_fix2(gflops100); puts_raw(" GFLOPS (");
    put_fix2(fpc100); puts_raw(" FLOP/cyc @ "); put_dec(m.eff_mhz); puts_raw(" MHz)");
    puts_raw(" | PKG="); put_fix2(m.pkg_mw / 10ULL); puts_raw(" W (");
    put_fix2(pj_pkg100); puts_raw(" pJ/FLOP)");
    puts_raw(" | Core="); put_fix2(pj_pp0100); puts_raw(" pJ/FLOP\n");
    g_arena_ptr = saved_arena;
}

/* ============================================================================
 * TEST D: Real 4-Layer d=512 d_ff=1536 Transformer (10.5M params!) — 200 Tokens
 *   FP32 AVX = 40.0 MiB (DDR3-bound every token)
 *   atg-radix 5-trit/byte = 2.09 MiB (ENTIRE 10.5M-PARAM MODEL FITS INSIDE 3 MiB L3 CACHE!)
 *   Measures tokens/sec, mJ/token (RAPL), and exact per-token jitter (min/med/p99/max us)!
 * ============================================================================ */
static void rmsnorm(float *out, const float *x, int d) {
    float ss = 0.0f;
    for (int i = 0; i < d; i++) ss += x[i] * x[i];
    float inv = 1.0f / hw_sqrtf(ss / (float)d + 1e-5f);
    for (int i = 0; i < d; i++) out[i] = x[i] * inv;
}

static void sort_u64(uint64_t *a, int n) {
    for (int i = 1; i < n; i++) {
        uint64_t key = a[i];
        int j = i - 1;
        while (j >= 0 && a[j] > key) { a[j + 1] = a[j]; j--; }
        a[j + 1] = key;
    }
}

typedef struct {
    float   *wq_f, *wk_f, *wv_f, *wo_f, *wup_f, *wdn_f;
    uint8_t *wq_a, *wk_a, *wv_a, *wo_a, *wup_a, *wdn_a;
} layer_t;

__attribute__((noinline)) static void test_transformer_10m(void) {
    const int NL = 4, D = 512, DFF = 1536, SEQ = 32, TOKENS = 200;
    const uint64_t params_per_layer = 4ULL * D * D + 2ULL * D * DFF; /* 2,621,440 */
    const uint64_t total_params = (uint64_t)NL * params_per_layer;   /* 10,485,760 */

    puts_raw("\n[TEST D] Zero-OS 4-Layer Transformer (d=512, d_ff=1536, 10.49M params) x 200 tokens\n");
    uint64_t saved_arena = g_arena_ptr;

    layer_t L[4];
    int ng4_d   = (D + 19) / 20;   /* 26 */
    int ng4_dff = (DFF + 19) / 20; /* 77 */
    uint64_t sz_dd_f  = (uint64_t)D * D * 4ULL;
    uint64_t sz_ud_f  = (uint64_t)DFF * D * 4ULL;
    uint64_t sz_dd_a  = (uint64_t)ng4_d * D * 4ULL;
    uint64_t sz_up_a  = (uint64_t)ng4_d * DFF * 4ULL;
    uint64_t sz_dn_a  = (uint64_t)ng4_dff * D * 4ULL;

    uint64_t total_fp32_kib = (uint64_t)NL * (4ULL * sz_dd_f + 2ULL * sz_ud_f) >> 10;
    uint64_t total_atg_kib  = (uint64_t)NL * (4ULL * sz_dd_a + sz_up_a + sz_dn_a) >> 10;

    int8_t *scratch_raw = (int8_t *)arena_alloc((uint64_t)DFF * (uint64_t)D, 64);

    for (int l = 0; l < NL; l++) {
        L[l].wq_f  = (float *)arena_alloc(sz_dd_f, 64);
        L[l].wk_f  = (float *)arena_alloc(sz_dd_f, 64);
        L[l].wv_f  = (float *)arena_alloc(sz_dd_f, 64);
        L[l].wo_f  = (float *)arena_alloc(sz_dd_f, 64);
        L[l].wup_f = (float *)arena_alloc(sz_ud_f, 64);
        L[l].wdn_f = (float *)arena_alloc(sz_ud_f, 64);

        L[l].wq_a  = (uint8_t *)arena_alloc(sz_dd_a, 64);
        L[l].wk_a  = (uint8_t *)arena_alloc(sz_dd_a, 64);
        L[l].wv_a  = (uint8_t *)arena_alloc(sz_dd_a, 64);
        L[l].wo_a  = (uint8_t *)arena_alloc(sz_dd_a, 64);
        L[l].wup_a = (uint8_t *)arena_alloc(sz_up_a, 64);
        L[l].wdn_a = (uint8_t *)arena_alloc(sz_dn_a, 64);

        float   *fs[6] = { L[l].wq_f, L[l].wk_f, L[l].wv_f, L[l].wo_f, L[l].wup_f, L[l].wdn_f };
        uint8_t *as[6] = { L[l].wq_a, L[l].wk_a, L[l].wv_a, L[l].wo_a, L[l].wup_a, L[l].wdn_a };
        int      ms[6] = { D, D, D, D, DFF, D };
        int      ks[6] = { D, D, D, D, D, DFF };
        for (int p = 0; p < 6; p++) {
            size_t cnt = (size_t)ms[p] * (size_t)ks[p];
            for (size_t i = 0; i < cnt; i++) {
                uint64_t r = xorshift64() % 3ULL;
                scratch_raw[i] = (r == 0) ? -1 : ((r == 1) ? 0 : 1);
            }
            pack_weights(scratch_raw, fs[p], NULL, as[p], ms[p], ks[p]);
        }
    }

    float *x    = (float *)arena_alloc(D * 4ULL, 64);
    float *xn   = (float *)arena_alloc(D * 4ULL, 64);
    float *q    = (float *)arena_alloc(D * 4ULL, 64);
    float *kbuf = (float *)arena_alloc((uint64_t)NL * SEQ * D * 4ULL, 64);
    float *vbuf = (float *)arena_alloc((uint64_t)NL * SEQ * D * 4ULL, 64);
    float *att  = (float *)arena_alloc(D * 4ULL, 64);
    float *o    = (float *)arena_alloc(D * 4ULL, 64);
    float *ff   = (float *)arena_alloc(DFF * 4ULL, 64);
    uint64_t *lat_tsc = (uint64_t *)arena_alloc((uint64_t)TOKENS * 8ULL, 64);

    float final_checksum[2] = {0.0f, 0.0f};

    for (int mode = 0; mode < 2; mode++) {
        /* Reset initial token embedding & KV cache identically for both modes */
        for (int i = 0; i < D; i++) x[i] = (float)((i % 7) - 3) * 0.25f;
        memset(kbuf, 0, (size_t)NL * SEQ * D * 4ULL);
        memset(vbuf, 0, (size_t)NL * SEQ * D * 4ULL);

        /* Warmup 4 tokens */
        for (int t = 0; t < 4; t++) {
            int slot = t % SEQ;
            for (int l = 0; l < NL; l++) {
                rmsnorm(xn, x, D);
                float *kc = kbuf + ((size_t)l * SEQ + slot) * D;
                float *vc = vbuf + ((size_t)l * SEQ + slot) * D;
                if (mode == 0) {
                    gemv_fp32_avx(L[l].wq_f, xn, q, D, D);
                    gemv_fp32_avx(L[l].wk_f, xn, kc, D, D);
                    gemv_fp32_avx(L[l].wv_f, xn, vc, D, D);
                    gemv_fp32_avx(L[l].wo_f, vc, o, D, D);
                    for (int i = 0; i < D; i++) x[i] += o[i] * 0.01f;
                    rmsnorm(xn, x, D);
                    gemv_fp32_avx(L[l].wup_f, xn, ff, DFF, D);
                    for (int i = 0; i < DFF; i++) if (ff[i] < 0.0f) ff[i] = 0.0f;
                    gemv_fp32_avx(L[l].wdn_f, ff, o, D, DFF);
                    for (int i = 0; i < D; i++) x[i] += o[i] * 0.01f;
                } else {
                    gemv_atg_5trit(L[l].wq_a, xn, q, D, D);
                    gemv_atg_5trit(L[l].wk_a, xn, kc, D, D);
                    gemv_atg_5trit(L[l].wv_a, xn, vc, D, D);
                    gemv_atg_5trit(L[l].wo_a, vc, o, D, D);
                    for (int i = 0; i < D; i++) x[i] += o[i] * 0.01f;
                    rmsnorm(xn, x, D);
                    gemv_atg_5trit(L[l].wup_a, xn, ff, DFF, D);
                    for (int i = 0; i < DFF; i++) if (ff[i] < 0.0f) ff[i] = 0.0f;
                    gemv_atg_5trit(L[l].wdn_a, ff, o, D, DFF);
                    for (int i = 0; i < D; i++) x[i] += o[i] * 0.01f;
                }
            }
        }

        /* Re-seed cleanly for measured 200-token run */
        for (int i = 0; i < D; i++) x[i] = (float)((i % 7) - 3) * 0.25f;
        memset(kbuf, 0, (size_t)NL * SEQ * D * 4ULL);
        memset(vbuf, 0, (size_t)NL * SEQ * D * 4ULL);

        snap_t run0 = snap_now();
        for (int t = 0; t < TOKENS; t++) {
            uint64_t tt0 = rdtsc_serial();
            int slot = t % SEQ;
            int active_seq = (t + 1 < SEQ) ? (t + 1) : SEQ;

            for (int l = 0; l < NL; l++) {
                rmsnorm(xn, x, D);
                float *kc = kbuf + ((size_t)l * SEQ + slot) * D;
                float *vc = vbuf + ((size_t)l * SEQ + slot) * D;
                if (mode == 0) {
                    gemv_fp32_avx(L[l].wq_f, xn, q, D, D);
                    gemv_fp32_avx(L[l].wk_f, xn, kc, D, D);
                    gemv_fp32_avx(L[l].wv_f, xn, vc, D, D);
                } else {
                    gemv_atg_5trit(L[l].wq_a, xn, q, D, D);
                    gemv_atg_5trit(L[l].wk_a, xn, kc, D, D);
                    gemv_atg_5trit(L[l].wv_a, xn, vc, D, D);
                }
                /* Real KV-cache causal attention over active_seq slots */
                float scores[32];
                float maxs = -1e30f;
                for (int s = 0; s < active_seq; s++) {
                    const float *ks = kbuf + ((size_t)l * SEQ + s) * D;
                    float dot = 0.0f;
                    for (int i = 0; i < D; i++) dot += q[i] * ks[i];
                    dot *= 0.0441941738f; /* 1 / sqrt(512) */
                    scores[s] = dot;
                    if (dot > maxs) maxs = dot;
                }
                /* Fast positive normalized weights (ReLU-attn / shifted linear-approx avoids expf libc) */
                float wsum = 1e-5f;
                for (int s = 0; s < active_seq; s++) {
                    float d = scores[s] - maxs;
                    float w = (d > -4.0f) ? (1.0f + 0.25f * d) : 0.0f;
                    w = w * w;
                    scores[s] = w;
                    wsum += w;
                }
                float invw = 1.0f / wsum;
                for (int i = 0; i < D; i++) att[i] = 0.0f;
                for (int s = 0; s < active_seq; s++) {
                    float w = scores[s] * invw;
                    const float *vs = vbuf + ((size_t)l * SEQ + s) * D;
                    for (int i = 0; i < D; i++) att[i] += w * vs[i];
                }
                if (mode == 0) {
                    gemv_fp32_avx(L[l].wo_f, att, o, D, D);
                    for (int i = 0; i < D; i++) x[i] += o[i] * 0.01f;
                    rmsnorm(xn, x, D);
                    gemv_fp32_avx(L[l].wup_f, xn, ff, DFF, D);
                    for (int i = 0; i < DFF; i++) if (ff[i] < 0.0f) ff[i] = 0.0f;
                    gemv_fp32_avx(L[l].wdn_f, ff, o, D, DFF);
                    for (int i = 0; i < D; i++) x[i] += o[i] * 0.01f;
                } else {
                    gemv_atg_5trit(L[l].wo_a, att, o, D, D);
                    for (int i = 0; i < D; i++) x[i] += o[i] * 0.01f;
                    rmsnorm(xn, x, D);
                    gemv_atg_5trit(L[l].wup_a, xn, ff, DFF, D);
                    for (int i = 0; i < DFF; i++) if (ff[i] < 0.0f) ff[i] = 0.0f;
                    gemv_atg_5trit(L[l].wdn_a, ff, o, D, DFF);
                    for (int i = 0; i < D; i++) x[i] += o[i] * 0.01f;
                }
            }
            uint64_t tt1 = rdtsc_serial();
            lat_tsc[t] = tt1 - tt0;
        }
        snap_t run1 = snap_now();
        meas_t m = snap_diff(run0, run1);

        float chk = 0.0f;
        for (int i = 0; i < D; i++) chk += x[i] * (float)(i + 1);
        final_checksum[mode] = chk;

        sort_u64(lat_tsc, TOKENS);
        uint64_t min_us = lat_tsc[0] / g_tsc_mhz;
        uint64_t med_us = lat_tsc[TOKENS / 2] / g_tsc_mhz;
        uint64_t p99_us = lat_tsc[(TOKENS * 99) / 100] / g_tsc_mhz;
        uint64_t max_us = lat_tsc[TOKENS - 1] / g_tsc_mhz;
        /* tok/s * 100 = TOKENS * 100,000,000 / dt_us */
        uint64_t tps100 = ((uint64_t)TOKENS * 100000000ULL) / m.dt_us;
        /* mJ/token * 1000 = uJ/token = pkg_uj / TOKENS */
        uint64_t uj_tok_pkg = m.pkg_uj / (uint64_t)TOKENS;
        uint64_t uj_tok_pp0 = m.pp0_uj / (uint64_t)TOKENS;

        if (mode == 0) {
            puts_raw("  FP32 AVX-256      | RAM="); put_dec(total_fp32_kib); puts_raw(" KiB (DDR3)");
        } else {
            puts_raw("  atg-radix 5t/Byte | RAM="); put_dec(total_atg_kib);  puts_raw(" KiB (L3-FIT!)");
        }
        puts_raw(" | "); put_fix2(tps100); puts_raw(" tok/s");
        puts_raw(" | PKG="); put_fix3(uj_tok_pkg); puts_raw(" mJ/tok");
        puts_raw(" | Core="); put_fix3(uj_tok_pp0); puts_raw(" mJ/tok");
        puts_raw(" | "); put_fix2(m.pkg_mw / 10ULL); puts_raw(" W\n");

        puts_raw("    Per-token latency (200 tok, 0 OS interrupts): min=");
        put_dec(min_us); puts_raw(" us | med="); put_dec(med_us);
        puts_raw(" us | p99="); put_dec(p99_us);
        puts_raw(" us | max="); put_dec(max_us);
        puts_raw(" us | jitter(p99-min)="); put_dec(p99_us - min_us); puts_raw(" us\n");
    }

    float diff = final_checksum[0] - final_checksum[1];
    if (diff < 0.0f) diff = -diff;
    uint64_t diff_milli = (uint64_t)(diff * 1000.0f);
    puts_raw("  200-token end-to-end activation drift |FP32 - atg5| = 0.");
    if (diff_milli < 100) uart_putc('0');
    if (diff_milli < 10) uart_putc('0');
    put_dec(diff_milli);
    puts_raw(" (total_params="); put_dec(total_params); puts_raw(")\n");

    g_arena_ptr = saved_arena;
}

/* Entry point at exact physical 0x8000 */
__attribute__((section(".text.entry")))
void kmain(void) {
    /* Discover Intel AMT PCI SOL UART at 00:16.3 */
    uint32_t bar0 = pci_read32(0, 22, 3, 0x10);
    g_uart_port = (uint16_t)(bar0 & 0xFFFCU);

    puts_raw("\n====================================================================\n");
    puts_raw("=== M92p ZERO-OS BARE-METAL AI + atg-radix + RAPL X-RAY (Exp 1) ===\n");
    puts_raw("====================================================================\n");

    /* CPU brand string */
    uint32_t brand[13];
    for (uint32_t leaf = 0; leaf < 3; leaf++) {
        uint32_t a, b, c, d;
        __asm__ volatile ("cpuid" : "=a"(a), "=b"(b), "=c"(c), "=d"(d) : "a"(0x80000002U + leaf));
        brand[leaf * 4 + 0] = a; brand[leaf * 4 + 1] = b;
        brand[leaf * 4 + 2] = c; brand[leaf * 4 + 3] = d;
    }
    brand[12] = 0;
    puts_raw("CPU: "); puts_raw((const char *)brand); puts_raw("\n");

    /* Verify AVX XCR0 + TSC frequency + RAPL unit */
    uint64_t xcr0 = xgetbv0();
    uint64_t pinfo = rdmsr(0xCE);
    uint64_t base_ratio = (pinfo >> 8) & 0xFFULL;
    if (base_ratio >= 8 && base_ratio <= 60) g_tsc_mhz = base_ratio * 100ULL;
    uint64_t pstat = rdmsr(0x198);
    uint64_t cur_ratio = (pstat >> 8) & 0xFFULL;
    uint64_t rapl_unit = rdmsr(0x606);
    g_rapl_esu = (uint32_t)((rapl_unit >> 8) & 0x1F);

    puts_raw("Mode: 64-bit Long Mode | ZERO OS | CLI (0 interrupts) | XCR0=0x");
    put_hex(xcr0, 2);
    puts_raw(" (AVX="); puts_raw(((xcr0 & 7ULL) == 7ULL) ? "ACTIVE" : "OFF");
    puts_raw(") | TSC="); put_dec(g_tsc_mhz);
    puts_raw(" MHz | P-state="); put_dec(cur_ratio * 100ULL);
    puts_raw(" MHz | RAPL esu="); put_dec(g_rapl_esu); puts_raw("\n");

    init_mask8_lut();

    /* Run full suite */
    test_memory_wall();
    test_gemv_showdown(2048, 2048, 8, 120);
    test_gemv_showdown(4096, 2048, 4, 60);
    test_peak_gemm();
    test_transformer_10m();

    puts_raw("\n=== EXP1_DONE — HALTED ON BARE SILICON ===\n");
}

/*
 * zero_os_llm.c — Zero-OS Bare-Metal Real BitNet b1.58 LLM Server (M92P_BITNET_V1)
 *
 * Target: Lenovo ThinkCentre M92p (Intel Core i5-3470T, Ivy Bridge, 3 MiB L3 cache)
 * - ZERO OS, ZERO Linux kernel, ZERO TCP/IP stack, ZERO interrupts (cli), ZERO libm
 * - Direct PCI 00:19.0 Intel 82579LM Gigabit Ethernet MMIO + DMA RX/TX rings (AMT-safe!)
 * - Dedicated bare-metal IP 10.92.0.10 UDP:9292 (magic "2BAI")
 * - Loads real trained 2.16 MiB M92P_BITNET_V1 (atg-radix 5t/B + int8 tied emb/lm_head)
 *   over Gigabit Ethernet in ~90 ms, verifies CRC32, repacks into L3-optimal [ng4, M, 4]
 *   layout (2.21 MiB total -> 100% resident in 3 MiB L3 cache!)
 * - Full Transformer: 6 layers, d=384, 6 Q / 2 KV GQA heads, d_ff=1024 ReLU^2, SubLN,
 *   half-split RoPE (theta=10000), exact softmax expf, AVX1 int8 tied lm_head
 * - Real-time per-token & streaming UDP token generation + RDTSC + Intel RAPL energy
 */
#include <stdint.h>
#include <stddef.h>
#include <immintrin.h>

static uint16_t g_uart_port = 0;
static uint64_t g_arena_ptr = 0x04000000ULL;
static uint64_t g_tsc_mhz   = 2900;
static uint32_t g_rapl_esu  = 16;

static const uint8_t g_my_ip[4] = { 10, 92, 0, 10 };

void *memset(void *dst, int c, size_t n) {
    uint8_t *p = (uint8_t *)dst;
    for (size_t i = 0; i < n; i++) p[i] = (uint8_t)c;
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
static inline void pci_write32(uint8_t bus, uint8_t dev, uint8_t fn, uint8_t reg, uint32_t val) {
    uint32_t addr = 0x80000000U | ((uint32_t)bus << 16) | ((uint32_t)dev << 11) |
                    ((uint32_t)fn << 8) | (reg & 0xFCU);
    outl(0x0CF8, addr);
    outl(0x0CFC, val);
}
static inline uint64_t rdtsc_fast(void) {
    uint32_t lo, hi;
    __asm__ volatile ("rdtsc" : "=a"(lo), "=d"(hi));
    return ((uint64_t)hi << 32) | lo;
}
static inline uint64_t rdmsr(uint32_t msr) {
    uint32_t lo, hi;
    __asm__ volatile ("rdmsr" : "=a"(lo), "=d"(hi) : "c"(msr));
    return ((uint64_t)hi << 32) | lo;
}
static inline void mfence(void) {
    __asm__ volatile ("mfence" : : : "memory");
}
static void delay_ms(uint64_t ms) {
    uint64_t t0 = rdtsc_fast();
    uint64_t wait = ms * g_tsc_mhz * 1000ULL;
    while ((rdtsc_fast() - t0) < wait) __asm__ volatile ("pause");
}
static inline float hw_sqrtf(float x) {
    float r;
    __asm__ ("sqrtss %1, %0" : "=x"(r) : "x"(x));
    return r;
}

/* ============================================================================
 * Freestanding Math (zero libm): IEEE CRC32, fast accurate expf, double trig
 * ============================================================================ */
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

/* ============================================================================
 * UART Output (Intel AMT SOL)
 * ============================================================================ */
__attribute__((noinline))
static void uart_putc(char c) {
    if (!g_uart_port) return;
    for (int i = 0; i < 60000; i++) {
        if (inb(g_uart_port + 5) & 0x20) break;
    }
    outb(g_uart_port, (uint8_t)c);
}
__attribute__((noinline))
static void puts_raw(const char *s) {
    while (*s) {
        if (*s == '\n') uart_putc('\r');
        uart_putc(*s++);
    }
}
__attribute__((noinline))
static void put_hex(uint64_t v, int digits) {
    static const char hx[] = "0123456789ABCDEF";
    for (int i = (digits - 1) * 4; i >= 0; i -= 4) uart_putc(hx[(v >> i) & 0xF]);
}
__attribute__((noinline))
static void put_dec(uint64_t v) {
    char buf[24];
    int n = 0;
    if (v == 0) { uart_putc('0'); return; }
    while (v > 0) { buf[n++] = (char)('0' + (v % 10)); v /= 10; }
    while (n--) uart_putc(buf[n]);
}

/* ============================================================================
 * Intel 82579LM (PCI 00:19.0) Bare-Metal Driver (AMT-safe!)
 * ============================================================================ */
#define E1000_CTRL      0x0000
#define E1000_STATUS    0x0008
#define E1000_CTRL_EXT  0x0018
#define E1000_ICR       0x00C0
#define E1000_IMC       0x00D8
#define E1000_RCTL      0x0100
#define E1000_TCTL      0x0400
#define E1000_TIPG      0x0410
#define E1000_RDBAL     0x2800
#define E1000_RDBAH     0x2804
#define E1000_RDLEN     0x2808
#define E1000_RDH       0x2810
#define E1000_RDT       0x2818
#define E1000_RDTR      0x2820
#define E1000_RXDCTL    0x2828
#define E1000_RADV      0x282C
#define E1000_TDBAL     0x3800
#define E1000_TDBAH     0x3804
#define E1000_TDLEN     0x3808
#define E1000_TDH       0x3810
#define E1000_TDT       0x3818
#define E1000_TXDCTL    0x3828
#define E1000_TARC0     0x3840
#define E1000_RXCSUM    0x5000
#define E1000_RFCTL     0x5008
#define E1000_RAL0      0x5400
#define E1000_RAH0      0x5404

#define NUM_RX_DESC 64
#define NUM_TX_DESC 64
#define PKT_BUF_SZ  2048

typedef struct __attribute__((packed)) {
    uint64_t addr;
    uint16_t length;
    uint16_t csum;
    uint8_t  status;
    uint8_t  errors;
    uint16_t special;
} e1000_rx_desc_t;

typedef struct __attribute__((packed)) {
    uint64_t addr;
    uint16_t length;
    uint8_t  cso;
    uint8_t  cmd;
    uint8_t  status;
    uint8_t  css;
    uint16_t special;
} e1000_tx_desc_t;

static volatile uint8_t *g_nic_mmio = NULL;
static volatile e1000_rx_desc_t *g_rx_ring = NULL;
static volatile e1000_tx_desc_t *g_tx_ring = NULL;
static uint8_t *g_rx_bufs = NULL;
static uint8_t *g_tx_bufs = NULL;
static uint32_t g_rx_cur = 0;
static uint32_t g_tx_cur = 0;
static uint8_t  g_my_mac[6];

static inline uint32_t nic_r32(uint32_t reg) {
    return *(const volatile uint32_t *)(g_nic_mmio + reg);
}
static inline void nic_w32(uint32_t reg, uint32_t val) {
    *(volatile uint32_t *)(g_nic_mmio + reg) = val;
}

__attribute__((noinline))
static int nic_init_82579lm(void) {
    uint32_t id = pci_read32(0, 25, 0, 0x00);
    uint32_t bar0 = pci_read32(0, 25, 0, 0x10);
    uint32_t cmd = pci_read32(0, 25, 0, 0x04);
    if ((id & 0xFFFFU) != 0x8086U) return -1;

    pci_write32(0, 25, 0, 0x04, (cmd & 0xFFFF0000U) | ((cmd | 0x0406U) & 0xFFFFU));
    g_nic_mmio = (volatile uint8_t *)(uint64_t)(bar0 & 0xFFFFFFF0U);

    uint32_t pre_ctrl = nic_r32(E1000_CTRL);
    uint32_t ral = nic_r32(E1000_RAL0);
    uint32_t rah = nic_r32(E1000_RAH0);
    g_my_mac[0] = (uint8_t)(ral & 0xFFU);
    g_my_mac[1] = (uint8_t)((ral >> 8) & 0xFFU);
    g_my_mac[2] = (uint8_t)((ral >> 16) & 0xFFU);
    g_my_mac[3] = (uint8_t)((ral >> 24) & 0xFFU);
    g_my_mac[4] = (uint8_t)(rah & 0xFFU);
    g_my_mac[5] = (uint8_t)((rah >> 8) & 0xFFU);

    nic_w32(E1000_IMC, 0xFFFFFFFFU);
    nic_w32(E1000_RCTL, 0);
    nic_w32(E1000_TCTL, 0);
    (void)nic_r32(E1000_STATUS);
    delay_ms(10);

    for (int k = 0; k < 200; k++) {
        uint32_t extcnf = nic_r32(0x00F00);
        nic_w32(0x00F00, extcnf | 0x20U);
        if (nic_r32(0x00F00) & 0x20U) break;
        delay_ms(1);
    }
    (void)pci_read32(0, 25, 0, 0x00);

    nic_w32(E1000_CTRL, (pre_ctrl & ~(1U << 31)) | (1U << 26));
    delay_ms(25);

    nic_w32(E1000_IMC, 0xFFFFFFFFU);
    (void)nic_r32(E1000_ICR);
    nic_w32(E1000_CTRL_EXT, nic_r32(E1000_CTRL_EXT) | (1U << 28));
    nic_w32(E1000_CTRL, nic_r32(E1000_CTRL) | (1U << 6));
    (void)nic_r32(E1000_STATUS);
    delay_ms(5);

    uint32_t ral2 = nic_r32(E1000_RAL0);
    uint32_t rah2 = nic_r32(E1000_RAH0);
    if ((ral2 | (rah2 & 0xFFFFU)) == 0) {
        nic_w32(E1000_RAL0, ral);
        nic_w32(E1000_RAH0, rah | (1U << 31));
    }

    g_rx_ring = (volatile e1000_rx_desc_t *)arena_alloc(NUM_RX_DESC * sizeof(e1000_rx_desc_t), 4096);
    g_tx_ring = (volatile e1000_tx_desc_t *)arena_alloc(NUM_TX_DESC * sizeof(e1000_tx_desc_t), 4096);
    g_rx_bufs = (uint8_t *)arena_alloc(NUM_RX_DESC * PKT_BUF_SZ, 4096);
    g_tx_bufs = (uint8_t *)arena_alloc(NUM_TX_DESC * PKT_BUF_SZ, 4096);

    memset((void *)g_rx_ring, 0, NUM_RX_DESC * sizeof(e1000_rx_desc_t));
    memset((void *)g_tx_ring, 0, NUM_TX_DESC * sizeof(e1000_tx_desc_t));
    memset((void *)g_rx_bufs, 0, NUM_RX_DESC * PKT_BUF_SZ);
    for (int i = 0; i < NUM_RX_DESC; i++) {
        g_rx_ring[i].addr = (uint64_t)(g_rx_bufs + (size_t)i * PKT_BUF_SZ);
        g_rx_ring[i].status = 0;
    }
    for (int i = 0; i < NUM_TX_DESC; i++) {
        g_tx_ring[i].addr = (uint64_t)(g_tx_bufs + (size_t)i * PKT_BUF_SZ);
        g_tx_ring[i].status = 1;
    }
    mfence();

    nic_w32(E1000_RFCTL, nic_r32(E1000_RFCTL) & ~(1U << 15));
    nic_w32(E1000_RXCSUM, 0);

    uint64_t rxp = (uint64_t)g_rx_ring;
    nic_w32(E1000_RDBAL, (uint32_t)(rxp & 0xFFFFFFFFU));
    nic_w32(E1000_RDBAH, (uint32_t)(rxp >> 32));
    nic_w32(E1000_RDLEN, NUM_RX_DESC * 16U);
    nic_w32(E1000_RDH, 0);
    nic_w32(E1000_RDT, 0);
    nic_w32(E1000_RDTR, 0);
    nic_w32(E1000_RADV, 0);
    nic_w32(E1000_RXDCTL, 0x01010000U);
    g_rx_cur = 0;

    nic_w32(0x3004, nic_r32(0x3004) | 0x00050000U);

    uint64_t txp = (uint64_t)g_tx_ring;
    nic_w32(E1000_TDBAL, (uint32_t)(txp & 0xFFFFFFFFU));
    nic_w32(E1000_TDBAH, (uint32_t)(txp >> 32));
    nic_w32(E1000_TDLEN, NUM_TX_DESC * 16U);
    nic_w32(E1000_TDH, 0);
    nic_w32(E1000_TDT, 0);
    nic_w32(0x3820, 0);
    nic_w32(0x382C, 0);
    nic_w32(E1000_TXDCTL, 0x01410000U);
    nic_w32(0x3928,       0x01410000U);
    nic_w32(E1000_TARC0, (nic_r32(E1000_TARC0) & ~0x7FFU) | 0x00200403U);
    nic_w32(0x3940, nic_r32(0x3940) | 1U);
    nic_w32(E1000_TIPG, 0x00602008U);
    g_tx_cur = 0;

    nic_w32(E1000_RCTL, (1U << 1) | (1U << 3) | (1U << 4) | (1U << 15) | (1U << 26));
    (void)nic_r32(E1000_STATUS);
    nic_w32(E1000_RDT, NUM_RX_DESC - 1U);

    nic_w32(E1000_TCTL, 0x3103F0FAU);
    (void)nic_r32(E1000_STATUS);

    puts_raw("[NIC] 82579LM UP MAC=");
    for (int i = 0; i < 6; i++) { if (i) puts_raw(":"); put_hex(g_my_mac[i], 2); }
    puts_raw("\n");
    return 0;
}

static void nic_send(const void *frame, uint16_t len) {
    uint32_t idx = g_tx_cur;
    uint8_t *buf = g_tx_bufs + (size_t)idx * PKT_BUF_SZ;
    memcpy(buf, frame, len);
    g_tx_ring[idx].addr = (uint64_t)buf;
    g_tx_ring[idx].length = len;
    g_tx_ring[idx].cso = 0;
    g_tx_ring[idx].css = 0;
    g_tx_ring[idx].special = 0;
    g_tx_ring[idx].status = 0;
    g_tx_ring[idx].cmd = 0x01 | 0x02 | 0x08;
    mfence();
    g_tx_cur = (idx + 1U) & (NUM_TX_DESC - 1U);
    for (int k = 0; k < 2000; k++) {
        if (!(nic_r32(0x05B54) & 0x01000000U)) break;
        __asm__ volatile ("pause");
    }
    nic_w32(E1000_TDT, g_tx_cur);
    for (uint32_t spin = 0; spin < 5000000U; spin++) {
        if (g_tx_ring[idx].status & 1U) break;
    }
}

static uint16_t ip_checksum(const uint8_t *hdr, int len) {
    uint32_t sum = 0;
    for (int i = 0; i < len; i += 2) {
        sum += ((uint32_t)hdr[i] << 8) | (uint32_t)hdr[i + 1];
    }
    while (sum >> 16) sum = (sum & 0xFFFFU) + (sum >> 16);
    return (uint16_t)(~sum);
}

/* ============================================================================
 * M92P_BITNET_V1 Real LLM Engine (atg-radix 5t/B + int8 tied emb/lm_head)
 * ============================================================================ */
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
        __m128i b0 = _mm_loadl_epi64((const __m128i *)(w + i));
        __m128i b1 = _mm_loadl_epi64((const __m128i *)(w + i + 8));
        __m128i lo0 = _mm_cvtepi8_epi32(b0);
        __m128i hi0 = _mm_cvtepi8_epi32(_mm_srli_si128(b0, 4));
        __m256 wf0 = _mm256_insertf128_ps(_mm256_castps128_ps256(_mm_cvtepi32_ps(lo0)), _mm_cvtepi32_ps(hi0), 1);
        acc0 = _mm256_add_ps(acc0, _mm256_mul_ps(wf0, _mm256_loadu_ps(x + i)));

        __m128i lo1 = _mm_cvtepi8_epi32(b1);
        __m128i hi1 = _mm_cvtepi8_epi32(_mm_srli_si128(b1, 4));
        __m256 wf1 = _mm256_insertf128_ps(_mm256_castps128_ps256(_mm_cvtepi32_ps(lo1)), _mm_cvtepi32_ps(hi1), 1);
        acc1 = _mm256_add_ps(acc1, _mm256_mul_ps(wf1, _mm256_loadu_ps(x + i + 8)));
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

/* E19. Decode one finite-rank history on the target, with no external state.
   11*(j+k) + (n-j) <= 3060 bits. Arithmetic is unsigned, little endian. */
#define ID19 0x193a0001u
#define WORDS19 96
typedef struct { uint32_t limb[WORDS19]; } big19;
static int less19(const big19 *a,const big19 *b){
    for(int i=WORDS19-1;i>=0;i--)
        if(a->limb[i]!=b->limb[i])return a->limb[i]<b->limb[i];
    return 0;
}
static void subtract19(big19 *a,const big19 *b){
    uint64_t borrow=0;
    for(int i=0;i<WORDS19;i++){
        uint64_t x=a->limb[i],y=b->limb[i]+borrow;
        a->limb[i]=(uint32_t)(x-y);
        borrow=x<y;
    }
}
static void multiply19(big19 *a,uint32_t k){
    uint64_t carry=0;
    for(int i=0;i<WORDS19;i++){
        uint64_t next=(uint64_t)a->limb[i]*k+carry;
        a->limb[i]=(uint32_t)next;
        carry=next>>32;
    }
}
static uint32_t divide19(big19 *a,uint32_t k){
    uint64_t rem=0;
    for(int i=WORDS19-1;i>=0;i--){
        uint64_t next=(rem<<32)|a->limb[i];
        a->limb[i]=(uint32_t)(next/k);
        rem=next%k;
    }
    return (uint32_t)rem;
}
static int bits19(const big19 *a){
    for(int i=WORDS19-1;i>=0;i--)if(a->limb[i])
        return i*32+32-__builtin_clz(a->limb[i]);
    return 0;
}
static void choose19(big19 *a,int n,int k){
    memset(a,0,sizeof(*a));
    if(k<0||n<k)return;
    a->limb[0]=1;
    if(k>n-k)k=n-k;
    for(int i=1;i<=k;i++){
        multiply19(a,(uint32_t)(n-k+i));
        divide19(a,(uint32_t)i);
    }
}
static uint32_t word19(const uint8_t *p){
    return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
typedef struct {
    uint16_t ids[256],other[256];
    int n,j;
} decoded19;

static int decode19(const uint8_t *file,uint32_t len,decoded19 *d){
    if(len<16||len>400 || word19(file)!=0x01393145u || word19(file+4)!=g_model_crc)return 0;
    int n=file[8],j=file[9],k=file[10],end=file[11];
    if(j>n||k>n-j||end>n||(k?end<j+k:end!=j))return 0;
    big19 rank={{0}},capacity,one={{1}};
    if(k)choose19(&capacity,end-j-1,k-1);
    else choose19(&capacity,0,0);
    for(int i=0;i<k;i++)multiply19(&capacity,2047);
    for(unsigned i=0;i<len-16;i++)rank.limb[i/4]|=(uint32_t)file[12+i]<<(8*(i%4));
    d->ids[0]=0;
    d->n=n;d->j=j;
    for(int i=1;i<=j;i++)d->ids[i]=(uint16_t)divide19(&rank,2048);
    if(!less19(&rank,&capacity))return 0;
    subtract19(&capacity,&one);
    if((unsigned)((11*j+bits19(&capacity)+7)/8)!=len-16)return 0;
    memset(d->other,0xff,sizeof(d->other));
    if(!k)return bits19(&rank)==0;
    uint16_t digits[256];
    for(int i=k-1;i>=0;i--)digits[i]=(uint16_t)divide19(&rank,2047);
    d->other[end]=digits[k-1];
    /* Below the known last correction, remaining positions are a ranked subset.
       C(x-1,i)=C(x,i)*(x-i)/x, C(x-1,i-1)=C(x,i)*i/x. */
    int x=end-j-2;
    big19 c;
    choose19(&c,x,k-1);
    for(int i=k-1;i>0;i--){
        while(less19(&rank,&c)){
            if(x<i)return 0;
            multiply19(&c,(uint32_t)(x-i));divide19(&c,(uint32_t)x);
            x--;
        }
        if(x<i-1||x+j+1>=end)return 0;
        subtract19(&rank,&c);
        d->other[x+j+1]=digits[i-1];
        if(i>1){
            multiply19(&c,(uint32_t)i);divide19(&c,(uint32_t)x);
            x--;
        }
    }
    return bits19(&rank)==0;
}

static uint32_t restore19(const uint8_t *file,uint32_t len,int predict){
    decoded19 d;
    if(!g_model_ready||!decode19(file,len,&d)||(predict&&d.n>=255))return BAD18;
    if(replay18(d.ids,d.j,4)!=(uint32_t)d.j)return BAD18;
    for(int i=d.j+1;i<=d.n;i++){
        uint32_t pred=llm_forward_step(d.ids[i-1],1);
        uint32_t alt=d.other[i];
        if(pred>=2048u){g_pos=0;return BAD18;}
        d.ids[i]=(uint16_t)(alt==65535u?pred:alt+(alt>=pred));
    }
    uint8_t check[400+512];
    memcpy(check,file,len-4);
    for(int i=0;i<=d.n;i++){
        check[len-4+2*i]=(uint8_t)d.ids[i];
        check[len-3+2*i]=(uint8_t)(d.ids[i]>>8);
    }
    if(crc32_ieee(check,len-4+2*(d.n+1))!=word19(file+len-4)){
        g_pos=0;
        return BAD18;
    }
    return predict?llm_forward_step(d.ids[d.n],1):d.ids[d.n];
}

static uint32_t top_two19(uint32_t token){
    if(!g_model_ready||token>=2048u||g_pos>=255u)return BAD18;
    uint32_t first=llm_forward_step(token,1),second=0;
    float val=-1.e30f;
    for(uint32_t v=0;v<LLM_VOCAB;v++) if(v!=first){
        float score=dot_i8_f32_384(g_emb_i8+(size_t)v*LLM_D,g_h)*g_emb_sc[v];
        if(score>val){val=score;second=v;}
    }
    return first|(second<<11);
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

/* ============================================================================
 * Raw Ethernet IPv4/UDP Protocol (Magic "2BAI" / "2BOK", Port 9292)
 * ============================================================================ */
typedef struct __attribute__((packed)) {
    uint32_t magic;
    uint32_t seq;
    uint32_t op;
    uint32_t arg0;
    uint32_t arg1;
    uint32_t arg2;
} req_t;

typedef struct __attribute__((packed)) {
    uint32_t magic;
    uint32_t seq;
    uint32_t op;
    uint32_t result;
    uint64_t compute_cycles;
    uint64_t compute_ns;
    uint64_t rapl_pkg_nj;
    uint64_t rapl_pp0_nj;
} rep_t;

static uint8_t g_tx_frame[128] __attribute__((aligned(64)));

static void send_arp_reply(const uint8_t *rx_pkt) {
    uint8_t *f = g_tx_frame;
    memset(f, 0, 60);
    memcpy(f + 0, rx_pkt + 6, 6);
    memcpy(f + 6, g_my_mac, 6);
    f[12] = 0x08; f[13] = 0x06;
    f[14] = 0x00; f[15] = 0x01;
    f[16] = 0x08; f[17] = 0x00;
    f[18] = 6;    f[19] = 4;
    f[20] = 0x00; f[21] = 0x02;
    memcpy(f + 22, g_my_mac, 6);
    memcpy(f + 28, g_my_ip, 4);
    memcpy(f + 32, rx_pkt + 22, 6);
    memcpy(f + 38, rx_pkt + 28, 4);
    nic_send(f, 60);
}

static void send_udp_reply(const uint8_t *rx_pkt, const rep_t *rep) {
    uint8_t *f = g_tx_frame;
    memcpy(f + 0, rx_pkt + 6, 6);
    memcpy(f + 6, g_my_mac, 6);
    f[12] = 0x08; f[13] = 0x00;

    uint16_t udp_len = (uint16_t)(8 + sizeof(rep_t));
    uint16_t ip_len  = (uint16_t)(20 + udp_len);

    uint8_t *ip = f + 14;
    ip[0] = 0x45; ip[1] = 0x00;
    ip[2] = (uint8_t)(ip_len >> 8); ip[3] = (uint8_t)(ip_len & 0xFFU);
    ip[4] = rx_pkt[18]; ip[5] = rx_pkt[19];
    ip[6] = 0x40; ip[7] = 0x00;
    ip[8] = 64;   ip[9] = 17;
    ip[10] = 0;   ip[11] = 0;
    if (rx_pkt[33] == 255) {
        memcpy(ip + 12, g_my_ip, 4);
    } else {
        memcpy(ip + 12, rx_pkt + 30, 4);
    }
    memcpy(ip + 16, rx_pkt + 26, 4);
    uint16_t csum = ip_checksum(ip, 20);
    ip[10] = (uint8_t)(csum >> 8);
    ip[11] = (uint8_t)(csum & 0xFFU);

    uint8_t *udp = f + 34;
    udp[0] = rx_pkt[36]; udp[1] = rx_pkt[37];
    udp[2] = rx_pkt[34]; udp[3] = rx_pkt[35];
    udp[4] = (uint8_t)(udp_len >> 8); udp[5] = (uint8_t)(udp_len & 0xFFU);
    udp[6] = 0; udp[7] = 0;

    memcpy(f + 42, rep, sizeof(rep_t));
    nic_send(f, (uint16_t)(42 + sizeof(rep_t)));
}

__attribute__((section(".text.entry")))
void kmain(void) {
    uint32_t bar0 = pci_read32(0, 22, 3, 0x10);
    g_uart_port = (uint16_t)(bar0 & 0xFFFCU);

    uint64_t pinfo = rdmsr(0xCE);
    uint64_t base_ratio = (pinfo >> 8) & 0xFFULL;
    if (base_ratio >= 8 && base_ratio <= 60) g_tsc_mhz = base_ratio * 100ULL;
    g_rapl_esu = (uint32_t)((rdmsr(0x606) >> 8) & 0x1F);

    puts_raw("\n====================================================================\n");
    puts_raw("=== E19 M92p ZERO-OS REAL BITNET b1.58 LLM SERVER (M92P_BITNET_V1)   ===\n");
    puts_raw("====================================================================\n");

    if (nic_init_82579lm() != 0) {
        puts_raw("=== NODE_FAIL ===\n");
        return;
    }
    init_llm_buffers();
    init_replay();
    puts_raw("LLM_NODE_READY IP=10.92.0.10 UDP:9292 (0 OS, 0 TCP, 0 interrupts)\n");

    uint64_t rpc_total = 0;
    int running = 1;

    while (running) {
        volatile e1000_rx_desc_t *d = &g_rx_ring[g_rx_cur];
        if (!(d->status & 1U)) {
            __asm__ volatile ("pause");
            continue;
        }
        uint16_t len = d->length;
        const uint8_t *pkt = g_rx_bufs + (size_t)g_rx_cur * PKT_BUF_SZ;

        uint16_t etype = (uint16_t)(((uint16_t)pkt[12] << 8) | pkt[13]);

        if (etype == 0x0806 && len >= 42 && pkt[20] == 0x00 && pkt[21] == 0x01) {
            if (pkt[38] == g_my_ip[0] && pkt[39] == g_my_ip[1] &&
                pkt[40] == g_my_ip[2] && pkt[41] == g_my_ip[3]) {
                send_arp_reply(pkt);
            }
        } else if (etype == 0x0800 && len >= 42 + sizeof(req_t) && pkt[23] == 17) {
            uint16_t dport = (uint16_t)(((uint16_t)pkt[36] << 8) | pkt[37]);
            if (dport == 9292) {
                const req_t *req = (const req_t *)(pkt + 42);
                if (req->magic == 0x32424149U) {
                    rep_t rep;
                    rep.magic = 0x32424F4BU;
                    rep.seq   = req->seq;
                    rep.op    = req->op;
                    rep.result = 0;

                    uint64_t t0  = rdtsc_fast();
                    uint64_t ep0 = rdmsr(0x611) & 0xFFFFFFFFULL;
                    uint64_t ec0 = rdmsr(0x639) & 0xFFFFFFFFULL;

                    if (req->op == 1) {
                        /* OP_PING */
                        rep.result = req->arg0 ^ 0x2B2B2B2BU;
                    } else if (req->op == 10) {
                        /* OP_LOAD_CHUNK: arg0=offset, arg1=chunk_len, payload follows req_t */
                        uint32_t off = req->arg0;
                        uint32_t clen = req->arg1;
                        if (off + clen <= LLM_MAX_RAW && (uint32_t)len >= 42U + sizeof(req_t) + clen) {
                            memcpy(g_raw_buf + off, pkt + 42 + sizeof(req_t), clen);
                            rep.result = off + clen;
                        } else {
                            rep.result = 0xFFFFFFFFU;
                        }
                    } else if (req->op == 11) {
                        /* OP_LOAD_COMMIT: arg0=total_len */
                        ws->calibrated=0;ws->saved_n=BAD18;
                        rep.result = commit_loaded_model(req->arg0);
                    } else if (req->op == 12) {
                        /* OP_LLM_RESET */
                        g_pos = 0;
                        rep.result = (uint32_t)g_model_ready;
                    } else if (req->op == 13) {
                        /* OP_LLM_STEP: arg0=tok_id, arg1=compute_logits(0/1) */
                        rep.result = llm_forward_step(req->arg0, (int)req->arg1);
                    } else if (req->op == 14) {
                        /* OP_LLM_STATUS */
                        rep.result = g_model_ready ? g_model_crc : 0U;
                    } else if (req->op == 15) {
                        /* OP_LLM_BURST: arg0=first_tok, arg1=max_new, arg2=eos_id -> streams each token via UDP! */
                        uint32_t tok = req->arg0;
                        uint32_t max_new = req->arg1;
                        uint32_t eos_id = req->arg2;
                        if (max_new > 240U) max_new = 240U;
                        for (uint32_t k = 0; k < max_new; k++) {
                            uint64_t st0 = rdtsc_fast();
                            uint64_t sep0 = rdmsr(0x611) & 0xFFFFFFFFULL;
                            uint64_t sec0 = rdmsr(0x639) & 0xFFFFFFFFULL;
                            uint32_t nxt = llm_forward_step(tok, 1);
                            uint64_t st1 = rdtsc_fast();
                            uint64_t sep1 = rdmsr(0x611) & 0xFFFFFFFFULL;
                            uint64_t sec1 = rdmsr(0x639) & 0xFFFFFFFFULL;
                            rep_t srep;
                            srep.magic = 0x32424F4BU;
                            srep.seq   = req->seq + k;
                            srep.op    = 15;
                            srep.result = nxt;
                            srep.compute_cycles = st1 - st0;
                            srep.compute_ns     = ((st1 - st0) * 1000ULL) / g_tsc_mhz;
                            srep.rapl_pkg_nj    = (((sep1 - sep0) & 0xFFFFFFFFULL) * 1000000000ULL) >> g_rapl_esu;
                            srep.rapl_pp0_nj    = (((sec1 - sec0) & 0xFFFFFFFFULL) * 1000000000ULL) >> g_rapl_esu;
                            send_udp_reply(pkt, &srep);
                            if (nxt == eos_id || nxt == 0xFFFFFFFFU || g_pos >= LLM_MAX_SEQ - 1U) break;
                            tok = nxt;
                        }
                        goto done_rpc;
                    } else if (req->op >= 20 && req->op <= 27) {
                        rep.result = dispatch18(req->op,req->arg0,req->arg1,req->arg2,
                          pkt+42+sizeof(req_t),len-42-sizeof(req_t));
                    } else if (req->op == 28 || req->op == 29) {
                        uint32_t sz=req->arg0;
                        rep.result = (sz <= len-42-sizeof(req_t)) ?
                            restore19(pkt+42+sizeof(req_t),sz,req->op==29) : BAD18;
                    } else if (req->op == 30) {
                        rep.result = ID19;
                    } else if (req->op == 31) {
                        rep.result = top_two19(req->arg0);
                    } else if (req->op == 99) {
                        rep.result = (uint32_t)rpc_total;
                        running = 0;
                    }

                    uint64_t t1  = rdtsc_fast();
                    uint64_t ep1 = rdmsr(0x611) & 0xFFFFFFFFULL;
                    uint64_t ec1 = rdmsr(0x639) & 0xFFFFFFFFULL;

                    uint64_t dcyc = t1 - t0;
                    uint64_t dpkg = (ep1 - ep0) & 0xFFFFFFFFULL;
                    uint64_t dpp0 = (ec1 - ec0) & 0xFFFFFFFFULL;

                    rep.compute_cycles = dcyc;
                    rep.compute_ns     = (dcyc * 1000ULL) / g_tsc_mhz;
                    rep.rapl_pkg_nj    = (dpkg * 1000000000ULL) >> g_rapl_esu;
                    rep.rapl_pp0_nj    = (dpp0 * 1000000000ULL) >> g_rapl_esu;

                    send_udp_reply(pkt, &rep);
done_rpc:
                    rpc_total++;
                }
            }
        }

        d->status = 0;
        mfence();
        uint32_t old = g_rx_cur;
        g_rx_cur = (g_rx_cur + 1U) & (NUM_RX_DESC - 1U);
        nic_w32(E1000_RDT, old);
    }
    puts_raw("=== LLM_NODE_DONE ===\n");
}

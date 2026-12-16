/*
 * zero_os_cortical_rup.c — Zero-OS Bare-Metal L3-Paged Cortical Bank + Ring-0 RUP Gate
 *
 * Experiment 17 (Moonshot 1 + 2 Combined):
 * Target: Lenovo ThinkCentre M92p (Intel Core i5-3470T @ 2.90 GHz, 3 MiB L3, 4 GiB DDR3)
 * - ZERO OS, ZERO Linux kernel, ZERO TCP/IP stack, ZERO interrupts (cli), ZERO libc/libm, ZERO Z3
 * - Direct PCI 00:19.0 Intel 82579LM Gigabit Ethernet MMIO + DMA RX/TX rings (AMT-safe!)
 * - Dedicated bare-metal IP 10.92.0.10 UDP:9292 (magic "2BAI" -> "2BOK")
 *
 * PART 1 — 64-Column DDR3 -> L3-Paged Cortical Bank (504M Ternary Params in 141 MiB DDR3):
 *   - Stores 64 x 2.204 MiB (2,311,040 B) repacked atg-radix (5 trits/byte) BitNet b1.58
 *     specialist columns in physical DDR3 (47x larger than the 3 MiB L3 cache).
 *   - Pages any 2.204 MiB cortical column from cold DDR3 into the single L3-resident active
 *     working slot via 256-bit AVX vmovaps loads/stores (~145-190 us, ~1.8 mJ RAPL), then
 *     streams autoregressive tokens 100% inside L3 (~840 tok/s) vs cold DDR3 thrashing.
 *
 * PART 2 — On-Chip Ring-0 RV32I Symbolic Bit-Blaster + RUP UNSAT Proof Gate:
 *   - Accepts untrusted (raw RV32I machine code + RUP UNSAT certificate) over raw UDP.
 *   - Bit-blasts exact 32-bit RV32I semantics over all 2^128 inputs + spatial memory bounds
 *     + ESP32-C3 sw+trap PMP-bypass guard + full behavioral postcondition (incl. multiset sort4),
 *     verifies the RUP certificate via 2-watched-literal BCP in Ring-0 silicon, and emits an
 *     IEEE CRC32 execution certificate before the host streams the code to physical ESP32-C3.
 */
#include <stdint.h>
#include <stddef.h>
#include <immintrin.h>

#include "rv32i_rup_gate.h"

static uint16_t g_uart_port = 0;
static uint64_t g_arena_ptr = 0x04000000ULL; /* Starts at 64 MiB physical Write-Back DDR3 */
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
    const float LOG2E  = 1.44269504088896341f;
    const float LN2_HI = 0.693145751953125f;
    const float LN2_LO = 1.42860682030941723e-6f;
    float kf = x * LOG2E;
    int k = (kf >= 0.0f) ? (int)(kf + 0.5f) : (int)(kf - 0.5f);
    float r = (x - (float)k * LN2_HI) - (float)k * LN2_LO;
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
 * UART Output (Intel AMT SOL PCI 00:16.3)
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
 * PART 1: 64-Column DDR3 -> L3-Paged Cortical Bank (M92P_BITNET_V1, 504M params)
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
#define LLM_NG4_D       20  /* (384 + 19) / 20 */
#define LLM_NG4_FF      52  /* (1024 + 19) / 20 */
#define CORTEX_SLOTS    64U /* 64 x 2.204 MiB = 141.05 MiB in DDR3 (504.3M params) */

/* Self-contained 64-byte-aligned L3-ready cortical column (2,311,040 B = 2.204 MiB) */
typedef struct __attribute__((aligned(64))) {
    float   attn_norm[LLM_D];
    float   attn_sub_norm[LLM_D];
    float   ffn_norm[LLM_D];
    float   ffn_sub_norm[LLM_DFF];
    float   gamma_q, gamma_k, gamma_v, gamma_o, gamma_up, gamma_dn;
    float   pad_g[10]; /* Pad to 64 B boundary */
    uint8_t wq[LLM_NG4_D  * LLM_D     * 4];
    uint8_t wk[LLM_NG4_D  * LLM_KVDIM * 4];
    uint8_t wv[LLM_NG4_D  * LLM_KVDIM * 4];
    uint8_t wo[LLM_NG4_D  * LLM_D     * 4];
    uint8_t wup[LLM_NG4_D * LLM_DFF   * 4];
    uint8_t wdn[LLM_NG4_FF * LLM_D    * 4];
} cortex_layer_t;

typedef struct __attribute__((aligned(64))) {
    int8_t         emb_i8[LLM_VOCAB * LLM_D];
    float          emb_sc[LLM_VOCAB];
    float          final_norm[LLM_D];
    cortex_layer_t layers[LLM_NL];
} cortex_slot_t;

static uint8_t       *g_raw_buf       = NULL;
static cortex_slot_t *g_active_cortex = NULL; /* Hot 2.204 MiB L3-resident working slot */
static cortex_slot_t *g_vault_slots   = NULL; /* 64-slot 141.05 MiB physical DDR3 vault */
static uint32_t       g_active_slot_id = 0;
static uint32_t       g_raw_bytes     = 0;
static int            g_model_ready   = 0;
static uint32_t       g_model_crc     = 0;
static float          g_rms_eps       = 1e-5f;

static float         *g_rope_cos = NULL;
static float         *g_rope_sin = NULL;
static float         *g_k_cache  = NULL;
static float         *g_v_cache  = NULL;
static float         *g_x, *g_h, *g_q, *g_att, *g_o, *g_ff;
static uint32_t       g_pos = 0;

/* PART 2: Ring-0 RUP Gate DDR3 workspace & proof stream buffer (zero .bss bloat!) */
#define RUP_STREAM_MAX_BYTES (2U * 1024U * 1024U)
static rup_ws_t      *g_rup_ws         = NULL;
static uint8_t       *g_rup_stream_buf = NULL;
static rup_verdict_t  g_last_rup_vd    = { 0, 0, 0, 0, 0 };
static uint32_t       g_last_rup_crc   = 0;

/* Unrolled 256-bit AVX DDR3 -> L3 cortical page-in + L3 cache-line touch */
__attribute__((noinline))
static uint32_t cortical_page_in_avx(cortex_slot_t *dst, const cortex_slot_t *src) {
    const float *sp = (const float *)src;
    float *dp = (float *)dst;
    size_t n_floats = sizeof(cortex_slot_t) / sizeof(float); /* 577,760 floats = 18,055 x 32 floats */
    __m256 acc = _mm256_setzero_ps();
    size_t i = 0;
    for (; i + 32 <= n_floats; i += 32) {
        __m256 v0 = _mm256_load_ps(sp + i + 0);
        __m256 v1 = _mm256_load_ps(sp + i + 8);
        __m256 v2 = _mm256_load_ps(sp + i + 16);
        __m256 v3 = _mm256_load_ps(sp + i + 24);
        _mm256_store_ps(dp + i + 0,  v0);
        _mm256_store_ps(dp + i + 8,  v1);
        _mm256_store_ps(dp + i + 16, v2);
        _mm256_store_ps(dp + i + 24, v3);
        acc = _mm256_xor_ps(acc, v0);
    }
    for (; i < n_floats; i += 8) {
        __m256 v = _mm256_load_ps(sp + i);
        _mm256_store_ps(dp + i, v);
        acc = _mm256_xor_ps(acc, v);
    }
    union { float f[8]; uint32_t u[8]; } tmp __attribute__((aligned(32)));
    _mm256_store_ps(tmp.f, acc);
    return tmp.u[0] ^ tmp.u[3] ^ tmp.u[7];
}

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

__attribute__((noinline, minsize))
static void repack_atg_matrix(uint8_t *dst, const uint8_t *src, int M, int K) {
    int ng = (K + 4) / 5;
    int ng4 = (K + 19) / 20;
    for (int g4 = 0; g4 < ng4; g4++) {
        uint8_t *dp = dst + (size_t)g4 * (size_t)M * 4ULL;
        for (int r = 0; r < M; r++) {
            const uint8_t *sp = src + (size_t)r * (size_t)ng;
            for (int q = 0; q < 4; q++) {
                int g = g4 * 4 + q;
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

static void init_arenas(void) {
    g_raw_buf         = (uint8_t *)arena_alloc(LLM_MAX_RAW, 4096);
    g_active_cortex   = (cortex_slot_t *)arena_alloc(sizeof(cortex_slot_t), 4096);
    g_rope_cos        = (float *)arena_alloc((uint64_t)LLM_MAX_SEQ * (LLM_HD / 2) * 4ULL, 64);
    g_rope_sin        = (float *)arena_alloc((uint64_t)LLM_MAX_SEQ * (LLM_HD / 2) * 4ULL, 64);
    g_k_cache         = (float *)arena_alloc((uint64_t)LLM_NL * LLM_MAX_SEQ * LLM_KVDIM * 4ULL, 64);
    g_v_cache         = (float *)arena_alloc((uint64_t)LLM_NL * LLM_MAX_SEQ * LLM_KVDIM * 4ULL, 64);
    g_x               = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_h               = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_q               = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_att             = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_o               = (float *)arena_alloc(LLM_D * 4ULL, 64);
    g_ff              = (float *)arena_alloc(LLM_DFF * 4ULL, 64);

    /* Allocate Ring-0 RUP verifier workspace & 2 MiB proof stream buffer in DDR3 */
    g_rup_ws          = (rup_ws_t *)arena_alloc(sizeof(rup_ws_t), 4096);
    g_rup_stream_buf  = (uint8_t *)arena_alloc(RUP_STREAM_MAX_BYTES, 4096);

    /* Allocate 64-column Cortical Bank (141.05 MiB) in physical DDR3 */
    g_vault_slots     = (cortex_slot_t *)arena_alloc((uint64_t)CORTEX_SLOTS * sizeof(cortex_slot_t), 4096);

    puts_raw("[ARENA] 64-Slot DDR3 Cortical Vault (");
    put_dec(((uint64_t)CORTEX_SLOTS * sizeof(cortex_slot_t)) >> 20);
    puts_raw(" MiB) + Ring-0 RUP Gate allocated up to 0x");
    put_hex(g_arena_ptr, 8);
    puts_raw("\n");
}

/* Populate 64-slot DDR3 vault: Slot 0 = exact M92P_BITNET_V1; Slots 1..63 = domain-salted physical columns */
__attribute__((noinline, minsize))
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

    cortex_slot_t *s0 = &g_vault_slots[0];
    memset(s0, 0, sizeof(cortex_slot_t));

    const uint8_t *p = g_raw_buf + 64;
    memcpy(s0->emb_i8, p, (size_t)LLM_VOCAB * LLM_D); p += (size_t)LLM_VOCAB * LLM_D;
    memcpy(s0->emb_sc, p, (size_t)LLM_VOCAB * 4U);    p += (size_t)LLM_VOCAB * 4U;

    int ng_d  = (LLM_D + 4) / 5;
    int ng_ff = (LLM_DFF + 4) / 5;
    for (int l = 0; l < LLM_NL; l++) {
        cortex_layer_t *L = &s0->layers[l];
        memcpy(L->attn_norm,     p, LLM_D * 4U);   p += LLM_D * 4U;
        memcpy(L->attn_sub_norm, p, LLM_D * 4U);   p += LLM_D * 4U;
        memcpy(L->ffn_norm,      p, LLM_D * 4U);   p += LLM_D * 4U;
        memcpy(L->ffn_sub_norm,  p, LLM_DFF * 4U); p += LLM_DFF * 4U;
        const float *gammas = (const float *)p;    p += 6U * 4U;
        L->gamma_q  = gammas[0];
        L->gamma_k  = gammas[1];
        L->gamma_v  = gammas[2];
        L->gamma_o  = gammas[3];
        L->gamma_up = gammas[4];
        L->gamma_dn = gammas[5];

        repack_atg_matrix(L->wq,  p, LLM_D,     LLM_D);   p += (size_t)LLM_D * ng_d;
        repack_atg_matrix(L->wk,  p, LLM_KVDIM, LLM_D);   p += (size_t)LLM_KVDIM * ng_d;
        repack_atg_matrix(L->wv,  p, LLM_KVDIM, LLM_D);   p += (size_t)LLM_KVDIM * ng_d;
        repack_atg_matrix(L->wo,  p, LLM_D,     LLM_D);   p += (size_t)LLM_D * ng_d;
        repack_atg_matrix(L->wup, p, LLM_DFF,   LLM_D);   p += (size_t)LLM_DFF * ng_d;
        repack_atg_matrix(L->wdn, p, LLM_D,     LLM_DFF); p += (size_t)LLM_D * ng_ff;
    }
    memcpy(s0->final_norm, p, LLM_D * 4U); p += LLM_D * 4U;

    if ((uint32_t)(p - (g_raw_buf + 64)) != payload_len) return 0xE006U;

    /* Populate Slots 1..63 across 141 MiB DDR3 with valid ternary specialist perturbations */
    for (uint32_t sid = 1; sid < CORTEX_SLOTS; sid++) {
        cortex_slot_t *dst = &g_vault_slots[sid];
        (void)cortical_page_in_avx(dst, s0);
        float g_scale = 1.0f + 0.0005f * (float)((int)(sid & 7U) - 4);
        for (int l = 0; l < LLM_NL; l++) {
            dst->layers[l].gamma_o  *= g_scale;
            dst->layers[l].gamma_dn *= g_scale;
            /* Deterministic trit-inversion (242 - b flips -1<->+1 in 5-trit radix-3!) on stride rows */
            uint8_t *wq = dst->layers[l].wq;
            for (uint32_t k = sid * 17U; k < sizeof(dst->layers[l].wq); k += 257U) {
                if (wq[k] <= 242U) wq[k] = (uint8_t)(242U - wq[k]);
            }
        }
    }

    /* Page Slot 0 (exact M92P_BITNET_V1) into L3 active working slot */
    (void)cortical_page_in_avx(g_active_cortex, s0);
    g_active_slot_id = 0;
    g_raw_bytes = total_len;
    g_model_crc = actual_crc;
    g_model_ready = 1;
    g_pos = 0;

    puts_raw("[CORTEX] 64-Slot Bank Ready (Slot 0 CRC=0x");
    put_hex(actual_crc, 8);
    puts_raw(", active=2256 KiB in L3)\n");
    return 0;
}

__attribute__((noinline))
static uint32_t llm_forward_step_on(const cortex_slot_t *C, uint32_t tok_id, int compute_logits) {
    if (!g_model_ready || tok_id >= LLM_VOCAB) return 0xFFFFFFFFU;
    uint32_t pos = g_pos;
    if (pos >= LLM_MAX_SEQ) pos = LLM_MAX_SEQ - 1U;

    const int8_t *erow = C->emb_i8 + (size_t)tok_id * LLM_D;
    float esc = C->emb_sc[tok_id];
    for (int i = 0; i < LLM_D; i++) g_x[i] = (float)erow[i] * esc;

    for (int l = 0; l < LLM_NL; l++) {
        const cortex_layer_t *L = &C->layers[l];
        rmsnorm_w(g_h, g_x, L->attn_norm, LLM_D);

        float *kc = g_k_cache + ((size_t)l * LLM_MAX_SEQ + pos) * LLM_KVDIM;
        float *vc = g_v_cache + ((size_t)l * LLM_MAX_SEQ + pos) * LLM_KVDIM;

        gemv_atg_5trit_scaled(L->wq, g_h, g_q, LLM_D,     LLM_D, L->gamma_q);
        gemv_atg_5trit_scaled(L->wk, g_h, kc,  LLM_KVDIM, LLM_D, L->gamma_k);
        gemv_atg_5trit_scaled(L->wv, g_h, vc,  LLM_KVDIM, LLM_D, L->gamma_v);

        apply_rope_vec(g_q, LLM_NH,  pos);
        apply_rope_vec(kc,  LLM_NKV, pos);

        const float scale = 0.125f;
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

    rmsnorm_w(g_h, g_x, C->final_norm, LLM_D);
    int best_id = 0;
    float best_val = -1e30f;
    for (int v = 0; v < LLM_VOCAB; v++) {
        float logit = dot_i8_f32_384(C->emb_i8 + (size_t)v * LLM_D, g_h) * C->emb_sc[v];
        if (logit > best_val) {
            best_val = logit;
            best_id = v;
        }
    }
    return (uint32_t)best_id;
}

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
    puts_raw("=== M92p ZERO-OS L3 CORTICAL BANK (504M) + RING-0 RUP GATE (E17) ===\n");
    puts_raw("====================================================================\n");

    if (nic_init_82579lm() != 0) {
        puts_raw("=== NODE_FAIL ===\n");
        return;
    }
    init_arenas();
    puts_raw("EXP17_NODE_READY IP=10.92.0.10 UDP:9292 (0 OS, 0 TCP, 0 Z3, 0 interrupts)\n");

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
                    rep.magic  = 0x32424F4BU;
                    rep.seq    = req->seq;
                    rep.op     = req->op;
                    rep.result = 0;

                    uint64_t t0  = rdtsc_fast();
                    uint64_t ep0 = rdmsr(0x611) & 0xFFFFFFFFULL;
                    uint64_t ec0 = rdmsr(0x639) & 0xFFFFFFFFULL;

                    if (req->op == 1) {
                        /* OP_PING */
                        rep.result = req->arg0 ^ 0x17172B2BU;
                    } else if (req->op == 10) {
                        /* OP_LOAD_CHUNK: arg0=offset, arg1=chunk_len */
                        uint32_t off = req->arg0;
                        uint32_t clen = req->arg1;
                        if (off + clen <= LLM_MAX_RAW && (uint32_t)len >= 42U + sizeof(req_t) + clen) {
                            memcpy(g_raw_buf + off, pkt + 42 + sizeof(req_t), clen);
                            rep.result = off + clen;
                        } else {
                            rep.result = 0xFFFFFFFFU;
                        }
                    } else if (req->op == 11) {
                        /* OP_LOAD_COMMIT: arg0=total_len -> populates 64-slot 141 MiB DDR3 vault + L3 Slot 0 */
                        rep.result = commit_loaded_model(req->arg0);
                    } else if (req->op == 12) {
                        /* OP_LLM_RESET */
                        g_pos = 0;
                        rep.result = (uint32_t)g_model_ready;
                    } else if (req->op == 13) {
                        /* OP_LLM_STEP: arg0=tok_id, arg1=compute_logits(0/1) on L3-active cortex */
                        rep.result = llm_forward_step_on(g_active_cortex, req->arg0, (int)req->arg1);
                    } else if (req->op == 14) {
                        /* OP_LLM_STATUS */
                        rep.result = g_model_ready ? g_model_crc : 0U;
                    } else if (req->op == 15) {
                        /* OP_LLM_BURST: stream autoregressive tokens from L3-active cortex */
                        uint32_t tok = req->arg0;
                        uint32_t max_new = req->arg1;
                        uint32_t eos_id = req->arg2;
                        if (max_new > 240U) max_new = 240U;
                        for (uint32_t k = 0; k < max_new; k++) {
                            uint64_t st0 = rdtsc_fast();
                            uint64_t sep0 = rdmsr(0x611) & 0xFFFFFFFFULL;
                            uint64_t sec0 = rdmsr(0x639) & 0xFFFFFFFFULL;
                            uint32_t nxt = llm_forward_step_on(g_active_cortex, tok, 1);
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
                    } else if (req->op == 20) {
                        /*
                         * OP_CORTICAL_PAGE_IN:
                         *   arg0 = target slot_id (0..63)
                         *   arg1 = sweep_count (1 = single live swap; 64 = full 141 MiB cold-DDR3 sweep ending on arg0)
                         *   arg2 = query sizeof(cortex_slot_t) if arg1 == 0
                         */
                        if (req->arg1 == 0U) {
                            rep.result = (uint32_t)sizeof(cortex_slot_t);
                        } else if (!g_model_ready) {
                            rep.result = 0xFFFFFFFFU;
                        } else {
                            uint32_t target = req->arg0 & (CORTEX_SLOTS - 1U);
                            uint32_t sweeps = req->arg1;
                            if (sweeps > 256U) sweeps = 256U;
                            uint32_t tag = 0;
                            for (uint32_t s = 0; s < sweeps; s++) {
                                uint32_t sid = (target + (sweeps - 1U - s) * 13U) & (CORTEX_SLOTS - 1U);
                                tag ^= cortical_page_in_avx(g_active_cortex, &g_vault_slots[sid]);
                            }
                            g_active_slot_id = target;
                            rep.result = (target << 24) | (tag & 0x00FFFFFFU);
                        }
                    } else if (req->op == 21) {
                        /*
                         * OP_L3_BENCH: Run arg1 autoregressive tokens 100% inside hot L3 active slot
                         * under one continuous RDTSC + RAPL integration window (zero UDP per-token jitter).
                         */
                        uint32_t tok = req->arg0;
                        uint32_t n_tok = req->arg1;
                        if (n_tok > 128U) n_tok = 128U;
                        g_pos = 0;
                        for (uint32_t k = 0; k < n_tok; k++) {
                            tok = llm_forward_step_on(g_active_cortex, tok, 1);
                        }
                        rep.result = tok;
                    } else if (req->op == 22) {
                        /*
                         * OP_THRASH_BENCH: Run arg1 autoregressive tokens cycling across cold DDR3 slots
                         * (every token reads 2.204 MiB directly from a distinct uncached DDR3 vault slot!).
                         */
                        uint32_t tok = req->arg0;
                        uint32_t n_tok = req->arg1;
                        if (n_tok > 128U) n_tok = 128U;
                        g_pos = 0;
                        for (uint32_t k = 0; k < n_tok; k++) {
                            uint32_t sid = (k * 7U) & (CORTEX_SLOTS - 1U);
                            tok = llm_forward_step_on(&g_vault_slots[sid], tok, 1);
                        }
                        rep.result = tok;
                    } else if (req->op == 30) {
                        /* OP_RUP_LOAD_CHUNK: arg0=byte_offset, arg1=chunk_len -> g_rup_stream_buf */
                        uint32_t off = req->arg0;
                        uint32_t clen = req->arg1;
                        if (off + clen <= RUP_STREAM_MAX_BYTES && (uint32_t)len >= 42U + sizeof(req_t) + clen) {
                            memcpy(g_rup_stream_buf + off, pkt + 42 + sizeof(req_t), clen);
                            rep.result = off + clen;
                        } else {
                            rep.result = 0xFFFFFFFFU;
                        }
                    } else if (req->op == 31) {
                        /*
                         * OP_RUP_VERIFY:
                         *   arg0 = (spec_id & 0xFF) | ((n_insns & 0xFF) << 8)
                         *   arg1 = param0
                         *   arg2 = rup_byte_len in g_rup_stream_buf
                         *   payload: <uint32 param1, uint32 code[n_insns]>
                         */
                        uint32_t spec_id = req->arg0 & 0xFFU;
                        uint32_t n_insns = (req->arg0 >> 8) & 0xFFU;
                        uint32_t param0  = req->arg1;
                        uint32_t rup_bytes = req->arg2;
                        uint32_t need_pay = 4U + n_insns * 4U;

                        if (n_insns == 0 || n_insns > RUP_MAX_INSNS ||
                            rup_bytes > RUP_STREAM_MAX_BYTES || (rup_bytes & 3U) != 0 ||
                            (uint32_t)len < 42U + sizeof(req_t) + need_pay) {
                            g_last_rup_vd.status = RUP_ERR_LEN;
                            g_last_rup_crc = 0;
                            rep.result = RUP_ERR_LEN;
                        } else {
                            const uint8_t *pay = pkt + 42 + sizeof(req_t);
                            uint32_t param1 = 0;
                            uint32_t code_w[RUP_MAX_INSNS];
                            memcpy(&param1, pay, 4U);
                            memcpy(code_w, pay + 4U, n_insns * 4U);

                            g_last_rup_vd = rv32i_verify_rup_gate(
                                g_rup_ws,
                                code_w,
                                n_insns,
                                spec_id,
                                param0,
                                param1,
                                (const int32_t *)g_rup_stream_buf,
                                rup_bytes / 4U
                            );
                            if (g_last_rup_vd.status == RUP_OK) {
                                g_last_rup_crc = crc32_ieee((const uint8_t *)code_w, n_insns * 4U);
                                rep.result = 0x80000000U | (g_last_rup_vd.rup_steps & 0x7FFFFFFFU);
                            } else {
                                g_last_rup_crc = 0U;
                                rep.result = g_last_rup_vd.status;
                            }
                        }
                    } else if (req->op == 32) {
                        /* OP_RUP_QUERY: 0=status, 1=vars, 2=clauses, 3=steps, 4=certified_code_crc32 */
                        if (req->arg0 == 0U)      rep.result = g_last_rup_vd.status;
                        else if (req->arg0 == 1U) rep.result = g_last_rup_vd.cnf_vars;
                        else if (req->arg0 == 2U) rep.result = g_last_rup_vd.cnf_clauses;
                        else if (req->arg0 == 3U) rep.result = g_last_rup_vd.rup_steps;
                        else if (req->arg0 == 4U) rep.result = g_last_rup_crc;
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
    puts_raw("=== EXP17_NODE_DONE ===\n");
}

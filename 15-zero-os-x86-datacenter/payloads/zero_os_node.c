/*
 * zero_os_node.c — Experiment 2: "Datacentrum bez OS"
 * Zero-OS Bare-Metal Intel 82579LM Gigabit Ethernet Compute Node + 10.49M atg-radix Transformer
 *
 * - ZERO OS, ZERO Linux kernel, ZERO Docker, ZERO TCP/IP stack, ZERO interrupts (cli)
 * - Direct PCI 00:19.0 Intel 82579LM MMIO + DMA RX/TX rings (coexists safely with Intel AMT!)
 * - Dedicated bare-metal IP 10.92.0.92 (own 15-line ARP responder — zero overlap with AMT 10.92.0.2!)
 * - Listens on raw Ethernet IPv4/UDP port 9292 (magic "2BAI")
 */
#include <stdint.h>
#include <stddef.h>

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

/* Intel 82579LM (PCI 00:19.0) Registers */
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
#define E1000_GPRC      0x4074
#define E1000_GPTC      0x4080
#define E1000_RNBC      0x40A0
#define E1000_TPR       0x40D0
#define E1000_TPT       0x40D4
#define E1000_RXCSUM    0x5000
#define E1000_RFCTL     0x5008
#define E1000_RAL0      0x5400
#define E1000_RAH0      0x5404
#define E1000_MANC      0x5820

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
    uint32_t pre_cext = nic_r32(E1000_CTRL_EXT);
    uint32_t pre_rctl = nic_r32(E1000_RCTL);
    uint32_t pre_tctl = nic_r32(E1000_TCTL);
    uint32_t pre_rxd  = nic_r32(E1000_RXDCTL);
    uint32_t pre_txd  = nic_r32(E1000_TXDCTL);
    uint32_t pre_tarc = nic_r32(E1000_TARC0);

    puts_raw("[NIC] PRE: CTRL=0x"); put_hex(pre_ctrl, 8);
    puts_raw(" CEXT=0x"); put_hex(pre_cext, 8);
    puts_raw(" RCTL=0x"); put_hex(pre_rctl, 8);
    puts_raw(" TCTL=0x"); put_hex(pre_tctl, 8);
    puts_raw(" RXD=0x"); put_hex(pre_rxd, 8);
    puts_raw(" TXD=0x"); put_hex(pre_txd, 8);
    puts_raw(" TARC0=0x"); put_hex(pre_tarc, 8); puts_raw("\n");

    uint32_t ral = nic_r32(E1000_RAL0);
    uint32_t rah = nic_r32(E1000_RAH0);
    g_my_mac[0] = (uint8_t)(ral & 0xFFU);
    g_my_mac[1] = (uint8_t)((ral >> 8) & 0xFFU);
    g_my_mac[2] = (uint8_t)((ral >> 16) & 0xFFU);
    g_my_mac[3] = (uint8_t)((ral >> 24) & 0xFFU);
    g_my_mac[4] = (uint8_t)(rah & 0xFFU);
    g_my_mac[5] = (uint8_t)((rah >> 8) & 0xFFU);

    /* Clean host-only MAC reset (e1000_reset_hw_ich8lan, NO PHY_RST -> Intel AMT stays 100% alive!) */
    nic_w32(E1000_IMC, 0xFFFFFFFFU);
    nic_w32(E1000_RCTL, 0);
    nic_w32(E1000_TCTL, 0);
    (void)nic_r32(E1000_STATUS);
    delay_ms(10);

    /* Acquire EXTCNF_CTRL SWFLAG (0x00F00 bit 5) if available */
    for (int k = 0; k < 200; k++) {
        uint32_t extcnf = nic_r32(0x00F00);
        nic_w32(0x00F00, extcnf | 0x20U);
        if (nic_r32(0x00F00) & 0x20U) break;
        delay_ms(1);
    }
    /* Intel 82579 errata: PCI config read barrier before CTRL.RST */
    (void)pci_read32(0, 25, 0, 0x00);

    /* Host MAC reset ONLY (bit 26), NO PHY_RST (bit 31), NO immediate MMIO read flush! */
    nic_w32(E1000_CTRL, (pre_ctrl & ~(1U << 31)) | (1U << 26));
    delay_ms(25);

    /* Mask interrupts & re-assert DRV_LOAD + SLU */
    nic_w32(E1000_IMC, 0xFFFFFFFFU);
    (void)nic_r32(E1000_ICR);
    nic_w32(E1000_CTRL_EXT, nic_r32(E1000_CTRL_EXT) | (1U << 28));
    nic_w32(E1000_CTRL, nic_r32(E1000_CTRL) | (1U << 6));
    (void)nic_r32(E1000_STATUS);
    delay_ms(5);

    /* Restore RAL0/RAH0 if needed (usually auto-reloaded from NVM) */
    uint32_t ral2 = nic_r32(E1000_RAL0);
    uint32_t rah2 = nic_r32(E1000_RAH0);
    if ((ral2 | (rah2 & 0xFFFFU)) == 0) {
        nic_w32(E1000_RAL0, ral);
        nic_w32(E1000_RAH0, rah | (1U << 31));
    }

    /* Allocate 4 KiB-aligned DMA rings & buffers */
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

    /* Legacy RX descriptors, no offload */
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

    /* 82579LM post-reset KABGTXD bias (e1000_reset_hw_ich8lan) */
    nic_w32(0x3004, nic_r32(0x3004) | 0x00050000U);

    uint64_t txp = (uint64_t)g_tx_ring;
    nic_w32(E1000_TDBAL, (uint32_t)(txp & 0xFFFFFFFFU));
    nic_w32(E1000_TDBAH, (uint32_t)(txp >> 32));
    nic_w32(E1000_TDLEN, NUM_TX_DESC * 16U);
    nic_w32(E1000_TDH, 0);
    nic_w32(E1000_TDT, 0);
    nic_w32(0x3820, 0);  /* TIDV */
    nic_w32(0x382C, 0);  /* TADV */
    /* 82579LM erratum: TXDCTL(0) and TXDCTL(1) MUST match; GRAN=1, COUNT_DESC=1, WTHRESH=1, no prefetch */
    nic_w32(E1000_TXDCTL, 0x01410000U);
    nic_w32(0x3928,       0x01410000U);
    /* 82579LM TARC0 (bit 10 enable + bit 21 1Gbps speed mode + count=3) & TARC1 bit 0 */
    nic_w32(E1000_TARC0, (nic_r32(E1000_TARC0) & ~0x7FFU) | 0x00200403U);
    nic_w32(0x3940, nic_r32(0x3940) | 1U);
    nic_w32(E1000_TIPG, 0x00602008U);
    g_tx_cur = 0;

    /* Clear stat counters */
    (void)nic_r32(E1000_GPRC); (void)nic_r32(E1000_TPR);
    (void)nic_r32(E1000_GPTC); (void)nic_r32(E1000_TPT); (void)nic_r32(E1000_RNBC);

    /* Enable RX first, THEN publish RDT = NUM_RX_DESC - 1! */
    nic_w32(E1000_RCTL, (1U << 1) | (1U << 3) | (1U << 4) | (1U << 15) | (1U << 26));
    (void)nic_r32(E1000_STATUS);
    nic_w32(E1000_RDT, NUM_RX_DESC - 1U);

    /* Enable TX AFTER TARC0, preserving PXE's RRTHRESH/RTLC/COLD/CT (0x3103F0FA) */
    nic_w32(E1000_TCTL, 0x3103F0FAU);
    (void)nic_r32(E1000_STATUS);

    puts_raw("[NIC] POST: CTRL=0x"); put_hex(nic_r32(E1000_CTRL), 8);
    puts_raw(" STATUS=0x"); put_hex(nic_r32(E1000_STATUS), 8);
    puts_raw(" RCTL=0x"); put_hex(nic_r32(E1000_RCTL), 8);
    puts_raw(" TCTL=0x"); put_hex(nic_r32(E1000_TCTL), 8);
    puts_raw(" TXD=0x"); put_hex(nic_r32(E1000_TXDCTL), 8);
    puts_raw(" TARC0=0x"); put_hex(nic_r32(E1000_TARC0), 8);
    puts_raw(" PBA=0x"); put_hex(nic_r32(0x1000), 8);
    puts_raw(" MAC=");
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
    uint32_t spin = 0;
    for (; spin < 5000000U; spin++) {
        if (g_tx_ring[idx].status & 1U) break;
    }
    static int tx_log = 0;
    if (tx_log < 3) {
        tx_log++;
        puts_raw("  [TX#"); put_dec(tx_log);
        puts_raw(" len="); put_dec(len);
        puts_raw(" dd="); put_dec(g_tx_ring[idx].status & 1U);
        puts_raw(" spin="); put_dec(spin);
        puts_raw(" TDH="); put_dec(nic_r32(E1000_TDH));
        puts_raw(" TDT="); put_dec(nic_r32(E1000_TDT));
        puts_raw("]\n");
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
 * atg-radix 5-Trit/Byte AI Engine
 * ============================================================================ */
static uint64_t g_rng = 0x2B20261215CAFEULL;
static inline uint64_t xorshift64(void) {
    uint64_t x = g_rng;
    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
    g_rng = x;
    return x;
}

__attribute__((noinline))
static void build_trit5_lut(float T[256], float a0, float a1, float a2, float a3, float a4) {
    T[0] = 0.0f;
    T[1] = a0; T[2] = -a0;
    for (int i = 0; i < 3; i++)  { float v = T[i]; T[i + 3]  = v + a1; T[i + 6]   = v - a1; }
    for (int i = 0; i < 9; i++)  { float v = T[i]; T[i + 9]  = v + a2; T[i + 18]  = v - a2; }
    for (int i = 0; i < 27; i++) { float v = T[i]; T[i + 27] = v + a3; T[i + 54]  = v - a3; }
    for (int i = 0; i < 81; i++) { float v = T[i]; T[i + 81] = v + a4; T[i + 162] = v - a4; }
}

__attribute__((noinline))
static void gemv_atg_5trit(const uint8_t *W_atg, const float *x, float *y, int M, int K) {
    for (int r = 0; r < M; r++) y[r] = 0.0f;
    int ng4 = (K + 19) / 20;
    float T0[256] __attribute__((aligned(64)));
    float T1[256] __attribute__((aligned(64)));
    float T2[256] __attribute__((aligned(64)));
    float T3[256] __attribute__((aligned(64)));

    for (int g4 = 0; g4 < ng4; g4++) {
        int base = g4 * 20;
        float xv[20];
        for (int j = 0; j < 20; j++) xv[j] = (base + j < K) ? x[base + j] : 0.0f;
        build_trit5_lut(T0, xv[0],  xv[1],  xv[2],  xv[3],  xv[4]);
        build_trit5_lut(T1, xv[5],  xv[6],  xv[7],  xv[8],  xv[9]);
        build_trit5_lut(T2, xv[10], xv[11], xv[12], xv[13], xv[14]);
        build_trit5_lut(T3, xv[15], xv[16], xv[17], xv[18], xv[19]);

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

static void pack_atg_random(uint8_t *W_atg, int M, int K) {
    int ng4 = (K + 19) / 20;
    for (int g4 = 0; g4 < ng4; g4++) {
        uint8_t *wp = W_atg + (size_t)g4 * (size_t)M * 4ULL;
        for (int r = 0; r < M; r++) {
            for (int q = 0; q < 4; q++) {
                int kb = g4 * 20 + q * 5;
                uint8_t d0 = (kb + 0 < K) ? (uint8_t)(xorshift64() % 3ULL) : 0;
                uint8_t d1 = (kb + 1 < K) ? (uint8_t)(xorshift64() % 3ULL) : 0;
                uint8_t d2 = (kb + 2 < K) ? (uint8_t)(xorshift64() % 3ULL) : 0;
                uint8_t d3 = (kb + 3 < K) ? (uint8_t)(xorshift64() % 3ULL) : 0;
                uint8_t d4 = (kb + 4 < K) ? (uint8_t)(xorshift64() % 3ULL) : 0;
                wp[r * 4 + q] = (uint8_t)(d0 + 3U * d1 + 9U * d2 + 27U * d3 + 81U * d4);
            }
        }
    }
}

static void rmsnorm(float *out, const float *x, int d) {
    float ss = 0.0f;
    for (int i = 0; i < d; i++) ss += x[i] * x[i];
    float inv = 1.0f / hw_sqrtf(ss / (float)d + 1e-5f);
    for (int i = 0; i < d; i++) out[i] = x[i] * inv;
}

#define TF_NL   4
#define TF_D    512
#define TF_DFF  1536
#define TF_SEQ  32

typedef struct {
    uint8_t *wq, *wk, *wv, *wo, *wup, *wdn;
} tf_layer_t;

static uint8_t   *g_gemv_w = NULL;
static float     *g_gemv_x = NULL;
static float     *g_gemv_y = NULL;
static tf_layer_t g_tf[TF_NL];
static float     *g_tf_x, *g_tf_xn, *g_tf_q, *g_tf_kbuf, *g_tf_vbuf, *g_tf_att, *g_tf_o, *g_tf_ff;
static uint32_t   g_tf_pos = 0;

__attribute__((noinline))
static void init_models(void) {
    int ng4_2k = (2048 + 19) / 20;
    g_gemv_w = (uint8_t *)arena_alloc((uint64_t)ng4_2k * 2048ULL * 4ULL, 64);
    g_gemv_x = (float *)arena_alloc(2048ULL * 4ULL, 64);
    g_gemv_y = (float *)arena_alloc(2048ULL * 4ULL, 64);
    pack_atg_random(g_gemv_w, 2048, 2048);

    int ng4_d   = (TF_D + 19) / 20;
    int ng4_dff = (TF_DFF + 19) / 20;
    uint64_t sz_dd = (uint64_t)ng4_d * TF_D * 4ULL;
    uint64_t sz_up = (uint64_t)ng4_d * TF_DFF * 4ULL;
    uint64_t sz_dn = (uint64_t)ng4_dff * TF_D * 4ULL;
    for (int l = 0; l < TF_NL; l++) {
        g_tf[l].wq  = (uint8_t *)arena_alloc(sz_dd, 64); pack_atg_random(g_tf[l].wq,  TF_D, TF_D);
        g_tf[l].wk  = (uint8_t *)arena_alloc(sz_dd, 64); pack_atg_random(g_tf[l].wk,  TF_D, TF_D);
        g_tf[l].wv  = (uint8_t *)arena_alloc(sz_dd, 64); pack_atg_random(g_tf[l].wv,  TF_D, TF_D);
        g_tf[l].wo  = (uint8_t *)arena_alloc(sz_dd, 64); pack_atg_random(g_tf[l].wo,  TF_D, TF_D);
        g_tf[l].wup = (uint8_t *)arena_alloc(sz_up, 64); pack_atg_random(g_tf[l].wup, TF_DFF, TF_D);
        g_tf[l].wdn = (uint8_t *)arena_alloc(sz_dn, 64); pack_atg_random(g_tf[l].wdn, TF_D, TF_DFF);
    }
    g_tf_x    = (float *)arena_alloc(TF_D * 4ULL, 64);
    g_tf_xn   = (float *)arena_alloc(TF_D * 4ULL, 64);
    g_tf_q    = (float *)arena_alloc(TF_D * 4ULL, 64);
    g_tf_kbuf = (float *)arena_alloc((uint64_t)TF_NL * TF_SEQ * TF_D * 4ULL, 64);
    g_tf_vbuf = (float *)arena_alloc((uint64_t)TF_NL * TF_SEQ * TF_D * 4ULL, 64);
    g_tf_att  = (float *)arena_alloc(TF_D * 4ULL, 64);
    g_tf_o    = (float *)arena_alloc(TF_D * 4ULL, 64);
    g_tf_ff   = (float *)arena_alloc(TF_DFF * 4ULL, 64);
    memset(g_tf_kbuf, 0, (size_t)TF_NL * TF_SEQ * TF_D * 4ULL);
    memset(g_tf_vbuf, 0, (size_t)TF_NL * TF_SEQ * TF_D * 4ULL);
    g_tf_pos = 0;

    puts_raw("[AI] Models resident in L3-sized RAM: 2048x2048 GEMV (824 KiB) + 10.49M Transformer (2072 KiB)\n");
}

static uint32_t run_transformer_token(uint32_t token_id, uint32_t reset_kv) {
    if (reset_kv) {
        memset(g_tf_kbuf, 0, (size_t)TF_NL * TF_SEQ * TF_D * 4ULL);
        memset(g_tf_vbuf, 0, (size_t)TF_NL * TF_SEQ * TF_D * 4ULL);
        g_tf_pos = 0;
    }
    uint32_t s = token_id * 2654435761U + 17U;
    for (int i = 0; i < TF_D; i++) {
        s ^= s << 13; s ^= s >> 17; s ^= s << 5;
        g_tf_x[i] = (float)((int)(s % 9U) - 4) * 0.25f;
    }
    uint32_t slot = g_tf_pos % TF_SEQ;
    uint32_t active_seq = (g_tf_pos + 1U < TF_SEQ) ? (g_tf_pos + 1U) : TF_SEQ;

    for (int l = 0; l < TF_NL; l++) {
        rmsnorm(g_tf_xn, g_tf_x, TF_D);
        float *kc = g_tf_kbuf + ((size_t)l * TF_SEQ + slot) * TF_D;
        float *vc = g_tf_vbuf + ((size_t)l * TF_SEQ + slot) * TF_D;
        gemv_atg_5trit(g_tf[l].wq, g_tf_xn, g_tf_q, TF_D, TF_D);
        gemv_atg_5trit(g_tf[l].wk, g_tf_xn, kc,     TF_D, TF_D);
        gemv_atg_5trit(g_tf[l].wv, g_tf_xn, vc,     TF_D, TF_D);

        float scores[TF_SEQ];
        float maxs = -1e30f;
        for (uint32_t j = 0; j < active_seq; j++) {
            const float *ks = g_tf_kbuf + ((size_t)l * TF_SEQ + j) * TF_D;
            float dot = 0.0f;
            for (int i = 0; i < TF_D; i++) dot += g_tf_q[i] * ks[i];
            dot *= 0.0441941738f;
            scores[j] = dot;
            if (dot > maxs) maxs = dot;
        }
        float wsum = 1e-5f;
        for (uint32_t j = 0; j < active_seq; j++) {
            float d = scores[j] - maxs;
            float w = (d > -4.0f) ? (1.0f + 0.25f * d) : 0.0f;
            w = w * w;
            scores[j] = w;
            wsum += w;
        }
        float invw = 1.0f / wsum;
        for (int i = 0; i < TF_D; i++) g_tf_att[i] = 0.0f;
        for (uint32_t j = 0; j < active_seq; j++) {
            float w = scores[j] * invw;
            const float *vs = g_tf_vbuf + ((size_t)l * TF_SEQ + j) * TF_D;
            for (int i = 0; i < TF_D; i++) g_tf_att[i] += w * vs[i];
        }
        gemv_atg_5trit(g_tf[l].wo, g_tf_att, g_tf_o, TF_D, TF_D);
        for (int i = 0; i < TF_D; i++) g_tf_x[i] += g_tf_o[i] * 0.01f;
        rmsnorm(g_tf_xn, g_tf_x, TF_D);
        gemv_atg_5trit(g_tf[l].wup, g_tf_xn, g_tf_ff, TF_DFF, TF_D);
        for (int i = 0; i < TF_DFF; i++) if (g_tf_ff[i] < 0.0f) g_tf_ff[i] = 0.0f;
        gemv_atg_5trit(g_tf[l].wdn, g_tf_ff, g_tf_o, TF_D, TF_DFF);
        for (int i = 0; i < TF_D; i++) g_tf_x[i] += g_tf_o[i] * 0.01f;
    }
    g_tf_pos++;

    int best = 0;
    float bestv = g_tf_x[0];
    for (int i = 1; i < TF_D; i++) {
        if (g_tf_x[i] > bestv) { bestv = g_tf_x[i]; best = i; }
    }
    return (uint32_t)best;
}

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
    /* 14B Eth + 28B ARP = 42B (padded to 60B) */
    uint8_t *f = g_tx_frame;
    memset(f, 0, 60);
    memcpy(f + 0, rx_pkt + 6, 6);     /* dst MAC = requester */
    memcpy(f + 6, g_my_mac, 6);       /* src MAC = M92p MAC */
    f[12] = 0x08; f[13] = 0x06;       /* ARP */
    f[14] = 0x00; f[15] = 0x01;       /* HTYPE Ethernet */
    f[16] = 0x08; f[17] = 0x00;       /* PTYPE IPv4 */
    f[18] = 6;    f[19] = 4;          /* HLEN=6, PLEN=4 */
    f[20] = 0x00; f[21] = 0x02;       /* OPER = Reply (2) */
    memcpy(f + 22, g_my_mac, 6);      /* SHA = our MAC */
    memcpy(f + 28, g_my_ip, 4);       /* SPA = 10.92.0.92 */
    memcpy(f + 32, rx_pkt + 22, 6);   /* THA = requester MAC */
    memcpy(f + 38, rx_pkt + 28, 4);   /* TPA = requester IP */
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
    /* Use 10.92.0.92 if dst was broadcast, else echo dst IP */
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
    puts_raw("=== M92p ZERO-OS ETHERNET COMPUTE NODE (Exp 2: Datacentrum bez OS) ===\n");
    puts_raw("====================================================================\n");

    if (nic_init_82579lm() != 0) {
        puts_raw("=== NODE_FAIL ===\n");
        return;
    }
    init_models();

    puts_raw("NODE_READY IP=10.92.0.10 UDP:9292 (0 OS, 0 TCP, 0 interrupts)\n");

    uint64_t rx_total = 0, rpc_total = 0;
    uint64_t last_hb = rdtsc_fast();
    int hb_cnt = 0;
    int running = 1;

    while (running) {
        volatile e1000_rx_desc_t *d = &g_rx_ring[g_rx_cur];
        if (!(d->status & 1U)) {
            uint64_t now = rdtsc_fast();
            if (rpc_total == 0 && hb_cnt < 5 && (now - last_hb) > (g_tsc_mhz * 2000000ULL)) {
                last_hb = now;
                hb_cnt++;
                puts_raw("  [HB] RDH="); put_dec(nic_r32(E1000_RDH));
                puts_raw(" RDT="); put_dec(nic_r32(E1000_RDT));
                puts_raw(" TDH="); put_dec(nic_r32(E1000_TDH));
                puts_raw(" TDT="); put_dec(nic_r32(E1000_TDT));
                puts_raw(" GPRC="); put_dec(nic_r32(E1000_GPRC));
                puts_raw(" TPR="); put_dec(nic_r32(E1000_TPR));
                puts_raw(" RNBC="); put_dec(nic_r32(E1000_RNBC));
                puts_raw(" GPTC="); put_dec(nic_r32(E1000_GPTC));
                puts_raw(" rx="); put_dec(rx_total);
                puts_raw("\n");
            }
            __asm__ volatile ("pause");
            continue;
        }
        uint16_t len = d->length;
        const uint8_t *pkt = g_rx_bufs + (size_t)g_rx_cur * PKT_BUF_SZ;
        rx_total++;

        uint16_t etype = (uint16_t)(((uint16_t)pkt[12] << 8) | pkt[13]);
        if (rx_total <= 6) {
            puts_raw("  [RX#"); put_dec(rx_total);
            puts_raw(" len="); put_dec(len);
            puts_raw(" st=0x"); put_hex(d->status, 2);
            puts_raw(" err=0x"); put_hex(d->errors, 2);
            puts_raw("] ");
            int dl = (len < 54) ? len : 54;
            for (int k = 0; k < dl; k++) { put_hex(pkt[k], 2); if ((k & 3) == 3) puts_raw(" "); }
            puts_raw("\n");
        }

        /* 1) Handle ARP Who-has 10.92.0.92 */
        if (etype == 0x0806 && len >= 42 && pkt[20] == 0x00 && pkt[21] == 0x01) {
            if (pkt[38] == g_my_ip[0] && pkt[39] == g_my_ip[1] &&
                pkt[40] == g_my_ip[2] && pkt[41] == g_my_ip[3]) {
                send_arp_reply(pkt);
                puts_raw("  [ARP] Replied 10.92.0.10 -> M92p MAC\n");
            }
        }
        /* 2) Handle IPv4 UDP:9292 with magic "2BAI" */
        else if (etype == 0x0800 && len >= 42 + sizeof(req_t) && pkt[23] == 17) {
            uint16_t dport = (uint16_t)(((uint16_t)pkt[36] << 8) | pkt[37]);
            if (dport == 9292) {
                const req_t *req = (const req_t *)(pkt + 42);
                if (req->magic == 0x32424149U) {
                    rep_t rep;
                    rep.magic = 0x32424F4BU;
                    rep.seq   = req->seq;
                    rep.op    = req->op;
                    rep.result = 0;

                    uint64_t t0 = rdtsc_fast();
                    uint64_t ep0 = rdmsr(0x611) & 0xFFFFFFFFULL;
                    uint64_t ec0 = rdmsr(0x639) & 0xFFFFFFFFULL;

                    if (req->op == 1) {
                        rep.result = req->arg0 ^ 0x2B2B2B2BU;
                    } else if (req->op == 2) {
                        uint32_t s = req->arg0 * 2654435761U + 1U;
                        for (int i = 0; i < 2048; i++) {
                            s ^= s << 13; s ^= s >> 17; s ^= s << 5;
                            g_gemv_x[i] = (float)((int)(s % 9U) - 4);
                        }
                        gemv_atg_5trit(g_gemv_w, g_gemv_x, g_gemv_y, 2048, 2048);
                        int32_t sum = 0;
                        for (int i = 0; i < 2048; i++) sum += (int32_t)g_gemv_y[i];
                        rep.result = (uint32_t)sum;
                    } else if (req->op == 3) {
                        rep.result = run_transformer_token(req->arg0, req->arg1);
                    } else if (req->op == 99) {
                        rep.result = (uint32_t)rpc_total;
                        running = 0;
                    }

                    uint64_t t1 = rdtsc_fast();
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
                    rpc_total++;

                    if (rpc_total <= 5 || req->op == 99) {
                        puts_raw("  [RPC #"); put_dec(rpc_total);
                        puts_raw("] op="); put_dec(req->op);
                        puts_raw(" seq="); put_dec(req->seq);
                        puts_raw(" res="); put_dec(rep.result);
                        puts_raw(" cpu_us="); put_dec(rep.compute_ns / 1000ULL);
                        puts_raw("\n");
                    }
                }
            }
        }

        d->status = 0;
        mfence();
        uint32_t old = g_rx_cur;
        g_rx_cur = (g_rx_cur + 1U) & (NUM_RX_DESC - 1U);
        nic_w32(E1000_RDT, old);
    }

    puts_raw("=== NODE_DONE rx_frames="); put_dec(rx_total);
    puts_raw(" rpcs="); put_dec(rpc_total); puts_raw(" ===\n");
}

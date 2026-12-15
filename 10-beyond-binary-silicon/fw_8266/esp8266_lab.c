/* Bare-metal ESP8266EX (Xtensa LX106 @ 80 MHz, 26 MHz XTAL) RAM-only crystal & timing firmware.
 * Zero OS, zero SDK, zero flash writes. Loaded directly into IRAM/DRAM via ROM load_ram.
 */
#include <stdint.h>
#include <stddef.h>

extern void rom_i2c_writeReg(unsigned block, unsigned host, unsigned reg, unsigned value);
extern void ets_update_cpu_frequency(unsigned mhz);
extern void ets_wdt_disable(void);
extern uint32_t _bss_start[], _bss_end[];

#define REG(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define UART(off) REG(0x60000000u + (off))
#define MUX(off)  REG(0x60000800u + (off))
#define MHZ       80u

static inline uint32_t rd_ccount(void) {
    uint32_t v;
    __asm__ volatile ("rsr %0, ccount" : "=a"(v));
    return v;
}

static inline void feed_wdt(void) {
    REG(0x60000914u) = 0x73u;
}

static void delay_cycles(uint32_t cyc) {
    uint32_t t0 = rd_ccount();
    while ((uint32_t)(rd_ccount() - t0) < cyc) {
        feed_wdt();
    }
}

static uint8_t uart_rx_u8(void) {
    for (;;) {
        if ((UART(0x1Cu) & 0xFFu) != 0u) {
            return (uint8_t)(UART(0x00u) & 0xFFu);
        }
        feed_wdt();
    }
}

static uint32_t uart_rx_u32(void) {
    uint32_t b0 = uart_rx_u8();
    uint32_t b1 = uart_rx_u8();
    uint32_t b2 = uart_rx_u8();
    uint32_t b3 = uart_rx_u8();
    return b0 | (b1 << 8) | (b2 << 16) | (b3 << 24);
}

static void uart_tx_u8(uint8_t b) {
    while (((UART(0x1Cu) >> 16) & 0xFFu) >= 120u) {
        feed_wdt();
    }
    UART(0x00u) = (uint32_t)b;
}

static void uart_tx_bytes(const uint8_t *buf, uint32_t len) {
    for (uint32_t i = 0; i < len; ++i) {
        uart_tx_u8(buf[i]);
    }
}

static void uart_tx_u32(uint32_t v) {
    uart_tx_u8((uint8_t)(v & 0xFFu));
    uart_tx_u8((uint8_t)((v >> 8) & 0xFFu));
    uart_tx_u8((uint8_t)((v >> 16) & 0xFFu));
    uart_tx_u8((uint8_t)((v >> 24) & 0xFFu));
}

static inline uint32_t xorshift32(uint32_t *st) {
    uint32_t x = *st;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *st = x;
    return x;
}

static uint32_t crc32_update(uint32_t crc, uint8_t b) {
    crc ^= (uint32_t)b;
    for (int i = 0; i < 8; ++i) {
        crc = (crc >> 1) ^ (0xEDB88320u & (uint32_t)(-(int32_t)(crc & 1u)));
    }
    return crc;
}

/* Phase-locked 80 MHz (26 MHz XTAL) crystal beacon emitter */
static void cmd_beacon(void) {
    uint32_t n_beacons = uart_rx_u32();
    uint32_t interval_cyc = uart_rx_u32();
    uint32_t target = rd_ccount();
    for (uint32_t seq = 0; seq < n_beacons; ++seq) {
        if (seq > 0u) {
            target += interval_cyc;
            while ((int32_t)(rd_ccount() - target) < 0) {
                feed_wdt();
            }
        }
        uint32_t now = rd_ccount();
        uart_tx_u32(0x30314342u); /* "BC10" */
        uart_tx_u32(seq);
        uart_tx_u32(now);
    }
}

/* Non-binary pulse-interval / timing modulation transmitter */
static void cmd_timing_tx(void) {
    uint32_t n_syms = uart_rx_u32();
    uint32_t base_cyc = uart_rx_u32();
    uint32_t step_cyc = uart_rx_u32();
    uint8_t alpha = uart_rx_u8();
    uint32_t seed = uart_rx_u32();
    if (alpha < 2u) alpha = 2u;

    uint32_t st = seed ? seed : 0x12345678u;
    uint32_t crc = 0xFFFFFFFFu;

    uint32_t t0 = rd_ccount();
    uint32_t prev = t0;
    uart_tx_u8(0x55u); /* Sync pulse t=0 */

    for (uint32_t k = 0; k < n_syms; ++k) {
        uint8_t sym = (uint8_t)(xorshift32(&st) & ((uint32_t)alpha - 1u));
        crc = crc32_update(crc, sym);
        uint32_t gap = base_cyc + (uint32_t)sym * step_cyc;
        uint32_t target = prev + gap;
        while ((int32_t)(rd_ccount() - target) < 0) {
            feed_wdt();
        }
        prev = target;
        uart_tx_u8(0xAAu);
    }
    uint32_t total_cyc = rd_ccount() - t0;
    delay_cycles(20u * 1000u * MHZ); /* 20 ms quiet guard */
    uart_tx_u32(0x30314D54u); /* "TM10" */
    uart_tx_u32(total_cyc);
    uart_tx_u32(crc ^ 0xFFFFFFFFu);
}

/* Classical binary framing baseline over 115200-baud UART */
static void cmd_binary_tx(void) {
    uint32_t n_bytes = uart_rx_u32();
    uint32_t seed = uart_rx_u32();
    uint32_t st = seed ? seed : 0x12345678u;
    uint32_t crc = 0xFFFFFFFFu;

    uint32_t t0 = rd_ccount();
    uart_tx_u32(0x30315246u); /* "FR10" */
    uart_tx_u32(n_bytes);
    for (uint32_t i = 0; i < n_bytes; ++i) {
        uint8_t b = (uint8_t)(xorshift32(&st) & 0xFFu);
        crc = crc32_update(crc, b);
        uart_tx_u8(b);
    }
    /* Wait for TX FIFO to drain for fair wire-completion cycle count */
    while (((UART(0x1Cu) >> 16) & 0xFFu) != 0u) {
        feed_wdt();
    }
    uint32_t tx_cyc = rd_ccount() - t0;
    uart_tx_u32(crc ^ 0xFFFFFFFFu);
    uart_tx_u32(tx_cyc);
}

void boot(void) {
    for (uint32_t *p = _bss_start; p < _bss_end; ++p) {
        *p = 0u;
    }
    ets_wdt_disable();
    /* Lock 26 MHz XTAL PLL to 80 MHz CPU clock */
    rom_i2c_writeReg(103u, 4u, 1u, 0x88u);
    rom_i2c_writeReg(103u, 4u, 2u, 0x91u);
    ets_update_cpu_frequency(MHZ);
    feed_wdt();

    /* Configure UART0 TX/RX pins at 115200 baud (8N1) */
    MUX(0x14u) &= ~0x130u;
    MUX(0x18u) &= ~0x130u;
    UART(0x14u) = (80000000u + 57600u) / 115200u;
    UART(0x20u) = 0x1Cu | (3u << 17);
    UART(0x20u) = 0x1Cu;
    delay_cycles(20u * 1000u * MHZ);

    for (;;) {
        uint8_t cmd = uart_rx_u8();
        if (cmd == (uint8_t)'P') {
            static const uint8_t tag[4] = {'8', '2', '6', '6'};
            uart_tx_bytes(tag, 4u);
            uart_tx_u32(rd_ccount());
        } else if (cmd == (uint8_t)'B') {
            cmd_beacon();
        } else if (cmd == (uint8_t)'T') {
            cmd_timing_tx();
        } else if (cmd == (uint8_t)'F') {
            cmd_binary_tx();
        }
    }
}

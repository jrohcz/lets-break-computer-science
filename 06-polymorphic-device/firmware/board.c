/* IdeaSpark ESP8266MOD, 26 MHz crystal. Only this file knows the hardware. */
#include "receiver.h"

extern void rom_i2c_writeReg(unsigned block, unsigned host, unsigned reg, unsigned value);
extern void ets_update_cpu_frequency(unsigned mhz);
extern void ets_wdt_disable(void);
extern uint32_t _bss_start[], _bss_end[];

#define REG(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define UART(off) REG(0x60000000u + (off))
#define GPIO(off) REG(0x60000300u + (off))
#define MUX(off)  REG(0x60000800u + (off))
#define RTC(word) REG(0x60000700u + (word) * 4u)
#define SDA (1u << 12)
#define SCL (1u << 14)
#define LED (1u << 2)
#define OLED_ADDR 0x3cu
#define MHZ 80u

static inline uint32_t cycles(void) {
    uint32_t value;
    __asm__ volatile ("rsr %0, ccount" : "=a"(value));
    return value;
}

static inline void feed(void) { REG(0x60000914u) = 0x73; }

static void delay_us(uint32_t us) {
    uint32_t start = cycles();
    while (cycles() - start < us * MHZ) {}
}

/* Deadlines stay within 20 s of the preceding one, below half a CCOUNT wrap. */
static uint32_t deadline;

void io_epoch(void) { deadline = cycles(); }

void io_wait(uint32_t ms) {
    deadline += ms * MHZ * 1000u;
    while ((int32_t)(deadline - cycles()) > 0) {
        feed();
        delay_us(10);
    }
}

int io_read(uint32_t within_ms) {
    while (cycles() - deadline < within_ms * MHZ * 1000u) {
        if (UART(0x1c) & 255)
            return (int)(UART(0) & 255u);
        feed();
    }
    return -1;
}

void io_write(const char *text) {
    /* Only short constant status lines, one session < 128 FIFO bytes in total. */
    while (*text)
        UART(0) = (uint8_t)*text++;
}

void io_led(bool on) { GPIO(on ? 0x08 : 0x04) = LED; }

/* GPIO output latch stays low. Release by disabling the output driver. */
static inline void low(uint32_t bits) { GPIO(0x10) = bits; }
static inline void release(uint32_t bits) { GPIO(0x14) = bits; }
static inline bool high(uint32_t bit) { return (GPIO(0x18) & bit) != 0; }

static bool clock_high(void) {
    release(SCL);
    uint32_t start = cycles();
    while (!high(SCL))
        if (cycles() - start > 100 * MHZ)
            return false;
    delay_us(5);
    return true;
}

static bool byte_out(uint8_t byte) {
    for (unsigned mask = 128; mask; mask >>= 1) {
        if (byte & mask)
            release(SDA);
        else
            low(SDA);
        delay_us(5);
        if (!clock_high())
            return false;
        low(SCL);
    }
    release(SDA);
    delay_us(5);
    if (!clock_high())
        return false;
    bool ack = !high(SDA);
    low(SCL);
    return ack;
}

bool io_bus(bool data, const uint8_t *bytes, size_t size) {
    uint32_t start = cycles();
    uint32_t budget = MHZ * (600u + 170u * (uint32_t)size);
    release(SDA);
    if (!clock_high() || !high(SDA))
        return false;
    low(SDA);
    delay_us(5);
    low(SCL);
    bool ok = byte_out(OLED_ADDR << 1) && byte_out(data ? 0x40 : 0x00);
    for (size_t i = 0; ok && i < size; ++i) {
        feed();
        ok = byte_out(bytes[i]) && cycles() - start <= budget;
    }
    low(SCL | SDA);
    delay_us(5);
    if (!clock_high())
        ok = false;
    release(SDA);
    delay_us(5);
    return ok;
}

void io_sleep(void) {
    /* Let the final UART stop bit leave. No D0-to-RST wire is needed. */
    uint32_t start = cycles();
    while (((UART(0x1c) >> 16) & 255) && cycles() - start < 10000 * MHZ) {}
    delay_us(200);
    ets_wdt_disable();
    /* RTC sequence and nominal tick rate: Arduino issue 6007, comment 578811346.
       The RTC alarm is ~1 h. Without GPIO16 wired to RST it cannot reboot us. */
    RTC(4) = 0;
    RTC(17) = 4;
    RTC(1) = RTC(7) + 5;
    RTC(6) = 8;
    RTC(2) = 1u << 20;
    delay_us(10);
    RTC(39) = 0x11;
    RTC(40) = 3;
    RTC(0) &= 0xfcfu;
    RTC(1) = RTC(7) + 632812500u;
    RTC(16) = 0x7f;
    RTC(2) = 1u << 20;
    /* Terminal hardware idle. No return to the interpreter. */
    for (;;)
        __asm__ volatile ("memw\n\twaiti 0" ::: "memory");
}

void boot(void) {
    for (uint32_t *p = _bss_start; p < _bss_end; ++p)
        *p = 0;
    rom_i2c_writeReg(103, 4, 1, 0x88);
    rom_i2c_writeReg(103, 4, 2, 0x91);
    ets_update_cpu_frequency(MHZ);
    feed();
    MUX(0x14) &= ~0x130u;
    MUX(0x18) &= ~0x130u;
    UART(0x14) = (80000000u + 57600u) / 115200u;
    UART(0x20) = 0x1c | (3u << 17);
    UART(0x20) = 0x1c;
    release(SDA | SCL);
    GPIO(0x08) = SDA | SCL;
    MUX(0x04) = (MUX(0x04) & ~0x130u) | 0xb0u;
    MUX(0x0c) = (MUX(0x0c) & ~0x130u) | 0xb0u;
    io_led(false);
    MUX(0x38) &= ~0x130u;
    GPIO(0x10) = LED;
    delay_us(20000);
    (void)pd_session();
}

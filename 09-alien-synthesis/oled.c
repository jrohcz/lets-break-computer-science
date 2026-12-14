/* Link the unchanged boot, UART and conservative bus routines from 06.
   This translation unit supplies a different session, loaded into RAM only. */
#include "board.c"

static uint8_t frame[1024];

static void number(uint32_t n) {
    static const unsigned powers[] = {
        1000000000,100000000,10000000,1000000,100000,10000,1000,100,10,1
    };
    char buf[12]; buf[0] = 32;
    unsigned pos = 1;
    for (unsigned i = 0; i < 10; ++i) {
        char digit = '0';
        while (n >= powers[i]) {
            n -= powers[i];
            ++digit;
        }
        if (pos > 1 || digit != '0' || i == 9) buf[pos++] = digit;
    }
    buf[pos] = 0; io_write(buf);
}

static inline bool rise(void) {
    release(SCL);
    if (!high(SCL)) {
        uint32_t t = cycles();
        while (!high(SCL))
            if (cycles() - t > 100 * MHZ) return false;
    }
    return true;
}

static inline void pad(unsigned n) {
    while (n--) __asm__ volatile ("nop");
}

/* 1 ACK, 0 NACK, -1 clock timeout */
static int send_fast(unsigned byte, unsigned gap) {
    for (unsigned mask = 128; mask; mask >>= 1) {
        if (byte & mask) release(SDA);
        else low(SDA);
        pad(gap);
        if (!rise()) return -1;
        pad(gap);
        low(SCL);
    }
    release(SDA);
    pad(gap);
    if (!rise()) return -1;
    pad(gap);
    bool ack = !high(SDA);
    low(SCL);
    return ack;
}

static bool transfer(unsigned gap, bool probe) {
    if (gap == 99 && !probe) return io_bus(true, frame, sizeof frame);
    release(SDA);
    if (!clock_high() || !high(SDA)) return false;
    low(SDA);
    delay_us(5);
    low(SCL);
    int ack = send_fast((OLED_ADDR + probe) << 1, gap);
    bool ok = probe ? ack == 0 : (ack == 1 && send_fast(0x40, gap) == 1);
    for (unsigned i = 0; !probe && ok && i < sizeof frame; ++i)
        ok = send_fast(frame[i], gap) == 1;
    low(SCL);
    low(SDA);
    delay_us(5);
    if (!clock_high()) ok = false;
    release(SDA);
    delay_us(5);
    return ok && high(SDA);
}

enum pd_status pd_session(void) {
    const uint8_t setup[] = {
        0xae, 0xd5, 0x80, 0xa8, 63, 0xd3, 0, 0x40, 0x8d, 0x14,
        0x20, 0, 0xa1, 0xc8, 0xda, 0x12, 0x81, 0x7f, 0xd9, 0xf1,
        0xdb, 0x40, 0xa4, 0xa6, 0x2e, 0x21, 0, 127, 0x22, 0, 7
    };
    const uint8_t on[] = {0xaf}, off[] = {0xae, 0x8d, 0x10};
    const unsigned gaps[] = {99, 32, 16, 8, 4, 2, 1, 0};
    delay_us(300000);
    io_write("\nOLED9\n");
    bool ok = io_bus(false, setup, sizeof setup) &&
              io_bus(true, frame, sizeof frame) && io_bus(false, on, 1);
    for (unsigned k = 0; ok && k < sizeof gaps / sizeof gaps[0]; ++k) {
        unsigned count = gaps[k] == 99 ? 8 : (gaps[k] ? 64 : 512);
        unsigned sent = 0, bus = 0;
        delay_us(10000);
        if (gaps[k] != 99 && !transfer(gaps[k], true)) {
            io_write("PROBE FAIL\n");
            ok = false;
            break;
        }
        uint32_t start = cycles();
        for (; sent < count; ++sent) {
            feed();
            /* Moving diagonal stripes. Horizontal mode wraps after 8 pages. */
            for (unsigned i = 0; i < sizeof frame; ++i)
                frame[i] = (uint8_t)(0x0707u >> ((i + sent) & 7));
            uint32_t t = cycles();
            if (!transfer(gaps[k], false)) {
                ok = false;
                break;
            }
            bus += cycles() - t;
        }
        uint32_t total = cycles() - start;
        io_write("ROW");
        number(gaps[k]); number(sent); number(bus); number(total);
        io_write(ok ? " OK\n" : " FAIL\n");
    }
    bool dark = io_bus(false,off,sizeof off);
    io_write(ok && dark ? "END OK\n" : "END FAIL\n");
    io_sleep();
    return PD_OK;
}

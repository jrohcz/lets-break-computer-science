/* QEMU sim/lx106 has RAM and a CPU, no ESP8266 ROM, RTC or peripherals.
   The receiver is compiled separately, unchanged. No simulation code in flash. */
#include "receiver.h"
#include "fixture.h" /* generated input[] = verified job + GO */

static _Noreturn void finish(int status) {
    __asm__ volatile ("movi a2, 1\n\tmov a3, %0\n\tsimcall"
                      : : "a"(status) : "a2", "a3", "memory");
    __builtin_unreachable();
}

static void write_trace(const void *src, size_t n) {
    __asm__ volatile ("movi a2, 4\n\tmovi a3, 1\n\tmov a4, %0\n\tmov a5, %1\n\tsimcall"
                      : : "a"(src), "a"(n) : "a2", "a3", "a4", "a5", "memory");
}

#define assert(expr) do { if (!(expr)) finish(99); } while (0)
#include "panel.h"

static void sample(bool sleep) {
    const uint8_t header[] = {(uint8_t)now, (uint8_t)(now >> 8), panel, led, sleep};
    write_trace(header, sizeof header);
    write_trace(pixels, sizeof pixels);
}

static size_t pos;
void io_epoch(void) { now = 0; }
int io_read(uint32_t within_ms) {
    (void)within_ms;
    return pos < sizeof input ? input[pos++] : -1;
}
void io_write(const char *text) { (void)text; }
void io_wait(uint32_t ms) { sample(false); now += ms; }
void io_sleep(void) { assert(!pump && !led && !panel); sample(true); }

/* In the flash build this division is provided by mask ROM. */
unsigned __udivsi3(unsigned a, unsigned b) {
    assert(b && a <= 132);
    unsigned q = 0;
    while (a >= b) { a -= b; ++q; }
    return q;
}

void boot(void) {
    extern uint32_t _bss_start[], _bss_end[];
    for (uint32_t *p = _bss_start; p < _bss_end; ++p)
        *p = 0;
    finish(pd_session());
}

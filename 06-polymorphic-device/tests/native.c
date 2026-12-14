/* A byte-level UART and an independent model of the SSD1306 address counter.
   Compile this in place of board.c, never in the flash image. */
#include "receiver.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "panel.h"

static FILE *trace;

static void sample(bool sleep) {
    if (!trace)
        return;
    unsigned char header[] = {
        (unsigned char)now, (unsigned char)(now >> 8), panel, led, sleep
    };
    assert(fwrite(header, 1, sizeof header, trace) == sizeof header);
    assert(fwrite(pixels, 1, sizeof pixels, trace) == sizeof pixels);
}

void io_epoch(void) { now = 0; }
int io_read(uint32_t within_ms) {
    assert(within_ms == 20000 || within_ms == 10000);
    return getchar();
}

void io_write(const char *text) {
    if (strcmp(text, "PD6 BAD\n") == 0)
        assert(!traffic); /* no OLED traffic, even initialization, for bad packets */
    fputs(text, stdout);
    fflush(stdout);
}

void io_wait(uint32_t ms) {
    sample(false);
    now += ms;
    assert(now <= 60000);
}

void io_sleep(void) {
    assert(!panel && !led && !pump);
    sample(true);
}

int main(int argc, char **argv) {
    if (argc > 1) {
        trace = fopen(argv[1], "wb");
        assert(trace);
    }
    fail_bus = argc > 2 && !strcmp(argv[2], "nack");
    int rc = pd_session();
    if (trace)
        assert(fclose(trace) == 0);
    return rc;
}

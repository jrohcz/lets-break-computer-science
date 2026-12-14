#include "receiver.h"

enum { SET = 1, WAIT = 2, REPEAT = 3, FILL = 16, SLEEP = 255,
       MAX_MS = 60000, POWER_MW = 2625, MAX_UJ = 165000000 };

static unsigned le16(const uint8_t *p) {
    return p[0] | ((unsigned)p[1] << 8);
}

static uint32_t checksum(const uint8_t *p, size_t n) {
    uint32_t crc = UINT32_MAX;
    for (size_t i = 0; i < n; ++i) {
        crc ^= p[i];
        for (unsigned k = 0; k < 8; ++k)
            crc = (crc >> 1) ^ ((crc & 1u) ? 0xedb88320u : 0u);
    }
    return ~crc;
}

static size_t packet_size(const uint8_t *p) {
    unsigned code = le16(p + 4);
    if (p[0] != 'P' || p[1] != 'D' || p[2] != '6' || p[3] != 1 ||
        code < 12 || code > PD_CODE || code % 4 != 0)
        return 0;
    return PD_HEADER + code + PD_FRAME + PD_CRC;
}

bool pd_valid(const uint8_t *p, size_t len) {
    if (!p || len < PD_HEADER || len != packet_size(p))
        return false;
    const uint8_t *end = p + len - PD_CRC;
    if (checksum(p, len - PD_CRC) != (le16(end) | ((uint32_t)le16(end + 2) << 16)))
        return false;

    const uint8_t *code = p + PD_HEADER;
    const unsigned size = le16(p + 4);
    const uint8_t *tail = code + size - 8;
    unsigned passes = tail[1];
    if (tail[-4] != WAIT || tail[0] != REPEAT || !passes || passes > 32 ||
        tail[2] || tail[3] || tail[4] != SLEEP || tail[5] || tail[6] || tail[7] ||
        (size / 4 - 1) * passes + 1 > 1024)
        return false;

    /* Count costs in ms, never multiply an untrusted time by power. */
    unsigned period = 0, cost = 1, work = 1;
    for (const uint8_t *w = code; w < tail; w += 4) {
        if (w[0] == WAIT) {
            unsigned ms = le16(w + 1);
            if (w[3] || ms < 50 || ms > 20000 || work + 1 > ms)
                return false;
            period += ms;
            cost += ms + 1;
            work = 0;
        } else if (w[0] == SET) {
            if (w[1] > 3 || w[2] || w[3])
                return false;
            cost += 2;
            work += 2;
        } else if (w[0] >= FILL && w[0] <= FILL + 3) {
            unsigned n = w[2];
            if (!n || (w[1] & 127u) + n > 128)
                return false;
            unsigned ms = 3 + (n + 4) / 5;
            cost += ms;
            work += ms;
        } else {
            return false;
        }
    }
    return passes * period <= MAX_MS && passes * cost + 50 <= MAX_UJ / POWER_MW;
}

/* SSD1306 horizontal addressing. Keep the display dark until GO. */
static bool open_panel(const uint8_t *frame) {
    static const uint8_t setup[] = {
        0xae, 0xd5, 0x80, 0xa8, 63, 0xd3, 0, 0x40, 0x8d, 0x14,
        0x20, 0, 0xa1, 0xc8, 0xda, 0x12, 0x81, 0x7f, 0xd9, 0xf1,
        0xdb, 0x40, 0xa4, 0xa6, 0x2e, 0x21, 0, 127, 0x22, 0, 7
    };
    return io_bus(false, setup, sizeof setup) && io_bus(true, frame, PD_FRAME);
}

static bool stripe(uint8_t *frame, const uint8_t *w) {
    unsigned off = (w[0] - FILL) * 256u + w[1];
    uint8_t x = off % 128, page = off / 128, n = w[2];
    const uint8_t addr[] = {0x21, x, (uint8_t)(x + n - 1), 0x22, page, page};
    for (unsigned j = 0; j < n; ++j)
        frame[off + j] = w[3];
    return io_bus(false, addr, sizeof addr) && io_bus(true, frame + off, n);
}

static enum pd_status execute(const uint8_t *code, uint8_t *frame) {
    unsigned left = frame[-7]; /* REPEAT count, just before the framebuffer */
    unsigned pc = 0;
    for (unsigned steps = 0; steps < 1024; ++steps) {
        const uint8_t *w = code + 4 * pc++;
        switch (w[0]) {
        case SET: {
            uint8_t mode = (w[1] & 1) ? 0xaf : 0xae;
            if (!io_bus(false, &mode, 1))
                return PD_OLED;
            io_led((w[1] & 2) != 0);
            break;
        }
        case WAIT:
            io_wait(le16(w + 1));
            break;
        case FILL: case FILL + 1: case FILL + 2: case FILL + 3:
            if (!stripe(frame, w))
                return PD_OLED;
            break;
        case REPEAT:
            if (--left)
                pc = 0;
            break;
        case SLEEP:
            return PD_OK;
        default:
            return PD_BAD;
        }
    }
    return PD_BAD;
}

enum pd_status pd_run(uint8_t *raw, size_t size) {
    if (!pd_valid(raw, size))
        return PD_BAD;
    const uint8_t *code = raw + PD_HEADER;
    uint8_t *frame = raw + PD_HEADER + le16(raw + 4);
    enum pd_status rc = PD_OLED;
    if (open_panel(frame)) {
        io_write("PD6 ARMED\n");
        io_epoch();
        if (io_read(10000) == 'G') {
            io_epoch();
            io_write("PD6 RUN\n");
            rc = execute(code, frame);
        } else {
            rc = PD_TIMEOUT;
        }
    }
    io_led(false);
    static const uint8_t off[] = {0xae, 0x8d, 0x10};
    if (!io_bus(false, off, sizeof off))
        rc = PD_OLED;
    return rc;
}

static enum pd_status receive(void) {
    static uint8_t packet[PD_MAX];
    io_write("PD6 READY\n");
    io_epoch();
    size_t expected = PD_HEADER;
    for (size_t i = 0; i < expected; ++i) {
        int ch = io_read(20000);
        if (ch < 0)
            return PD_TIMEOUT;
        packet[i] = (uint8_t)ch;
        if (i + 1 == PD_HEADER) {
            expected = packet_size(packet);
            if (expected == 0)
                return PD_BAD;
        }
    }
    return pd_run(packet, expected);
}

enum pd_status pd_session(void) {
    enum pd_status rc = receive();
    switch (rc) {
    case PD_OK:      io_write("PD6 DONE\n"); break;
    case PD_OLED:    io_write("PD6 OLED\n"); break;
    case PD_TIMEOUT: io_write("PD6 TIMEOUT\n"); break;
    default:         io_write("PD6 BAD\n"); break;
    }
    io_sleep();
    return rc; /* only the native mock returns */
}

/* Independent horizontal SSD1306 address counter shared by both test targets. */
#ifndef PD6_TEST_PANEL_H
#define PD6_TEST_PANEL_H
static bool panel, led, horizontal, pump, fail_bus;
static unsigned x, page, x0, x1, p0, p1, now, traffic;
static unsigned char pixels[PD_FRAME];

bool io_bus(bool data, const uint8_t *bytes, size_t count) {
    ++traffic;
    if (fail_bus)
        return false;
    assert(count > 0);
    for (size_t i = 0; i < count; ++i) {
        uint8_t value = bytes[i];
        if (data) {
            assert(horizontal && pump && page <= p1 && x <= x1);
            pixels[page * 128 + x] = value;
            if (++x > x1) {
                x = x0;
                if (++page > p1)
                    page = p0;
            }
        } else {
            switch (value) {
            case 0x21:
                assert(i + 2 < count);
                x = x0 = bytes[++i]; x1 = bytes[++i];
                assert(x0 <= x1 && x1 < 128);
                break;
            case 0x22:
                assert(i + 2 < count);
                page = p0 = bytes[++i]; p1 = bytes[++i];
                assert(p0 <= p1 && p1 < 8);
                break;
            case 0xae: panel = false; break;
            case 0xaf: assert(pump); panel = true; break;
            case 0x20:
                assert(i + 1 < count);
                horizontal = bytes[++i] == 0;
                break;
            case 0x8d:
                assert(i + 1 < count);
                pump = bytes[++i] == 0x14;
                break;
            case 0xa8: case 0xd5: case 0xd3: case 0xda: case 0x81:
            case 0xd9: case 0xdb:
                ++i;
                assert(i < count);
                break;
            case 0x40: case 0xa1: case 0xc8: case 0xa4: case 0xa6: case 0x2e:
                break;
            default:
                assert(0 && "unexpected SSD1306 command");
            }
        }
    }
    return true;
}

void io_led(bool on) { led = on; }
#endif

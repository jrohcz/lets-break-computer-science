"""These are the only components that know about appointments or breathing."""
from machine import SIZE, WIDTH, assemble, fill, outputs, wait

# A small, original row-major bitmap alphabet, 5 x 7 except for punctuation.
FONT = {
    "0": [14, 17, 17, 17, 17, 17, 14],
    "1": [4, 12, 20, 4, 4, 4, 31],
    "4": [2, 6, 10, 18, 31, 2, 2],
    "6": [14, 16, 16, 30, 17, 17, 14],
    ":": [0, 3, 3, 0, 3, 3, 0],
    "A": [14, 17, 17, 31, 17, 17, 17],
    "C": [15, 16, 16, 16, 16, 16, 15],
    "D": [30, 17, 17, 17, 17, 17, 30],
    "E": [31, 16, 16, 30, 16, 16, 31],
    "H": [17, 17, 17, 31, 17, 17, 17],
    "K": [17, 18, 20, 24, 20, 18, 17],
    "N": [17, 25, 21, 21, 21, 19, 17],
    "S": [15, 16, 16, 14, 1, 1, 30],
    "U": [17, 17, 17, 17, 17, 17, 14],
    "V": [17, 17, 17, 17, 17, 10, 4],
    "Y": [17, 17, 10, 4, 4, 4, 4],
    "Z": [31, 1, 2, 4, 8, 16, 31],
    "s": [0, 0, 15, 16, 14, 1, 30],
    " ": [0] * 7,
}


class Screen:
    def __init__(self):
        self.data = bytearray(SIZE)

    def rect(self, x, y, w=1, h=1):
        if not (0 <= x < x + w <= WIDTH and 0 <= y < y + h <= 64):
            raise ValueError("outside screen")
        for row in range(y, y + h):
            for col in range(x, x + w):
                self.data[(row // 8) * WIDTH + col] |= 1 << (row % 8)

    def label(self, center, top, text, scale=1):
        widths = [2 if ch in ": " else 5 for ch in text]
        x = center - ((sum(widths) + len(text) - 1) * scale // 2)
        for ch, width in zip(text, widths):
            base = {"Á": "A", "Ý": "Y", "Ů": "U"}.get(ch, ch)
            if ch in "ÁÝ":
                self.rect(x + 2, top - 2)
                self.rect(x + 3, top - 3)
            elif ch == "Ů":
                self.rect(x + 2, top - 4)
                self.rect(x + 1, top - 3)
                self.rect(x + 3, top - 3)
                self.rect(x + 2, top - 2)
            for row, bits in enumerate(FONT[base]):
                for col in range(width):
                    if bits & (1 << (width - 1 - col)):
                        self.rect(x + col * scale, top + row * scale, scale, scale)
            x += (width + 1) * scale


def meeting() -> bytes:
    screen = Screen()
    screen.label(64, 7, "SCHŮZKA")
    screen.rect(12, 10, 22)
    screen.rect(94, 10, 22)
    screen.label(64, 22, "14:00", 4)
    code = (fill(7, 12, 104, 0x3C) + outputs(True, True) + wait(250)
            + fill(7, 12, 104, 0) + outputs(True, False) + wait(1250))
    return assemble(bytes(screen.data), code, 4)


def breathe() -> bytes:
    screen = Screen()
    screen.label(32, 13, "NÁDECH")
    screen.label(96, 13, "VÝDECH")
    screen.rect(63, 10, 1, 10)
    screen.rect(2, 30, 1, 12)
    screen.rect(125, 30, 1, 12)
    for x in range(4, 125, 10):
        screen.rect(x, 43, 1, 3 if x % 30 == 4 else 1)
    screen.label(32, 52, "4 s")
    screen.label(96, 52, "6 s")
    for x, direction in [(10, 1), (74, -1)]:
        screen.rect(x, 52, 1, 7)
        for d in (1, 2, 3):
            y = (52 if direction > 0 else 58) + d * direction
            screen.rect(x - d, y)
            screen.rect(x + d, y)
    # 8 * 15 = 12 * 10 = 120 pixels. End each pass with a clear bar.
    code = fill(0, 78, 36, 0) + fill(0, 14, 36, 0x30) + outputs(True, True)
    for x in range(4, 124, 15):
        code += fill(4, x, 15, 0xFF) + wait(500)
    code += fill(0, 14, 36, 0) + fill(0, 78, 36, 0x30) + outputs(True, False)
    for x in range(114, 3, -10):
        code += fill(4, x, 10, 0) + wait(500)
    return assemble(bytes(screen.data), code, 6)


INTENTS = {"meeting": meeting, "breathe": breathe}

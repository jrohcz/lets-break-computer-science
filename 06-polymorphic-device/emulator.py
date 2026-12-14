"""Reference interpreter. A sample is the stable output for one WAIT, or terminal sleep."""
from dataclasses import dataclass

from machine import FILL, LED, PANEL, REPEAT, SET, SLEEP, WAIT, WIDTH
from verify import prove


@dataclass(frozen=True)
class Sample:
    at_ms: int
    on: bool
    led: bool
    asleep: bool
    ram: bytes

    def pixel(self, x: int, y: int) -> bool:
        if not (0 <= x < WIDTH and 0 <= y < 64):
            raise IndexError("outside panel")
        return self.on and bool(self.ram[(y >> 3) * WIDTH + x] & (1 << (y & 7)))


def emulate(raw: bytes) -> list[Sample]:
    proof = prove(raw)
    words = proof.packet.words()
    remaining = words[-2][1]
    ram = bytearray(proof.packet.frame)
    panel = led = False
    pc = now = 0
    samples = []
    for _ in range(proof.steps):
        op, a, b, c = words[pc]
        pc += 1
        if op == SET:
            panel, led = bool(a & PANEL), bool(a & LED)
        elif op == WAIT:
            samples.append(Sample(now, panel, led, False, bytes(ram)))
            now += a + 256 * b
        elif FILL <= op <= FILL + 3:
            start = (op - FILL) * 256 + a
            ram[start:start + b] = bytes([c]) * b
        elif op == REPEAT:
            remaining -= 1
            if remaining:
                pc = 0
        elif op == SLEEP:
            if now != proof.duration_ms:
                raise RuntimeError("timeline mismatch")
            samples.append(Sample(now, False, False, True, bytes(ram)))
            return samples
        else:
            raise RuntimeError("unverified opcode")
    raise RuntimeError("did not reach SLEEP")


def capture(raw: bytes) -> str:
    """Pack each stable state as (time, flags, changed spans) for the offline viewer."""
    from base64 import b64encode
    import struct
    buf = bytearray()
    last = bytes(1024)
    for s in emulate(raw):
        spans = []
        i = 0
        while i < len(last):
            if last[i] == s.ram[i]:
                i += 1
                continue
            start = i
            while i < len(last) and last[i] != s.ram[i]:
                i += 1
            spans.append((start, s.ram[start:i]))
        flags = int(s.on) | (int(s.led) << 1) | (int(s.asleep) << 2)
        buf.extend(struct.pack("<HBH", s.at_ms, flags, len(spans)))
        for start, data in spans:
            buf.extend(struct.pack("<HH", start, len(data)))
            buf.extend(data)
        last = s.ram
    return b64encode(buf).decode("ascii")


def refresh(page: str) -> str:
    """Preserve the hand-authored viewer. Replace only the two verified traces."""
    import re
    from intents import INTENTS
    for name, synth in INTENTS.items():
        raw = synth()
        pattern = rf'const {name} = decode\("[^"]*", \d+\);'
        declaration = f'const {name} = decode("{capture(raw)}", {len(raw)});'
        page, count = re.subn(pattern, declaration, page)
        if count != 1:
            raise ValueError(f"missing or duplicate capture: {name}")
    return page


if __name__ == "__main__":
    from pathlib import Path
    path = Path(__file__).with_name("oled.html")
    path.write_text(refresh(path.read_text(encoding="utf-8")), encoding="utf-8")

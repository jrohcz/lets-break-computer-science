"""PD6 wire format and host-side assembler. Assembly alone grants no permission to run."""
from dataclasses import dataclass
import struct
import zlib

MAGIC = b"PD6\x01"
HEADER = struct.Struct("<4sH")
CHECK = struct.Struct("<I")
WORD, MAX_CODE = 4, 256
WIDTH, HEIGHT = 128, 64
SIZE = WIDTH * HEIGHT // 8
SET, WAIT, REPEAT, FILL, SLEEP = 1, 2, 3, 0x10, 0xFF
PANEL, LED = 1, 2
MAX_PACKET = HEADER.size + MAX_CODE + SIZE + CHECK.size
POWER_MW, MAX_UJ = 2625, 165_000_000


class Rejected(ValueError):
    """Invalid or unproved machine."""


@dataclass(frozen=True)
class Packet:
    code: bytes
    frame: bytes

    def encode(self) -> bytes:
        if len(self.frame) != SIZE:
            raise ValueError("expected one SSD1306 frame")
        raw = HEADER.pack(MAGIC, len(self.code)) + self.code + self.frame
        return raw + CHECK.pack(zlib.crc32(raw))

    @classmethod
    def parse(cls, raw: bytes) -> "Packet":
        if type(raw) is not bytes or not HEADER.size <= len(raw) <= MAX_PACKET:
            raise Rejected("immutable byte string of bounded length required")
        magic, size = HEADER.unpack_from(raw)
        if magic != MAGIC or not 12 <= size <= MAX_CODE or size % WORD:
            raise Rejected("bad header")
        cut = HEADER.size + size
        if len(raw) != cut + SIZE + CHECK.size:
            raise Rejected("bad packet length")
        if CHECK.unpack_from(raw, len(raw) - CHECK.size)[0] != zlib.crc32(raw[:-CHECK.size]):
            raise Rejected("bad CRC-32")
        return cls(raw[HEADER.size:cut], raw[cut:cut + SIZE])

    def words(self):
        return tuple(struct.iter_unpack("4B", self.code))


def outputs(panel: bool, led: bool) -> bytes:
    return bytes((SET, int(panel) | (int(led) << 1), 0, 0))


def wait(ms: int) -> bytes:
    return struct.pack("<BHB", WAIT, ms, 0)


def fill(page: int, x: int, length: int, pattern: int) -> bytes:
    off = WIDTH * page + x
    return bytes((FILL + (off >> 8), off & 255, length, pattern))


def assemble(frame: bytes, body: bytes, passes: int) -> bytes:
    return Packet(body + bytes((REPEAT, passes, 0, 0, SLEEP, 0, 0, 0)), frame).encode()

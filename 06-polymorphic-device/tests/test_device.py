"""Run from 06-polymorphic-device with python -m unittest discover -s tests -v."""
import contextlib
from datetime import datetime, timezone
import io
import os
from pathlib import Path
import random
import shlex
import struct
import subprocess
import tempfile
import unittest
from unittest import mock
import zlib

import z3

from emulator import Sample, emulate, refresh
import host
from intents import INTENTS, breathe, meeting
from machine import (FILL, MAGIC, MAX_PACKET, Packet, REPEAT, Rejected, SIZE,
                     SLEEP, assemble, fill, outputs, wait)
from verify import prove

ROOT = Path(__file__).resolve().parents[1]
FRAME = bytes(range(256)) * 4
TRACE = struct.Struct("<H???1024s")
GOLDEN = {
    # wire bytes, bytecode, dispatches, ms, bound in uJ, SHA-256
    "meeting": (1066, 32, 29, 6000, 16458750,
                "49043c938e38a53e48d1fb9e5602cf65d20f8385869b10a93331232826620239"),
    "breathe": (1226, 192, 283, 60000, 160419000,
                "6868028b2937cc0565acedc1a409a9ec3bb08a6b93a1527a99b610be26e824b3"),
}


def attacks():
    ok = meeting()
    yield "corrupt", ok[:-1] + bytes([ok[-1] ^ 128])
    yield "length", MAGIC + b"\xff\xff" + ok[6:]
    yield "short", ok[:5]
    yield "wrong magic", b"Q" + ok[1:]
    yield "truncated frame", ok[:-5]
    yield "no body", assemble(FRAME, b"", 1)
    yield "empty cycle", assemble(FRAME, wait(50), 0)
    yield "too many passes", assemble(FRAME, wait(50), 33)
    yield "jump to self", assemble(FRAME, b"\x7f\0\0\0" + wait(50), 1)
    yield "nested repeat", assemble(FRAME, bytes([REPEAT, 2, 0, 0]) + wait(50), 1)
    yield "early sleep", assemble(FRAME, bytes([SLEEP, 0, 0, 0]) + wait(50), 1)
    yield "no sleep", Packet(wait(50) + bytes([REPEAT, 1, 0, 0]) + wait(50), FRAME).encode()
    yield "reserved tail", Packet(wait(50) + bytes([REPEAT, 1, 1, 0, SLEEP, 0, 0, 0]), FRAME).encode()
    yield "reserved flags", assemble(FRAME, b"\1\4\0\0" + wait(50), 1)
    yield "bad wait bits", assemble(FRAME, wait(50)[:3] + b"\1", 1)
    yield "last word", assemble(FRAME, outputs(True, False), 1)
    yield "page wrap", assemble(FRAME, fill(0, 127, 2, 1) + wait(50), 1)
    yield "RAM overrun", assemble(FRAME, fill(7, 127, 2, 255) + wait(50), 1)
    yield "page eight", assemble(FRAME, bytes([FILL + 4, 0, 1, 0]) + wait(50), 1)
    yield "count zero", assemble(FRAME, fill(0, 0, 0, 0) + wait(50), 1)
    yield "latency", assemble(FRAME, fill(0, 0, 128, 1) * 2 + wait(50), 1)
    yield "too short", assemble(FRAME, wait(49), 1)
    yield "clock range", assemble(FRAME, wait(20_001), 1)
    yield "time", assemble(FRAME, wait(2000), 31)
    yield "dispatch", assemble(FRAME, wait(50) * 32, 32)
    yield "energy only", assemble(FRAME, fill(0, 0, 128, 1) * 8 + wait(3000), 20)
    yield "too long", assemble(FRAME, wait(50) * 63, 1)
    yield "misaligned", assemble(FRAME, wait(50) + b"\x00", 1)


class ProofTests(unittest.TestCase):
    def test_embedded_browser_traces(self):
        page = (ROOT / "oled.html").read_text(encoding="utf-8")
        self.assertEqual(refresh(page), page)

    def test_exact_bytes_and_cost(self):
        for name, synth in INTENTS.items():
            raw = synth()
            p = prove(raw)
            self.assertEqual(raw, synth())
            self.assertEqual(raw, p.packet.encode())
            self.assertEqual((len(raw), len(p.packet.code), p.steps, p.duration_ms,
                              p.bound_uj, p.digest), GOLDEN[name])

    def test_reject_before_uart(self):
        connect = mock.Mock(side_effect=AssertionError("port must stay closed"))
        for kind, raw in attacks():
            with self.subTest(kind=kind), self.assertRaises(Rejected):
                host.send(raw, "unused", connect=connect)
        connect.assert_not_called()
        for bad in (meeting() + b"G", bytearray(meeting())):
            with self.assertRaises(Rejected):
                prove(bad)

    def test_energy_alone_and_witness(self):
        with self.assertRaisesRegex(Rejected, "energy"):
            prove(dict(attacks())["energy only"])
        with self.assertRaisesRegex(Rejected, "FILL bounds"):
            prove(dict(attacks())["RAM overrun"])

    def test_unknown_is_not_permission(self):
        with mock.patch.object(z3.Solver, "check", return_value=z3.unknown):
            with self.assertRaisesRegex(Rejected, "unproved"):
                prove(meeting())

    def test_dst(self):
        for utc, expected in [
            ("2026-03-28T15:00:00", "2026-03-29T14:00:00+02:00"),
            ("2026-10-24T16:00:00", "2026-10-25T14:00:00+01:00"),
            ("2026-12-14T12:59:59", "2026-12-14T14:00:00+01:00"),
            ("2026-12-14T13:00:01", "2026-12-15T14:00:00+01:00"),
        ]:
            now = datetime.fromisoformat(utc).replace(tzinfo=timezone.utc)
            self.assertEqual(host.next_meeting(now).isoformat(), expected)
        with self.assertRaises(ValueError):
            host.next_meeting(datetime(2026, 12, 14))

    def test_scheduled_go_and_missed_deadline(self):
        target = datetime(2026, 12, 14, 13, tzinfo=timezone.utc)
        for skew in (0, 2):
            actions = []
            uart = mock.MagicMock()
            uart.__enter__.return_value = uart
            uart.write.side_effect = lambda data: actions.append(data) or len(data)
            def connect(port):
                actions.append(port)
                return uart
            def ack(_, name, timeout):
                actions.append(name)
            with mock.patch.object(host, "until", side_effect=actions.append), \
                 mock.patch.object(host, "expect", side_effect=ack), \
                 mock.patch.object(host.time, "sleep"), \
                 mock.patch.object(host.time, "time", side_effect=[target.timestamp()-5, target.timestamp()+skew]), \
                 contextlib.redirect_stdout(io.StringIO()):
                if skew:
                    with self.assertRaises(TimeoutError):
                        host.send(meeting(), "port", start=target, connect=connect)
                else:
                    host.send(meeting(), "port", start=target, connect=connect)
            expected = [target.timestamp()-6, "port", b"READY", meeting(), b"ARMED", target.timestamp()]
            if not skew:
                expected.extend([b"G", b"RUN", b"DONE"])
            self.assertEqual(actions, expected)

    def test_meeting(self):
        samples = emulate(meeting())
        self.assertEqual([s.at_ms for s in samples], [0, 250, 1500, 1750, 3000,
                                                       3250, 4500, 4750, 6000])
        for i, s in enumerate(samples[:-1]):
            self.assertTrue(s.on)
            self.assertEqual(s.led, i % 2 == 0)
            for x in range(128):
                for y in range(56, 64):
                    self.assertEqual(s.pixel(x, y), s.led and 12 <= x < 116 and 58 <= y < 62)
        self.assertTrue(samples[-1].asleep)
        self.assertFalse(any(samples[-1].pixel(x, y) for y in range(64) for x in range(128)))

    def test_breathe(self):
        samples = emulate(breathe())
        self.assertEqual([s.at_ms for s in samples], list(range(0, 60_001, 500)))
        for i, s in enumerate(samples[:-1]):
            slot = i % 20
            inhale = slot < 8
            width = (slot + 1) * 15 if inhale else (19 - slot) * 10
            self.assertTrue(s.on)
            self.assertEqual(s.led, inhale)
            self.assertEqual(sum(s.pixel(x, 35) for x in range(4, 124)), width)
            self.assertEqual(s.pixel(32, 4), inhale)
            self.assertEqual(s.pixel(96, 4), not inhale)
        self.assertTrue(samples[-1].asleep and not samples[-1].led and not samples[-1].on)

    def test_corners_page_bits_and_led_only(self):
        body = (fill(0, 0, 1, 1) + fill(7, 127, 1, 128) + outputs(False, True)
                + wait(50) + outputs(True, False) + wait(50))
        off, on, end = emulate(assemble(bytes(SIZE), body, 1))
        self.assertTrue(off.led and not off.pixel(0, 0))
        self.assertTrue(on.pixel(0, 0) and on.pixel(127, 63))
        self.assertEqual(sum(on.pixel(x, y) for y in range(64) for x in range(128)), 2)
        self.assertFalse(end.pixel(127, 63))
        for x, y in ((-1, 0), (0, 64), (128, 0)):
            with self.assertRaises(IndexError):
                on.pixel(x, y)


class PipeUART:
    """One real compiled C session with stdin/stdout in place of UART RX/TX."""
    def __init__(self, path):
        self.proc = subprocess.Popen([path], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     bufsize=0)
        self.read = self.proc.stdout.read
        self.write = self.proc.stdin.write

    def reset_input_buffer(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.proc.stdin.close()
        self.proc.stdout.close()
        self.proc.wait(timeout=3)


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.binary = Path(temp.name) / "native"
        cls.trace = Path(temp.name) / "output"
        flags = shlex.split(os.environ.get("TEST_CFLAGS", "-O2"))
        subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-Wall", "-Wextra",
                        "-Werror", "-pedantic", *flags, "-Ifirmware", "tests/native.c",
                        "firmware/receiver.c", "-o", cls.binary], cwd=ROOT, check=True)

    def run_c(self, raw, extra=()):
        p = subprocess.run([self.binary, self.trace, *extra], input=raw,
                           stdout=subprocess.PIPE, timeout=5)
        self.assertIn(p.returncode, (0, 1, 2, 3))
        samples = [Sample(*values) for values in TRACE.iter_unpack(self.trace.read_bytes())]
        return p.returncode, p.stdout, samples

    def test_byte_for_byte_led_ram_timing(self):
        for raw in (meeting(), breathe(),
                    assemble(FRAME, fill(7, 127, 1, 247) + wait(20_000), 3),
                    assemble(FRAME, wait(50) * 62, 16),
                    assemble(FRAME, wait(50), 32)):
            rc, log, samples = self.run_c(raw + b"G")
            self.assertEqual((rc, log), (0, b"PD6 READY\nPD6 ARMED\nPD6 RUN\nPD6 DONE\n"))
            self.assertEqual(samples, emulate(raw))

    def test_independent_rejection(self):
        for kind, raw in attacks():
            with self.subTest(kind=kind):
                rc, log, samples = self.run_c(raw)
                self.assertIn(rc, (1, 3))
                self.assertEqual(log, b"PD6 READY\n" + (b"PD6 BAD\n" if rc == 1 else b"PD6 TIMEOUT\n"))
                self.assertNotIn(b"ARMED", log)
                self.assertNotIn(b"RUN", log)
                self.assertEqual(samples, [Sample(0, False, False, True, bytes(SIZE))])

    def test_no_go_and_bus_error(self):
        for go in (b"", b"X"):
            rc, log, samples = self.run_c(meeting() + go)
            self.assertEqual(rc, 3)
            self.assertEqual(log, b"PD6 READY\nPD6 ARMED\nPD6 TIMEOUT\n")
            self.assertTrue(samples[0].asleep and not samples[0].on)
        rc, log, _ = self.run_c(meeting() + b"G", ("nack",))
        self.assertEqual((rc, log), (2, b"PD6 READY\nPD6 OLED\n"))

    def test_transmitter_to_real_c_session(self):
        for fn in INTENTS.values():
            uart = PipeUART(self.binary)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                host.send(fn(), "pipe", manual=True, connect=lambda _: uart)
            self.assertIn("DONE", out.getvalue())
            self.assertEqual(uart.proc.returncode, 0)

    def test_crc_valid_mutations_agree(self):
        rng = random.Random(1997)
        for _ in range(40):
            raw = bytearray(meeting())
            raw[rng.randrange(6, 38)] ^= 1 << rng.randrange(8)
            raw[-4:] = struct.pack("<I", zlib.crc32(raw[:-4]))
            wire = bytes(raw)
            rc, _, samples = self.run_c(wire + b"G")
            try:
                expected = emulate(wire)
            except Rejected:
                self.assertEqual(rc, 1)
            else:
                self.assertEqual(rc, 0)
                self.assertEqual(samples, expected)


class ImageTests(unittest.TestCase):
    def test_rom_image(self):
        data = (ROOT / "firmware" / "receiver.bin").read_bytes()
        magic, count, mode, size_freq, entry = struct.unpack_from("<4BI", data)
        self.assertEqual((magic, count, mode, size_freq), (0xe9, 2, 2, 0x40))
        offset, checksum = 8, 0xef
        ranges = {0x40100000: 32768, 0x3ffe8000: 81920}
        for _ in range(count):
            start, size = struct.unpack_from("<II", data, offset)
            self.assertTrue(size and size % 4 == 0 and size <= ranges.pop(start))
            if start == 0x40100000:
                self.assertTrue(start <= entry < start + size)
            offset += 8
            for b in data[offset:offset + size]:
                checksum ^= b
            offset += size
        self.assertFalse(ranges)
        self.assertEqual(len(data), (offset | 15) + 1)
        self.assertEqual(data[-1], checksum)
        self.assertNotIn(meeting()[6:-4], data)
        self.assertNotIn(breathe()[6:-4], data)
        self.assertLess(len(data), 4096)
        self.assertEqual(MAX_PACKET, 1290)


if __name__ == "__main__":
    unittest.main()

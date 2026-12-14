"""Synthesize a PD6 machine or verify and transmit one over USB UART."""
import argparse
from datetime import datetime, timedelta
from pathlib import Path
import sys
import time
from zoneinfo import ZoneInfo

from intents import INTENTS
from machine import Rejected
from verify import prove


def next_meeting(now: datetime) -> datetime:
    if now.tzinfo is None:
        raise ValueError("timezone-aware time required")
    local = now.astimezone(ZoneInfo("Europe/Prague"))
    start = local.replace(hour=14, minute=0, second=0, microsecond=0)
    return start if start >= local else start + timedelta(days=1)


def until(stamp: float):
    while (delay := stamp - time.time()) > 0:
        time.sleep(min(delay, 1.0))


def open_uart(port):
    import serial
    uart = serial.Serial(port=None, baudrate=115200, timeout=0.1, write_timeout=2)
    uart.dtr = False
    uart.rts = False
    uart.port = port
    uart.open()
    return uart


def expect(uart, word: bytes, timeout: float):
    # The boot ROM speaks at a different baud. Match only complete PD6 markers.
    deadline = time.monotonic() + timeout
    tail = bytearray()
    while time.monotonic() < deadline:
        tail.extend(uart.read(1))
        del tail[:-32]
        if tail.endswith(b"PD6 " + word + b"\n"):
            return
        for error in (b"BAD", b"OLED", b"TIMEOUT"):
            if tail.endswith(b"PD6 " + error + b"\n"):
                raise RuntimeError(f"receiver: {error.decode()}")
    raise TimeoutError(f"no PD6 {word.decode()} response")


def write_exact(uart, data):
    if uart.write(data) != len(data):
        raise OSError("incomplete UART write")


def send(raw: bytes, port: str, *, start=None, manual=False, connect=open_uart):
    # Prove the very same immutable value written below, before touching the port.
    verified = prove(raw)
    print(verified, flush=True)
    target = start.timestamp() if start is not None else None
    if target is not None:
        print(f"GO at {start.isoformat()} | keep the host awake", flush=True)
        until(target - 6)
    with connect(port) as uart:
        uart.reset_input_buffer()
        if manual:
            print("Press RST now.", flush=True)
        else:
            uart.rts = True
            time.sleep(0.1)
            uart.rts = False
        expect(uart, b"READY", 20 if manual else 4)
        write_exact(uart, raw)
        expect(uart, b"ARMED", 3)
        if target is not None:
            if target - time.time() > 8:
                raise RuntimeError("host clock moved backwards")
            until(target)
            if time.time() - target > 1:
                raise TimeoutError("missed GO by over one second")
        write_exact(uart, b"G")
        expect(uart, b"RUN", 2)
        print("RUN", flush=True)
        expect(uart, b"DONE", verified.duration_ms / 1000 + 3)
        print("DONE | sleep requested", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="action", required=True)
    build = cmds.add_parser("make", help="emit a proved binary packet")
    build.add_argument("intent", choices=INTENTS)
    build.add_argument("path", type=Path)
    tx = cmds.add_parser("send", help="reset, arm, start and wait for DONE")
    tx.add_argument("intent", choices=INTENTS)
    tx.add_argument("--port", required=True)
    tx.add_argument("--now", action="store_true", help="preview the 14:00 reminder now")
    tx.add_argument("--manual-reset", action="store_true", help="use RST instead of RTS")
    args = cli.parse_args()
    raw = INTENTS[args.intent]()
    if args.action == "make":
        print(prove(raw))
        args.path.write_bytes(raw)
        return
    when = None
    if args.intent == "meeting" and not args.now:
        when = next_meeting(datetime.now().astimezone())
    send(raw, args.port, start=when, manual=args.manual_reset)


if __name__ == "__main__":
    try:
        main()
    except (OSError, Rejected, RuntimeError) as error:
        sys.exit(f"STOP: {error}")

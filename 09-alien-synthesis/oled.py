"""ESP8266 ROM RAM loader and UART capture. No flash programming."""
import argparse
import time
from types import SimpleNamespace
from esptool.cmds import load_ram
from esptool.targets.esp8266 import ESP8266ROM

p = argparse.ArgumentParser()
p.add_argument("--port", required=True)
args = p.parse_args()
rom = ESP8266ROM(args.port,115200)
uart = rom._port
try:
    rom.connect()
    if rom.read_reg(rom.CHIP_DETECT_MAGIC_REG_ADDR) not in rom.CHIP_DETECT_MAGIC_VALUE:
        raise RuntimeError("unexpected chip")
    load_ram(rom,SimpleNamespace(filename="build/oled.bin"))
    uart.timeout = 1
    deadline = time.monotonic()+45
    started = False
    rows = 0
    while time.monotonic()<deadline:
        line = uart.readline().strip()
        if line == b"OLED9":
            started = True
            last = time.monotonic()
            print("OLED9")
        elif started and line.startswith(b"ROW "):
            now = time.monotonic()
            _,gap,n,bus,total,status = line.split()
            n,bus,total = map(int,(n,bus,total))
            print(line.decode(), "host_s %.4f"%(now-last),flush=True)
            last = now
            rows += 1
        elif started and line.startswith(b"END "):
            print(line.decode())
            if line!=b"END OK" or rows!=8:
                raise RuntimeError("incomplete sweep")
            break
    else:
        raise TimeoutError("no complete UART report")
finally:
    uart.close()

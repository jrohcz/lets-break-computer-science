PYTHON ?= python
ZIG ?= zig
CROSS8266 ?= xtensa-lx106-elf-

.PHONY: all clean instance c3 esp8266

all: build/c3_lab.bin build/esp8266_lab.bin

build:
	mkdir -p build

fw_c3/ising_instance.h: gen_instance.py
	$(PYTHON) gen_instance.py

instance: fw_c3/ising_instance.h

build/c3_lab.elf: fw_c3/c3_start.S fw_c3/c3_lab.c fw_c3/ising_instance.h fw_c3/c3.ld Makefile | build
	$(ZIG) cc -target riscv32-freestanding -mcpu=generic_rv32 -O3 -ffreestanding -fno-builtin -fomit-frame-pointer -nostdlib -Wall -Wextra -Werror -Wl,-T,fw_c3/c3.ld,--gc-sections fw_c3/c3_start.S fw_c3/c3_lab.c -o $@

build/c3_lab.bin: build/c3_lab.elf
	$(PYTHON) -m esptool --chip esp32c3 elf2image -o $@ $<

build/esp8266_lab.elf: fw_8266/start.S fw_8266/esp8266_lab.c fw_8266/esp8266.ld Makefile | build
	$(CROSS8266)gcc -std=c11 -O3 -Wall -Wextra -Werror -ffreestanding -fno-builtin -fno-stack-protector -mlongcalls -mtext-section-literals -ffunction-sections -fdata-sections -nostdlib -Wl,--gc-sections,-T,fw_8266/esp8266.ld fw_8266/start.S fw_8266/esp8266_lab.c -lgcc -o $@
	$(CROSS8266)size -A $@

build/esp8266_lab.bin: build/esp8266_lab.elf
	$(PYTHON) -m esptool --chip esp8266 elf2image --version 1 -o build/esp8266- $<
	mv build/esp8266-0x00000.bin $@

clean:
	rm -rf build

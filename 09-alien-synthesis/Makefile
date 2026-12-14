FW = ../06-polymorphic-device/firmware
CROSS ?= xtensa-lx106-elf-
ZIG ?= zig
.PHONY: check
check: build/kernels.elf
	python race.py

build:
	mkdir -p build

build/kernels.elf: kernels.c Makefile | build
	$(ZIG) cc -target riscv32-freestanding -mcpu=generic_rv32 -O3 -ffreestanding -fomit-frame-pointer -g0 -nostdlib -Wl,-e,ahead $< -o $@

build/oled.bin: oled.c $(FW)/board.c $(FW)/receiver.h $(FW)/start.S $(FW)/esp8266.ld Makefile | build
	$(CROSS)gcc -std=c11 -O3 -Wall -Wextra -Werror -ffreestanding -fno-builtin -fno-stack-protector -mlongcalls -mtext-section-literals -ffunction-sections -fdata-sections -nostdlib -Wl,--gc-sections,-T,$(FW)/esp8266.ld -I$(FW) $(FW)/start.S oled.c -lgcc -o build/oled.elf
	$(CROSS)size -A build/oled.elf
	test -z "$$($(CROSS)nm -u build/oled.elf)"
	python -m esptool --chip esp8266 elf2image --version 1 -o build/ram- build/oled.elf
	mv build/ram-0x00000.bin $@

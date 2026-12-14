CROSS ?= xtensa-lx106-elf-
PYTHON ?= python3
BUILD ?= build
CC = $(CROSS)gcc
CFLAGS = -std=c11 -Os -Wall -Wextra -Werror -ffreestanding -fno-builtin \
         -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables \
         -mlongcalls -mtext-section-literals -ffunction-sections -fdata-sections
LDFLAGS = -nostdlib -Wl,--gc-sections,-T,esp8266.ld,-Map,$(BUILD)/receiver.map
ELF = $(BUILD)/receiver.elf
BIN = $(BUILD)/receiver.bin

.PHONY: all inspect
all: $(BIN)

$(BUILD):
	mkdir -p $@

$(ELF): start.S board.c receiver.c receiver.h esp8266.ld Makefile | $(BUILD)
	$(CC) $(CFLAGS) $(LDFLAGS) start.S board.c receiver.c -lgcc -o $@
	$(CROSS)size -A $@
	test -z "$$($(CROSS)nm -u $@)"

$(BIN): $(ELF)
	$(PYTHON) -m esptool --chip esp8266 elf2image --version 1 --flash_mode dio \
	    --flash_freq 40m --flash_size 4MB -o $(BUILD)/pd6- $<
	mv $(BUILD)/pd6-0x00000.bin $@

inspect: $(BIN)
	$(PYTHON) -m esptool --chip esp8266 image_info $<

# Optional ISA-level test. Generated fixture.h is never a flash dependency.
$(BUILD)/test.elf: start.S receiver.c receiver.h esp8266.ld Makefile \
                   ../tests/lx106.c ../tests/panel.h $(BUILD)/fixture.h | $(BUILD)
	$(CC) $(CFLAGS) -I. -I$(BUILD) -c receiver.c -o $(BUILD)/core.o
	$(CC) $(CFLAGS) -I. -I$(BUILD) -nostdlib -Wl,--gc-sections,-T,esp8266.ld \
	    start.S ../tests/lx106.c $(BUILD)/core.o -lgcc -o $@

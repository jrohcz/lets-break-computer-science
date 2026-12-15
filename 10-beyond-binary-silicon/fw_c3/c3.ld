/* Bare-metal ESP32-C3 RAM-only linker script (zero flash writes). */
ENTRY(_start)

MEMORY {
    /* SRAM1 IBUS for instructions: 0x40380000..0x40388000 (aliases DBUS 0x3FC80000..0x3FC88000) */
    iram (rx) : ORIGIN = 0x40380000, LENGTH = 32K
    /* SRAM1 DBUS for rodata/data/bss: 0x3FC88000..0x3FCC0000 (below ROM stack at 0x3FCDxxxx) */
    dram (rw) : ORIGIN = 0x3FC88000, LENGTH = 224K
}

_stack_top = ORIGIN(dram) + LENGTH(dram);

SECTIONS {
    .text : ALIGN(4) {
        KEEP(*(.text.start))
        *(.text .text.*)
        . = ALIGN(4);
    } > iram

    .data : ALIGN(4) {
        *(.rodata .rodata.* .srodata .srodata.*)
        *(.data .data.* .sdata .sdata.*)
        . = ALIGN(4);
    } > dram

    .bss (NOLOAD) : ALIGN(4) {
        _bss_start = .;
        *(.sbss .sbss.* .bss .bss.* COMMON)
        . = ALIGN(4);
        _bss_end = .;
    } > dram

    ASSERT(_bss_end <= _stack_top - 4096, "insufficient stack headroom")
}

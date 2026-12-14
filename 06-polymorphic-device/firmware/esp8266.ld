/* ROM v1 image. No cache-mapped code, SDK, runtime or bootloader in flash. */
ENTRY(_start)
MEMORY {
    iram (rx) : ORIGIN = 0x40100000, LENGTH = 32K
    dram (rw) : ORIGIN = 0x3ffe8000, LENGTH = 80K
}
_stack_top = ORIGIN(dram) + LENGTH(dram);
PROVIDE(rom_i2c_writeReg = 0x400072d8);
PROVIDE(ets_update_cpu_frequency = 0x40002f04);
PROVIDE(ets_wdt_disable = 0x400030f0);
PROVIDE(__udivsi3 = 0x4000e21c);
SECTIONS {
    .text : ALIGN(4) {
        KEEP(*(.literal.start .text.start))
        *(.literal .literal.* .text .text.*)
        . = ALIGN(4);
    } > iram
    .data : ALIGN(4) {
        *(.rodata .rodata.* .srodata* .data .data.* .sdata .sdata.*)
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

    .section .text.start,"ax",@progbits
    .align 4
    .global _start
_start:
    /* Disable interrupts and set stack pointer in SRAM1 DBUS */
    csrw    mstatus, zero
    la      sp, _stack_top

    /* Zero .bss */
    la      t0, _bss_start
    la      t1, _bss_end
1:
    bgeu    t0, t1, 2f
    sw      zero, 0(t0)
    addi    t0, t0, 4
    j       1b
2:
    call    c3_main
3:
    j       3b

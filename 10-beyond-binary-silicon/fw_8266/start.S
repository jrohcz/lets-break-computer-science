    .section .text.start,"ax",@progbits
    .align 4
    .global _start
    .literal_position
    .type _start,@function
_start:
    rsil    a2, 15
    movi    a2, 0
    wsr     a2, intenable
    rsync
    movi    a1, _stack_top
    call0   boot
1:  waiti   0
    j       1b
    .size _start, .-_start

/*
 * boot64_avx.s — Minimal 1024-byte 16-bit Real Mode -> 64-bit Long Mode + SSE + AVX trampoline.
 * Loaded by PXE at physical 0x7C00.
 * Identity-maps full 4 GiB physical space using 2 MiB huge pages:
 *   0x00000000 .. 0xDFFFFFFF -> Write-Back (0x83)
 *   0xE0000000 .. 0xFFFFFFFF -> Uncacheable MMIO (0x9B)
 * Enables SSE (CR0.MP, CR4.OSFXSR|OSXMMEXCPT) and AVX (CR4.OSXSAVE, XCR0 = 0x7)
 * BEFORE calling kmain() at physical 0x8000.
 */
    .code16
    .text
    .globl _start

_start:
    cli
    xor %ax, %ax
    mov %ax, %ds
    mov %ax, %es
    mov %ax, %ss
    mov $0x7C00, %sp
    cld

    /* Fast A20 gate */
    inb $0x92, %al
    orb $0x02, %al
    andb $0xFE, %al
    outb %al, $0x92

    /* Zero 24 KiB page-table area at 0x40000..0x45FFF using ES=0x1000 */
    mov $0x4000, %ax
    mov %ax, %es
    xor %di, %di
    xor %eax, %eax
    mov $6144, %cx
    rep stosl

    /* PML4[0] at 0x40000 -> PDPT at 0x41000 (P|RW) */
    movl $0x41003, %es:0x0000

    /* PDPT[0..3] at 0x41000 -> PD0..PD3 at 0x12000..0x15000 */
    movl $0x42003, %es:0x1000
    movl $0x43003, %es:0x1008
    movl $0x44003, %es:0x1010
    movl $0x45003, %es:0x1018

    /* Fill 2048 x 2 MiB PDEs at 0x12000..0x45FFF (4 GiB total) */
    mov $0x4200, %ax
    mov %ax, %es
    xor %di, %di
    xor %ebx, %ebx
    mov $2048, %cx
.Lpde_loop:
    mov %ebx, %eax
    cmp $0xE0000000, %ebx
    jae .Lpde_mmio
    orl $0x00000083, %eax   /* P | RW | PS (WB RAM) */
    jmp .Lpde_store
.Lpde_mmio:
    orl $0x0000009B, %eax   /* P | RW | PWT | PCD | PS (UC MMIO) */
.Lpde_store:
    movl %eax, %es:(%di)
    movl $0, %es:4(%di)
    add $0x00200000, %ebx
    add $8, %di
    dec %cx
    jnz .Lpde_loop

    xor %ax, %ax
    mov %ax, %es

    /* Load 64-bit GDT */
    lgdt (gdt64_desc - _start + 0x7C00)

    /* CR4: PAE (bit 5) */
    mov %cr4, %eax
    orl $0x20, %eax
    mov %eax, %cr4

    /* CR3 = 0x40000 (PML4) */
    mov $0x40000, %eax
    mov %eax, %cr3

    /* IA32_EFER (0xC0000080): set LME (bit 8) */
    mov $0xC0000080, %ecx
    rdmsr
    orl $0x00000100, %eax
    wrmsr

    /* CR0: set PE (0) and PG (31), clear CD (30) & NW (29) */
    mov %cr0, %eax
    andl $0x9FFFFFFF, %eax
    orl $0x80000001, %eax
    mov %eax, %cr0

    /* Far jump into 64-bit Long Mode code segment (0x08) */
    .byte 0x66, 0xEA
    .long (long_mode_entry - _start + 0x7C00)
    .word 0x0008

    .align 8
gdt64:
    .quad 0x0000000000000000    /* 0x00: null */
    .quad 0x00AF9A000000FFFF    /* 0x08: 64-bit code */
    .quad 0x00CF92000000FFFF    /* 0x10: data */
gdt64_end:

gdt64_desc:
    .word (gdt64_end - gdt64 - 1)
    .long (gdt64 - _start + 0x7C00)

    .code64
    .align 16
long_mode_entry:
    mov $0x10, %ax
    mov %ax, %ds
    mov %ax, %es
    mov %ax, %fs
    mov %ax, %gs
    mov %ax, %ss
    mov $0x00070000, %rsp
    and $-32, %rsp

    /* Enable x87 + SSE: CR0 clear EM (bit 2) & TS (bit 3), set MP (bit 1) & NE (bit 5) */
    mov %cr0, %rax
    and $~0x0C, %rax
    or  $0x22, %rax
    mov %rax, %cr0

    /* Enable OSFXSR (bit 9) | OSXMMEXCPT (bit 10) */
    mov %cr4, %rax
    or  $0x600, %rax
    mov %rax, %cr4

    /* Check CPUID.1:ECX for XSAVE (bit 26) & AVX (bit 28) -> enable OSXSAVE + XCR0[2:0]=7 */
    mov $1, %eax
    cpuid
    and $0x14000000, %ecx
    cmp $0x14000000, %ecx
    jne .Lno_avx
    mov %cr4, %rax
    or  $0x40000, %rax      /* CR4.OSXSAVE (bit 18) */
    mov %rax, %cr4
    xor %ecx, %ecx
    xgetbv
    or  $0x7, %eax          /* XCR0: x87 (0) | SSE (1) | AVX (2) */
    xsetbv
.Lno_avx:

    /* Call C entry point kmain() placed at exact physical 0x8000 */
    mov $0x0000000000008000, %rax
    call *%rax

.Lhalt64:
    cli
    hlt
    jmp .Lhalt64

# PC s klasickým BIOSem. Při vstupu je sektor na adrese 0x7c00.
.code16
.intel_syntax noprefix
.global _start
_start:
    cli
    ljmp 0, start
start:
    xor ax, ax
    mov ss, ax
    mov sp, 0x7c00
    mov ds, ax
    cld
    # Vlastní vektor pro IRQ8. Z dvojice řadičů PIC pustíme jen hodiny.
    mov word ptr [4*0x70], offset budik
    mov word ptr [4*0x70+2], ax
    mov al, 0xfb
    out 0x21, al
    mov al, 0xfe
    out 0xa1, al
    # Zobrazovací paměť VGA v režimu 80 x 25, který nastavil BIOS.
    mov ax, 0xb800
    mov es, ax
    xor di, di
    mov ax, 0x1720
    mov cx, 2000
    rep stosw
    # Standardní 24h hodiny s BCD. Povol jen přerušení při shodě času.
    mov al, 0x0b
    out 0x70, al
    mov al, 0x22
    out 0x71, al
    mov al, 0x0c
    out 0x70, al
    in al, 0x71
    mov al, 1
    out 0x70, al
    xor al, al
    out 0x71, al             # sekunda budíku = 00
obnov:
    cli
    call cas
    mov bp, dx
    mov si, offset tabulka
hledej:
    lodsw                     # konec platnosti tohoto zobrazení, HHMM
    cmp dx, ax
    jb nastav
    add si, 2
    cmp si, offset konec
    jb hledej
    mov si, offset tabulka    # po poslední změně čekáme na zítřek
    lodsw
nastav:
    mov bx, ax
    mov al, 3
    out 0x70, al
    mov al, bl
    out 0x71, al
    mov al, 5
    out 0x70, al
    mov al, bh
    out 0x71, al
    lodsw
    mov si, ax
    mov di, 2*(12*80+16)
    mov cx, 48
    mov ax, 0x1f20
    rep stosw
    mov di, 2*(12*80+16)
pis:
    lodsb
    test al, al
    jz over
    stosw
    jmp pis
over:
    call cas
    cmp dx, bp                # nepřešla mezitím minuta?
    jne obnov
    sti
    hlt
    jmp obnov

# Během aktualizace RTC počkej. Čtení zkontrolujeme i na konci.
cas:
    mov al, 0x0a
    out 0x70, al
    in al, 0x71
    test al, 0x80
    jnz cas
    mov al, 2
    out 0x70, al
    in al, 0x71
    mov dl, al
    mov al, 4
    out 0x70, al
    in al, 0x71
    mov dh, al
    mov al, 0x0a
    out 0x70, al
    in al, 0x71
    test al, 0x80
    jnz cas
    ret

budik:
    mov al, 0x0c
    out 0x70, al
    in al, 0x71
    mov al, 0x20
    out 0xa0, al
    out 0x20, al
    iret

.include "tabulka.inc"
.org 510
.word 0xaa55

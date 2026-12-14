# x86 real mode, standard legacy PC. Only keyboard IRQ1 and RTC IRQ8.
# The editor keeps its digits in the actual VGA cells. BP identifies the
# record being edited, BX points to the next cell. ES is the VGA segment.
.code16
.intel_syntax noprefix
.global _start
.equ ENTRY, 2*(15*80+16)
.equ ROW, 2*(12*80+16)
_start:
    cli
    ljmp 0,start
start:
    xor ax,ax
    mov ss,ax
    mov sp,0x7c00
    mov ds,ax
    mov bp,ax
    cld
    mov word ptr [4*9], offset keyboard
    mov word ptr [4*9+2], ax
    mov word ptr [4*0x70], offset alarm
    mov word ptr [4*0x70+2], ax
    mov al,0xf9
    out 0x21,al
    mov al,0xfe
    out 0xa1,al
    mov ax,0xb800
    mov es,ax
    xor di,di
    mov ax,0x1f20
    mov cx,2000
    rep stosw
    # Require running 24h BCD RTC. Preserve mode, turn off periodic/update
    # interrupts, enable alarm. Index writes assume NMI normally enabled.
    mov al,11
    out 0x70,al
    in al,0x71
    mov ah,al
    and ah,0x86
    cmp ah,2
    je valid
refuse:
    hlt
    jmp refuse
valid:
    and al,0x8f
    or al,0x20
    xchg ax,dx
    mov al,11
    out 0x70,al
    xchg ax,dx
    out 0x71,al
    mov al,12
    out 0x70,al
    in al,0x71
    mov al,1
    out 0x70,al
    xor al,al
    out 0x71,al
refresh:
    cli
    call clock
    mov si,offset events
find:
    mov ax,[si]
    cmp dx,ax
    jb future
    mov ax,[si+2]
    cmp dx,ax
    jb current
    add si,6
    cmp si,offset end_events
    jb find
    mov si,offset events
    mov ax,[si]
future:
    mov cl,'>'
    jmp arm
current:
    mov cl,'*'
arm:
    # AX is the next change of state. DX remains the observed time.
    xchg al,ch
    mov al,3
    out 0x70,al
    mov al,ch
    out 0x71,al
    mov al,5
    out 0x70,al
    mov al,ah
    out 0x71,al
    mov di,ROW
    mov ax,0x1f20
    mov al,cl
    stosw
    mov al,' '
    stosw
    lodsw
    call time
    mov al,'-'
    stosw
    lodsw
    call time
    mov al,' '
    stosw
    mov si,[si]
print:
    lodsb
    test al,al
    jz pad_line
    stosw
    jmp print
pad_line:
    mov al,' '
clear:
    stosw
    cmp di,ROW+96
    jb clear
    mov si,dx
    call clock
    cmp si,dx
    jne refresh
    # At this boundary AX,CX,DX,SI,DI and arithmetic flags are dead.
    # BP and BX are editor state. Only the keyboard handler modifies them.
    sti
idle:
    hlt
    jmp refresh

time:
    mov cl,al
    mov al,ah
    call digits
    mov al,':'
    stosw
    mov al,cl
digits:
    .byte 0xd4,16   # AAM with base 16 breaks BCD into digits
    add ax,0x3030
    xchg al,ah
    stosb
    inc di
    mov al,ah
    mov ah,0x1f
    stosw
    ret

clock:
    mov dx,0xffff
again:
    mov cx,dx
    mov al,2
    out 0x70,al
    in al,0x71
    mov dl,al
    mov al,4
    out 0x70,al
    in al,0x71
    mov dh,al
    mov al,10
    out 0x70,al
    in al,0x71
    test al,128
    jnz clock
    cmp dx,cx
    jne again
    ret

alarm:
    mov al,12
    out 0x70,al
    in al,0x71
    mov al,0x20
    out 0xa0,al
    jmp ack
keyboard:
    in al,0x60
    cmp al,1
    je cancel
    dec ax
    cmp al,10
    ja ack
    aam   # AX=quotient:remainder of AL divided by ten
    test bp,bp
    jnz append
    dec ax
    cmp al,2
    ja ack
    imul bp,ax,6
    add bp,offset events
    inc ax
    xchg ax,dx
    call erase
    xchg ax,dx
append:
    add al,'0'
    mov es:[bx],al
    add bx,2
    cmp bl,(ENTRY+18)&255
    jb ack
    mov si,ENTRY+2
    call parse
    mov cx,dx
    call parse
    cmp cx,dx
    jae bad
    cmp cx,[bp-4]
    jb bad
    cmp dx,[bp+6]
    ja bad
    mov [bp],cx
    mov [bp+2],dx
    mov al,'+'
    jmp status
bad:
    mov al,'!'
status:
    mov es:[ENTRY+20],al
    xor bp,bp
ack:
    mov al,0x20
    out 0x20,al
    iret
cancel:
    xor bp,bp
    call erase
    jmp ack
erase:
    mov di,ENTRY
    mov bx,di
    mov cx,11
    mov ax,0x1e20
    rep stosw
    ret
parse:
    call pair
    mov dh,al
    call pair
    mov dl,al
    cmp dh,0x23
    ja invalid
    cmp dl,0x59
    jbe parsed
invalid:
    add sp,2     # discard return from parse, abort this editor transaction
    jmp bad
parsed:
    ret
pair:
    es lodsw
    shl al,4
    add al,es:[si]
    sub al,'0'
    inc si
    inc si
    ret

n1:    .asciz "Porada"
n2:    .asciz "Obed s Evou"
n3:    .asciz "Telefonat s Janem"
.byte 0,0,0  # terminator plus first zero gives a midnight lower bound
.org 492  # last upper bound is the boot signature 0xaa55
events:
.word 0x0900,0x0930,n1
.word 0x1315,0x1400,n2
.word 0x1640,0x1700,n3
end_events:
payload_end:
.org 510
.word 0xaa55

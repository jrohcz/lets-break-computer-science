# 386+ real mode, QEMU PC only. The BIOS reads the rest of the
# program once. There is NO disk write. A test medium occupies
# thirteen provisioned, file-backed guest bytes at physical 0x5000.
# See FORMAT.md for the persistence contract and failure model.
.code16
.intel_syntax noprefix
.global _start
.equ ENTRY, 2*(15*80+16)
.equ ROW, 2*(12*80+16)
.equ VROW, 2*(14*80+16)
.equ NV, 0x5000
.equ TRIP, 0x5020
.equ STOPPED, 0x5021
# Test build only. A host-provisioned count of 1..15 selects a single
# cut point across one or three commits. IRQs are still masked.
.macro checkpoint
.ifdef TEST_CUT
    dec byte ptr [TRIP]
    jnz 2f
    mov byte ptr [STOPPED],0x97
1:  hlt
    jmp 1b
2:
.endif
.endm
_start:
    cli
    ljmp 0,start
start:
    xor ax,ax
    mov ss,ax
    mov sp,0x7c00
    mov ds,ax
    mov es,ax
    mov bx,0x7e00
    mov ax,0x0202               # two additional sectors from sector 2
    mov cx,2
    xor dh,dh
    sti
    int 0x13                  # BIOS read only, DL = boot drive
    cli
    jc fault
    xor ax,ax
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
    call recover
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
    add si,8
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
    mov si,[si+2]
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
    mov di,VROW
    mov ax,0x1e56
    stosw
    mov si,offset events+4
    mov cx,3
versions:
    mov al,[si]
    shr al,2
    add al,'1'
    mov es:[di+2],ax
    mov al,[si]
    and al,3
    add al,'0'
    mov es:[di+16],ax
    add si,8
    add di,2
    loop versions
    mov word ptr es:[VROW+14],0x1e52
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

fault:
    cli
    mov ax,0xb800
    mov es,ax
    mov word ptr es:[ROW],0x4f3f
    jmp refuse

n1: .asciz "Porada"
n2: .asciz "Obed s Evou"
n3: .asciz "Telefonat s Janem"
spare: .byte 0
.space 6
events:
# BCD start, BCD end, version/room, physical slot, constant name pointer.
.word 0,0,0,n1
.word 0,0,0,n2
.word 0,0,0,n3
end_events:
.word 0xffff
boot_used:
.org 510
.word 0xaa55

alarm:
    mov al,12
    out 0x70,al
    in al,0x71
    mov al,0x20
    out 0xa0,al
    jmp ack
keyboard:
    in al,0x60
    cmp al,0x3c
    jb number
    cmp al,0x3f
    ja ack
    test bp,bp
    jnz ack
    cmp al,0x3c
    je migrate
    # F3 through F5 advance the room for each meeting, upgrading it.
    sub al,0x3d
    movzx ax,al
    imul bp,ax,8
    add bp,offset events
    mov al,[bp+4]
    inc ax
    and al,3
    or al,4
    mov [bp+4],al
    jmp changed
migrate:
    # Each record is individually committed, so a partially migrated
    # collection has a well-defined interpretation after a restart.
    mov bp,offset events
upgrade:
    test byte ptr [bp+4],4
    jnz next_record
    mov byte ptr [bp+4],4
    call publish
next_record:
    add bp,8
    cmp bp,offset end_events
    jb upgrade
    jmp confirmed
number:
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
    imul bp,ax,8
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
    cmp cx,[bp-6]
    jb bad
    cmp dx,[bp+8]
    ja bad
    mov [bp],cx
    mov [bp+2],dx
changed:
    call publish
confirmed:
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

# EAX contains up to 24 meaningful bits. PF on return is their parity.
parity:
    mov edx,eax
    shr edx,16
    xor dl,ah
    xor dl,al
    ret

# Convert a valid BCD time in AX to a minute index.
to_min:
    mov dx,ax
    mov al,dh
    .byte 0xd4,16
    aad
    imul cx,ax,60
    mov al,dl
    .byte 0xd4,16
    aad
    add ax,cx
    ret

# Convert a minute index in AX to HHMM BCD. Clobbers DX.
to_bcd:
    mov dl,60
    div dl
    mov dh,ah
    aam
    shl ah,4
    or ah,al
    mov dl,ah
    mov al,dh
    aam
    shl ah,4
    or al,ah
    mov ah,dl
    ret

# BP is the logical meeting pointer. No other keyboard registers live
# across this call. No intervening reader until IRET, single CPU only.
publish:
    mov ax,[bp]
    call to_min
    movzx ebx,ax
    mov ax,[bp+2]
    call to_min
    movzx eax,ax
    test byte ptr [bp+4],4
    jz legacy
    mov edx,eax
    dec edx
    imul eax,edx
    shr eax,1
    add eax,ebx
    movzx edx,byte ptr [bp+4]
    shl edx,20
    or eax,edx
    jmp protect
legacy:
    shl eax,11
    or eax,ebx
protect:
    call parity
    jp protected
    bts eax,23
protected:
    movzx bx,byte ptr [spare]
    mov cl,bl
    xor cl,[bp+5]
    dec cl
    mov dl,1
    shl dl,cl                # flip exactly one of the three selector bits
    imul bx,bx,3
    add bx,NV+1
    checkpoint
store0:
    mov [bx],al
    checkpoint
store1:
    mov [bx+1],ah
    checkpoint
    shr eax,16
store2:
    mov [bx+2],al
    checkpoint
commit:
    xor byte ptr [NV],dl
    checkpoint
    mov al,[bp+5]
    xchg al,[spare]
    mov [bp+5],al
    ret

# Boot recovery. Never read or validate the ignored slot.
recover:
    mov al,[NV]
    mov ah,al
    and ah,0xf8
    cmp ah,0xa8
    jne fault
    test al,4
    jz simple
    xor al,3
simple:
    and al,3
    mov [spare],al
    xor bx,bx
    mov si,NV+1
    mov di,offset events
read_slot:
    cmp bl,[spare]
    je skip
    mov [di+5],bl
    movzx eax,word ptr [si]
    movzx edx,byte ptr [si+2]
    shl edx,16
    or eax,edx
    call parity
    jnp fault
    and eax,0x7fffff
    mov byte ptr [di+4],0
    bt eax,22
    jnc v1
    mov edx,eax
    shr edx,20
    mov [di+4],dl
    and eax,0xfffff
    mov ecx,1
unrank:
    cmp eax,ecx
    jb decoded
    sub eax,ecx
    inc ecx
    jmp unrank
v1:
    mov ecx,eax
    shr ecx,11
    and eax,0x7ff
decoded:
    cmp cx,1439
    ja fault
    cmp ax,cx
    jae fault
    call to_bcd
    mov [di],ax
    mov ax,cx
    call to_bcd
    mov [di+2],ax
    add di,8
skip:
    add si,3
    inc bx
    cmp bx,4
    jb read_slot
    mov si,offset events
    call order
    add si,8
    call order
    sub si,8
    call order
    mov ax,[si+2]
    cmp ax,[si+8]
    ja fault
    mov ax,[si+10]
    cmp ax,[si+16]
    ja fault
    ret

# Swap only time, room/schema and physical location. Names stay in order.
order:
    mov ax,[si]
    cmp ax,[si+8]
    jbe ordered
    mov eax,[si]
    xchg eax,[si+8]
    mov [si],eax
    mov ax,[si+4]
    xchg ax,[si+12]
    mov [si+4],ax
ordered:
    ret
used:
.org 1536

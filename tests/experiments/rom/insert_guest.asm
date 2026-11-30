        org $100
        ld hl,$c9c9
        ld ($5f10),hl
        ld de,clear
        ld c,9
        call 5
        xor a
next:   ld (column),a
        ld a,32
        ld (loccol),a
        call locate
        ld b,80
draw:   push bc
        ld a,b
        and 1
        ld de,normal
        jr z,setattr
        ld de,reverse
setattr:ld c,9
        call 5
        pop bc
        push bc
        ld a,b
        and 63
        add a,33
        ld e,a
        ld c,2
        call 5
        pop bc
        djnz draw
        ld de,normal
        ld c,9
        call 5
        ld a,(column)
        add a,32
        ld (loccol),a
        call locate
        ; Exercise both values of R24 bit 7. The following operations
        ; also verify that insertion leaves the hardware cursor in place.
        ld a,24
        call readreg
        and $7f
        ld d,a
        ld a,(column)
        rrca
        and $80
        or d
        out (c),a
        call registers
        ld (saved),hl
        ld (saved+2),a
        call $5f10
        ld de,insert
        ld c,9
        call 5
        call $5f11
        call registers
        ld de,(saved)
        or a
        sbc hl,de
        jp nz,$5f1f
        ld hl,saved+2
        cp (hl)
        jp nz,$5f1f
        ld a,(column)
        inc a
        cp 80
        jp nz,next
        jp 0
locate: ld de,loc
        ld c,9
        call 5
        ld a,(loccol)           ; column 4 encodes '$', a BDOS 9 terminator
        ld e,a
        ld c,2
        jp 5
registers:
        ld a,14
        call readreg
        ld h,a
        ld a,15
        call readreg
        ld l,a
        ld a,24
readreg:ld d,a
        ld bc,$d600
wait:   in a,(c)
        jp p,wait
        out (c),d
        inc c
        in a,(c)
        ret
saved:  ds 3
column: db 0
loc:    db 27,'=',32+10,'$'
loccol: db 32
clear:  db $1a,'$'
insert: db 27,'Q','$'
reverse:db 27,'G4','$'
normal: db 27,'G0','$'

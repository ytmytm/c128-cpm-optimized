        org $100
        ld hl,$c9c9
        ld ($5f20),hl
        ld ($5f22),hl
        ld hl,commands
next:   ld a,(hl)
        or a
        jp z,0
        push hl
        ld de,locate
        ld c,9
        call 5
        pop hl
        ld e,(hl)
        inc hl
        push hl
        ld c,2
        call 5
        pop hl
        ld e,(hl)
        inc hl
        push hl
        ld c,2
        call 5
        pop hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        push de
        call $5f20
        ld c,9
        call 5
        call $5f21
        pop de
        ld b,32
        call $5f22
repeat_command:
        push bc
        push de
        ld c,9
        call 5
        pop de
        pop bc
        djnz repeat_command
        call $5f23
        pop hl
        jr next
locate: db 27,'=','$'
commands:
        db 32+10,32
        dw eol
        db 32,32
        dw eos
        db 32+10,32
        dw del
        db 32+10,32
        dw ins
        db 32+23,32
        dw lf
        db 0
eol:    db 27,'T','$'
eos:    db 27,'Y','$'
del:    db 27,'R','$'
ins:    db 27,'E','$'
lf:     db 10,'$'

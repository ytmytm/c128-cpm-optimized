        org $0100
        ld de,clear
        ld c,9
        call 5
        ld a,$c9
        ld ($5f10),a
        ld hl,0
draw:   push hl
        ld a,l
        and 63
        add a,33
        ld e,a
        ld c,2
        call 5
        pop hl
        inc hl
        ld a,h
        or a
        jr nz,more
        ld a,l
        cp 79
        jr nz,more
        push hl
        call checkpoint         ; immediately before the first line wraps
        ld de,reverse
        ld c,9
        call 5
        pop hl
more:   ld de,2017              ; scroll and finish on a partially filled row
        push hl
        or a
        sbc hl,de
        pop hl
        jr nz,draw
        call checkpoint
        jp 0

checkpoint:
        ld a,14
        call read_vdc
        ld ($5f11),a
        ld a,15
        call read_vdc
        ld ($5f12),a
        jp $5f10
read_vdc:
        ld bc,$d600
        ld d,a
ready:  in a,(c)
        jp p,ready
        out (c),d
        inc c
        in a,(c)
        ret
clear:  db $1a,'$'
reverse: db 27,'G4','$'

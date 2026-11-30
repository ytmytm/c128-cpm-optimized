; Replacement for FR$trk$sect, Z80 $03E3..$044E.
        org $03e3
        ld hl,($fd16)
        ld de,680
        or a
        sbc hl,de
        ld a,35
        jr nc,side
        add hl,de
        xor a
side:   ld ($2400),a
        inc hl
        inc hl
        ld de,357
        ld bc,$1500
        ld a,$b5                ; low byte of the 21-sector skew table
        or a
        sbc hl,de
        jr c,zone
        inc hl                  ; skip track 18 sector 0
        ld de,133
        ld bc,$1311
        ld a,$ca
        sbc hl,de
        jr c,zone
        ld de,108
        ld bc,$1218
        ld a,$dd
        sbc hl,de
        jr c,zone
        ld de,0
        ld bc,$111e
        ld a,$ef
zone:   add hl,de
        push af                 ; chosen skew table, all four in ROM page $0F
        ld d,0
        ld e,b
        jr test_high
high_byte:
        inc c
        sbc hl,de               ; carry clear from OR A
test_high:
        ld a,h
        or a
        jr nz,high_byte
low_byte:
        ld a,l
divide: inc c
        sub e
        jr nc,divide
        add a,e
        ld l,a
        ld a,($2400)
        add a,c
        ld ($fd03),a
        ld c,l
        ld b,d
        pop af
        ld l,a
        ld h,$0f
        add hl,bc
        ld a,(hl)
        ld ($fd04),a
        inc a
        ret
        if $ > $044f
        .error GCR routine exceeds its original ROM space
        endif
        defs $044f-$,0

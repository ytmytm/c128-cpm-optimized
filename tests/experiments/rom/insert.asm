; Optional overlay for the stock 16 KiB VDC text layout.
; $1000..$104E and $1800..$184E are temporary character/attribute buffers.
        org $0791
        call cursor_address_80         ; HL = cursor, A = columns remaining + 1
        dec a
        jp z,L0905                     ; last column: just write the space
        ld e,a
        ld a,24
        call wait_select_vdc
        in d,(c)
        push de                        ; restore copy/fill mode after the blit
        ld a,e
        cp 1
        jr z,insert_one
        push hl
        push af
        ld de,$1000
        call L08C5                     ; stage both planes, attribute offset $0800
        pop af
        pop de
        ld hl,$1000
        jr insert_shift
insert_one:
        ld d,h                         ; single byte has no destructive overlap
        ld e,l
insert_shift:
        inc de
        call L08C5
        ld a,24
        call wait_select_vdc
        pop de
        out (c),d
        ld hl,($2411)
        jp L0905                       ; blank with the current attribute
        if $ > delete_char_80
        .error Insert routine exceeds its original ROM slot
        endif

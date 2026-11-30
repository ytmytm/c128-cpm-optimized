; Block copy needs only the R18/R19 destination pointer. Reuse the
; packaged display ROM's high/low register writer (A = Rn, HL = value).
        org L08D8
        push af
        ld a,18
        call write_vdc_pair
        ld a,24
        call wait_select_vdc
        in a,(c)
        or $80
        out (c),a
        ex de,hl
        ld a,32
        call write_vdc_pair
        ex de,hl
        ld a,30
        call wait_select_vdc
        pop af
        out (c),a
        ret
font_dispatch:
        jr nz,L08B0             ; nonzero destination high byte selects a copy
        jp L0847                ; otherwise fill at HL with zero
        if $ > L08FE
        .error Block copy exceeds its ROM slot
        endif

; Verify the VDC's update pointer after a fill (including early 8563s).
        org $088f
        ex de,hl                ; DE = expected end; saved fill byte is on stack
        ld a,18
        call wait_select_vdc
        in h,(c)
        inc a                   ; R19 follows R18
        dec c
        call poll_index
        in l,(c)
        pop bc
check_fill:
        call compare_hl_de
        ret nc
        push bc                 ; B holds the fill byte
        call L0953
        pop af                  ; A = fill byte, BC still addresses $D601
        out (c),a
        ld b,a                  ; retain the byte across the next compare
        inc hl
        jr check_fill
        if $ > block_move
        .error Fill repair exceeds its ROM slot
        endif

; Batch whole-row upward moves within each plane of the 24-row user area.
        org $0702
        call screen_move
        org $0827
        ld hl,1840
        sbc hl,de               ; cursor_address_80 returns carry clear
        ld b,h
        ld c,l
        ld hl,80
        add hl,de               ; source is 80 bytes beyond destination
        ld a,b
        or a
        call screen_or_short
        jp L0705
        if $ > block_fill
        .error Delete line exceeds its ROM slot
        endif

; Keep the public charset entry and glyph uploader at their stock addresses.
; Store the original sequence as destination, packed length and source. A zero
; destination denotes a zero fill at the source address.
        org $05c6
        ld hl,font_ops
font_op:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        ld c,a
        and 7
        ld b,a
        xor c
        ld c,a
        inc hl
        ld a,(hl)
        inc hl
        push hl
        ld h,(hl)
        ld l,a
        ld a,d
        or a
        call font_dispatch
        pop hl
        inc hl
        ld a,l
        cp font_ops_end & $ff
        jr nz,font_op
        jr $0648
; Counts are multiples of eight. The low three bits carry the high byte.
font_record macro destination,length,source
        if (length & 7) | (length >> 11)
        .error Invalid packed font length
        endif
        dw destination
        db (length & $f8) | (length >> 8)
        dw source
        endm
font_ops:
        font_record 0,$400,$3800
        font_record $38a0,8,$37a0
        font_record $3890,8,$3690
        font_record $38e0,$18,$35e0
        font_record $3610,$198,$3010
        font_record 0,$200,$3000
        font_record $3400,8,$2000
        font_record $35b0,$28,$21b0
        font_record $3800,8,$21c0
        font_record $3810,$18,$21e0
        font_record $3c00,$3f8,$2400
font_ops_end:

screen_or_short:
        jp z,L08C2
screen_move:
        ex de,hl
        push bc
        call stream_plane
        pop bc
        set 3,h                 ; $0000..$077F -> $0800..$0F7F
        set 3,d
stream_plane:
        push de
        push bc
        xor a
        call L08D8              ; first 256 bytes, leaves both pointers intact
        pop de                  ; D full pages, E trailing bytes
stream_next:
        ld a,30
        call wait_select_vdc
        dec d
        jr z,stream_tail
        xor a
        out (c),a
        jr stream_next
stream_tail:
        ld a,e
        or a
        jr z,stream_done
        out (c),a
stream_done:
        pop de
        ret
        if $ > $0648
        .error Stream exceeds charset initialization slot
        endif

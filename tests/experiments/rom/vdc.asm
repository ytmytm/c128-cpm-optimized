; In-place alternatives for the 318020-05 window. Each entry retains its address.
        org $068f
        jr nz,advance_column
        jp $06cd                ; original wrap and scroll
advance_column:
        inc a
        ld ($2413),a
        inc hl                  ; $0907 preserved the screen address in HL
        ld ($2411),hl

        org $069c
        ld a,14
write_vdc_pair:
        call $0945
        out (c),h
        inc a                   ; R15 follows R14, BC is already $D601
        dec c
        call poll_index
        out (c),l
        ret

        org $0945
        ld bc,$d600
poll_index:
        in c,(c)
        ld c,0
        jp p,poll_index
        out (c),a
        inc c
        ret

        org $095a
        inc a                   ; R19 follows R18
        dec c
        call poll_index
        out (c),l

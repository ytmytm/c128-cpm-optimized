; Test-only U35 overlay for a disposable 80-column boot. Use the 40-column
; character-insert slot for the probe. Preserve the requested count in A so
; the original end-pointer check still expects all 80 bytes.
        org $0887
        call shortfill
        nop
        org insert_char_40
shortfill:
        push af
        cp 79
        jr nz,submit_fill
        ld a,h
        and $f7                 ; row 10 begins at $0320 or $0B20
        cp 3
        jr nz,submit_fill
        ld a,l
        cp $20
        jr nz,submit_fill
        pop af
        push af
        sub 3
        out (c),a
        jr submitted
submit_fill:
        pop af
        push af
        out (c),a
submitted:
        pop af
        ld b,0
        ret
shortfill_end:

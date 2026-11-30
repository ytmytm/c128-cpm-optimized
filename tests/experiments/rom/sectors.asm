; Runs in bank 0 after the boot test reaches its last transient.
        org $4800
        di
        ld a,$3f
        ld ($ff00),a
        ld sp,$7fff
        ld hl,0
again:  ld ($fd16),hl
        call $03e3
        call snapshot
        ld hl,result
        ld de,expected
        ld bc,11
        ldir
        call candidate
        call snapshot
        ld hl,result
        ld de,expected
        ld b,11
check:  ld a,(de)
        cp (hl)
        jp nz,failed
        inc hl
        inc de
        djnz check
        ld hl,($fd16)
        inc hl
        ld de,1360
        push hl
        or a
        sbc hl,de
        pop hl
        jr nz,again

; Measure the ROM entry only. The driver runs this same loop with both images.
timed:  ld hl,0
scan:   ld ($fd16),hl
        push hl
        call $03e3
        pop hl
        inc hl
        ld de,1360
        push hl
        or a
        sbc hl,de
        pop hl
        jr nz,scan
passed: halt
failed: halt

snapshot:
        ld (result+2),bc
        ld (result+4),de
        ld (result+6),hl
        push af
        pop hl
        ld (result),hl
        ld hl,($fd03)           ; physical track and sector
        ld (result+8),hl
        ld a,($2400)            ; scratch side offset
        ld (result+10),a
        ret
result: defs 11
expected: defs 11

; All internal branches in gcr.asm are relative. The absolute data references
; still point to the real ROM skew tables and BIOS workspace.
candidate: incbin "gcr.bin"

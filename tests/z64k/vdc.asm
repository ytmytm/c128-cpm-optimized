; Guest for the Z64K renderer and CP/M console test. Runs in TPA bank 1.
        org $100
        di
        xor a
        ld ($6204),a
        dec a
        ld ($6205),a
        ld hl,$4751
        ld ($6200),hl
        call wait_ack
        ei
        ld ix,cases
next_case:
        ld a,(ix+0)
        or a
        jr z,layouts
        ld de,position
        ld c,9
        call 5
        ld e,(ix+0)
        ld c,2
        call 5
        ld e,(ix+1)
        ld c,2
        call 5
        di
        ld hl,planar
        call upload
        ei
        ld e,(ix+2)
        ld d,(ix+3)
        push ix
        ld c,9
        call 5
        pop ix
        di
        call dump
        call reset_samples
        ld b,32
console_batch:
        push bc
        push ix
        call timer_start
        ld e,(ix+2)
        ld d,(ix+3)
        ei
        ld c,9
        call 5
        di
        call timer_sample
        pop ix
        pop bc
        djnz console_batch
        call checkpoint
        ei
        ld de,4
        add ix,de
        jr next_case
layouts:
        di
        ld a,10
        ld e,$20              ; hide cursor for pixel comparison
        call write_reg
        ld hl,planar
        call upload
        call checkpoint
        ld hl,striped
        call upload
        ld a,20
        ld e,0
        call write_reg
        ld a,21
        ld e,80
        call write_reg
        ld a,27
        call write_reg        ; 80 displayed + 80 skipped
        call checkpoint
        ld a,27
        ld e,0                ; wrong stride: negative rendering control
        call write_reg
        call checkpoint
        ; Two equally batched raw moves. Keep the last user row, status
        ; row and font outside the copy. Time the copy including READY.
        xor a
        ld (layout),a
next_layout:
        ld hl,planar
        ld e,8
        ld a,(layout)
        or a
        jr z,screen_base
        ld hl,striped
        ld e,0
screen_base:
        ld a,20
        call write_reg
        ld a,(layout)
        or a
        ld e,0
        jr z,screen_stride
        ld e,80
screen_stride:
        ld a,21
        call write_reg
        ld a,27
        call write_reg
        call upload
        call move_rows
        call dump
        call reset_samples
        ld b,32
copy_batch:
        push bc
        call timer_start
        call move_rows
        call timer_sample
        pop bc
        djnz copy_batch
        call checkpoint
        ld a,(layout)
        inc a
        ld (layout),a
        cp 2
        jr nz,next_layout
        jr $

move_rows:
        ld hl,80
        ld de,0
        ld ix,1840
        ld a,(layout)
        or a
        jr nz,one_span
        call copy_span
        ld hl,$850
        ld de,$800
        ld ix,1840
        jr copy_span
one_span:
        ld hl,160
        ld ix,3680
copy_span:
        push hl
        push de
        ld a,24
        ld bc,$d600
        ld d,a
wait_mode:
        in a,(c)
        jp p,wait_mode
        out (c),d
        inc c
        in a,(c)
        or $80
        ld e,a
        ld a,24
        call write_reg
        pop hl
        ld e,h
        ld a,18
        call write_reg
        ld e,l
        ld a,19
        call write_reg
        pop hl
        ld e,h
        ld a,32
        call write_reg
        ld e,l
        ld a,33
        call write_reg
        push ix
        pop hl
full_page:
        ld a,h
        or a
        jr z,last_bytes
        ld e,0
        ld a,30
        call write_reg
        dec h
        jr full_page
last_bytes:
        ld e,l
        ld a,30
        call write_reg
        dec c
wait_done:
        in a,(c)
        jp p,wait_done
        ret

; CIA2 timer A counts system cycles in this disposable emulator session.
; Each sample fits in 16 bits. The console still services normal IRQs.
reset_samples:
        ld hl,$6100
        ld (sample_ptr),hl
        ld bc,$dd0d
        ld a,1
        out (c),a                ; mask timer A as an NMI source
        ret
timer_start:
        ld bc,$dd0e
        xor a
        out (c),a
        ld c,4
        dec a
        out (c),a
        inc c
        out (c),a
        ld c,14
        ld a,$11
        out (c),a
        ret
timer_sample:
        ld bc,$dd0e
        xor a
        out (c),a
        ld hl,(sample_ptr)
        ld c,4
        in a,(c)
        cpl
        ld (hl),a
        inc hl
        inc c
        in a,(c)
        cpl
        ld (hl),a
        inc hl
        ld (sample_ptr),hl
        ret
sample_ptr: dw 0
layout: db 0

write_reg:
        ld bc,$d600
        ld d,a
regwait:in a,(c)
        jp p,regwait
        out (c),d
        inc c
        out (c),e
        ret
address_zero:
        ld a,18
        ld e,0
        call write_reg
        ld a,19
        call write_reg
        dec c
select_data:
        in a,(c)
        jp p,select_data
        ld a,31
        out (c),a
        ret
upload: call address_zero
        ld de,4096
send:   in a,(c)
        jp p,send
        inc c
        ld a,(hl)
        out (c),a
        dec c
        inc hl
        dec de
        ld a,d
        or e
        jr nz,send
        ret
dump:   call address_zero
        ld hl,$7000
receive:in a,(c)
        jp p,receive
        inc c
        in a,(c)
        ld (hl),a
        dec c
        inc hl
        ld a,h
        cp $80
        jr nz,receive
        ret
checkpoint:
        ld a,(stage)
        inc a
        ld (stage),a
        ld ($6204),a
        ld hl,$4751
        ld ($6200),hl
wait_ack:
        ld a,($6205)
        ld hl,stage
        cp (hl)
        jr nz,wait_ack
        ret
stage:  db 0
position:db 27,'=','$'
cases:  db 42,32
        dw eol
        db 32,32
        dw eos
        db 42,32
        dw del
        db 42,32
        dw ins
        db 55,32
        dw lf
        db 42,39
        dw ich
        db 39,39              ; delete at row 7: 1280 bytes per plane
        dw del
        db 51,39              ; delete at row 19: 320 bytes per plane
        dw del
        db 52,39              ; delete at row 20: 240 bytes per plane
        dw del
        db 54,39              ; delete at row 22: 80 bytes per plane
        dw del
        db 55,39              ; delete at row 23: 0 bytes per plane
        dw del
        db 0
eol:    db 27,'T','$'
eos:    db 27,'Y','$'
del:    db 27,'R','$'
ins:    db 27,'E','$'
lf:     db 10,'$'
ich:    db 27,'Q','$'
planar: incbin "planar.bin"
striped:incbin "striped.bin"

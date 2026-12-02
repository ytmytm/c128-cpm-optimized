; Real BDOS sequential reads: 20 KiB from M:, every byte checked twice.
        org 5000h
        maclib z80
        maclib method
        sta 0ff02h
        lxi sp,6ff0h
        lxi h,0c9c9h
        shld 5f01h
        shld 5f03h
        lxi d,8000h
        mvi c,26
        call 5
        call 5f01h
        call readfile
        call 5f02h
        call readfile
        call 5f03h
        jmp 5f05h
readfile:
        lxi h,fcb+12
        mvi b,24
clear:  mvi m,0
        inx h
        dcr b
        jnz clear
        lxi d,fcb
        mvi c,15
        call 5
        inr a
        jz 5f04h
        xra a
        sta expect
        lxi b,160
record: push b
        lxi d,fcb
        mvi c,20
        call 5
        ora a
        jnz 5f04h
        lxi h,8000h
        mvi b,128
        lda expect
check:  cmp m
        jnz 5f04h
        inr a
        inx h
        dcr b
        jnz check
        sta expect
        pop b
        dcx b
        mov a,b
        ora c
        jnz record
        lxi d,fcb
        mvi c,16
        jmp 5
expect: db 0
fcb:    db appdrive,'TIMING  BIN'
        ds 24
        end

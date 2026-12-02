; Read a 20 KiB file in 16 KiB + 4 KiB BDOS groups, checking every byte.
        org 5000h
        maclib z80
        maclib method
        sta 0ff02h
        lxi sp,6ff0h
        lxi h,0c9c9h
        shld 5f01h
        shld 5f03h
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
        lxi d,128
        call readgroup
        mvi b,64
        mvi e,0
        call verify
        lxi d,32
        call readgroup
        mvi b,16
        mvi e,64
        call verify
        lxi d,fcb
        mvi c,16
        jmp 5
readgroup:
        mvi c,44
        call 5
        lxi d,8000h
        mvi c,26
        call 5
        lxi d,fcb
        mvi c,20
        call 5
        ora a
        jnz 5f04h
        ret
verify: lxi h,8000h
checkpage: mov a,h
        sui 80h
        add e
        mov d,a
byte:   mov a,l
        xra d
        cmp m
        jnz 5f04h
        inr l
        jnz byte
        inr h
        dcr b
        jnz checkpage
        ret
fcb:    db appdrive,'TIMING  BIN'
        ds 24
        end

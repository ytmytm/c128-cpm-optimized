; Execute the bundled KEYFIG current-definition import/export routines.
        org 5000h
        maclib z80
        lxi sp,6ff0h
        lhld 1
        lxi d,57h
        dad d
        shld 14abh
        call 1459h
        lxi h,219ch
        lxi d,8000h
        lxi b,400h
        ldir
        lda 21bch
        xri 55h
        sta 21bch
        sta expected
        call 1479h
        call 1459h
        lda expected
        lxi h,21bch
        cmp m
        jnz failed
        lxi h,8000h
        lxi d,219ch
        lxi b,400h
        ldir
        call 1479h
        call 1459h
        lxi h,8000h
        lxi d,219ch
        lxi b,400h
check:  ldax d
        cmp m
        jnz failed
        inx h
        inx d
        dcx b
        mov a,b
        ora c
        jrnz check
        call 13d0h
        jnc failed
        lxi h,219ch
        lxi d,9000h
        lxi b,400h
        ldir
        lda 21bch
        xri 33h
        sta 21bch
        sta expected
        call 13d5h
        jnc failed
        call 13d0h
        jnc failed
        lda expected
        lxi h,21bch
        cmp m
        jnz failed
        lxi h,9000h
        lxi d,219ch
        lxi b,400h
        ldir
        call 13d5h
        jnc failed
        mvi a,5ah
        sta 5f06h
        jmp 5f03h
failed: jmp 5f04h
expected: db 0

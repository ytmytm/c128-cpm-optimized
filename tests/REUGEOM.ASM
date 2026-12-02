; Inspect the mounted M: DPB through the public BIOS vector.
        org 5000h
        maclib z80
        lxi sp,6ff0h
        lxi d,params
        mvi c,50
        call 5
        mov a,h
        ora l
        jz fail
        lxi d,12
        dad d
        mov e,m
        inx h
        mov d,m
        xchg
        lxi d,8000h
        lxi b,17
        ldir
        ei
        ; Exercise eligible EI interbank MOVE after mounting M:.
        lhld 1
        lxi d,3*(25-1)
        dad d
        shld moveop+1
        lxi d,3*(29-25)
        dad d
        shld xmoveop+1
        lxi h,3400h
fill:   mov a,h
        xra l
        mov m,a
        inx h
        mov a,h
        cpi 36h
        jnz fill
        lxi b,1
        call xmoveop
        lxi d,3400h
        lxi h,3400h
        lxi b,512
        call moveop
        lxi b,100h
        call xmoveop
        lxi d,3400h
        lxi h,3800h
        lxi b,512
        call moveop
        lxi h,3800h
verify: mov a,h
        sui 4
        xra l
        cmp m
        jnz fail
        inx h
        mov a,h
        cpi 3ah
        jnz verify
        jmp 5f08h
moveop: jmp 0
xmoveop: jmp 0
fail:   jmp 5f09h
params: db 9,0
        dw 12,1,0
        end

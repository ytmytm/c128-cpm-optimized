; Poll the public AUXIST after DEVICE selects the ACIA alone.
        org 5000h
        maclib z80
        maclib cxequ
        maclib method
        di
        sta bank$1
        lxi sp,6ff0h
        lxi h,0c9c9h
        shld 5f01h
        call 5f01h
        lxi b,4096
poll:   push b
        call auxistadr
        ora a
        jnz 5f04h
        pop b
        dcx b
        mov a,b
        ora c
        jrnz poll
        call 5f02h
        ldai
        jpe 5f04h
        lda force$map
        cpi 7fh
        jrnz 5f04h
        jmp 5f03h

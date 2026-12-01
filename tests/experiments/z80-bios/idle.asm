; Bound the whole interrupt cost; this is not a proposal to disable IRQs.
        org 5000h
        sta 0ff02h
        lxi sp,6ff0h
        lxi h,0c9c9h
        shld 5f01h
        shld 5f03h
        di
        call 5f01h
        lxi b,0
loopdi: dcx b
        mov a,b
        ora c
        jnz loopdi
        call 5f02h
        ei
        call 5f03h
        lxi b,0
loopei: dcx b
        mov a,b
        ora c
        jnz loopei
        call 5f04h
        jmp 5f05h
        end

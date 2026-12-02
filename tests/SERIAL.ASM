; Keep a wrong AUX byte observable and return to CCP on both paths.
        org 100h
        lxi h,0c9c9h
        shld 5f07h
        lxi h,5f09h
        mvi m,0c9h
        mvi e,5ah
        mvi c,4
        call 5
        mvi c,3
        call 5
        sta 5f08h
        cpi 5ah
        jz passed
        call 5f09h
        jmp 0
passed: call 5f07h
        jmp 0
        end

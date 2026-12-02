; Compare the emitted GCR setup against four stock-ROM translations per block.
        org 5000h
        maclib z80
        maclib cxequ
        maclib method
        di
        sta bank$0
        lxi sp,6ff0h
        mvi a,0c9h
        sta listadr
        lxi h,0c9c9h
        shld 5f01h
        lxi h,0
        shld block
        call 5f01h
again:  lhld block
        dad h
        dad h
        shld @trk
        lxi d,expected
        mvi b,4
oracle: push b
        push d
        RCALL FR$trk$sect
        lhld vic$trk
        pop d
        mov a,l
        stax d
        inx d
        mov a,h
        stax d
        inx d
        lhld @trk
        inx h
        shld @trk
        pop b
        djnz oracle
        lhld block
        shld @trk
        mvi a,dsk$c128
        call setupadr
        lxi h,bufferadr
        lxi d,expected
        mvi b,8
check:  ldax d
        cmp m
        jnz 5f04h
        inx d
        inx h
        djnz check
        lhld block
        inx h
        shld block
        lxi d,340
        ora a
        dsbc d
        jrnz again
        mvi a,05ah
        sta 5f06h
        call 5f02h
        lxi h,0
        shld block
repeat: lhld block
        shld @trk
        mvi a,dsk$c128
        call setupadr
        lhld block
        inx h
        shld block
        lxi d,340
        ora a
        dsbc d
        jrnz repeat
        jmp 5f03h
block:  dw 0
expected: ds 8

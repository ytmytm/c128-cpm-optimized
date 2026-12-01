; Disposable bank-1 guest: empty polling and buffered/macro keyboard states.
        org 5000h
        maclib z80
        maclib cxequ
        maclib method
        di
        sta bank$0
        lxi sp,6ff0h
        lxi h,8000h
        shld civec             ; SCB console-input vector: keyboard only
        xra a
        sta key$buf
        lxi h,0
        shld msgptr
        lxi h,key$buffer
        shld key$get$ptr
        mvi m,0ffh
        sta bank$1
        lxi h,0c9c9h
        shld 5f01h
        call constadr
        ora a
        jnz 5f04h
        ldai
        jpe 5f04h              ; CONST must preserve DI
        lda force$map
        cpi 7fh
        jnz 5f04h
        call 5f01h
        lxi b,4096
poll:   push b
        call constadr
        ora a
        jnz 5f04h
        pop b
        dcx b
        mov a,b
        ora c
        jnz poll
        call 5f02h
        sta bank$0
        mvi a,'A'
        sta key$buf
        sta bank$1
        call constadr
        cpi 0ffh
        jnz 5f04h
        sta bank$0
        lda key$buf
        cpi 'A'
        jnz 5f04h
        xra a
        sta key$buf
        lxi h,0fe00h
        mvi m,'B'
        inx h
        mvi m,0
        dcx h
        shld msgptr
        sta bank$1
        call constadr
        cpi 0ffh
        jnz 5f04h
        sta bank$0
        lda key$buf
        cpi 'B'
        jnz 5f04h
        lhld msgptr
        mov a,h
        ora l
        jnz 5f04h
        ; A queued RETURN must use the full translator and consume its slot.
        xra a
        sta key$buf
        lhld key$get$ptr
        mvi m,1                 ; RETURN matrix index in CXKYCODE.ASM
        inx h
        mvi m,0
        sta bank$1
        call constadr
        cpi 0ffh
        jnz 5f04h
        sta bank$0
        lda key$buf
        cpi 0dh
        jnz 5f04h
        lxi h,key$buffer
        mov a,m
        inr a
        jnz 5f04h
        ; With no input devices selected, queued keys must not report ready.
        lxi h,0
        shld civec
        sta bank$1
        call constadr
        ora a
        jnz 5f04h
        jmp 5f03h
        end

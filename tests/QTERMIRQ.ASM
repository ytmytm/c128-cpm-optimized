; Call the shipped QTERM hook with its receive queue below common RAM.
        maclib z80
        maclib port
        org 5000h
        di
        sta 0ff04h
        lxi sp,6ff0h
        lxi h,0
        shld 0df00h
        sta 0ff03h
        lxi h,0a5a5h
        shld 0df00h
        shld 0df02h
        shld 0df04h
        sta 0ff04h
        mvi a,'A'
        call send
        sta 0ff03h
        lxi b,1234h
        lxi d,5678h
        lxi h,9abch
        stc
        mvi a,55h
        call 0fe00h
        jnc fail
        cpi 55h
        jnz fail
        mov a,b
        cpi 12h
        jnz fail
        mov a,c
        cpi 34h
        jnz fail
        mov a,d
        cpi 56h
        jnz fail
        mov a,e
        cpi 78h
        jnz fail
        mov a,h
        cpi 9ah
        jnz fail
        mov a,l
        cpi 0bch
        jnz fail
        lda 0ff00h
        cpi 3eh
        jnz fail
        lxi h,0df00h
        mvi b,6
check0: mov a,m
        cpi 0a5h
        jnz fail
        inx h
        dcr b
        jnz check0
        sta 0ff04h
        lda 0df01h
        cpi 1
        jnz fail
        lda 0df03h
        cpi 'A'
        jnz fail
        mvi a,'B'
        call send
        call 0fe00h
        lda 0ff00h
        cpi 7eh
        jnz fail
        lda 0df01h
        cpi 2
        jnz fail
        lda 0df04h
        cpi 'B'
        jnz fail
        mvi a,'C'
        call send
        sta 0ff01h              ; bank 0, I/O hidden
        call 0fe00h
        lda 0ff00h
        cpi 3fh
        jnz fail
        sta 0ff04h
        lda 0df01h
        cpi 3
        jnz fail
        lda 0df05h
        cpi 'C'
        jnz fail
        mvi a,'D'
        call send
        sta 0ff02h              ; bank 1, I/O hidden
        call 0fe00h
        lda 0ff00h
        cpi 7fh
        jnz fail
        lda 0df01h
        cpi 4
        jnz fail
        lda 0df06h
        cpi 'D'
        jnz fail
        ldai
        jpe fail
        jmp 5f08h
send:   lxi b,port65
        outp a
        inr c
wait:   inp a
        ani 8
        jrz wait
        ret
fail:   jmp 5f09h
        end

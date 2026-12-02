; SwiftLink QTERM receive hook, derived from Goodenough's QT-C128X.Z.
; SUBMIT can lower the ring buffer below common RAM. Select its bank
; explicitly, then restore the interrupted mapping before the BIOS IRQ.
        maclib z80
        maclib profile
        maclib cxequ
        org 03feh
        dw qterm$irq             ; build-time destination, not copied code
        org 0400h
        di
        push h
        push b
        push psw
        push d
        lda 0ff00h
        mov d,a
        sta 0ff04h              ; I/O visible, bank 1
        lxi b,port65+1
        inp a
        ani 8
        jrz done
here:   lxi h,0                 ; patched by QTERM initialization
        mov a,m
        inx h
        mov c,m
        inr c
        cmp c
        jrz done
        mov m,c
        inx h
        mvi b,0
        dad b
        lxi b,port65
        inp a
        mov m,a
done:   mov a,d
        sta 0ff00h
        pop d
        pop psw
        pop b
        pop h
        jmp 0                   ; patched with the preceding IRQ vector
        end

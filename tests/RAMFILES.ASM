; Scripted BDOS file workload. Enter after DONE.COM, with records at 6000h.
; Each item is operation, expected record count, seed, FCB drive and 8.3 name.
        org 5000h
        maclib z80
        lxi sp,5ef0h
        mvi c,45
        mvi e,0ffh
        call 5
        lxi d,buf
        mvi c,26
        call 5
        lxi h,6000h
next:   shld cursor
        mov a,m
        ora a
        jz 5f08h
        lxi d,op
        lxi b,16
        ldir
        lxi h,fcb+12
        mvi b,24
clear:  mvi m,0
        inx h
        djnz clear
        lda op
        cpi 'D'
        jz erase
        cpi 'R'
        jz read
        mvi c,22
        call file
        mov b,a
        lda op
        cpi 'X'
        jnz made
        inr b
        jnz fail
        jmp advance
made:   inr b
        jz fail
write:  lhld left
        mov a,h
        ora l
        jz filled
        call pattern
        mvi c,21
        call file
        ora a
        jnz fail
        call decleft
        jmp write
filled: lda op
        cpi 'F'
        jnz close
        mvi c,21
        call file
        cpi 2           ; no free data blocks
        jnz fail
        jmp close
read:   mvi c,15
        call checked
again:  mvi c,20
        call file
        mov b,a
        lhld left
        mov a,h
        ora l
        jz eof
        mov a,b
        ora a
        jnz fail
        call pattern
        call decleft
        jmp again
eof:    dcr b
        jnz fail
close:  mvi c,16
        call checked
        jmp advance
erase:  mvi c,19
        call checked
advance: lhld cursor
        lxi d,16
        dad d
        jmp next
checked: call file
        inr a
        jz fail
        ret
file:   lxi d,fcb
        jmp 5
decleft: lhld left
        dcx h
        shld left
        ret
; Include both record index bytes so a 32 KiB wrap is observable.
pattern: lhld left
        xchg
        lxi h,buf
        mvi b,128
byte:   lda seed
        add b
        xra e
        add d
        mov c,a
        lda op
        cpi 'R'
        jz compare
        mov m,c
compare: mov a,m
        cmp c
        jnz fail
        inx h
        djnz byte
        ret
fail:   jmp 5f09h
cursor: dw 0
op:     db 0
left:   dw 0
seed:   db 0
fcb:    ds 36
buf:    ds 128
        end

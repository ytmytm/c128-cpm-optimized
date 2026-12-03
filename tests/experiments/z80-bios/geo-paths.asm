; Entire public BIOS READ/WRITE path, including staging and CPU handoff.
        org 5000h
        maclib z80
        maclib cxequ
        maclib method
        di
        sta bank$0
        lxi sp,6ff0h
        if dmabank
        sta bank$1
        endif
        lxi h,4800h
fill:   mov a,l
        xri 0a5h
        mov m,a
        inr l
        jnz fill
        sta bank$1
        ei
        lxi h,0c9c9h
        shld 5f01h
        lxi b,diskidx
        mvi a,9
        call bios
        mov a,h
        ora l
        jz 5f04h
        lxi b,24
        mvi a,10
        call bios
        lxi b,0
        mvi a,11
        call bios
        lxi b,4800h
        mvi a,12
        call bios
        mvi a,dmabank
        sta params+1
        mvi a,28
        call bios
        mvi a,14
        call bios
        ora a
        jnz 5f04h
        di
        if dmabank = 0
        sta bank$0
        endif
        lxi h,4800h
wipe:   mvi m,0
        inr l
        jnz wipe
        sta bank$1
        ei
        mvi a,13
        call bios
        ora a
        jnz 5f04h
        call verify
        call 5f01h
        mvi a,64
pairs:  push psw
        mvi a,14
        call bios
        ora a
        jnz 5f04h
        mvi a,13
        call bios
        ora a
        jnz 5f04h
        pop psw
        dcr a
        jnz pairs
        call 5f02h
        call verify
        if dmabank
        call lowtests
        endif
        if nativelayout
        lxi b,0ff00h
        mvi a,12
        call bios
        mvi a,13
        call bios
        dcr a
        jnz 5f04h
        mvi a,14
        call bios
        dcr a
        jnz 5f04h
        lda force$map
        cpi 7fh
        jnz 5f04h
        endif
        jmp 5f03h
verify: di
        if dmabank = 0
        sta bank$0
        endif
        lxi h,4800h
check:  mov a,l
        xri 0a5h
        cmp m
        jnz 5f04h
        inr l
        jnz check
        sta bank$1
        ei
        ret
; Program loaders use low TPA buffers. With I/O visible the Z80 maps
; 1000-13FF to color RAM, so this must use staging rather than native I/O.
lowtests:
        lxi b,25
        mvi a,10
        call bios
        lxi h,lowlist
        shld lowitem
        mvi a,4
lowcase:
        sta lowleft
        lhld lowitem
        mov e,m
        inx h
        mov d,m
        inx h
        shld lowitem
        xchg
        shld lowptr
        lxi b,256
lowfill:
        mov a,h
        xra l
        xri 5ah
        mov m,a
        inx h
        dcx b
        mov a,b
        ora c
        jnz lowfill
        lbcd lowptr
        mvi a,12
        call bios
        mvi a,14
        call bios
        ora a
        jnz 5f04h
        lhld lowptr
        lxi b,256
lowwipe:
        mvi m,0
        inx h
        dcx b
        mov a,b
        ora c
        jnz lowwipe
        mvi a,13
        call bios
        ora a
        jnz 5f04h
        lhld lowptr
        lxi b,256
lowcheck:
        mov a,h
        xra l
        xri 5ah
        cmp m
        jnz 5f04h
        inx h
        dcx b
        mov a,b
        ora c
        jnz lowcheck
        lda lowleft
        dcr a
        jnz lowcase
        ret
lowlist: dw 0f80h,1080h,1380h,1480h
lowitem: dw 0
lowptr:  dw 0
lowleft: db 0
bios:   sta params
        sbcd params+2
        lxi d,params
        mvi c,50
        jmp 5
params: db 0,0
        dw 0,1,0
        end

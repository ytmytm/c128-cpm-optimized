* = $4800
; Called as 8502 BIOS user function 9 with KERNAL and I/O hidden.
lda #1
sta $d030
lda #$3f
sta $ff00
ldx #$27
ldy #$52
lda #$91
brk
!byte 0
cmp #$91
bne bad
; Synthesize the hardware NMI frame and dispatch through the RAM vector.
lda #>resume
pha
lda #<resume
pha
php
lda #$5d
jmp ($fffa)
resume:
cmp #$5d
bne bad
cpx #$27
bne bad
cpy #$52
bne bad
lda $ff00
cmp #$3f
bne bad
lda #$bd
sta $fd06
rts
bad:
lda #0
sta $fd06
rts

* = $5000
; Z80 guest. Run BIOS command 13 with interrupts disabled and enabled.
!byte $f3,$32,$01,$ff       ; DI / LD ($ff01),A -> bank zero
!byte $31,$f0,$6f           ; LD SP,$6ff0
!byte $01,$30,$d0,$3e,1,$ed,$79 ; BC=$d030 / A=1 / OUT (C),A
!byte $3e,13,$cd
!word fun65
!byte $ed,$57,$ea           ; LD A,I / JP PE,fail
!word fail
!byte $01,$30,$d0,$ed,$78,$e6,1,$c2 ; IN A,($d030) / AND 1 / JP NZ,fail
!word fail
!byte $fb,$3e,13,$cd
!word fun65
!byte $ed,$57,$e2           ; LD A,I / JP PO,fail
!word fail
!byte $21,$00,$48,$22,$05,$fd  ; LD HL,$4800 / LD ($fd05),HL
!byte $3e,9,$cd
!word fun65
!byte $fe,$bd,$c2
!word fail
!byte $01,$30,$d0,$ed,$78,$e6,1,$c2
!word fail
pass:
!byte $76
fail:
!byte $76

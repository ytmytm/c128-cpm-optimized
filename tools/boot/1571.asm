; CBM autoboot sector loaded by the C128 KERNAL at $0b00.
* = $0b00
!text "CBM"
!fill 6,0
lda #15
ldx $ba
stx selected
tay
jsr $ffba
lda #5
ldx #<burst
ldy #>burst
jsr $ffbd
jsr $ffc0
lda #15
jsr $ffc3
sei
jsr $ff84
lda #$3e
sta $ff00
ldx #shim_end-shim-1
copy:
lda shim,x
sta $2000,x
dex
bpl copy
lda #$c3
sta $ffee
lda #0
sta $ffef
lda #$20
sta $fff0
jmp $ffd0
burst: !text "U0>V1"
shim:
; Z80 ROM entry $0008, followed by the initialization at $018c.
!hex 31773c 3e3f 3200ff       ; LD SP,$3c77 / map bank 0 RAM
!hex 210030 110130 01ffce     ; clear $3000 through $feff
!hex 75 edb0
!hex 21220d 110030 01c301 edb0 ; copy ROM 8502 driver to $3000
; Patch both SETLFS calls in the relocated 8502 loader.
!byte $3e
selected: !byte 8
!hex 32e330 321331           ; LD ($30e3),A / LD ($3113),A
!hex c3a601                  ; resume ROM at $01a6
shim_end:
!fill $0bff-*,0
!byte $ff

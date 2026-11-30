* = $4800
lda #0
sta $dfff
lda #24
sta $dffe
ldx #0
lda $fd03
bne read
write:
lda $fe00,x
sta $de00,x
inx
bne write
rts
read:
lda $de00,x
sta $fe00,x
inx
bne read
rts

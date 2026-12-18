; Monitor-only 8502 probe for an already open command channel.
; The probe never resets a drive flag. Only the literal zero reply is clean.
* = $2000
    jsr en_kernal
    ldx #channel
    jsr $ffc9
    bcs failed
    ldy #0
send:
    tya
    pha
    lda command,y
    jsr $ffd2
    pla
    tay
    iny
    cpy #6
    bne send
    jsr $ffcc
    ldx #channel
    jsr $ffc6
    bcs failed
    jsr $ffcf
    pha
    jsr $ffb7
    and #$bf
    bne error
    pla
    jmp done
error:
    pla
failed:
    lda #$ff
done:
    sta $fd06
    jmp $ffcc
command:
    !text "M-R"
    !byte flag,0,1

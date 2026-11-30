; Boundaries for the VICE stopwatch. Each RET has its own address.
	org	0100h
begin   equ     5f01h
shown   equ     5f02h
cold    equ     5f03h
warm    equ     5f04h
lookups equ     5f05h
        lxi     h,0c9c9h
        shld    begin
        shld    cold
        mvi     a,0c9h
        sta     lookups
        call    begin
	lxi	b,1024
chars:	push	b
	mvi	e,'X'
	mvi	c,2
	call	5
	pop	b
	dcx	b
	mov	a,b
	ora	c
	jnz	chars
	call	shown
	call	readfile
	call	cold
	call	readfile
	call	warm
	mvi	b,64
lookup:	push	b
	call	openfile
	call	closefile
	pop	b
	dcr	b
	jnz	lookup
	call	lookups
	jmp	0

; Open a fresh FCB on both passes so the second read measures cached I/O.
readfile:
	call	openfile
	mvi	b,96
record:	push	b
	lxi	d,fcb
	mvi	c,20
	call	5
	ora	a
	jnz	fail
	pop	b
	dcr	b
	jnz	record
closefile:
	lxi	d,fcb
	mvi	c,16
	jmp	5
openfile:
	lxi	h,fcb+12
	mvi	b,24
clear:	mvi	m,0
	inx	h
	dcr	b
	jnz	clear
	lxi	d,fcb
	mvi	c,15
	call	5
	inr	a
	jz	fail
	ret
fail:	jmp	fail
fcb:	db	1,'TIMING  BIN'
	ds	24
	end

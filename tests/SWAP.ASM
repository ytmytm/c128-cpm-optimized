; The host changes unit 9 at mark+2. PAYLOAD also checks the file up to ENDPAGE.
	maclib	symbols
result	equ	mark+0d0h
	org	100h
	lxi	h,0c9c9h
	shld	mark
	shld	mark+2
	shld	mark+4
	lxi	h,mark
	call	mark
	if	payload
	call	open
	lxi	h,mark+6
	mvi	m,0c9h
	call	mark+6
	mvi	a,1
	sta	reading+1	; skip data only during the initial login
	endif
	call	open
	sta	result
	lxi	h,mark+1
	call	mark+1
	call	open
	sta	result+1
	if	(dirty ne 0) or opened
	mvi	c,45
	mvi	e,0ffh	; return disk errors to the caller
	call	5
	if	other eq 1
	lxi	d,second
	mvi	c,15
	call	5
	inr	a
	jz	fail
	endif
	call	openfile
	endif
	if	dirty ne 0
	if	guarded
	lxi	h,2000h
	mov	a,m
	xri	5ah
	mov	m,a
	endif
	lxi	d,2000h
	mvi	c,26
	call	5
	lxi	d,fcb
	mvi	c,21
	call	5
	ora	a
	jnz	fail
	endif
	lxi	h,mark+2
	call	mark+2
	; Allow time for the simulated drive door to close.
	if	guarded
	mvi	d,4	; wait through VICE's second write-protect transition
	endif
	lxi	b,0
delay:	dcx	b
	mov	a,b
	ora	c
	jnz	delay
	if	guarded
	dcr	d
	jnz	delay
	endif
	lxi	h,mark+3
	call	mark+3
	if	other eq 2
; OPEN Y consumes the change indication. Try a write via X's old FCB.
	lxi	d,second
	mvi	c,15
	call	5
	shld	result+4
	lxi	d,2000h
	mvi	c,26
	call	5
	lxi	d,fcb
	mvi	c,21
	call	5
	shld	result+6
	mvi	c,48
	call	5
	shld	result+8
	mvi	c,29
	call	5
	shld	result+10
	else
	if	(dirty ne 0) or opened
	if	other ne 0
	lxi	d,second
	else
	lxi	d,fcb
	endif
	mvi	c,dirty+16*opened
	call	5
	shld	result+4
	endif
	endif
	call	open
	sta	result+2
	lxi	h,mark+5
	call	mark+5
	lxi	d,2
	mvi	c,37
	call	5
	ora	a
	jnz	fail
	call	open
	sta	result+3
	if	other eq 2
	mvi	c,29
	call	5
	shld	result+12
	endif
	lxi	h,mark+4
	call	mark+4
	jmp	0
openfile:	lxi	h,fcb+12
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
open:	call	openfile
	lda	fcb+15
	push	psw
	if	payload
reading:	mvi	a,0
	ora	a
	jz	close
	lxi	h,2000h
loop:	push	h
	xchg
	mvi	c,26
	call	5
	lxi	d,fcb
	mvi	c,20
	call	5
	ora	a
	jnz	fail
	pop	h
	lxi	d,128
	dad	d
	mov	a,h
	cpi	endpage
	jnz	loop
	endif
close:	lxi	d,fcb
	mvi	c,16
	call	5
	inr	a
	jz	fail
	pop	psw
	ret
fail:	hlt
	jmp	fail
fcb:	db	2,'MEDIA   BIN'
	ds	24
	if	other ne 0
second:	db	2,'OTHER   BIN'
	db	0,0,0,0,0,0,0,0,0,0,0,0
	db	0,0,0,0,0,0,0,0,0,0,0,0
	endif
	end

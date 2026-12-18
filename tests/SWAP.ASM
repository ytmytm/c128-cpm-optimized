; The host changes unit 9 at 5F32. PAYLOAD also checks the file up to ENDPAGE.
	maclib	symbols
	org	100h
	lxi	h,0c9c9h
	shld	5f30h
	shld	5f32h
	shld	5f34h
	lxi	h,5f30h
	call	5f30h
	if	payload
	call	open
	lxi	h,5f36h
	mvi	m,0c9h
	call	5f36h
	mvi	a,1
	sta	reading+1	; skip data only during the initial login
	endif
	call	open
	sta	6000h
	lxi	h,5f31h
	call	5f31h
	call	open
	sta	6001h
	if	(dirty ne 0) or opened
	mvi	c,45
	mvi	e,0ffh	; return disk errors to the caller
	call	5
	if	other
	lxi	d,second
	mvi	c,15
	call	5
	inr	a
	jz	fail
	endif
	call	openfile
	endif
	if	dirty ne 0
	lxi	d,2000h
	mvi	c,26
	call	5
	lxi	d,fcb
	mvi	c,21
	call	5
	ora	a
	jnz	fail
	endif
	lxi	h,5f32h
	call	5f32h
	; Allow time for the simulated drive door to close.
	lxi	b,0
delay:	dcx	b
	mov	a,b
	ora	c
	jnz	delay
	lxi	h,5f33h
	call	5f33h
	if	(dirty ne 0) or opened
	if	other
	lxi	d,second
	else
	lxi	d,fcb
	endif
	mvi	c,dirty+16*opened
	call	5
	shld	6004h
	endif
	call	open
	sta	6002h
	lxi	h,5f35h
	call	5f35h
	lxi	d,2
	mvi	c,37
	call	5
	ora	a
	jnz	fail
	call	open
	sta	6003h
	lxi	h,5f34h
	call	5f34h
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
	if	other
second:	db	2,'OTHER   BIN'
	db	0,0,0,0,0,0,0,0,0,0,0,0
	db	0,0,0,0,0,0,0,0,0,0,0,0
	endif
	end

	maclib	symbols
; Read 12 KiB with return-error mode, then retry on the same or replacement disk.
	org	100h
	lxi	h,0c9c9h
	shld	6000h
	shld	6006h
	mvi	c,45
	mvi	e,0ffh
	call	5
	call	load
	shld	6002h
	lxi	h,6000h
	call	6000h
	if	same
	xra	a
	sta	fcb+32
	call	retry
	else
	lxi	b,0
delay:	dcx	b
	mov	a,b
	ora	c
	jnz	delay
	lxi	d,2
	mvi	c,37
	call	5
	ora	a
	jnz	fail
	call	load
	endif
	shld	6004h
	lxi	h,6001h
	call	6001h
fail:	hlt
load:	lxi	h,fcb+12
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
retry:
	lxi	d,2000h
	mvi	c,26
	call	5
	mvi	e,96
	mvi	c,44
	call	5
	lxi	d,fcb
	lxi	h,6006h
	call	6006h
	mvi	c,20
	call	5
	ret
fcb:	db	2,'MEDIA   BIN'
	ds	24
	end

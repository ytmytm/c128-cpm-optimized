; Scratch REU: 16 KiB MULTIO writes and reads across 512 KiB boundaries.
	org	100h
	maclib	z80
	lxi	b,12
	mvi	a,9
	call	bios
	mov	a,h
	ora	l
	jz	fail
	lxi	h,4000h
fill:	mov	a,h
	xra	l
	mov	m,a
	inx	h
	mov	a,h
	cpi	80h
	jnz	fill
	mvi	a,7
	sta	hightrk
	call	roundtrip
	mvi	a,15
	sta	hightrk
	call	roundtrip
	jmp	0
roundtrip:
	mvi	a,14
	sta	operation
	call	transfer
	lxi	h,4000h
clear:	mvi	m,0
	inx	h
	mov	a,h
	cpi	80h
	jnz	clear
	mvi	a,13
	sta	operation
	call	transfer
	lxi	h,4000h
verify:	mov	a,h
	xra	l
	cmp	m
	jnz	fail
	inx	h
	mov	a,h
	cpi	80h
	jnz	verify
	ret
transfer:
	lxi	b,64
	mvi	a,23
	call	bios
	lxi	h,4000h
sector:
	push	h
	mov	b,h
	mov	c,l
	mvi	a,12
	call	bios
	pop	h
	push	h
	mov	a,h
	sui	40h
	adi	0f8h
	mov	c,a
	lda	hightrk
	aci	0
	mov	b,a
	mvi	a,10
	call	bios
	lxi	b,0
	lda	operation
	call	bios
	ora	a
	jnz	fail
	pop	h
	inr	h
	mov	a,h
	cpi	80h
	jnz	sector
	ret
fail:	jmp	9004h
bios:	sta	params
	sbcd	params+2
	lxi	d,params
	mvi	c,50
	jmp	5
hightrk: db	0
operation: db	0
params:	db	0,0
	dw	0,1,0
	end

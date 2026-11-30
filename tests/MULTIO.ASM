; Exercise the public BIOS through BDOS function 50. Scratch REU only.
	org	100h
	maclib	z80
	lxi	h,0c9c9h
	shld	9001h
	shld	9003h
	shld	9005h
	; Run all four XMOVE combinations. Bank 0 scratch is the unused
	; boot-loader workspace at $3400. The TPA runs in bank 1.
	lhld	1
	lxi	d,3*(25-1)
	dad	d
	shld	moveop+1
	lxi	d,3*(29-25)
	dad	d
	shld	xmoveop+1
	lxi	h,3400h
pattern: mov	a,h
	xra	l
	mov	m,a
	inx	h
	mov	a,h
	cpi	36h
	jnz	pattern
	lxi	b,1			; source 1, destination 0
	lxi	d,3400h
	lxi	h,3400h
	call	copy512
	call	9005h
	lxi	b,0
	lxi	d,3400h
	lxi	h,3600h
	call	copy512
	call	9006h
	lxi	b,100h			; source 0, destination 1
	lxi	d,3600h
	lxi	h,3800h
	call	copy512
	lxi	b,101h
	lxi	d,3800h
	lxi	h,3a00h
	call	copy512
	lxi	h,3a00h
verify: mov	a,h
	sui	6
	xra	l
	cmp	m
	jnz	fail
	inx	h
	mov	a,h
	cpi	3ch
	jnz	verify
	lxi	b,16
	mvi	a,9
	call	bios
	mov	a,h
	ora	l
	jnz	fail
	lxi	b,255
	mvi	a,9
	call	bios
	mov	a,h
	ora	l
	jnz	fail
	call	selM
	lxi	h,4000h
fill:	mov	a,h
	xra	l
	mov	m,a
	inx	h
	mov	a,h
	cpi	80h
	jnz	fill
	call	9001h
	mvi	a,1
	call	store
	call	9002h
	mvi	a,2
	sta	trackhi
	mvi	a,64
	call	store
	call	9003h
	; Cancel an announced run by selecting another drive and returning.
	lxi	b,64
	mvi	a,23
	call	bios
	lxi	b,0
	mvi	a,9
	call	bios
	call	selM
	lxi	b,4000h
	mvi	a,12
	call	bios
	lxi	b,512
	mvi	a,10
	call	bios
	lxi	b,0
	mvi	a,14
	call	bios
	jmp	0
copy512:
xmoveop: call	0
	lxi	b,512
moveop:	jmp	0
selM:	lxi	b,12
	mvi	a,9
	call	bios
	mov	a,h
	ora	l
	rnz
fail:	jmp	9004h
store:	mov	c,a
	mvi	b,0
	mvi	a,23
	call	bios
	lxi	h,4000h
sector:	push	h
	mov	b,h
	mov	c,l
	mvi	a,12
	call	bios
	pop	h
	push	h
	mov	c,h
	lda	trackhi
	mov	b,a		; first track 320
	mvi	a,10
	call	bios
	lxi	b,0
	mvi	a,14
	call	bios
	ora	a
	jnz	fail
	pop	h
	inr	h
	mov	a,h
	cpi	80h
	jnz	sector
	ret
bios:	sta	params
	sbcd	params+2
	lxi	d,params
	mvi	c,50
	jmp	5
trackhi: db	1
params:	db	0,0		; function and accumulator
	dw	0,1,0		; BC, DE (logged-in flag), HL
	end

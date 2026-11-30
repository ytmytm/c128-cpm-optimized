; Destructive sector microbenchmark for disposable emulator cartridges.
	org	5000h
	maclib	z80
	maclib	method
	di
	sta	0ff01h
	lxi	sp,6ff0h
	lxi	h,0fe00h
fill:	mov	a,l
	xri	0a5h
	mov	m,a
	inr	l
	jnz	fill
	lxi	h,0c9c9h
	shld	5f01h
	lxi	h,0fe00h
	shld	0fd05h
	lxi	h,24
	shld	0fd03h
	; Four warm-up round trips and 64 measured round trips.
	mvi	a,4
	call	run
	call	5f01h
	mvi	a,64
pairs:	push	psw
	mvi	d,0
	call	xfer
	mvi	d,1
	call	xfer
	pop	psw
	dcr	a
	jnz	pairs
	call	5f02h
	mvi	a,1
	call	run
	jmp	5f03h
run:	push	psw
	mvi	d,0
	call	xfer
	lxi	h,0fe00h
wipe:	mvi	m,0
	inr	l
	jnz	wipe
	mvi	d,1
	call	xfer
	lxi	h,0fe00h
check:	mov	a,l
	xri	0a5h
	cmp	m
	jnz	5f04h
	inr	l
	jnz	check
	pop	psw
	dcr	a
	jnz	run
	ret
xfer:
	if	device = 0	; REU: identical setup and 1 MHz DMA in both paths
	sta	0ff03h
	lxi	b,0d030h
	xra	a
	outp	a
	lxi	b,0df02h
	outp	a
	inr	c
	mvi	a,0feh
	outp	a
	inr	c
	xra	a
	outp	a
	inr	c
	mvi	a,24
	outp	a
	inr	c
	xra	a
	outp	a
	inr	c
	outp	a
	inr	c
	mvi	a,1
	outp	a
	sta	0ff01h
	if	native
	sta	0ff03h
	mov	a,d
	ori	80h
	lxi	b,0df01h
	outp	a
	mvi	a,3fh
	sta	0ff00h
	ret
	else
	mvi	a,11
	sub	d
	jmp	fun65
	endif
	endif
	if	device = 1	; internal bank 2, page 24
	if	native
	di
	sta	0ff03h
	lxi	b,0d50ah
	mvi	a,2
	outp	a
	dcr	c
	mvi	a,24
	outp	a
	sta	0ff02h
	lxi	h,0fe00h
	mov	a,d
	lxi	d,100h
	ora	a
	jz	bcopy
	xchg
bcopy:	lxi	b,256
	ldir
	sta	0ff03h
	lxi	b,0d50ah
	mvi	a,1
	outp	a
	dcr	c
	outp	a
	sta	0ff01h
	ei
	ret
	else
	mvi	a,17
	sub	d
	jmp	fun65
	endif
	endif
	if	device = 2	; GeoRAM: bank 0, page 24
	if	native
	sta	0ff03h
	lxi	b,0dfffh
	xra	a
	outp	a
	dcr	c
	mvi	a,24
	outp	a
	lxi	b,0de00h
	lxi	h,0fe00h
	mov	a,d
	ora	a
	jnz	gr
gw:	mov	a,m
	outp	a
	inx	h
	inr	c
	jnz	gw
	jmp	gend
gr:	inp	a
	mov	m,a
	inx	h
	inr	c
	jnz	gr
gend:	sta	0ff01h
	ret
	else
	lxi	h,4800h
	shld	0fd05h
	mov	a,d
	sta	0fd03h
	mvi	a,9
	jmp	fun65
	endif
	endif
	end

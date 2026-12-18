; Test only, 80-column mode. Use the existing 8502 user function.
	maclib	symbols
	org	2100h
	lda	drive
	cpi	target
	jnz	invalidate
	mov	a,b
	if	search
	cpi	17
	jz	check
	endif
	cpi	16
	jz	check
	cpi	15
	jnz	invalidate
check:	push	b
	push	b
	push	d
	push	h
	lxi	h,2000h
	shld	0fd05h
	mvi	a,9
	call	fun65
	pop	h
	pop	d
	pop	b
	mov	c,a
	mov	a,b
	cpi	15
	mov	a,c
	jnz	decide
	sta	21ffh
decide:	pop	b
	ora	a
	rz
	jmp	invalidate
	end

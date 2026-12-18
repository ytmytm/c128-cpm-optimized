; A read-only directory probe. The host changes unit 9 at the third RET.
	org	100h
	lxi	h,0c9c9h
	shld	5f30h
	shld	5f32h
	shld	5f34h
	lxi	h,5f30h
	call	5f30h
	call	probe
	sta	6000h
	lxi	h,5f31h
	call	5f31h
	call	probe
	sta	6001h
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
	call	probe
	sta	6002h
	lxi	h,5f35h
	call	5f35h
	lxi	d,2
	mvi	c,37
	call	5
	ora	a
	jnz	fail
	call	probe
	sta	6003h
	lxi	h,5f34h
	call	5f34h
	jmp	0
probe:	lxi	h,fcb+12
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
	lda	fcb+15
	push	psw
	lxi	d,fcb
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
	end

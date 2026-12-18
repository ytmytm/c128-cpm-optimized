; PROBE DATA.BIN verifies the 16-bit index repeated across each record.
	maclib	workload
	org	100h
	lxi	d,5ch
	mvi	c,15
	call	5
	inr	a
	jz	fail
	lxi	d,2000h
	mvi	c,26
	call	5
	mvi	e,batch
	mvi	c,44
	call	5
	lxi	b,0
next:	push	b
	lxi	d,5ch
	if	scatter
	mov	a,c
	sta	7dh
	mov	a,b
	sta	7eh
	xra	a
	sta	7fh
	mvi	c,33
	else
	mvi	c,20
	endif
	call	5
	pop	b
	ora	a
	jnz	fail
	lxi	h,2000h
	mvi	d,batch
record:	mvi	e,64
word:	mov	a,m
	cmp	c
	jnz	fail
	inx	h
	mov	a,m
	cmp	b
	jnz	fail
	inx	h
	dcr	e
	jnz	word
	if	scatter
	; Visit records 0,256,512,1,257,513,... without changing their contents.
	inr	b
	mov	a,b
	cpi	3
	jnz	next
	mvi	b,0
	inr	c
	jnz	next
	else
	inx	b
	dcr	d
	jnz	record
	mov	a,b
	cpi	3
	jnz	next
	endif
done:	lxi	h,5f04h
	mvi	m,0c9h
	call	5f04h
	jmp	0
fail:	hlt
	jmp	fail
	end

; Warm the file, overwrite 128 records, then reread into a different buffer.
	org	100h
	mvi	e,128
	mvi	c,44
	call	5
	ora	a
	jnz	fail
	call	open
	lxi	d,6000h
	call	read
	lxi	h,6000h
change:	inr	m
	inx	h
	mov	a,h
	cpi	0a0h
	jnz	change
	call	open
	lxi	h,0c9c9h
	shld	5f05h
	call	5f05h
	mvi	c,21
	call	io
	call	close
	lxi	d,0
	mvi	c,48
	call	5
	ora	a
	jnz	fail
	call	5f06h
	call	open
	lxi	d,0a000h
	call	read
	lxi	d,0a000h
	lxi	h,6000h
check:	ldax	d
	cmp	m
	jnz	fail
	inx	d
	inx	h
	mov	a,h
	cpi	0a0h
	jnz	check
	lxi	h,5f04h
	mvi	m,0c9h
	call	5f04h
	jmp	0
open:	xra	a
	sta	68h
	sta	6ah
	sta	7ch
	mvi	c,15
	jmp	fcb
read:	mvi	c,26
	call	5
	mvi	c,20
	call	io
close:	mvi	c,16
fcb:	lxi	d,5ch
	call	5
	inr	a
	rnz
fail:	hlt
	jmp	fail
io:	lxi	d,5ch
	call	5
	ora	a
	rz
	jmp	fail
	end

; ZPM3 banked BCB lookup. Preserve the existing single-buffer shortcut,
; victim priority and move-to-front code. BC holds drive and record low.
	maclib	z80
	maclib	symbols
	org	base+2a20h
prev	equ	base+286ah
victim	equ	base+286eh
mode	equ	base+2c64h
	lxi	d,0
	sded	victim
	lbcd	base+2825h
scan:	push	h
	mov	a,m
	cmp	c
	jrnz	other
	inx	h
	mov	a,m
	cmp	b
	jrnz	same
	lded	base+2827h
	inx	h
	mov	a,m
	cmp	e
	jrnz	same
	inx	h
	mov	a,m
	cmp	d
	jrnz	same
	pop	h
	shld	base+2868h
	jr	base+2abch
; Same drive, different record. Only a directory request may reuse
; an entry whose final subsector has been consumed.
same:	lda	mode
	ora	a
	jrnz	advance
	lda	base+280bh
	ora	a
	jrz	advance
	pop	h
	push	h
	lxi	d,5
	dad	d
	cmp	m
	jrnz	advance
	jr	pick
other:	inr	a
	jrnz	advance
; The last unused slot wins. Suppress further spent candidates.
	inr	a
	sta	mode
pick:	lhld	prev
	shld	victim
advance:
	pop	h
	push	b
	push	h
	call	base+2ae2h
	pop	d
	pop	b
	jrz	last
	sded	prev
	jr	scan
last:	lhld	victim
	mov	a,l
	ora	h
	jrz	base+2a8fh
	shld	prev
	jr	base+2a92h
	end

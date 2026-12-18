; Native CP/M calls on IBM-8 DS. Read the file again after a cold boot.
	maclib	symbols
	org	100h
	lxi	h,0c9c9h
	shld	5f40h
	shld	5f42h
	shld	5f44h
	call	open
	call	close
	lxi	h,5f40h
	call	5f40h
	mvi	b,64
pairs:	push	b
	call	open
	call	close
	pop	b
	dcr	b
	jnz	pairs
	lxi	h,5f41h
	call	5f41h
	mvi	b,8
scans:	push	b
	lxi	d,pattern
	mvi	c,17
	call	5
	inr	a
	jz	fail
	lxi	d,pattern
	mvi	c,18
	call	5
	inr	a
	jnz	fail
	pop	b
	dcr	b
	jnz	scans
	lxi	h,5f42h
	call	5f42h
	call	open
	lxi	d,2000h
	mvi	c,26
	call	5
	mvi	e,64
	mvi	c,44
	call	5
	lxi	d,fcb
	mvi	c,20
	call	5
	ora	a
	jnz	fail
	call	close
	lxi	h,5f43h
	call	5f43h
fail:	hlt
open:	lxi	h,fcb+12
	mvi	b,24
clear:	mvi	m,0
	inx	h
	dcr	b
	jnz	clear
	mvi	c,15
	jmp	check
close:	mvi	c,16
check:	lxi	d,fcb
	call	5
	inr	a
	jz	fail
	ret
pattern: db	2,'???????????'
	ds	24
fcb:	db	2,'MEDIA   BIN'
	ds	24
	end

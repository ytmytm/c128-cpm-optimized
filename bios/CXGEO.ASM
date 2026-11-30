	title	'Battery-backed GeoRAM on M:'
	maclib	cpm3
	maclib	z80
	maclib	cxequ
	public	RMdsk
	extrn	@dtbl,?dkmov,?fun65
	cseg
	dw	write,read,login,init
	db	0,0
RMdsk:	dw	0
	ds	10
	dw	geoDPB,0,0fffeh,0fffeh,0fffeh,0fffeh
	db	0
geoDPB:	dw	2		; one 256-byte sector per track
	geoBSH:	db	4,15,1
	dw	254
geoDRM:	dw	255		; reserve the first 2 KiB for the header
	geoAL:	db	0c0h,0
	dw	8000h,8
	db	1,1

	dseg
init:	sta	io$0
	lxi	b,0dffeh
	xra	a
	outp	a
	inr	c
	outp	a
	lxi	h,key
	call	match
	jrz	legacy
	lxi	h,bigkey
	call	match
	jrnz	newdisk
	inp	a			; stored size exponent, 1..3
	ora	a
	jrz	newdisk
	cpi	4
	jrnc	newdisk
	mov	e,a
	call	measure
	cmp	e
	jc	absent			; never mount a truncated persistent volume
	mov	a,e
	jmp	mount
legacy:	xra	a
mount:	sta	bank$0
	mov	e,a
	adi	4
	sta	geoBSH
	mov	b,a
	mvi	a,1
mask:	add	a
	djnz	mask
	dcr	a
	sta	geoBSH+1
	rrc
	rrc
	rrc
	ani	15
	sta	geoBSH+2
	mov	a,e
	ora	a
	mvi	a,127
	jrz	dirsize
	mvi	a,255
dirsize: sta	geoDRM
	mov	a,e
	cpi	2
	mvi	a,0c0h
	jrc	diralloc
	mvi	a,80h
diralloc: sta	geoAL
login:	ret

match:	lxi	b,0de00h
check:	inp	a
	cmp	m
	rnz
	inx	h
	inr	c
	mov	a,c
	cpi	keyend-key
	jnz	check
	ret

newdisk:
	lxi	b,0de00h
	mvi	d,55h
	call	probe
	jnz	absent
	mvi	d,0aah
	call	probe
	jnz	absent
	call	measure
	push	psw
	ora	a
	mvi	e,24			; legacy 4 KiB directory
	jrz	fmtdir
	mvi	e,40			; extended 8 KiB directory
fmtdir:	mvi	d,8
clrpage: lxi	b,0dffeh
	outp	d
	lxi	b,0de00h
	mvi	a,0e5h
clrbyte: outp	a
	inr	c
	jnz	clrbyte
	inr	d
	mov	a,d
	cmp	e
	jnz	clrpage

	lxi	b,0dffeh
	xra	a
	outp	a
	lxi	b,0de00h
	pop	psw
	push	psw
	ora	a
	lxi	h,key
	jrz	savekey
	lxi	h,bigkey
	mvi	c,keyend-key
	outp	a			; write geometry before publishing signature
	mvi	c,0
savekey: mov	a,m
	outp	a
	inx	h
	inr	c
	mov	a,c
	cpi	keyend-key
	jnz	savekey
	pop	psw
	jmp	mount

; Detect mirroring by changing only byte 31 in the reserved header.
; Test both patterns so an unrelated bank containing either one is safe.
; E is preserved. Return with bank zero selected and original byte restored.
measure:
	lxi	b,0de1fh
	inp	a
	push	psw
	mvi	l,0
	mvi	d,32			; first possible mirror at 512 KiB
mirloop:
	mvi	h,055h
	call	mirror
	jrnz	bigger
	mvi	h,0aah
	call	mirror
	jrz	measured
bigger:	inr	l
	mov	a,d
	add	a
	mov	d,a
	jnz	mirloop
measured:
	lxi	b,0dfffh
	xra	a
	outp	a
	lxi	b,0de1fh
	pop	psw
	outp	a
	mov	a,l
	ret
mirror:	lxi	b,0dfffh
	xra	a
	outp	a
	lxi	b,0de1fh
	outp	h
	lxi	b,0dfffh
	outp	d
	lxi	b,0de1fh
	inp	a
	cmp	h
	ret
probe:	outp	d
	inp	a
	cmp	d
	ret
absent:	sta	bank$0
	lxi	h,0
	shld	@dtbl+24
	ret
key:	db	'C128CPM-GEO512',1
keyend:
bigkey:	db	'C128CPM-GEOEXT',1

write:	lhld	@dma
	mvi	a,1
	call	?dkmov+3
	mvi	a,19
	call	transfer
	xra	a
	ret
read:	mvi	a,18
	call	transfer
	lhld	@dma
	xra	a
	call	?dkmov+3
	xra	a
	ret
transfer:
	lhld	@trk
	mov	b,l
	dad	h
	dad	h
	mov	l,b
	shld	vic$trk	; low six bits of L = page, H = GeoRAM bank
	jmp	?fun65
	end

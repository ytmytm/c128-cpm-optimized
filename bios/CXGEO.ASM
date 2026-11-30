	title	'512 KiB battery-backed GeoRAM on M:'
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
	db	4,15,1
	dw	254,127		; reserve the first 2 KiB for the header
	db	0c0h,0
	dw	8000h,8
	db	1,1

	dseg
init:	sta	io$0
	lxi	b,0dffeh
	xra	a
	outp	a
	inr	c
	outp	a
	lxi	b,0de00h
	lxi	h,key
check:	inp	a
	cmp	m
	jnz	newdisk
	inx	h
	inr	c
	mov	a,c
	cpi	keyend-key
	jnz	check
	sta	bank$0
login:	ret
newdisk:
	; Check that the data window is writable before exposing M:.
	lxi	b,0de00h
	mvi	d,55h
	call	probe
	jnz	absent
	mvi	d,0aah
	call	probe
	jnz	absent

	; Bank zero, pages 8..23 contain the 128 directory entries.
	mvi	d,8
clrpage:	lxi	b,0dffeh
	outp	d
	lxi	b,0de00h
	mvi	a,0e5h
clrbyte:	outp	a
	inr	c
	jnz	clrbyte
	inr	d
	mov	a,d
	cpi	24
	jnz	clrpage

	lxi	b,0dffeh
	xra	a
	outp	a
	lxi	b,0de00h
	lxi	h,key
savekey:	mov	a,m
	outp	a
	inx	h
	inr	c
	mov	a,c
	cpi	keyend-key
	jnz	savekey
	sta	bank$0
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

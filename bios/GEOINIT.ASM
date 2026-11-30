; Initialize the directory on a 512 KiB GeoRAM. Requires GEOINIT ERASE.
	org	100h
	maclib	z80
	lxi	h,80h
	lxi	d,confirm
	mvi	b,7
args:	ldax	d
	cmp	m
	jnz	usage
	inx	h
	inx	d
	djnz	args
	di
	sta	0ff04h
	lxi	b,0dfffh
	xra	a
	outp	a
	dcr	c
	outp	a
	lxi	b,0de00h
	outp	a		; invalidate the signature before formatting
	mvi	d,8
clrpage:	lxi	b,0dffeh
	outp	d
	lxi	b,0de00h
	mvi	a,0e5h
clear:	outp	a
	inr	c
	jnz	clear
	inr	d
	mov	a,d
	cpi	24
	jnz	clrpage
	lxi	b,0dffeh
	xra	a
	outp	a
	lxi	b,0de00h
	lxi	h,key
copy:	mov	a,m
	outp	a
	inx	h
	inr	c
	mov	a,c
	cpi	keyend-key
	jnz	copy
	lxi	h,key
	mvi	c,0
verify:	inp	a
	cmp	m
	jnz	failed
	inx	h
	inr	c
	mov	a,c
	cpi	keyend-key
	jnz	verify
	lxi	d,done
	jmp	restore
failed:	lxi	d,error
restore: sta	0ff02h
	ei
	jmp	print
usage:	lxi	d,help
print:	mvi	c,9
	jmp	5
confirm: db	6,' ERASE'
key:	db	'C128CPM-GEO512',1
keyend:
done:	db	'Directory initialized. Cold boot to mount M:.',13,10,'$'
error:	db	'GeoRAM header verification failed.',13,10,'$'
help:	db	'GEOINIT ERASE clears the 512 KiB GeoRAM directory.',13,10,'$'
	end

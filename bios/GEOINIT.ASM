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
	inp	a
	ora	a
	jnz	failed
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
done:	db	'Cold boot to initialize the GeoRAM directory.',13,10,'$'
error:	db	'GeoRAM header verification failed.',13,10,'$'
help:	db	'GEOINIT ERASE requests a fresh GeoRAM directory on cold boot.',13,10,'$'
	end

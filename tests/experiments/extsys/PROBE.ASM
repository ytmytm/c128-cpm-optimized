	maclib	z80
	org	100h
	jmp	start
banked	equ	-1
force$map equ	4100h
bank$0	equ	4101h
rxrdy	equ	08h
txrdy	equ	10h
usart$adr: dw	4000h
@trk:	db	2
@sect:	db	7
@dma:	dw	data
@dbnk:	db	0
rxptr:	dw	data+128
txptr:	dw	4200h

; INSERT EXTSYS

receive:
	push	h
	lhld	rxptr
	mov	a,m
	inx	h
	shld	rxptr
	pop	h
	ret
transmit:
	push	h
	lhld	txptr
	mov	m,a
	inx	h
	shld	txptr
	pop	h
	ret

start:	call	fd$write
	ora	a
	rnz
	lxi	h,4300h
	shld	@dma
	call	fd$read
	ora	a
	rnz
	lxi	d,wmsg
	call	print
	lxi	h,4200h
	lxi	d,data+128+130
	mvi	b,135
	call	check
	lxi	d,rmsg
	call	print
	lxi	h,4300h
	lxi	d,data
	mvi	b,128
check:	ldax	d
	cmp	m
	jnz	bad
	inx	d
	inx	h
	dcr	b
	jnz	check
	lxi	d,okmsg
	jmp	print
bad:	lxi	d,badmsg
print:	mvi	c,9
	jmp	5
wmsg:	db	'WRITE $'
rmsg:	db	'READ $'
okmsg:	db	'match',13,10,'$'
badmsg:	db	'mismatch',13,10,'$'
data:
	end

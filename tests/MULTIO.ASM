; Exercise the public BIOS through BDOS function 50. Scratch REU only.
	org	100h
	maclib	z80
	lxi	h,0c9c9h
	shld	9001h
	shld	9003h
	shld	9005h
	shld	9007h
	shld	9009h
	; Run all four XMOVE combinations. Bank 0 scratch is the unused
	; boot-loader workspace at $3400. The TPA runs in bank 1.
	lhld	1
	lxi	d,3*(25-1)
	dad	d
	shld	moveop+1
	lxi	d,3*(29-25)
	dad	d
	shld	xmoveop+1
	lxi	h,3400h
pattern: mov	a,h
	xra	l
	mov	m,a
	inx	h
	mov	a,h
	cpi	36h
	jnz	pattern
	call	9007h
	lxi	b,1			; source 1, destination 0
	lxi	d,3400h
	lxi	h,3400h
	call	copy512
	call	9008h
	ldai
	jpo	fail
	call	9005h
	lxi	b,0
	lxi	d,3400h
	lxi	h,3600h
	call	copy512
	call	9006h
	call	9009h
	lxi	b,100h			; source 0, destination 1
	lxi	d,3600h
	lxi	h,3800h
	call	copy512
	call	900ah
	lxi	b,101h
	lxi	d,3800h
	lxi	h,3a00h
	call	copy512
	lxi	h,3a00h
verify: mov	a,h
	sui	6
	xra	l
	cmp	m
	jnz	fail
	inx	h
	mov	a,h
	cpi	3ch
	jnz	verify
	; Compare the MMU window with public MOVE in both directions.
	call	banktests
	call	windowtests
	lxi	b,16
	mvi	a,9
	call	bios
	mov	a,h
	ora	l
	jnz	fail
	lxi	b,255
	mvi	a,9
	call	bios
	mov	a,h
	ora	l
	jnz	fail
	call	selM
	lxi	h,4000h
fill:	mov	a,h
	xra	l
	mov	m,a
	inx	h
	mov	a,h
	cpi	80h
	jnz	fill
	call	9001h
	mvi	a,1
	call	store
	call	9002h
	mvi	a,2
	sta	trackhi
	mvi	a,64
	call	store
	call	9003h
	; Cancel an announced run by selecting another drive and returning.
	lxi	b,64
	mvi	a,23
	call	bios
	lxi	b,0
	mvi	a,9
	call	bios
	call	selM
	lxi	b,4000h
	mvi	a,12
	call	bios
	lxi	b,512
	mvi	a,10
	call	bios
	lxi	b,0
	mvi	a,14
	call	bios
	jmp	0
copy512:
	call	xselect
	lxi	b,512
moveop:	jmp	0
xselect:
xmoveop: jmp	0
selM:	lxi	b,12
	mvi	a,9
	call	bios
	mov	a,h
	ora	l
	rnz
fail:	jmp	9004h
store:	mov	c,a
	mvi	b,0
	mvi	a,23
	call	bios
	lxi	h,4000h
sector:	push	h
	mov	b,h
	mov	c,l
	mvi	a,12
	call	bios
	pop	h
	push	h
	mov	c,h
	lda	trackhi
	mov	b,a		; first track 320
	mvi	a,10
	call	bios
	lxi	b,0
	mvi	a,14
	call	bios
	ora	a
	jnz	fail
	pop	h
	inr	h
	mov	a,h
	cpi	80h
	jnz	sector
	ret
bios:	sta	params
	sbcd	params+2
	lxi	d,params
	mvi	c,50
	jmp	5
trackhi: db	1
params:	db	0,0		; function and accumulator
	dw	0,1,0		; BC, DE (logged-in flag), HL
	; Page one contains the start of this COM file. Execute the window
	; experiment from ordinary bank-1 RAM while that page is displaced.
	org	0400h
banktests:
	lxi	h,0c9c9h
	shld	9013h
	shld	9015h
	shld	9017h
	shld	9019h
	lxi	d,3400h
	lxi	h,36f3h
	lxi	b,1
	call	xselect
	di
	call	9013h
	lxi	b,512
	call	moveop
	call	9014h
	ldai
	jpe	fail
	ei
	; Read bank 0 independently through the interruptible staged path.
	lxi	b,100h
	lxi	d,36f3h
	lxi	h,423bh
	call	copy512
	lxi	h,423bh
	call	checkwin
	lxi	b,100h
	lxi	d,36f3h
	lxi	h,453ah
	mvi	m,0a5h
	lxi	h,473bh
	mvi	m,05ah
	lxi	h,453bh
	call	xselect
	di
	call	9015h
	lxi	b,512
	call	moveop
	call	9016h
	mov	a,h
	cpi	47h
	jnz	fail
	mov	a,l
	cpi	3bh
	jnz	fail
	mov	a,d
	cpi	38h
	jnz	fail
	mov	a,e
	cpi	0f3h
	jnz	fail
	ldai
	jpe	fail
	ei
	lxi	h,453bh
	call	checkwin
	lda	453ah
	cpi	0a5h
	jnz	fail
	lda	473bh
	cpi	05ah
	jnz	fail
	; Cross the low-memory exclusion boundary in bank 1. Also exercise
	; the staged tail and a zero count immediately after the window path.
	lxi	d,36f3h
	lxi	h,13ffh
	lxi	b,100h
	call	xselect
	lxi	b,512
	di
	call	moveop
	ei
	lxi	h,13ffh
	call	checkwin
	lxi	h,37f1h
	mvi	m,71h
	lxi	b,100h
	lxi	d,36f3h
	call	xselect
	lxi	b,0
	call	moveop
	mov	a,m
	cpi	71h
	jnz	fail
	; An odd staged tail must preserve the following byte.
	lxi	h,4e11h
	mvi	m,0ach
	lxi	h,4e00h
	lxi	d,36f3h
	lxi	b,100h
	call	xselect
	lxi	b,17
	call	moveop
	mov	a,m
	cpi	0ach
	jnz	fail
	lxi	h,4e00h
	lxi	d,3400h
	lxi	b,17
	call	winbyte
	; One CP/M record, straddling two physical bank-0 pages.
	lxi	d,36f3h
	lxi	h,4c00h
	lxi	b,100h
	call	xselect
	di
	call	9017h
	lxi	b,128
	call	moveop
	call	9018h
	ei
	lxi	d,3400h
	lxi	h,4c00h
	lxi	b,128
	call	winbyte
	mvi	a,64
	call	9019h
records:
	push	psw
	lxi	d,36f3h
	lxi	h,4d00h
	lxi	b,100h
	call	xselect
	lxi	b,128
	call	moveop
	pop	psw
	dcr	a
	jnz	records
	call	901ah
	lxi	h,4d00h
	lxi	d,3400h
	lxi	b,128
	call	winbyte
	; A caller can own a nonstandard page one. Keep it mapped across
	; MOVE and verify both the staged data and the MMU register.
	lxi	d,36f3h
	lxi	h,483bh
	lxi	b,100h
	call	xselect
	di
	sta	0ff04h
	lxi	b,0d509h
	mvi	a,55h			; leave page one in bank 1
	outp	a
	sta	0ff02h
	lxi	b,512
	call	moveop
	sta	0ff04h
	lxi	b,0d509h
	inp	e
	mvi	a,1
	outp	a
	sta	0ff02h
	ei
	mov	a,e
	cpi	55h
	jnz	fail
	lxi	h,483bh
	jmp	checkwin
windowtests:
	lxi	h,0c9c9h
	shld	900bh
	shld	900dh
	shld	900fh
	shld	9011h
	lxi	h,3400h
	lxi	d,3600h
	call	900bh
	call	pagewrite
	call	900ch
	; Check the physical bank-0 destination through the original BIOS.
	lxi	b,100h
	lxi	d,3600h
	lxi	h,3c00h
	call	copy512
	lxi	h,3c00h
	call	checkwin
	; Read back to a fresh address using the page window.
	lxi	h,3600h
	lxi	d,3e00h
	call	900dh
	call	pageread
	call	900eh
	lxi	h,3e00h
	call	checkwin
	; Repeat with a 16-byte interrupt service interval.
	lxi	h,3400h
	lxi	d,3800h
	call	900fh
	call	shortwrite
	call	9010h
	lxi	h,3800h
	lxi	d,4000h
	call	9011h
	call	shortread
	call	9012h
	lxi	h,4000h
checkwin:
	lxi	d,3400h
	lxi	b,512
winbyte: ldax	d
	cmp	m
	jnz	fail
	inx	h
	inx	d
	dcx	b
	mov	a,b
	ora	c
	jnz	winbyte
	ret

; HL = source, DE = destination. The guest fixture owns both pages and
; starts with interrupts enabled and the normal bank-1 page-one mapping.
pagewrite:
	mvi	a,1
	jmp	fullwin
pageread:
	xra	a
fullwin:
	lxi	b,256
	jmp	startwin
shortwrite:
	mvi	a,1
	jmp	smallwin
shortread:
	xra	a
smallwin:
	lxi	b,16
startwin:
	sta	writing
	sbcd	winsize
	ora	a
	jz	winptr
	xchg			; HL always walks physical bank 0
winptr:	lxi	b,512
winloop:
	push	b
	push	h
	di
	sta	0ff04h			; bank 1, I/O visible
	lxi	b,0d50ah
	xra	a
	outp	a			; physical bank 0
	dcr	c
	outp	h			; commit target page
	sta	0ff02h			; bank 1, all RAM
	mvi	h,1
	lda	writing
	ora	a
	jz	winload
	xchg
winload: lbcd	winsize
	ldir
	ora	a			; LDIR preserves A
	jz	winrest
	xchg
winrest: sta	0ff04h
	lxi	b,0d50ah
	mvi	a,1
	outp	a
	dcr	c
	outp	a
	sta	0ff02h
	ei
	pop	h
	lbcd	winsize
	dad	b
	xthl				; HL = remaining, stack = next address
	ora	a
	dsbc	b
	mov	a,h
	ora	l
	mov	b,h
	mov	c,l
	pop	h
	jnz	winloop
	ret
writing: db	0
winsize: dw	0
	end

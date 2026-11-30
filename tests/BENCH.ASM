; Boundaries for the VICE stopwatch. Each RET has its own address.
	maclib	workload
	org	0100h
begin   equ     5f01h
shown   equ     5f02h
cold    equ     5f03h
warm    equ     5f04h
lookups equ     5f05h
scans   equ     5f06h
        lxi     h,0c9c9h
        shld    begin
        shld    cold
        shld    lookups
	if	printer = 1
	call	cursorreg
	sta	oldcursor
	lxi	d,hide
	mvi	c,9
	call	5
	call	cursorreg
	ani	60h
	cpi	20h
	jnz	fail
	lxi	d,show
	mvi	c,9
	call	5
	call	cursorreg
	mov	b,a
	lda	oldcursor
	cmp	b
	jnz	fail
	endif
        call    begin
	lxi	b,1024
chars:	push	b
	mvi	e,'X'
	mvi	c,2
	call	5
	pop	b
	dcx	b
	mov	a,b
	ora	c
	jnz	chars
	call	shown
	call	readfile
	call	cold
	call	readfile
	call	warm
	mvi	b,64
lookup:	push	b
	call	openfile
	call	closefile
	pop	b
	dcr	b
	jnz	lookup
	call	lookups
	mvi	b,8
scan:	push	b
	lxi	d,pattern
	mvi	c,17		; search first
	call	5
	inr	a
	jz	fail		; the boot disk contains files
next:	lxi	d,pattern
	mvi	c,18		; search next until no match
	call	5
	inr	a
	jnz	next
	pop	b
	dcr	b
	jnz	scan
	call	scans
	if	printer
	; LISTST is BIOS entry 15, fourteen jumps after WBOOT.
	lhld	1
	lxi	d,14*3
	dad	d
	lxi	d,status
	push	d
	pchl
status:
	if	printer = 1
	cpi	0ffh
	else
	ora	a
	endif
	jnz	fail
	mvi	c,5		; Write a character to LST:
	mvi	e,'K'
	call	5
	endif
	jmp	0

; Open a fresh FCB on both passes so the second read measures cached I/O.
readfile:
	call	openfile
	mvi	b,records
record:	push	b
	lxi	d,fcb
	mvi	c,20
	call	5
	ora	a
	jnz	fail
	pop	b
	dcr	b
	jnz	record
closefile:
	lxi	d,fcb
	mvi	c,16
	jmp	5
openfile:
	lxi	h,fcb+12
	mvi	b,24
clear:	mvi	m,0
	inx	h
	dcr	b
	jnz	clear
	lxi	d,fcb
	mvi	c,15
	call	5
	inr	a
	jz	fail
	ret
fail:	jmp	fail
pattern:	db	1,'???????????'
	ds	24
fcb:	db	1,'TIMING  BIN'
	ds	24
	if	printer = 1
hide:	db	27,'C4',27,'C4','$'
show:	db	27,'B4','$'
oldcursor: db	0
cursorreg:
	di
	lda	0ff00h
	push	psw
	sta	0ff04h
	lxi	b,0d600h
	mvi	a,10
	db	0edh,79h		; OUT (C),A
cursorwait:
	db	0edh,78h		; IN A,(C)
	ora	a
	jp	cursorwait
	inr	c
	db	0edh,78h
	mov	d,a
	pop	psw
	sta	0ff00h
	ei
	mov	a,d
	ret
	endif
	end

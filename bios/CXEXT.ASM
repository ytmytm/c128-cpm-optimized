; ?int65 now sets 6551 baud rate based on baudrate byte set in devtbl.
;
; user assumes all liability for the use of this module
;
; original copyright maintained by Commodore
;-------------------------------------------------------------------------
; CHANGES by Randy Winchester, 6 May 89
;
; Drive D: returned to active duty.
;
; RAM disk set back to drive M:
;
; Table entry made for Drive E:, used by Quick Brown Box.
;-------------------------------------------------------------------------

	title	'C128 external Disk drive support   6 May   89'

	maclib	cpm3

	maclib	z80

	maclib	cxequ
	maclib	profile


	extrn	X6551$baud
	public	?int65,?in65,?ins65,?out65,?ost65

; Utility routines in standard BIOS
	extrn	?pmsg		; print message @<HL> up to 00
				; saves <BC> & <DE>
	extrn	?pdec		; print binary number in <A> from 0 to 99.
	extrn	?pderr		; print BIOS disk error header
	extrn	?conin,?cono	; con in and out
	extrn	?const		; get console status
;
;	drive table
;
	public	@dtbl
	extrn	cmdsk0,cmdsk1,cmdsk2,cmdsk3,cmdsk4,RMdsk
	if	bank23
	extrn	RM23dsk
	endif


	page
;
;	DRVTBL.ASM		
;
	CSEG		; place code in common memory

;**************************************
; Drives A: - D: are 1541/71
; Drive E: is shared with A:, Drive M: is REU, Drive N: is 128K RAM disk in RAM banks 2&3
;****************************************

@dtbl:

	dw	cmdsk0			;* drive A 1541/1571 
	dw	cmdsk1			;* drive B 1541/1571
	dw	cmdsk2			;* drive C 1541/1571
	dw	cmdsk3			;* drive D 1571
	dw	cmdsk4			;* drive E (virtual A)
	dw	0			;* drive F 
	dw	0			;* drive G
	dw	0			;* drive H
	dw	0			;* drive I
	dw	0			;* drive J
	dw	0			;* drive K
	dw	0			;* drive L
	if	withreu
	dw	RMdsk			;* drive M REU
	else
	dw	0			; SwiftLink at DF00 occupies the REU registers
	endif
	if	bank23
	dw	RM23dsk			;* drive N bank 2&3
	else
	dw	0
	endif
	dw	0			;* drive O
	dw	0			;* drive P

	page

	if	acia
	dseg
?int65:
	lda	X6551$baud
	lxi	h,rates
	mov	e,a
	mvi	d,0
	dad	d
	mov	a,m
	ora	a
	jnz	setrate
	mvi	a,14		; unsupported rate: select 9600
	sta	X6551$baud
	mvi	a,1ch
setrate:
	lxi	b,port65+3
	call	write65
	dcx	b
	mvi	a,cmd$init	; assert DTR and RTS, polled I/O
	jmp	write65

; SwiftLink uses twice the standard 6551 crystal frequency.
; Indexed by CP/M DEVICE baud code. Zero selects the fallback.
rates:	db	0,0,0,0,0,12h,15h,16h,17h,0,18h,19h,1ah,1bh,1ch,1eh

?in65:
	call	?ins65
	jrz	?in65
	lxi	b,port65
	jmp	read65

?ins65:
	call	status65
	ani	rxrdy
	rz
	ori	0ffh
	ret
?ost65:
	call	status65
	ani	txrdy
	rz
	ori	0ffh
	ret
status65:
	lxi	b,port65+1
	jmp	read65

?out65:
	mov	e,c
wait65:
	call	?ost65
	jrz	wait65
	mov	a,e
	lxi	b,port65
	jmp	write65

; vector$io selects bank 0 before entering a device routine.
	cseg
read65:
	sta	io$0
	inp	a
	sta	bank$0
	ret
write65:
	sta	io$0
	outp	a
	sta	bank$0
	ret
	else
	dseg
?in65:
?ins65:
?ost65:
	xra	a
?int65:
?out65:
	ret
	endif
	end

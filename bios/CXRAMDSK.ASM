; equate has been added to set the proper drive name in this module
; (used to remove the drive from DRVTBL if the ramdisk is not present)
;-------------------------------------------------------------------------
; CHANGES by Randy Winchester, 6 May 89
;
; RAM disk is now drive M: again.
;
; Disk Label for the RAM disk has been changed back to ERTWINE VON from
;   RAMDISK RAM.  Not only do I believe in honoring programmers rather
;   than hardware, there was no need to fuss with it in the first place.
;   No need to tempt fate.
;-------------------------------------------------------------------------
;
	title	'C128 Ram Disk support   6 May   89'


	maclib	cpm3

	maclib	z80

	maclib	cxequ

	maclib	x6502


; Utility routines in standard BIOS
	extrn	?pmsg		; print message @<HL> up to 00
				; saves <BC> & <DE>
	extrn	?pdec		; print binary number in <A> from 0 to 99.
	extrn	?pderr		; print BIOS disk error header
	extrn	?conin,?cono	; con in and out
	extrn	?const		; get console status
	extrn	@dtbl		; DMA ram bank

	public	RMdsk

	extrn	?fun65
	extrn	?dkmov

drive$name	equ	'M'
;
	page
;
	CSEG		; place code in common memory

;
; Extended Disk Parameter Headers (XPDHs)
;
	dw	RM$write
	dw	RM$read
	dw	RM$login
	dw	RM$init
	db	0		; relative drive zero
	db	0		; format type byte
RMdsk:		;	dph	0,dpb$RM$512
	dw	0			; TRANSLATE TABLE ADDRESS
	db	0,0,0,0,0,0,0,0,0	; BDOS SCRATCH AREA
     	db	0			; MEDIA FLAG
DPB$ptr:
	dw	rmdpb		; populated for the installed volume at boot
	dw	00000h			; CHECKSUM VECTOR ALLOCATED BY
	dw	0FFFEh			; ALLOC VECTOR ALLOCATED BY GENCPM
	dw	0FFFEh			; DIRBCB
	dw	0FFFEh			; DTABCB
	dw	0FFFEh			; HASH ALLOC'D
	db	0			; HASH BANK


                ;
                ; DPB FOR RAM disk
                ;

; RMAC uses 16-bit expressions. Supply DSM explicitly for large media.
ramdpb macro shift,exm,dsm,drm,dirbits
	dw	2
	db	shift,(1 shl shift)-1,exm
	dw	dsm,drm
	db	dirbits,0
	dw	8000h,0
	db	1,1
	endm

rmdpb:	; GENCPM reserves vectors for the largest geometry.
	ramdpb	7,7,1023,255,80h

	page
;
;
;
	dseg
RM$write:
	mvi	d,VIC$RM$wr
	jr	RMtransfer
RM$read:
	mvi	d,VIC$RM$rd
RMtransfer:
	lda	@cnt
	ora	a
	jp	RMfirst
	inr	a			; negative count of already transferred sectors
	sta	@cnt
	xra	a
	ret
RMfirst:
	ora	a
	jnz	RMlength
	inr	a			; default to one sector
RMlength:
	mov	e,a
	; REU DMA increments only the low 19 address bits, even on larger
	; cartridges. End this group at the next 512 KiB boundary; later
	; BIOS calls transfer the remaining pages with their own addresses.
	dcr	a
	jrz	RMcountready
	lhld	@trk
	mov	a,h
	ani	7
	cpi	7
	jrnz	RMcountready
	mov	a,l
	add	e
	jrnc	RMcountready
	ora	a
	jrz	RMcountready	; ending exactly at the boundary is safe
	mov	a,l
	cma
	inr	a
	mov	e,a
RMcountready:
	lhld	@dma
	lda	@dbnk
	ora	a
	jz	RMdirect
	; Bank 1 changes to common RAM at E000. The relocated low pages
	; and buffers spanning the common boundary use the BIOS copy.
	mov	a,h
	cpi	2
	jrc	RMbuffered
	add	e
	jrc	RMbuffered
	cpi	0e0h
	jrc	RMbank1
	jrnz	RMbuffered
	mov	a,l
	ora	a
	jrnz	RMbuffered
RMbank1:
	mov	a,d
	adi	8			; internal bank-1 commands 18/19
	mov	d,a
RMdirect:
	mvi	a,1
	sub	e
	sta	@cnt
	jr	RMdma
RMbuffered:
	xra	a
	sta	@cnt			; subsequent calls each copy one sector
	mov	a,d
	cpi	VIC$RM$rd
	jrz	RMbufread
	mvi	a,1
	call	?dkmov+3
	mvi	d,VIC$RM$wr
	lxi	h,@buffer
	mvi	e,1
	jr	RMdma
RMbufread:
	lxi	h,@buffer
	mvi	e,1
	call	RMdma
	lhld	@dma
	xra	a
	call	?dkmov+3
	xra	a
	ret
RMdma:
	lxi	b,VIC$speed
	xra	a
	outp	a
	lxi	b,RM$128$low
	outp	l
	inr	c		; RM$128$mid
	outp	h
	inr	c		; RM$ext$low
	xra	a
	outp	a
	lhld	@trk
	inr	c		; RM$ext$mid
	outp	l
	inr	c		; RM$ext$hi
	outp	h
	mvi	l,0
	mov	h,e
	inr	c		; RM$count$low
	outp	l
	inr	c		; RM$count$hi
	outp	h
	mov	a,d		; get rd/wr command
	call	?fun65
	xra	a		; set no errors
	ret

	page
;
;
;
	dseg
RM$init:
	xra	a
	sta	move$layout
	sta	@cnt
	lxi	b,VIC$speed
	xra	a
	outp	a
	lxi	b,RM$control
	xra	a
	outp	a			; increment both addresses
	dcr	c			; point to interrupt control register
	outp	a			; disable interrupts

	lxi	h,0			; point to track 0
	shld	@trk
	xra	a
	sta	@dbnk			; set DMA bank to zero
	lxi	h,@buffer		; 
	shld	@dma

test$device$present:
	mov	m,l			; place a pattern in the directory
	inr	l			; ..buffer area
	jrnz	test$device$present	; 

	call	RM$read			; read track 0 to DMA buffer
	lxi	h,@buffer		; ..(buffer not changed if
	lxi	d,dir$label
	call	matchlabel
	jrnz	checkext
	mov	a,m
	cpi	'N'
	jrz	legacy
checkext:
	lxi	h,@buffer
	lxi	d,move$signature
	call	matchlabel
	jrnz	checkold
	mvi	a,1
	sta	move$layout
	jr	checkindex
checkold:
	lxi	h,@buffer
	lxi	d,extlabel
	call	matchlabel
	jrnz	no$match
checkindex:
	lda	@buffer+11		; the last character records the geometry
	sui	'0'
	cpi	8
	jnc	offline
	push	psw
	call	measure
	mov	b,a
	pop	psw
	cmp	b
	jz	setsize
	jc	setsize
	jmp	offline
legacy:	lxi	b,RM$status
	inp	a
	ani	10h
	mvi	a,0			; historical 128 KiB or 512 KiB layout
	jz	setsize
	mvi	a,2
	jmp	setsize
matchlabel:
	mvi	b,11
matchlp: ldax	d
	cmp	m
	rnz
	inx	h
	inx	d
	djnz	matchlp
	ret

;	test if device is present, remove vector if not
;
no$match:
	mvi	l,0			; start back at the buffer beginning
test$for$ram$dsk:
	mov	a,m
	cmp	l			; buffer changed?
	jrnz	device$is$present	; yes, then device is present
	inr	l			; no, buffer end?
	jrnz	test$for$ram$dsk	; no, test rest of buffer
					; yes, L=0
;
;	device is missing, remove vector
;
	offline: lxi	h,0		; remove vector to RAM disk
;**********************************************
	shld	@dtbl+(drive$name-'A')*2	; .. (drive D:)
;*****************************************************
	ret
;
;	initialize directory buffer
;
device$is$present:
	call	measure
	push	psw
	call	setsize
	call	init$buffer
	lxi	h,dir$label
	lxi	d,@buffer
	lxi	b,32
	ldir
	pop	psw
	; Keep the original label on the two historical capacities.
	ora	a
	jrz	formatdir
	cpi	2
	jrz	formatdir
	adi	'0'
	sta	@buffer+11
	lxi	h,extlabel
	lxi	d,@buffer
	lxi	b,11
	ldir
formatdir:
	lxi	h,0
	shld	@trk
	lda	rmdpb+7			; DRM low, 32-byte entries
	inr	a
	rrc
	rrc
	rrc
	ani	31
	jnz	dirpages
	mvi	a,32			; 256 entries
dirpages: push	psw
	call	RM$write
	call	init$buffer
	lhld	@trk
	inx	h
	shld	@trk
	pop	psw
	dcr	a
	jnz	dirpages
	ret

; On entry @dma=@buffer, @dbnk=0. Only byte zero of sector zero is
; changed during the alias test; restore it even for a mirrored bank.
measure:
	lxi	h,0
	shld	@trk
	call	RM$read
	lda	@buffer
	push	psw
	mvi	b,2			; units of 64 KiB, start at 128 KiB
	mvi	c,0			; log2(capacity / 128 KiB)
sizescan:
	mvi	e,55h
	call	mirror
	jrnz	larger
	mvi	e,0aah
	call	mirror
	jrz	gotcap
larger: ; A 1764 exposes an unmapped hole above its 256 KiB.
	; Check that the candidate bank can actually retain a changed byte.
	push	b
	call	RM$read
	lda	@buffer
	push	psw
	cma
	sta	@buffer
	call	RM$write
	call	RM$read
	lda	@buffer
	mov	e,a
	pop	psw
	cmp	e
	sta	@buffer
	push	psw
	call	RM$write
	pop	psw
	pop	b
	jrz	gotcap
	inr	c
	mov	a,b
	add	a
	mov	b,a
	jnz	sizescan
gotcap:	lxi	h,0
	shld	@trk
	push	b
	call	RM$read
	pop	b
	pop	psw
	sta	@buffer
	push	b
	call	RM$write
	pop	b
	mov	a,c
	ret
mirror:	push	b
	push	d
	lxi	h,0
	shld	@trk
	call	RM$read
	pop	d
	mov	a,e
	sta	@buffer
	push	d
	call	RM$write
	pop	d
	pop	b
	push	b
	push	d
	mov	h,b
	mvi	l,0
	shld	@trk
	call	RM$read
	pop	d
	pop	b
	lda	@buffer
	cmp	e
	ret

; Each DPB is 17 bytes. Keep the selected DPB visible in common RAM.
setsize: mov	l,a
	mvi	h,0
	mov	e,l
	mov	d,h
	dad	h
	dad	h
	dad	h
	dad	h
	dad	d
	lxi	d,geoms
	dad	d
	lxi	d,rmdpb
	lxi	b,17
	ldir
	lda	move$layout
	ora	a
	rz
	lda	rmdpb+2
	mov	b,a
	lxi	h,512
move$blocks:
	srlr	h
	rarr	l
	djnz	move$blocks
	xchg
	lhld	rmdpb+5
	ora	a
	dsbc	d
	shld	rmdpb+5
RM$login:
	ret

	page
;
;
;
init$buffer:
	lxi	h,@buffer
	mvi	m,0E5h
	lxi	d,@buffer+1
	lxi	b,256-1
	ldir
	ret

;
;
;
dir$label:	;123456789012  3 4 5 6
	db	' ERTWINE VON',1,0,0,0
	dw	0,0,0,0
	dw	date$hex,0
	dw	date$hex,0


extlabel: db	' C128REU   '
geoms:
	ramdpb	3,0,127,63,0c0h
	ramdpb	3,0,255,63,0c0h
	ramdpb	4,1,255,127,0c0h
	ramdpb	5,3,255,255,0c0h
	ramdpb	6,7,255,255,80h
	ramdpb	7,15,255,255,80h
	ramdpb	7,7,511,255,80h
	ramdpb	7,7,1023,255,80h

; Reserved-layout compatibility also applies when DMA MOVE is disabled.
move$layout:	db	0
move$signature:	db	' C128MOVE  '

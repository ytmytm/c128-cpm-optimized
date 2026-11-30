; RAM disk in banks 2 and 3 on a 256 KiB C128.
; Original driver by Maciej Witkowiak, July 2022.
	title	'C128 Ram Disk in RAM bank 2,3 support   25 Jul 2022'


	maclib	cpm3

	maclib	z80

	maclib	profile
	maclib	cxequ

	public	RM23dsk

	extrn	?fun65
	extrn	?dkmov

;
	page
;
	if	tpa60
	dseg		; header and DPB share the bank of the floppy headers
	else
	cseg
	endif

;
; Extended Disk Parameter Headers (XPDHs)
;
	dw	RM23$write
	dw	RM23$read
	dw	RM23$login
	dw	RM23$init
	db	0		; relative drive zero
	db	0		; format type byte
RM23dsk:
	dw	0			; TRANSLATE TABLE ADDRESS
	db	0,0,0,0,0,0,0,0,0	; BDOS SCRATCH AREA
	db	0			; MEDIA FLAG
	dw	dpb$RM$128		; DISK PARAMETER BLOCK
	dw	00000h			; CHECKSUM VECTOR ALLOCATED BY
	dw	0FFFEh			; ALLOC VECTOR ALLOCATED BY GENCPM
	dw	0FFFEh			; DIRBCB
	dw	0FFFEh			; DTABCB
	dw	0FFFEh			; HASH ALLOC'D
	db	0			; HASH BANK


                ;
                ; DPB FOR RAM disk
                ;

dpb$RM$128:	;	dpb	256,1,512,1024,64,0
	DW	0002		; 128 BYTE RECORDS PER TRACK
	DB	03,07		; BLOCK SHIFT AND MASK
	DB	00		; EXTENT MASK
	DW	007Fh		; MAXIMUM BLOCK NUMBER
	DW	003Fh		; MAXIMUM DIRECTORY ENTRY NUMBER
	DB	0C0h,00h	; ALLOC VECTOR FOR DIRECTORY
	DW	8000h		; CHECKSUM SIZE
	DW	0		; OFFSET FOR SYSTEM TRACKS
	DB	1,1		; PHYSICAL SECTOR SIZE SHIFT

	page

; disk READ and WRITE entry points.
; These entries are called with the following arguments:
;	relative drive number in @rdrv (8 bits)
;	absolute drive number in @adrv (8 bits)
;	disk transfer address in @dma (16 bits)
;	disk transfer bank	in @dbnk (8 bits)
;	disk track address	in @trk (16 bits)
;	disk sector address	in @sect (16 bits)
;	pointer to XDPH in <DE>

;
;
;
	dseg

RM23$write:
	mvi	d,VIC$RM23$wr
	lda	@dbnk		; get disk bank
	ana	a
	lhld	@dma
	jrz	RM23$do$rd$wr
	call	?dkmov+3	; A<>0 transfers data from local$DMA to buffer
	mvi	d,VIC$RM23$wr
	jr	RM23$do$rd$wr$buf
;
;
;
RM23$read:
	mvi	d,VIC$RM23$rd
	lda	@dbnk		; get disk bank
	ana	a		; is it bank zero
	lhld	@dma
	jrz	RM23$do$rd$wr	; yes, go read it

	call	RM23$do$rd$wr$buf	; no,  transfer through buffer
	lhld	@dma
	call	?dkmov+3	; A=0 transfers data from buffer to local$DMA
	xra	a
	ret
;
;
;
RM23$do$rd$wr$buf:
	lxi	h,@buffer
RM23$do$rd$wr:
	shld	vic$count	; bank 0 DMA address
	lhld	@trk
	shld	vic$trk		; low byte = page, high byte selects bank
	mov	a,d		; get rd/wr command
	call	?fun65
	xra	a		; set no errors
	ret

	page
;
;
;
	dseg
RM23$init:
	lxi	h,0			; point to track 0
	shld	@trk
	xra	a
	sta	@dbnk			; set DMA bank to zero
	lxi	h,@buffer		; 
	shld	@dma

	call	RM23$read
	lxi	h,@buffer
	lxi	d,dir$label
	lxi	b,12			; test if KEY has been installed
test$next$key:
	ldax	d
	inx	d
	cci
	jrnz	format$directory		; initialize a fresh volume
	jpe	test$next$key
	ret	               	; preserve the existing volume

	page
;
format$directory:
	call	init$buffer		; fill buffer with E5`s
	lxi	h,dir$label
	lxi	d,@buffer
	lxi	b,32
	ldir				; install directory label in 1st record
	lxi	h,0
	shld	@trk			; set track=0

clear$dir:
	call	RM23$write		; erase director sectors
	call	init$buffer		; fill buffer with E5`s
	lda	@trk
	inr	a
	sta	@trk
	cpi	8			; 64 directory entries at 32 bytes each
	jrnz	clear$dir

RM23$login:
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
; CP/M directory label (user byte 20h followed by the 8.3 name).
;
dir$label:	;123456789012  3 4 5 6
	db	    ' BANKS23 RAM',1,0,0,0
	dw	0,0,0,0
	dw	date$hex,0
	dw	date$hex,0

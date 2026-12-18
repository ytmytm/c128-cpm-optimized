; ZPM3 fixed patches for MAC with Z80.LIB. ORG is a file offset in
; the SPR (including its 100h header), except for the linked BDOS loop.
; Anchor objcopy at zero. Only the specified ranges are installed.
	maclib	z80
	org	0
	db	0

check	macro	?limit
	if	$ ne ?limit
 'ZPM3 PATCH SIZE ERROR'
	endif
	endm

; RESBDOS3.SPR +01E9. Replace the five-character CMP/JR/INX/DJNZ
; loop with CPIR. Exit at resident +0117 on a match.
	org	01e9h
	lxi	b,5
	db	0edh,0b1h	; CPIR
	jrz	0217h
	nop
	check	01f1h

; RESBDOS3.SPR +045A. On a hash miss keep HL on the slot instead
; of swapping it twice. Update both stack counters. Retry at +0348.
	org	045ah
	pop	d
	inx	d
	pop	b
	dcx	b
	mov	a,b
	ora	c
	push	b
	push	d
	jrnz	0448h
	nop
	nop
	check	0466h

; Linked BNKBDOS3 +116C. Original RZ continued past larger entries.
; All three tables are sorted. A zero terminator underflows to FF
; so the caller still sees NZ on a miss.
	org	116ch
search:	mov	a,m
	cmp	b
	rnc
	inx	h
	sui	1
	jrnc	search
	ret
	check	1175h

; BNKBDOS3.SPR +1A7C, read experiment only. Replace CALL / JC
; with a PSM test before the existing JRNZ. Keep LDA relocatable.
	org	1a7ch
	lda	280bh
	ora	a
	nop
	nop
	check	1a82h

; BNKBDOS3.SPR +1ACF, both experiment only. Original CPI 2.
	org	1acfh
	cpi	129
	check	1ad1h

; BNKBDOS3.SPR +2BD1. The original MOV D,M / INX H / MOV E,M
; byte-swapped the list head, causing needless relinks on hits.
	org	2bd1h
	mov	e,m
	inx	h
	mov	d,m
	check	2bd4h
	end

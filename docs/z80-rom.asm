; Commodore 318020-05, Z80 window. Addresses in the margin are ROM offsets.
; Pasmo syntax. Embedded 8502 instructions carry their execution addresses.
; See z80-rom.md for the boot sequence, service ABI and verification.
switch_ram equ $ffd0

        org 0

reset:
        ld a,03eh                              ; 0000  Map the startup configuration before touching peripherals.
        ld (0ff00h),a                          ; 0002
        jp select_machine_mode                 ; 0005

cpm_cold_start:
        ld sp,03c77h                           ; 0008  Disk bootstrap entry, independent of hardware RESET.
        ld a,03fh                              ; 000B
        jp load_cpm                            ; 000D

jump_display_inline:
        pop hl                                 ; 0010  Discard the return address and use the selector byte it points to.
        ld l,(hl)                              ; 0011
        jp call_display                        ; 0012
        nop                                    ; 0015
        nop                                    ; 0016
        nop                                    ; 0017

jump_fixed_inline:
        pop hl                                 ; 0018
        ld l,(hl)                              ; 0019
        jp dispatch                            ; 001A
        nop                                    ; 001D
        nop                                    ; 001E
        nop                                    ; 001F

call_display:
        ld a,(0fd0fh)                          ; 0020  A nonzero display flag chooses the second word of the pair.
        and a                                  ; 0023
        jr z,dispatch                          ; 0024
        inc l                                  ; 0026
        inc l                                  ; 0027

dispatch:
        ld h,001h                              ; 0028
        ld a,(hl)                              ; 002A
        inc hl                                 ; 002B
        ld h,(hl)                              ; 002C
        ld l,a                                 ; 002D
        jp (hl)                                ; 002E
        nop                                    ; 002F

rom_date:
        db "05/12/85"                          ; 0030  Date as stored

interrupt_vector:
        jp 0fdfdh                              ; 0038

select_machine_mode:
        ld bc,0d02fh                           ; 003B
        ld de,0fffch                           ; 003E
        out (c),d                              ; 0041
        inc bc                                 ; 0043
        out (c),e                              ; 0044
        ld bc,0d505h                           ; 0046
        ld a,0b0h                              ; 0049
        out (c),a                              ; 004B
        in a,(c)                               ; 004D  Sample active-low cartridge mode lines on the MMU.
        cpl                                    ; 004F
        and 030h                               ; 0050
        jr z,scan_commodore_key                ; 0052

enter_c64:
        ld a,0f1h                              ; 0054
        out (c),a                              ; 0056
        rst 0                                  ; 0058

scan_commodore_key:
        ld bc,0dc0fh                           ; 0059
        ld a,008h                              ; 005C
        out (c),a                              ; 005E
        dec c                                  ; 0060
        out (c),a                              ; 0061
        ld c,003h                              ; 0063
        xor a                                  ; 0065
        out (c),a                              ; 0066
        dec c                                  ; 0068
        dec a                                  ; 0069
        out (c),a                              ; 006A
        dec c                                  ; 006C
        dec c                                  ; 006D
        ld a,07fh                              ; 006E
        out (c),a                              ; 0070
        inc bc                                 ; 0072
        in a,(c)                               ; 0073  Column bit 5 is low when the Commodore key is down.
        and 020h                               ; 0075
        ld bc,0d505h                           ; 0077
        jr z,enter_c64                         ; 007A

setup_native_mmu:
        ld hl,00fb4h                           ; 007C
        ld bc,0d50ah                           ; 007F
        ld d,00bh                              ; 0082

L0084:
        ld a,(hl)                              ; 0084
        out (c),a                              ; 0085
        dec hl                                 ; 0087
        dec c                                  ; 0088
        dec d                                  ; 0089
        jr nz,L0084                            ; 008A

install_reset_stub:
        ld hl,00d1ah                           ; 008C
        ld de,01100h                           ; 008F
        ld bc,00008h                           ; 0092
        ldir                                   ; 0095

install_cpu_switch:
        ld hl,switch_from_8502                 ; 0097
        ld de,switch_ram                       ; 009A
        ld bc,switch_end-switch_from_8502      ; 009D
        ldir                                   ; 00A0
        ld hl,01100h                           ; 00A2
        ld (0fffah),hl                         ; 00A5  Install temporary 8502 hardware vectors in RAM.
        ld (0fffch),hl                         ; 00A8
        ld (0fffeh),hl                         ; 00AB
        ld (0ffddh),hl                         ; 00AE  Change the JMP operand in the RAM copy to $1100.
        jp 0ffe0h                              ; 00B1

scan_directory_block:
        call read_allocation_block             ; 00B4
        ld a,(03c06h)                          ; 00B7

L00BA:
        ld (0fd18h),hl                         ; 00BA
        ld de,000edh                           ; 00BD
        push af                                ; 00C0
        call compare_directory_entry           ; 00C1
        call z,collect_extent                  ; 00C4
        pop af                                 ; 00C7
        ld hl,(0fd18h)                         ; 00C8
        ld de,00020h                           ; 00CB
        add hl,de                              ; 00CE
        dec a                                  ; 00CF
        jr nz,L00BA                            ; 00D0
        ret                                    ; 00D2

compare_directory_entry:
        ld b,00ch                              ; 00D3
        ex de,hl                               ; 00D5

L00D6:
        ld a,(de)                              ; 00D6
        and 07fh                               ; 00D7
        cp (hl)                                ; 00D9
        ret nz                                 ; 00DA
        inc hl                                 ; 00DB
        inc de                                 ; 00DC
        djnz L00D6                             ; 00DD
        ld a,(03c06h)                          ; 00DF
        cp 040h                                ; 00E2
        ld a,(de)                              ; 00E4
        jr nz,L00E8                            ; 00E5
        rra                                    ; 00E7

L00E8:
        ld (03c35h),a                          ; 00E8

return_zero:
        xor a                                  ; 00EB
        ret                                    ; 00EC

system_file_pattern:
        db 0,"CPM+    SYS",0                   ; 00ED  User zero and eleven filename bytes, followed by zero

compare_hl_de:
        ld a,h                                 ; 00FA
        cp d                                   ; 00FB
        ret nz                                 ; 00FC
        ld a,l                                 ; 00FD
        cp e                                   ; 00FE
        ret                                    ; 00FF

services:
        dw write_char_80                       ; 0100  selector $00
        dw write_char_40                       ; 0102  selector $02
        dw cursor_position_80                  ; 0104  selector $04
        dw cursor_position_40                  ; 0106  selector $06
        dw cursor_up_80                        ; 0108  selector $08
        dw cursor_up_40                        ; 010A  selector $0A
        dw cursor_down_80                      ; 010C  selector $0C
        dw cursor_down_40                      ; 010E  selector $0E
        dw cursor_left_80                      ; 0110  selector $10
        dw cursor_left_40                      ; 0112  selector $12
        dw cursor_right_80                     ; 0114  selector $14
        dw cursor_right_40                     ; 0116  selector $16
        dw carriage_return_80                  ; 0118  selector $18
        dw carriage_return_40                  ; 011A  selector $1A
        dw clear_to_eol_80                     ; 011C  selector $1C
        dw clear_to_eol_40                     ; 011E  selector $1E
        dw clear_to_eos_80                     ; 0120  selector $20
        dw clear_to_eos_40                     ; 0122  selector $22
        dw insert_char_80                      ; 0124  selector $24
        dw insert_char_40                      ; 0126  selector $26
        dw delete_char_80                      ; 0128  selector $28
        dw delete_char_40                      ; 012A  selector $2A
        dw insert_line_80                      ; 012C  selector $2C
        dw insert_line_40                      ; 012E  selector $2E
        dw delete_line_80                      ; 0130  selector $30
        dw delete_line_40                      ; 0132  selector $32
        dw set_color_80                        ; 0134  selector $34
        dw set_color_40                        ; 0136  selector $36
        dw set_attribute_80                    ; 0138  selector $38
        dw set_attribute_40                    ; 013A  selector $3A
        dw read_char_attr_80                   ; 013C  selector $3C
        dw read_char_attr_40                   ; 013E  selector $3E
        dw write_char_attr_80                  ; 0140  selector $40
        dw write_char_attr_40                  ; 0142  selector $42
        dw read_color_80                       ; 0144  selector $44
        dw read_color_40                       ; 0146  selector $46
        dw return_zero                         ; 0148  selector $48 (unused)
        dw return_zero                         ; 014A  selector $4A (unused)
        dw return_zero                         ; 014C  selector $4C (unused)
        dw return_zero                         ; 014E  selector $4E (unused)
        dw track_sector                        ; 0150  selector $50
        dw check_cbm                           ; 0152  selector $52
        dw bell                                ; 0154  selector $54
        dw return_zero                         ; 0156  selector $56 (unused)
        dw return_zero                         ; 0158  selector $58 (unused)
        dw return_zero                         ; 015A  selector $5A (unused)
        dw return_zero                         ; 015C  selector $5C (unused)
        dw return_zero                         ; 015E  selector $5E (unused)
        dw track_40                            ; 0160  selector $60
        dw set_cursor_40                       ; 0162  selector $62
        dw paint_line                          ; 0164  selector $64
        dw paint_screen                        ; 0166  selector $66
        dw inline_message                      ; 0168  selector $68
        dw print_de_both                       ; 016A  selector $6A
        dw update_display                      ; 016C  selector $6C
        dw return_zero                         ; 016E  selector $6E (unused)
        dw ascii_to_pet                        ; 0170  selector $70
        dw cursor_address_40                   ; 0172  selector $72
        dw cursor_address_80                   ; 0174  selector $74
        dw lookup_color                        ; 0176  selector $76
        dw return_zero                         ; 0178  selector $78 (unused)
        dw block_fill                          ; 017A  selector $7A
        dw block_move                          ; 017C  selector $7C
        dw install_char                        ; 017E  selector $7E

write_vdc_memory:
        jp L090A                               ; 0180

read_vdc_memory:
        jp L0933                               ; 0183

set_vdc_address:
        jp L0953                               ; 0186

select_vdc_register:
        jp wait_select_vdc                     ; 0189

load_cpm:
        ld (0ff00h),a                          ; 018C  A = $3F on entry. Clear $3000 through $FEFF.
        ld hl,03000h                           ; 018F
        ld de,03001h                           ; 0192
        ld bc,0ceffh                           ; 0195
        ld (hl),l                              ; 0198
        ldir                                   ; 0199

copy_disk_helper:
        ld hl,00d22h                           ; 019B  Copy 451 bytes of 8502 code and command data to $3000.
        ld de,03000h                           ; 019E
        ld bc,001c3h                           ; 01A1
        ldir                                   ; 01A4

install_loader_switch:
        ld hl,switch_from_8502                 ; 01A6
        ld de,switch_ram                       ; 01A9
        ld bc,switch_end-switch_from_8502      ; 01AC
        ldir                                   ; 01AF
        ld a,0c9h                              ; 01B1
        ld (0ffeeh),a                          ; 01B3  Replace the RAM switch tail (RST $08) with RET.
        call 0ffe0h                            ; 01B6
        ld hl,00fb4h                           ; 01B9
        ld bc,0d50ah                           ; 01BC
        ld d,00bh                              ; 01BF

L01C1:
        ld a,(hl)                              ; 01C1
        out (c),a                              ; 01C2
        dec hl                                 ; 01C4
        dec c                                  ; 01C5
        dec d                                  ; 01C6
        jr nz,L01C1                            ; 01C7
        ld hl,01000h                           ; 01C9
        ld de,01001h                           ; 01CC
        ld bc,01fffh                           ; 01CF
        ld (hl),l                              ; 01D2
        ldir                                   ; 01D3
        ld a,01ah                              ; 01D5
        call wait_select_vdc                   ; 01D7
        ld a,090h                              ; 01DA
        out (c),a                              ; 01DC
        ld a,083h                              ; 01DE
        ld (02415h),a                          ; 01E0
        ld a,00eh                              ; 01E3
        ld (0240dh),a                          ; 01E5
        call init_charset                      ; 01E8
        ld a,019h                              ; 01EB
        ld (02408h),a                          ; 01ED
        call inline_message                    ; 01F0
        db $ff,$81,$0a,$42,$4f,$4f,$54,$49,$4e,$47,$20,$43,$50,$2f,$4d,$20,$50,$4c,$55,$53,$00 ; 01F3  Inline message / display controls: <FF><81><0A>BOOTING CP/M PLUS<00>
        ld bc,0d018h                           ; 0208
        ld a,0b6h                              ; 020B
        out (c),a                              ; 020D
        call identify_boot_disk                ; 020F
        jp nz,missing_system                   ; 0212

search_directory:
        ld hl,00fb2h                           ; 0215
        ld (03c02h),hl                         ; 0218
        call scan_directory_block              ; 021B
        call scan_directory_block              ; 021E
        ld hl,(03c09h)                         ; 0221
        ld a,h                                 ; 0224
        or l                                   ; 0225
        jp z,missing_system                    ; 0226

read_system_header:
        ld hl,03c09h                           ; 0229
        ld (03c02h),hl                         ; 022C
        call read_allocation_block             ; 022F  Fetch first allocation block and save twelve header bytes.
        ld hl,03400h                           ; 0232
        ld de,03c29h                           ; 0235
        ld bc,0000ch                           ; 0238
        ldir                                   ; 023B
        call inline_message                    ; 023D
        db $8a,$00,$00                         ; 0240  Inline message / display controls: <8A><00><00>
        ld hl,03480h                           ; 0243
        call L0534                             ; 0246
        ld hl,03500h                           ; 0249
        ld (03c04h),hl                         ; 024C
        call inline_message                    ; 024F
        db $83,$0c,$44,$41,$54,$41,$20,$54,$41,$42,$4c,$45,$53,$00 ; 0252  Inline message / display controls: <83><0C>DATA TABLES<00>
        ld hl,(03c33h)                         ; 0260
        ld (0fd09h),hl                         ; 0263
        ld hl,03c32h                           ; 0266
        call L0331                             ; 0269
        ld (0fd0bh),hl                         ; 026C

L026F:
        call copy_record                       ; 026F
        ld de,00080h                           ; 0272
        add hl,de                              ; 0275
        jr nz,L026F                            ; 0276
        call inline_message                    ; 0278
        db $84,$0c,$43,$4f,$4d,$4d,$4f,$4e,$20,$43,$4f,$44,$45,$00 ; 027B  Inline message / display controls: <84><0C>COMMON CODE<00>
        ld hl,03c2ah                           ; 0289
        call load_descending                   ; 028C
        call inline_message                    ; 028F
        db $85,$0c,$42,$41,$4e,$4b,$45,$44,$20,$43,$4f,$44,$45,$00 ; 0292  Inline message / display controls: <85><0C>BANKED CODE<00>
        ld hl,03c2ch                           ; 02A0
        call load_descending                   ; 02A3
        call inline_message                    ; 02A6
        db $86,$0c,$42,$49,$4f,$53,$38,$35,$30,$32,$20,$43,$4f,$44,$45,$00 ; 02A9  Inline message / display controls: <86><0C>BIOS8502 CODE<00>
        ld hl,03c30h                           ; 02B9
        call load_descending                   ; 02BC
        ld a,(03c30h)                          ; 02BF
        ld b,a                                 ; 02C2
        ld a,(03c2fh)                          ; 02C3
        sub b                                  ; 02C6
        ld (0ffdeh),a                          ; 02C7
        xor a                                  ; 02CA
        ld (0ffddh),a                          ; 02CB

enter_loaded_system:
        ld hl,(03c2dh)                         ; 02CE  Header word at $3C2D supplies the Z80 entry address.
        jp (hl)                                ; 02D1

identify_boot_disk:
        ld hl,0fe00h                           ; 02D2
        ld (0fd18h),hl                         ; 02D5
        xor a                                  ; 02D8
        ld (0fd04h),a                          ; 02D9
        inc a                                  ; 02DC
        ld (0fd03h),a                          ; 02DD
        call request_sector                    ; 02E0
        call check_cbm                         ; 02E3
        ret nz                                 ; 02E6
        inc a                                  ; 02E7
        ld hl,03800h                           ; 02E8
        ld a,020h                              ; 02EB
        jr nz,L02F2                            ; 02ED
        ld h,03ch                              ; 02EF
        add a,a                                ; 02F1

L02F2:
        ld (03c07h),hl                         ; 02F2
        ld (03c06h),a                          ; 02F5
        xor a                                  ; 02F8
        ret                                    ; 02F9

collect_extent:
        ld de,03c09h                           ; 02FA
        ld a,(03c35h)                          ; 02FD
        or a                                   ; 0300
        jr z,L030A                             ; 0301
        ld de,03c19h                           ; 0303
        dec a                                  ; 0306
        jp nz,file_too_large                   ; 0307

L030A:
        ld hl,(0fd18h)                         ; 030A
        ld bc,00010h                           ; 030D
        add hl,bc                              ; 0310
        ldir                                   ; 0311
        ld a,(03c09h)                          ; 0313
        or a                                   ; 0316
        ret z                                  ; 0317
        ld hl,(03c18h)                         ; 0318
        xor a                                  ; 031B
        cp l                                   ; 031C
        jr z,L0321                             ; 031D
        cp h                                   ; 031F
        ret z                                  ; 0320

L0321:
        jp read_system_header                  ; 0321

load_descending:
        call L0331                             ; 0324

L0327:
        ld de,0ff80h                           ; 0327
        add hl,de                              ; 032A
        call copy_record                       ; 032B
        jr nz,L0327                            ; 032E
        ret                                    ; 0330

L0331:
        ld e,(hl)                              ; 0331
        ld d,000h                              ; 0332
        ld a,e                                 ; 0334
        or a                                   ; 0335
        jp z,bad_system                        ; 0336
        ex de,hl                               ; 0339
        add hl,hl                              ; 033A
        ld (03c00h),hl                         ; 033B
        ex de,hl                               ; 033E
        dec hl                                 ; 033F
        ld h,(hl)                              ; 0340
        ld l,000h                              ; 0341
        ret                                    ; 0343

copy_record:
        push hl                                ; 0344
        ld hl,(03c07h)                         ; 0345
        ex de,hl                               ; 0348
        ld hl,(03c04h)                         ; 0349
        call compare_hl_de                     ; 034C
        call z,read_allocation_block           ; 034F
        ex de,hl                               ; 0352
        ld hl,00080h                           ; 0353
        add hl,de                              ; 0356
        ld (03c04h),hl                         ; 0357
        pop hl                                 ; 035A
        push hl                                ; 035B
        ex de,hl                               ; 035C
        ld bc,00080h                           ; 035D
        ldir                                   ; 0360
        ld hl,(03c00h)                         ; 0362
        dec hl                                 ; 0365
        ld (03c00h),hl                         ; 0366
        ld a,l                                 ; 0369
        or h                                   ; 036A
        pop hl                                 ; 036B
        ret                                    ; 036C

read_allocation_block:
        ld hl,03400h                           ; 036D  Fill $3400 onward using the current allocation list.
        ld (0fd18h),hl                         ; 0370
        push hl                                ; 0373
        ld hl,(03c02h)                         ; 0374
        ld d,000h                              ; 0377
        ld e,(hl)                              ; 0379
        inc hl                                 ; 037A
        ld (03c02h),hl                         ; 037B
        ex de,hl                               ; 037E
        add hl,hl                              ; 037F
        add hl,hl                              ; 0380
        ld a,(03c06h)                          ; 0381
        rrca                                   ; 0384
        rrca                                   ; 0385
        rrca                                   ; 0386
        cp 004h                                ; 0387
        jr z,L038C                             ; 0389
        add hl,hl                              ; 038B

L038C:
        ld (0fd16h),hl                         ; 038C

L038F:
        dec a                                  ; 038F
        ld (0fd05h),a                          ; 0390
        push af                                ; 0393
        ld a,001h                              ; 0394
        ld (031bdh),a                          ; 0396
        call track_sector                      ; 0399
        ld hl,(0fd16h)                         ; 039C
        inc hl                                 ; 039F
        ld (0fd16h),hl                         ; 03A0
        pop af                                 ; 03A3
        jr z,L03D0                             ; 03A4
        ld a,(0fd08h)                          ; 03A6
        and a                                  ; 03A9
        jr z,L03D0                             ; 03AA
        ld hl,(0fd03h)                         ; 03AC
        push hl                                ; 03AF

L03B0:
        call track_sector                      ; 03B0
        pop hl                                 ; 03B3
        ld a,(0fd03h)                          ; 03B4
        cp l                                   ; 03B7
        jr nz,L03CD                            ; 03B8
        push hl                                ; 03BA
        ld hl,(0fd16h)                         ; 03BB
        inc hl                                 ; 03BE
        ld (0fd16h),hl                         ; 03BF
        ld hl,031bdh                           ; 03C2
        inc (hl)                               ; 03C5
        ld hl,0fd05h                           ; 03C6
        dec (hl)                               ; 03C9
        jr nz,L03B0                            ; 03CA
        pop hl                                 ; 03CC

L03CD:
        ld (0fd03h),hl                         ; 03CD

L03D0:
        call request_sector                    ; 03D0
        ld hl,0fd19h                           ; 03D3
        ld a,(031bdh)                          ; 03D6
        add a,(hl)                             ; 03D9
        ld (hl),a                              ; 03DA
        ld a,(0fd05h)                          ; 03DB
        and a                                  ; 03DE
        jr nz,L038F                            ; 03DF
        pop hl                                 ; 03E1
        ret                                    ; 03E2

track_sector:
        ld a,023h                              ; 03E3  Map a logical sector through the GCR track zones and skew tables.
        ld (02400h),a                          ; 03E5
        ld hl,(0fd16h)                         ; 03E8
        ld de,002a8h                           ; 03EB
        or a                                   ; 03EE
        sbc hl,de                              ; 03EF
        jr nc,L03F8                            ; 03F1
        xor a                                  ; 03F3
        ld (02400h),a                          ; 03F4
        add hl,de                              ; 03F7

L03F8:
        inc hl                                 ; 03F8
        inc hl                                 ; 03F9
        ld de,00165h                           ; 03FA
        ld bc,01500h                           ; 03FD
        or a                                   ; 0400
        sbc hl,de                              ; 0401
        jr c,L0420                             ; 0403
        inc hl                                 ; 0405
        ld de,00085h                           ; 0406
        ld bc,01311h                           ; 0409
        sbc hl,de                              ; 040C
        jr c,L0420                             ; 040E
        ld de,0006ch                           ; 0410
        ld bc,01218h                           ; 0413
        sbc hl,de                              ; 0416
        jr c,L0420                             ; 0418
        ld de,00000h                           ; 041A
        ld bc,0111eh                           ; 041D

L0420:
        add hl,de                              ; 0420
        ld d,000h                              ; 0421
        ld e,b                                 ; 0423
        or a                                   ; 0424

L0425:
        inc c                                  ; 0425
        sbc hl,de                              ; 0426
        jr nc,L0425                            ; 0428
        add hl,de                              ; 042A
        ld a,(02400h)                          ; 042B
        add a,c                                ; 042E
        ld (0fd03h),a                          ; 042F
        push hl                                ; 0432
        ld hl,00fb5h                           ; 0433
        ld bc,00015h                           ; 0436
        ld a,e                                 ; 0439
        cp c                                   ; 043A
        jr z,L0447                             ; 043B
        add hl,bc                              ; 043D
        dec bc                                 ; 043E
        dec bc                                 ; 043F

L0440:
        cp c                                   ; 0440
        jr z,L0447                             ; 0441
        add hl,bc                              ; 0443
        dec bc                                 ; 0444
        jr L0440                               ; 0445

L0447:
        pop bc                                 ; 0447
        add hl,bc                              ; 0448
        ld a,(hl)                              ; 0449
        ld (0fd04h),a                          ; 044A
        inc a                                  ; 044D
        ret                                    ; 044E

request_sector:
        ld a,003h                              ; 044F
        ld (03c36h),a                          ; 0451

L0454:
        ld a,001h                              ; 0454
        ld (0fd01h),a                          ; 0456
        call L058C                             ; 0459
        call 0ffe0h                            ; 045C  Run the relocated 8502 helper via the common-RAM switch.
        ld a,03fh                              ; 045F
        ld (0ff00h),a                          ; 0461
        ld a,(0fd06h)                          ; 0464
        or a                                   ; 0467
        jr nz,L049C                            ; 0468
        ret                                    ; 046A

check_cbm:
        ld hl,0fe00h                           ; 046B  Check C, B, M at $FE00, then return the final sector byte.
        ld a,(hl)                              ; 046E
        cp 043h                                ; 046F
        ret nz                                 ; 0471
        inc l                                  ; 0472
        ld a,(hl)                              ; 0473
        cp 042h                                ; 0474
        ret nz                                 ; 0476
        inc l                                  ; 0477
        ld a,(hl)                              ; 0478
        cp 04dh                                ; 0479
        ret nz                                 ; 047B
        ld l,0ffh                              ; 047C
        ld a,(hl)                              ; 047E
        ret                                    ; 047F

file_too_large:
        call inline_message                    ; 0480
        db $93,$05,$33,$32,$4b,$20,$4d,$41,$58,$20,$43,$50,$4d,$2b,$2e,$53,$59,$53,$20,$53,$49,$5a,$45,$00 ; 0483  Inline message / display controls: <93><05>32K MAX CPM+.SYS SIZE<00>

L049B:
        rst 8                                  ; 049B

L049C:
        inc a                                  ; 049C
        jr z,L049B                             ; 049D

retry_read:
        ld a,(03c36h)                          ; 049F
        dec a                                  ; 04A2
        ld (03c36h),a                          ; 04A3
        jr nz,L0454                            ; 04A6
        call inline_message                    ; 04A8
        db $93,$05,$52,$45,$41,$44,$20,$45,$52,$52,$4f,$52,$00 ; 04AB  Inline message / display controls: <93><05>READ ERROR<00>

prompt_retry:
        call inline_message                    ; 04B8
        db $20,$2d,$20,$48,$49,$54,$20,$52,$45,$54,$55,$52,$4e,$20,$54,$4f,$20,$52,$45,$54,$52,$59,$94,$0f,$44,$45,$4c,$20,$54,$4f,$20,$45,$4e,$54,$45,$52,$20,$43,$31,$32,$38,$20,$4d,$4f,$44,$45,$00 ; 04BB  Inline message / display controls:  - HIT RETURN TO RETRY<94><0F>DEL TO ENTER C128 MODE<00>

L04EA:
        ld bc,0dc00h                           ; 04EA
        ld a,0feh                              ; 04ED
        out (c),a                              ; 04EF
        inc c                                  ; 04F1
        in a,(c)                               ; 04F2
        and 002h                               ; 04F4
        jr z,L049B                             ; 04F6
        in a,(c)                               ; 04F8
        and 001h                               ; 04FA
        jr nz,L04EA                            ; 04FC
        rst 0                                  ; 04FE

missing_system:
        call inline_message                    ; 04FF
        db $93,$05,$4e,$4f,$00                 ; 0502  Inline message / display controls: <93><05>NO<00>

L0507:
        call inline_message                    ; 0507
        db $20,$43,$50,$4d,$2b,$2e,$53,$59,$53,$20,$46,$49,$4c,$45,$00 ; 050A  Inline message / display controls:  CPM+.SYS FILE<00>
        jr prompt_retry                        ; 0519

bad_system:
        call inline_message                    ; 051B
        db $93,$05,$42,$41,$44,$00             ; 051E  Inline message / display controls: <93><05>BAD<00>
        jr L0507                               ; 0524

inline_message:
        ex (sp),hl                             ; 0526  Exchange the caller PC with HL to consume the inline message.
        call L0534                             ; 0527
        ex (sp),hl                             ; 052A
        ret                                    ; 052B

update_display:
        ld hl,0ffffh                           ; 052C  Start the differential XOR text decoder with $FF.
        ld (02404h),hl                         ; 052F

print_de_both:
        push de                                ; 0532
        pop hl                                 ; 0533

L0534:
        ld d,(hl)                              ; 0534
        inc hl                                 ; 0535
        ld a,(02405h)                          ; 0536
        and a                                  ; 0539
        jr z,L0541                             ; 053A
        xor d                                  ; 053C
        ld (02405h),a                          ; 053D
        ld d,a                                 ; 0540

L0541:
        ld a,d                                 ; 0541
        or a                                   ; 0542
        ret z                                  ; 0543
        cp 024h                                ; 0544
        ret z                                  ; 0546
        push hl                                ; 0547
        ld hl,00533h                           ; 0548
        push hl                                ; 054B
        cp 00ah                                ; 054C
        ret z                                  ; 054E
        cp 00dh                                ; 054F
        jr nz,L055E                            ; 0551
        call carriage_return_40                ; 0553
        call carriage_return_80                ; 0556
        call cursor_down_40                    ; 0559
        rst 18h                                ; 055C
        db $0c                                 ; 055D  Tail-call selector for RST $18

L055E:
        cp 0ffh                                ; 055E
        jr nz,L0579                            ; 0560
        ld de,01800h                           ; 0562
        call L0585                             ; 0565
        call clear_to_eol_40                   ; 0568
        call clear_to_eol_80                   ; 056B
        ld de,00000h                           ; 056E
        call L0585                             ; 0571
        call clear_to_eos_40                   ; 0574
        rst 18h                                ; 0577
        db $20                                 ; 0578  Tail-call selector for RST $18

L0579:
        and 080h                               ; 0579
        jr z,L05B6                             ; 057B
        pop bc                                 ; 057D
        pop hl                                 ; 057E
        ld e,(hl)                              ; 057F
        inc hl                                 ; 0580
        push hl                                ; 0581
        push bc                                ; 0582
        res 7,d                                ; 0583

L0585:
        push de                                ; 0585
        call cursor_position_40                ; 0586
        pop de                                 ; 0589
        rst 18h                                ; 058A
        db $04                                 ; 058B  Tail-call selector for RST $18

L058C:
        ld de,0184ah                           ; 058C
        call cursor_position_80                ; 058F
        ld de,01822h                           ; 0592
        call cursor_position_40                ; 0595
        ld a,(0fd03h)                          ; 0598
        call L05A6                             ; 059B
        ld d,020h                              ; 059E
        call L05B6                             ; 05A0
        ld a,(0fd04h)                          ; 05A3

L05A6:
        ld b,02fh                              ; 05A6

L05A8:
        inc b                                  ; 05A8
        sub 00ah                               ; 05A9
        jr nc,L05A8                            ; 05AB
        add a,03ah                             ; 05AD
        push af                                ; 05AF
        ld a,b                                 ; 05B0
        call L05B5                             ; 05B1
        pop af                                 ; 05B4

L05B5:
        ld d,a                                 ; 05B5

L05B6:
        push de                                ; 05B6
        call write_char_40                     ; 05B7
        pop de                                 ; 05BA
        rst 18h                                ; 05BB
        db $00                                 ; 05BC  Tail-call selector for RST $18

init_charset:
        ld hl,03004h                           ; 05BD
        call L093D                             ; 05C0
        inc b                                  ; 05C3
        dec b                                  ; 05C4
        ret z                                  ; 05C5
        ld hl,03800h                           ; 05C6
        ld bc,00400h                           ; 05C9
        ld d,000h                              ; 05CC
        call L0847                             ; 05CE
        ld hl,037a0h                           ; 05D1
        ld de,038a0h                           ; 05D4
        ld bc,00008h                           ; 05D7
        call L08B0                             ; 05DA
        ld hl,03690h                           ; 05DD
        ld de,03890h                           ; 05E0
        ld bc,00008h                           ; 05E3
        call L08B0                             ; 05E6
        ld hl,035e0h                           ; 05E9
        ld de,038e0h                           ; 05EC
        ld bc,00018h                           ; 05EF
        call L08B0                             ; 05F2
        ld hl,03010h                           ; 05F5
        ld de,03610h                           ; 05F8
        ld bc,00198h                           ; 05FB
        call L08B0                             ; 05FE
        ld hl,03000h                           ; 0601
        ld bc,00200h                           ; 0604
        ld d,000h                              ; 0607
        call L0847                             ; 0609
        ld hl,02000h                           ; 060C
        ld de,03400h                           ; 060F
        ld bc,00008h                           ; 0612
        call L08B0                             ; 0615
        ld hl,021b0h                           ; 0618
        ld de,035b0h                           ; 061B
        ld bc,00028h                           ; 061E
        call L08B0                             ; 0621
        ld hl,021c0h                           ; 0624
        ld de,03800h                           ; 0627
        ld bc,00008h                           ; 062A
        call L08B0                             ; 062D
        ld hl,021e0h                           ; 0630
        ld de,03810h                           ; 0633
        ld bc,00018h                           ; 0636
        call L08B0                             ; 0639
        ld hl,02400h                           ; 063C
        ld de,03c00h                           ; 063F
        ld bc,003f8h                           ; 0642
        call L08B0                             ; 0645
        ld de,00f1ah                           ; 0648  DE addresses nine 8-row ROM glyphs for the VDC.
        ld hl,035c0h                           ; 064B
        call upload_glyph                      ; 064E
        ld hl,035e0h                           ; 0651
        ld b,003h                              ; 0654
        call L0662                             ; 0656
        ld hl,037b0h                           ; 0659
        ld b,005h                              ; 065C
        jr L0662                               ; 065E

install_char:
        pop hl                                 ; 0660
        ex (sp),hl                             ; 0661

L0662:
        push bc                                ; 0662
        push hl                                ; 0663
        call upload_glyph                      ; 0664
        pop hl                                 ; 0667
        ld bc,00010h                           ; 0668
        add hl,bc                              ; 066B
        pop bc                                 ; 066C
        djnz L0662                             ; 066D
        ret                                    ; 066F

upload_glyph:
        call L0953                             ; 0670
        ld h,008h                              ; 0673

L0675:
        ld a,(de)                              ; 0675
        out (c),a                              ; 0676
        dec c                                  ; 0678
        inc de                                 ; 0679

L067A:
        in a,(c)                               ; 067A
        rla                                    ; 067C
        jr nc,L067A                            ; 067D
        inc c                                  ; 067F
        dec h                                  ; 0680
        jr nz,L0675                            ; 0681
        ret                                    ; 0683

write_char_80:
        ld hl,(02411h)                         ; 0684
        call L0907                             ; 0687
        ld a,(02413h)                          ; 068A
        cp 04fh                                ; 068D
        jr z,L06CD                             ; 068F
        inc a                                  ; 0691
        ld (02413h),a                          ; 0692
        ld hl,(02411h)                         ; 0695
        inc hl                                 ; 0698
        ld (02411h),hl                         ; 0699

L069C:
        ld a,00eh                              ; 069C
        call wait_select_vdc                   ; 069E
        out (c),h                              ; 06A1
        ld a,00fh                              ; 06A3
        call wait_select_vdc                   ; 06A5
        out (c),l                              ; 06A8
        ret                                    ; 06AA

cursor_position_80:
        ld a,d                                 ; 06AB
        cp 019h                                ; 06AC
        ret nc                                 ; 06AE
        ld a,e                                 ; 06AF
        cp 050h                                ; 06B0
        ret nc                                 ; 06B2
        ex de,hl                               ; 06B3
        ld (02413h),hl                         ; 06B4

L06B7:
        ld hl,(02413h)                         ; 06B7
        call L0CCE                             ; 06BA
        ld (02411h),hl                         ; 06BD
        jr L069C                               ; 06C0

cursor_up_80:
        ld a,(02414h)                          ; 06C2
        or a                                   ; 06C5
        ret z                                  ; 06C6
        dec a                                  ; 06C7

L06C8:
        ld (02414h),a                          ; 06C8
        jr L06B7                               ; 06CB

L06CD:
        xor a                                  ; 06CD
        ld (02413h),a                          ; 06CE

cursor_down_80:
        ld a,(02414h)                          ; 06D1
        cp 017h                                ; 06D4
        jr z,L06F9                             ; 06D6
        jr nc,L06F4                            ; 06D8
        inc a                                  ; 06DA
        jr L06C8                               ; 06DB

cursor_left_80:
        ld a,(02413h)                          ; 06DD
        or a                                   ; 06E0
        ret z                                  ; 06E1
        dec a                                  ; 06E2

L06E3:
        ld (02413h),a                          ; 06E3
        jr L06B7                               ; 06E6

cursor_right_80:
        ld a,(02413h)                          ; 06E8
        inc a                                  ; 06EB
        cp 050h                                ; 06EC
        jr nz,L06E3                            ; 06EE
        ret                                    ; 06F0

carriage_return_80:
        xor a                                  ; 06F1
        jr L06E3                               ; 06F2

L06F4:
        ld a,017h                              ; 06F4
        ld (02414h),a                          ; 06F6

L06F9:
        ld hl,00050h                           ; 06F9
        ld de,00000h                           ; 06FC
        ld bc,00730h                           ; 06FF
        call L08B0                             ; 0702

L0705:
        ld hl,00730h                           ; 0705
        ld bc,00050h                           ; 0708
        call L0841                             ; 070B
        jr L06B7                               ; 070E

set_attribute_80:
        ld a,(02415h)                          ; 0710
        cpl                                    ; 0713
        or b                                   ; 0714
        cpl                                    ; 0715
        or c                                   ; 0716
        ld (02415h),a                          ; 0717
        ret                                    ; 071A

set_color_80:
        ld a,b                                 ; 071B
        sub 020h                               ; 071C
        cp 020h                                ; 071E
        jr c,L072C                             ; 0720
        ld c,020h                              ; 0722
        call L0CE5                             ; 0724
        ret c                                  ; 0727
        ld a,(hl)                              ; 0728
        and 00fh                               ; 0729
        add a,b                                ; 072B

L072C:
        ld (02400h),a                          ; 072C
        ld c,020h                              ; 072F
        add a,030h                             ; 0731
        ld hl,00f0ah                           ; 0733
        call L0CE8                             ; 0736
        ld a,(hl)                              ; 0739
        add a,b                                ; 073A
        cp 010h                                ; 073B
        jr c,L075A                             ; 073D
        and 00fh                               ; 073F
        ld (02416h),a                          ; 0741
        push af                                ; 0744
        ld a,01ah                              ; 0745
        call wait_select_vdc                   ; 0747
        pop af                                 ; 074A
        out (c),a                              ; 074B
        ret                                    ; 074D

read_color_80:
        ld a,(02416h)                          ; 074E
        ld b,a                                 ; 0751
        ld a,(02415h)                          ; 0752
        ld d,a                                 ; 0755
        ld a,(02417h)                          ; 0756
        ret                                    ; 0759

L075A:
        ld b,a                                 ; 075A
        ld a,(02415h)                          ; 075B
        and 0f0h                               ; 075E
        or b                                   ; 0760
        ld (02415h),a                          ; 0761
        ld a,(02400h)                          ; 0764
        ld (02417h),a                          ; 0767
        ld hl,(02411h)                         ; 076A
        ld de,00800h                           ; 076D
        add hl,de                              ; 0770
        call L0953                             ; 0771
        ld a,(02415h)                          ; 0774
        out (c),a                              ; 0777
        ret                                    ; 0779

clear_to_eol_80:
        call cursor_address_80                 ; 077A
        inc bc                                 ; 077D
        jr L078E                               ; 077E

clear_to_eos_80:
        call cursor_address_80                 ; 0780
        ex de,hl                               ; 0783
        ld hl,00780h                           ; 0784
        xor a                                  ; 0787
        sbc hl,de                              ; 0788
        ret m                                  ; 078A
        ld b,h                                 ; 078B
        ld c,l                                 ; 078C
        ex de,hl                               ; 078D

L078E:
        jp L0841                               ; 078E

insert_char_80:
        call cursor_address_80                 ; 0791
        ld hl,0004fh                           ; 0794
        add hl,de                              ; 0797
        dec a                                  ; 0798
        jr z,L07C7                             ; 0799
        ld d,h                                 ; 079B
        ld e,l                                 ; 079C
        dec hl                                 ; 079D
        push bc                                ; 079E
        push hl                                ; 079F
        push de                                ; 07A0
        call L07AD                             ; 07A1
        ld bc,00800h                           ; 07A4
        pop hl                                 ; 07A7
        add hl,bc                              ; 07A8
        ex de,hl                               ; 07A9
        pop hl                                 ; 07AA
        add hl,bc                              ; 07AB
        pop bc                                 ; 07AC

L07AD:
        push bc                                ; 07AD
        call L0953                             ; 07AE
        in a,(c)                               ; 07B1
        ex de,hl                               ; 07B3
        push af                                ; 07B4
        call L0953                             ; 07B5
        pop af                                 ; 07B8
        out (c),a                              ; 07B9
        ex de,hl                               ; 07BB
        pop bc                                 ; 07BC
        dec hl                                 ; 07BD
        dec de                                 ; 07BE
        dec bc                                 ; 07BF
        ld a,b                                 ; 07C0
        or c                                   ; 07C1
        jr nz,L07AD                            ; 07C2
        ld hl,(02411h)                         ; 07C4

L07C7:
        jp L0905                               ; 07C7

delete_char_80:
        call cursor_address_80                 ; 07CA
        push de                                ; 07CD
        ld d,h                                 ; 07CE
        ld e,l                                 ; 07CF
        inc hl                                 ; 07D0
        call L08B0                             ; 07D1
        pop hl                                 ; 07D4
        ld de,0004fh                           ; 07D5
        add hl,de                              ; 07D8
        jp L0905                               ; 07D9

insert_line_80:
        ld de,00f62h                           ; 07DC  DE also supplies the hidden message if the cursor test succeeds.
        ld a,017h                              ; 07DF
        ld hl,(02413h)                         ; 07E1
        cp h                                   ; 07E4
        jp z,L0705                             ; 07E5
        jr c,check_credits_column              ; 07E8
        ld hl,006e0h                           ; 07EA
        ld de,00730h                           ; 07ED
        ld b,018h                              ; 07F0

L07F2:
        call L080A                             ; 07F2
        ld a,(02414h)                          ; 07F5
        cp b                                   ; 07F8
        jr nz,L07F2                            ; 07F9
        call cursor_address_80                 ; 07FB
        ex de,hl                               ; 07FE
        ld bc,00050h                           ; 07FF
        jr L0841                               ; 0802

check_credits_column:
        inc a                                  ; 0804  On the last row, column 24 (zero-based) enters the message decoder.
        cp l                                   ; 0805
        ret nz                                 ; 0806
        jp update_display                      ; 0807

L080A:
        push bc                                ; 080A
        push hl                                ; 080B
        push de                                ; 080C
        ld bc,00050h                           ; 080D
        call L08B0                             ; 0810
        ld bc,0ffb0h                           ; 0813
        pop hl                                 ; 0816
        add hl,bc                              ; 0817
        ex de,hl                               ; 0818
        pop hl                                 ; 0819
        add hl,bc                              ; 081A
        pop bc                                 ; 081B
        dec b                                  ; 081C
        ret                                    ; 081D

delete_line_80:
        ld a,(02414h)                          ; 081E
        cp 018h                                ; 0821
        ret nc                                 ; 0823
        call cursor_address_80                 ; 0824
        ld hl,00050h                           ; 0827
        add hl,de                              ; 082A
        ex de,hl                               ; 082B
        push hl                                ; 082C
        ld hl,00780h                           ; 082D
        xor a                                  ; 0830
        sbc hl,de                              ; 0831
        ld b,h                                 ; 0833
        ld c,l                                 ; 0834
        pop hl                                 ; 0835
        ex de,hl                               ; 0836
        call L08B0                             ; 0837
        jp L0705                               ; 083A

block_fill:
        pop hl                                 ; 083D
        ex (sp),hl                             ; 083E
        jr L0847                               ; 083F

L0841:
        ld a,(02415h)                          ; 0841
        ld e,a                                 ; 0844
        ld d,020h                              ; 0845

L0847:
        ld a,b                                 ; 0847
        and a                                  ; 0848
        jr z,L0858                             ; 0849

L084B:
        push hl                                ; 084B
        push de                                ; 084C
        push bc                                ; 084D
        xor a                                  ; 084E
        call L085B                             ; 084F
        pop bc                                 ; 0852
        pop de                                 ; 0853
        pop hl                                 ; 0854
        inc h                                  ; 0855
        djnz L084B                             ; 0856

L0858:
        ld a,c                                 ; 0858
        and a                                  ; 0859
        ret z                                  ; 085A

L085B:
        push af                                ; 085B
        push hl                                ; 085C
        push de                                ; 085D
        call L086C                             ; 085E
        pop de                                 ; 0861
        ld bc,00800h                           ; 0862
        pop hl                                 ; 0865
        add hl,bc                              ; 0866
        call L08FE                             ; 0867
        pop af                                 ; 086A
        ld d,e                                 ; 086B

L086C:
        push af                                ; 086C
        call L0953                             ; 086D
        out (c),d                              ; 0870
        pop af                                 ; 0872
        dec a                                  ; 0873
        ret z                                  ; 0874
        push af                                ; 0875
        ld a,018h                              ; 0876
        call wait_select_vdc                   ; 0878
        in a,(c)                               ; 087B
        and 07fh                               ; 087D
        out (c),a                              ; 087F
        ld a,01eh                              ; 0881
        call wait_select_vdc                   ; 0883
        pop af                                 ; 0886
        out (c),a                              ; 0887
        ld b,000h                              ; 0889
        ld c,a                                 ; 088B
        inc bc                                 ; 088C
        add hl,bc                              ; 088D
        push de                                ; 088E
        push hl                                ; 088F
        ld a,012h                              ; 0890
        call wait_select_vdc                   ; 0892
        in h,(c)                               ; 0895
        ld a,013h                              ; 0897
        call wait_select_vdc                   ; 0899
        in l,(c)                               ; 089C
        pop de                                 ; 089E
        pop bc                                 ; 089F

L08A0:
        call compare_hl_de                     ; 08A0
        ret nc                                 ; 08A3
        push bc                                ; 08A4
        call L0953                             ; 08A5
        pop bc                                 ; 08A8
        out (c),b                              ; 08A9
        inc hl                                 ; 08AB
        jr L08A0                               ; 08AC

block_move:
        pop hl                                 ; 08AE
        ex (sp),hl                             ; 08AF

L08B0:
        ld a,b                                 ; 08B0
        and a                                  ; 08B1
        jr z,L08C2                             ; 08B2

L08B4:
        push hl                                ; 08B4
        push de                                ; 08B5
        push bc                                ; 08B6
        xor a                                  ; 08B7
        call L08C5                             ; 08B8
        pop bc                                 ; 08BB
        pop de                                 ; 08BC
        pop hl                                 ; 08BD
        inc h                                  ; 08BE
        inc d                                  ; 08BF
        djnz L08B4                             ; 08C0

L08C2:
        ld a,c                                 ; 08C2
        and a                                  ; 08C3
        ret z                                  ; 08C4

L08C5:
        ex de,hl                               ; 08C5
        push af                                ; 08C6
        push hl                                ; 08C7
        push de                                ; 08C8
        call L08D8                             ; 08C9
        ld bc,00800h                           ; 08CC
        pop hl                                 ; 08CF
        add hl,bc                              ; 08D0
        ex de,hl                               ; 08D1
        pop hl                                 ; 08D2
        add hl,bc                              ; 08D3
        call L08FE                             ; 08D4
        pop af                                 ; 08D7

L08D8:
        push af                                ; 08D8
        call L0953                             ; 08D9
        ld a,018h                              ; 08DC
        call wait_select_vdc                   ; 08DE
        in a,(c)                               ; 08E1
        or 080h                                ; 08E3
        out (c),a                              ; 08E5
        ld a,020h                              ; 08E7
        call wait_select_vdc                   ; 08E9
        out (c),d                              ; 08EC
        ld a,021h                              ; 08EE
        call wait_select_vdc                   ; 08F0
        out (c),e                              ; 08F3
        ld a,01eh                              ; 08F5
        call wait_select_vdc                   ; 08F7
        pop af                                 ; 08FA
        out (c),a                              ; 08FB
        ret                                    ; 08FD

L08FE:
        ld a,h                                 ; 08FE
        cp 020h                                ; 08FF
        ret c                                  ; 0901
        pop af                                 ; 0902
        pop af                                 ; 0903
        ret                                    ; 0904

L0905:
        ld d,020h                              ; 0905

L0907:
        ld a,(02415h)                          ; 0907

L090A:
        push hl                                ; 090A
        push de                                ; 090B
        ld de,00800h                           ; 090C
        add hl,de                              ; 090F
        ld d,a                                 ; 0910
        call L0916                             ; 0911
        pop de                                 ; 0914
        pop hl                                 ; 0915

L0916:
        call L0953                             ; 0916
        out (c),d                              ; 0919
        ret                                    ; 091B

read_char_attr_80:
        call cursor_position_80                ; 091C
        ld hl,(02411h)                         ; 091F
        call L0933                             ; 0922
        ld c,a                                 ; 0925
        ret                                    ; 0926

write_char_attr_80:
        push bc                                ; 0927
        call cursor_position_80                ; 0928
        ld hl,(02411h)                         ; 092B
        pop bc                                 ; 092E
        ld d,b                                 ; 092F
        ld a,c                                 ; 0930
        jr L090A                               ; 0931

L0933:
        push hl                                ; 0933
        ld de,00800h                           ; 0934
        add hl,de                              ; 0937
        call L093D                             ; 0938
        ld a,b                                 ; 093B
        pop hl                                 ; 093C

L093D:
        push af                                ; 093D
        call L0953                             ; 093E
        pop af                                 ; 0941
        in b,(c)                               ; 0942
        ret                                    ; 0944

wait_select_vdc:
        push af                                ; 0945  Poll VDC READY at $D600 before selecting register A.
        ld bc,0d600h                           ; 0946

L0949:
        in a,(c)                               ; 0949
        rla                                    ; 094B
        jr nc,L0949                            ; 094C
        pop af                                 ; 094E
        out (c),a                              ; 094F
        inc c                                  ; 0951
        ret                                    ; 0952

L0953:
        ld a,012h                              ; 0953
        call wait_select_vdc                   ; 0955
        out (c),h                              ; 0958
        ld a,013h                              ; 095A
        call wait_select_vdc                   ; 095C
        out (c),l                              ; 095F
        ld a,01fh                              ; 0961
        call wait_select_vdc                   ; 0963
        dec c                                  ; 0966

L0967:
        in a,(c)                               ; 0967
        rla                                    ; 0969
        jr nc,L0967                            ; 096A
        inc c                                  ; 096C
        ret                                    ; 096D

write_char_40:
        ld b,d                                 ; 096E
        call ascii_to_pet                      ; 096F
        ld hl,(02409h)                         ; 0972
        ld b,a                                 ; 0975
        ld a,(02410h)                          ; 0976
        or b                                   ; 0979
        ld (hl),a                              ; 097A
        inc hl                                 ; 097B
        ld (02409h),hl                         ; 097C
        ld de,007ffh                           ; 097F
        add hl,de                              ; 0982
        ld a,(0240dh)                          ; 0983
        ld (hl),a                              ; 0986
        ld a,(0240bh)                          ; 0987
        cp 04fh                                ; 098A
        jr z,L09ED                             ; 098C
        inc a                                  ; 098E
        ld (0240bh),a                          ; 098F
        jp set_cursor_40                       ; 0992

read_char_attr_40:
        call L09C1                             ; 0995
        ld hl,(02409h)                         ; 0998
        ld b,(hl)                              ; 099B
        ld de,00800h                           ; 099C
        add hl,de                              ; 099F
        ld c,(hl)                              ; 09A0
        ret                                    ; 09A1

write_char_attr_40:
        push bc                                ; 09A2
        call L09C1                             ; 09A3
        pop bc                                 ; 09A6
        ld hl,(02409h)                         ; 09A7
        ld a,b                                 ; 09AA
        and 07fh                               ; 09AB
        bit 6,c                                ; 09AD
        jr z,L09B3                             ; 09AF
        add a,080h                             ; 09B1

L09B3:
        ld (hl),a                              ; 09B3
        ld de,00800h                           ; 09B4
        add hl,de                              ; 09B7
        ld (hl),c                              ; 09B8
        jp set_cursor_40                       ; 09B9

cursor_position_40:
        ld hl,02404h                           ; 09BC
        set 6,(hl)                             ; 09BF

L09C1:
        ld a,d                                 ; 09C1
        cp 019h                                ; 09C2
        ret nc                                 ; 09C4
        ld a,e                                 ; 09C5
        cp 050h                                ; 09C6
        ret nc                                 ; 09C8
        ex de,hl                               ; 09C9
        ld (0240bh),hl                         ; 09CA

L09CD:
        ld hl,(0240bh)                         ; 09CD
        call L0CCE                             ; 09D0
        ld de,01400h                           ; 09D3
        add hl,de                              ; 09D6
        ld (02409h),hl                         ; 09D7
        jp set_cursor_40                       ; 09DA

cursor_up_40:
        ld a,(0240ch)                          ; 09DD
        or a                                   ; 09E0
        ret z                                  ; 09E1
        dec a                                  ; 09E2

L09E3:
        ld (0240ch),a                          ; 09E3

L09E6:
        ld hl,02404h                           ; 09E6
        set 6,(hl)                             ; 09E9
        jr L09CD                               ; 09EB

L09ED:
        xor a                                  ; 09ED
        ld (0240bh),a                          ; 09EE

cursor_down_40:
        ld a,(0240ch)                          ; 09F1
        cp 017h                                ; 09F4
        jr z,L0A02                             ; 09F6
        jr nc,L09FD                            ; 09F8
        inc a                                  ; 09FA
        jr L09E3                               ; 09FB

L09FD:
        ld a,017h                              ; 09FD
        ld (0240ch),a                          ; 09FF

L0A02:
        ld hl,01450h                           ; 0A02
        ld de,01400h                           ; 0A05
        ld bc,00730h                           ; 0A08
        ldir                                   ; 0A0B
        ex de,hl                               ; 0A0D
        ld de,01b31h                           ; 0A0E
        ld bc,0004fh                           ; 0A11
        call L0B24                             ; 0A14
        ld hl,01c50h                           ; 0A17
        ld de,01c00h                           ; 0A1A
        ld bc,00730h                           ; 0A1D
        ldir                                   ; 0A20
        ex de,hl                               ; 0A22
        ld de,02331h                           ; 0A23
        ld bc,0004fh                           ; 0A26
        ld a,(0240dh)                          ; 0A29
        ld (hl),a                              ; 0A2C
        ldir                                   ; 0A2D
        jr L09E6                               ; 0A2F

cursor_left_40:
        ld a,(0240bh)                          ; 0A31
        or a                                   ; 0A34
        ret z                                  ; 0A35
        dec a                                  ; 0A36

L0A37:
        ld (0240bh),a                          ; 0A37
        jr L09CD                               ; 0A3A

cursor_right_40:
        ld a,(0240bh)                          ; 0A3C
        inc a                                  ; 0A3F
        cp 050h                                ; 0A40
        jr nz,L0A37                            ; 0A42
        ret                                    ; 0A44

carriage_return_40:
        xor a                                  ; 0A45
        jr L0A37                               ; 0A46

clear_to_eol_40:
        ld hl,00bcfh                           ; 0A48
        push hl                                ; 0A4B
        call cursor_address_40                 ; 0A4C
        ld de,01400h                           ; 0A4F
        add hl,de                              ; 0A52
        call L0AB3                             ; 0A53
        ld a,c                                 ; 0A56
        and a                                  ; 0A57
        ret z                                  ; 0A58
        push bc                                ; 0A59
        push hl                                ; 0A5A
        ld d,h                                 ; 0A5B
        ld e,l                                 ; 0A5C
        inc de                                 ; 0A5D
        ldir                                   ; 0A5E
        jr L0A7E                               ; 0A60

clear_to_eos_40:
        ld hl,00c0ch                           ; 0A62
        push hl                                ; 0A65
        ld de,01b7fh                           ; 0A66
        ld hl,(02409h)                         ; 0A69
        ex de,hl                               ; 0A6C
        xor a                                  ; 0A6D
        sbc hl,de                              ; 0A6E
        ret m                                  ; 0A70
        ex de,hl                               ; 0A71
        jr z,L0AB3                             ; 0A72
        ld b,d                                 ; 0A74
        ld c,e                                 ; 0A75
        ld d,h                                 ; 0A76
        ld e,l                                 ; 0A77
        inc de                                 ; 0A78
        push bc                                ; 0A79
        push hl                                ; 0A7A
        call L0B24                             ; 0A7B

L0A7E:
        ld bc,00800h                           ; 0A7E
        pop hl                                 ; 0A81
        add hl,bc                              ; 0A82
        pop bc                                 ; 0A83
        ld d,h                                 ; 0A84
        ld e,l                                 ; 0A85
        inc de                                 ; 0A86
        ld a,(0240dh)                          ; 0A87
        ld (hl),a                              ; 0A8A
        ldir                                   ; 0A8B
        ret                                    ; 0A8D

insert_char_40:
        ld hl,00bcfh                           ; 0A8E
        push hl                                ; 0A91
        call cursor_address_40                 ; 0A92
        ld hl,0144fh                           ; 0A95
        add hl,de                              ; 0A98
        dec a                                  ; 0A99
        jr z,L0AB3                             ; 0A9A
        ld d,h                                 ; 0A9C
        ld e,l                                 ; 0A9D
        dec hl                                 ; 0A9E
        push bc                                ; 0A9F
        push de                                ; 0AA0
        lddr                                   ; 0AA1
        ex de,hl                               ; 0AA3
        call L0AB3                             ; 0AA4
        pop hl                                 ; 0AA7
        ld bc,00800h                           ; 0AA8
        add hl,bc                              ; 0AAB
        pop bc                                 ; 0AAC
        ld d,h                                 ; 0AAD
        ld e,l                                 ; 0AAE
        dec hl                                 ; 0AAF
        lddr                                   ; 0AB0
        ret                                    ; 0AB2

L0AB3:
        ld a,(02410h)                          ; 0AB3
        add a,020h                             ; 0AB6
        ld (hl),a                              ; 0AB8
        ret                                    ; 0AB9

delete_char_40:
        ld hl,00bcfh                           ; 0ABA
        push hl                                ; 0ABD
        call cursor_address_40                 ; 0ABE
        ld de,01400h                           ; 0AC1
        add hl,de                              ; 0AC4
        dec a                                  ; 0AC5
        jr z,L0AB3                             ; 0AC6
        ld d,h                                 ; 0AC8
        ld e,l                                 ; 0AC9
        push bc                                ; 0ACA
        push hl                                ; 0ACB
        inc hl                                 ; 0ACC
        ldir                                   ; 0ACD
        ex de,hl                               ; 0ACF
        call L0AB3                             ; 0AD0
        pop hl                                 ; 0AD3
        ld bc,00801h                           ; 0AD4
        add hl,bc                              ; 0AD7
        pop bc                                 ; 0AD8
        ld d,h                                 ; 0AD9
        ld e,l                                 ; 0ADA
        inc hl                                 ; 0ADB
        ldir                                   ; 0ADC
        ret                                    ; 0ADE

insert_line_40:
        ld hl,00c0ch                           ; 0ADF
        push hl                                ; 0AE2
        ld a,(0240ch)                          ; 0AE3
        cp 017h                                ; 0AE6
        jr z,L0B1B                             ; 0AE8
        ret nc                                 ; 0AEA
        call cursor_address_40                 ; 0AEB
        ld hl,01400h                           ; 0AEE
        add hl,de                              ; 0AF1
        push hl                                ; 0AF2
        ld de,00050h                           ; 0AF3
        add hl,de                              ; 0AF6
        ex de,hl                               ; 0AF7
        ld hl,01b80h                           ; 0AF8
        xor a                                  ; 0AFB
        sbc hl,de                              ; 0AFC
        ld b,h                                 ; 0AFE
        ld c,l                                 ; 0AFF
        ld hl,01b2fh                           ; 0B00
        ld de,01b7fh                           ; 0B03
        push bc                                ; 0B06
        lddr                                   ; 0B07
        pop bc                                 ; 0B09
        ld hl,0232fh                           ; 0B0A
        ld de,0237fh                           ; 0B0D
        lddr                                   ; 0B10
        pop hl                                 ; 0B12
        ld d,h                                 ; 0B13
        ld e,l                                 ; 0B14
        inc de                                 ; 0B15
        ld bc,0004fh                           ; 0B16
        jr L0B24                               ; 0B19

L0B1B:
        ld hl,01b30h                           ; 0B1B
        ld de,01b31h                           ; 0B1E
        ld bc,0004fh                           ; 0B21

L0B24:
        ld a,(02410h)                          ; 0B24
        add a,020h                             ; 0B27
        ld (hl),a                              ; 0B29
        ldir                                   ; 0B2A
        ret                                    ; 0B2C

delete_line_40:
        ld hl,00c0ch                           ; 0B2D
        push hl                                ; 0B30
        ld a,(0240ch)                          ; 0B31
        cp 017h                                ; 0B34
        jr z,L0B1B                             ; 0B36
        ret nc                                 ; 0B38
        call cursor_address_40                 ; 0B39
        ld hl,01400h                           ; 0B3C
        add hl,de                              ; 0B3F
        push hl                                ; 0B40
        ld de,00050h                           ; 0B41
        add hl,de                              ; 0B44
        ex de,hl                               ; 0B45
        ld hl,01b80h                           ; 0B46
        xor a                                  ; 0B49
        sbc hl,de                              ; 0B4A
        ld b,h                                 ; 0B4C
        ld c,l                                 ; 0B4D
        ex de,hl                               ; 0B4E
        pop de                                 ; 0B4F
        push bc                                ; 0B50
        push hl                                ; 0B51
        push de                                ; 0B52
        ldir                                   ; 0B53
        ld bc,00800h                           ; 0B55
        pop hl                                 ; 0B58
        add hl,bc                              ; 0B59
        ex de,hl                               ; 0B5A
        pop hl                                 ; 0B5B
        add hl,bc                              ; 0B5C
        pop bc                                 ; 0B5D
        ldir                                   ; 0B5E
        jr L0B1B                               ; 0B60

set_attribute_40:
        ld a,b                                 ; 0B62
        and 070h                               ; 0B63
        ld b,a                                 ; 0B65
        ld a,c                                 ; 0B66
        and 070h                               ; 0B67
        ld c,a                                 ; 0B69
        ld a,(0240dh)                          ; 0B6A
        cpl                                    ; 0B6D
        or b                                   ; 0B6E
        cpl                                    ; 0B6F
        or c                                   ; 0B70
        ld (0240dh),a                          ; 0B71
        rla                                    ; 0B74
        and 080h                               ; 0B75
        ld (02410h),a                          ; 0B77
        ret                                    ; 0B7A

set_color_40:
        ld a,b                                 ; 0B7B
        sub 020h                               ; 0B7C
        cp 030h                                ; 0B7E
        jr c,L0B90                             ; 0B80
        ld c,030h                              ; 0B82
        call L0CE5                             ; 0B84
        ret c                                  ; 0B87
        ld a,(hl)                              ; 0B88
        rrca                                   ; 0B89
        rrca                                   ; 0B8A
        rrca                                   ; 0B8B
        rrca                                   ; 0B8C
        and 00fh                               ; 0B8D
        add a,b                                ; 0B8F

L0B90:
        cp 010h                                ; 0B90
        jr c,L0BBD                             ; 0B92
        cp 020h                                ; 0B94
        jr c,L0BA3                             ; 0B96
        and 00fh                               ; 0B98
        ld (0240fh),a                          ; 0B9A
        ld bc,0d020h                           ; 0B9D
        out (c),a                              ; 0BA0
        ret                                    ; 0BA2

L0BA3:
        and 00fh                               ; 0BA3
        ld (0240eh),a                          ; 0BA5
        ld bc,0d021h                           ; 0BA8
        out (c),a                              ; 0BAB
        ret                                    ; 0BAD

read_color_40:
        ld a,(0240eh)                          ; 0BAE
        ld b,a                                 ; 0BB1
        ld a,(0240fh)                          ; 0BB2
        ld c,a                                 ; 0BB5
        ld a,(0240dh)                          ; 0BB6
        ld d,a                                 ; 0BB9
        and 00fh                               ; 0BBA
        ret                                    ; 0BBC

L0BBD:
        ld b,a                                 ; 0BBD
        ld a,(0240dh)                          ; 0BBE
        and 0f0h                               ; 0BC1
        or b                                   ; 0BC3
        ld (0240dh),a                          ; 0BC4
        ld hl,(02409h)                         ; 0BC7
        ld de,00800h                           ; 0BCA
        add hl,de                              ; 0BCD
        ld (hl),a                              ; 0BCE

paint_line:
        ld a,(02404h)                          ; 0BCF
        ld b,a                                 ; 0BD2
        or a                                   ; 0BD3
        call m,track_40                        ; 0BD4
        ld a,(02402h)                          ; 0BD7
        cp b                                   ; 0BDA
        ld (02404h),a                          ; 0BDB
        jr nz,paint_screen                     ; 0BDE
        call cursor_address_40                 ; 0BE0
        ld hl,01400h                           ; 0BE3
        add hl,de                              ; 0BE6
        ex de,hl                               ; 0BE7
        ld hl,(02402h)                         ; 0BE8
        add hl,de                              ; 0BEB
        push hl                                ; 0BEC
        ld a,(0240ch)                          ; 0BED
        ld l,a                                 ; 0BF0
        call L0C70                             ; 0BF1
        ex de,hl                               ; 0BF4
        pop hl                                 ; 0BF5
        push hl                                ; 0BF6
        push de                                ; 0BF7
        ld a,001h                              ; 0BF8
        call L0C27                             ; 0BFA
        pop hl                                 ; 0BFD
        ld bc,0e400h                           ; 0BFE
        add hl,bc                              ; 0C01
        ex de,hl                               ; 0C02
        pop hl                                 ; 0C03
        ld bc,00800h                           ; 0C04
        add hl,bc                              ; 0C07
        ld a,001h                              ; 0C08
        jr L0C27                               ; 0C0A

paint_screen:
        ld hl,(02402h)                         ; 0C0C
        ld a,(02408h)                          ; 0C0F
        push hl                                ; 0C12
        push af                                ; 0C13
        ld de,01400h                           ; 0C14
        add hl,de                              ; 0C17
        ld de,02c00h                           ; 0C18
        call L0C27                             ; 0C1B
        pop af                                 ; 0C1E
        pop hl                                 ; 0C1F
        ld de,01c00h                           ; 0C20
        add hl,de                              ; 0C23
        ld de,01000h                           ; 0C24

L0C27:
        ld (0ff03h),a                          ; 0C27

L0C2A:
        ld bc,00028h                           ; 0C2A
        ldir                                   ; 0C2D
        push de                                ; 0C2F
        ld de,00028h                           ; 0C30
        add hl,de                              ; 0C33
        pop de                                 ; 0C34
        dec a                                  ; 0C35
        jr nz,L0C2A                            ; 0C36
        ld (0ff01h),a                          ; 0C38
        ret                                    ; 0C3B

track_40:
        ld a,(0240bh)                          ; 0C3C
        sub 020h                               ; 0C3F
        jr nc,L0C44                            ; 0C41
        xor a                                  ; 0C43

L0C44:
        and 0f8h                               ; 0C44
        ld (02402h),a                          ; 0C46
        ret                                    ; 0C49

set_cursor_40:
        call L0C69                             ; 0C4A
        call paint_line                        ; 0C4D
        ld a,(02402h)                          ; 0C50
        ld b,a                                 ; 0C53
        ld hl,(0240bh)                         ; 0C54
        ld a,l                                 ; 0C57
        sub b                                  ; 0C58
        jr c,L0C69                             ; 0C59
        cp 028h                                ; 0C5B
        jr nc,L0C69                            ; 0C5D
        ld c,a                                 ; 0C5F
        ld b,000h                              ; 0C60
        ld l,h                                 ; 0C62
        call L0C70                             ; 0C63
        add hl,bc                              ; 0C66
        jr L0C6C                               ; 0C67

L0C69:
        ld hl,00000h                           ; 0C69

L0C6C:
        ld (02406h),hl                         ; 0C6C
        ret                                    ; 0C6F

L0C70:
        ld h,000h                              ; 0C70
        add hl,hl                              ; 0C72
        add hl,hl                              ; 0C73
        add hl,hl                              ; 0C74
        ld d,h                                 ; 0C75
        ld e,l                                 ; 0C76
        add hl,hl                              ; 0C77
        add hl,hl                              ; 0C78
        add hl,de                              ; 0C79
        ld de,02c00h                           ; 0C7A
        add hl,de                              ; 0C7D
        ret                                    ; 0C7E

ascii_to_pet:
        ld a,b                                 ; 0C7F
        cp 040h                                ; 0C80
        jr z,L0CC0                             ; 0C82
        ret c                                  ; 0C84
        cp 05bh                                ; 0C85
        ret c                                  ; 0C87
        sub 040h                               ; 0C88
        cp 020h                                ; 0C8A
        jr z,L0CA7                             ; 0C8C
        jr c,L0CB3                             ; 0C8E
        sub 020h                               ; 0C90
        cp 01bh                                ; 0C92
        ret c                                  ; 0C94
        cp 01bh                                ; 0C95
        jr z,L0CAA                             ; 0C97
        cp 01ch                                ; 0C99
        jr z,L0CAD                             ; 0C9B
        cp 01dh                                ; 0C9D
        jr z,L0CB0                             ; 0C9F
        cp 01eh                                ; 0CA1
        ret nz                                 ; 0CA3
        ld a,040h                              ; 0CA4
        ret                                    ; 0CA6

L0CA7:
        ld a,07eh                              ; 0CA7
        ret                                    ; 0CA9

L0CAA:
        ld a,073h                              ; 0CAA
        ret                                    ; 0CAC

L0CAD:
        ld a,05dh                              ; 0CAD
        ret                                    ; 0CAF

L0CB0:
        ld a,06bh                              ; 0CB0
        ret                                    ; 0CB2

L0CB3:
        cp 01ch                                ; 0CB3
        jr z,L0CBD                             ; 0CB5
        cp 01fh                                ; 0CB7
        ret nz                                 ; 0CB9
        ld a,064h                              ; 0CBA
        ret                                    ; 0CBC

L0CBD:
        ld a,07fh                              ; 0CBD
        ret                                    ; 0CBF

L0CC0:
        xor a                                  ; 0CC0
        ret                                    ; 0CC1

cursor_address_40:
        ld hl,(0240bh)                         ; 0CC2
        jr L0CCA                               ; 0CC5

cursor_address_80:
        ld hl,(02413h)                         ; 0CC7

L0CCA:
        ld a,04fh                              ; 0CCA
        sub l                                  ; 0CCC
        ld c,a                                 ; 0CCD

L0CCE:
        ld b,l                                 ; 0CCE
        ld l,h                                 ; 0CCF
        ld h,000h                              ; 0CD0
        add hl,hl                              ; 0CD2
        add hl,hl                              ; 0CD3
        add hl,hl                              ; 0CD4
        add hl,hl                              ; 0CD5
        ld d,h                                 ; 0CD6
        ld e,l                                 ; 0CD7
        add hl,hl                              ; 0CD8
        add hl,hl                              ; 0CD9
        add hl,de                              ; 0CDA
        ex de,hl                               ; 0CDB
        ld l,b                                 ; 0CDC
        ld h,000h                              ; 0CDD
        add hl,de                              ; 0CDF
        ld b,000h                              ; 0CE0
        inc a                                  ; 0CE2
        ret                                    ; 0CE3

lookup_color:
        ld a,b                                 ; 0CE4

L0CE5:
        ld hl,(0fd0dh)                         ; 0CE5

L0CE8:
        sub 030h                               ; 0CE8
        ret c                                  ; 0CEA
        cp c                                   ; 0CEB
        ccf                                    ; 0CEC
        ret c                                  ; 0CED
        ld b,a                                 ; 0CEE
        and 00fh                               ; 0CEF
        ld e,a                                 ; 0CF1
        ld d,000h                              ; 0CF2
        add hl,de                              ; 0CF4
        ld a,b                                 ; 0CF5
        and 030h                               ; 0CF6
        ld b,a                                 ; 0CF8
        ret                                    ; 0CF9

bell:
        ld bc,0d418h                           ; 0CFA  Program SID voice 1 from the BIOS sound parameters.
        ld hl,(0fd10h)                         ; 0CFD
        out (c),h                              ; 0D00
        ld c,005h                              ; 0D02
        out (c),l                              ; 0D04
        ld hl,(0fd12h)                         ; 0D06
        inc c                                  ; 0D09
        out (c),h                              ; 0D0A
        ld c,001h                              ; 0D0C
        out (c),l                              ; 0D0E
        ld hl,(0fd14h)                         ; 0D10
        ld c,004h                              ; 0D13
        out (c),h                              ; 0D15
        out (c),l                              ; 0D17
        ret                                    ; 0D19

native_reset_8502:
        db $a9,$00                             ; 0D1A  8502 $1100  lda #$00  Map native ROM, then fetch the 8502 RESET vector again.
        db $8d,$00,$ff                         ; 0D1C  8502 $1102  sta $FF00
        db $6c,$fc,$ff                         ; 0D1F  8502 $1105  jmp ($FFFC)

disk_helper_8502:
        db $a9,$00                             ; 0D22  8502 $3000  lda #$00  RAM $3000. Zero the result, perform the request, then return to Z80.
        db $8d,$06,$fd                         ; 0D24  8502 $3002  sta $FD06
        db $20,$11,$30                         ; 0D27  8502 $3005  jsr $3011
        db $78                                 ; 0D2A  8502 $3008  sei
        db $a9,$3e                             ; 0D2B  8502 $3009  lda #$3E
        db $8d,$00,$ff                         ; 0D2D  8502 $300B  sta $FF00
        db $4c,$d0,$ff                         ; 0D30  8502 $300E  jmp $FFD0
        db $d8                                 ; 0D33  8502 $3011  cld  Select initialization or sector read from the Z80 request byte.
        db $ad,$01,$fd                         ; 0D34  8502 $3012  lda $FD01
        db $d0,$21                             ; 0D37  8502 $3015  bne $3038
        db $a2,$00                             ; 0D39  8502 $3017  ldx #$00
        db $8e,$00,$ff                         ; 0D3B  8502 $3019  stx $FF00
        db $8e,$1a,$d0                         ; 0D3E  8502 $301C  stx $D01A
        db $a2,$63                             ; 0D41  8502 $301F  ldx #$63
        db $a0,$31                             ; 0D43  8502 $3021  ldy #$31
        db $8e,$14,$03                         ; 0D45  8502 $3023  stx $0314
        db $8c,$15,$03                         ; 0D48  8502 $3026  sty $0315
        db $8e,$16,$03                         ; 0D4B  8502 $3029  stx $0316
        db $8c,$17,$03                         ; 0D4E  8502 $302C  sty $0317
        db $8e,$18,$03                         ; 0D51  8502 $302F  stx $0318
        db $8c,$19,$03                         ; 0D54  8502 $3032  sty $0319
        db $4c,$d7,$30                         ; 0D57  8502 $3035  jmp $30D7
        db $ad,$18,$fd                         ; 0D5A  8502 $3038  lda $FD18  Copy the Z80 buffer address to the 8502 zero-page indirect pointer.
        db $85,$20                             ; 0D5D  8502 $303B  sta $20
        db $ad,$19,$fd                         ; 0D5F  8502 $303D  lda $FD19
        db $85,$21                             ; 0D62  8502 $3040  sta $21
        db $ad,$03,$fd                         ; 0D64  8502 $3042  lda $FD03
        db $8d,$bf,$31                         ; 0D67  8502 $3045  sta $31BF
        db $20,$78,$31                         ; 0D6A  8502 $3048  jsr $3178
        db $8e,$b1,$31                         ; 0D6D  8502 $304B  stx $31B1
        db $8d,$b0,$31                         ; 0D70  8502 $304E  sta $31B0
        db $ad,$04,$fd                         ; 0D73  8502 $3051  lda $FD04
        db $8d,$be,$31                         ; 0D76  8502 $3054  sta $31BE
        db $20,$78,$31                         ; 0D79  8502 $3057  jsr $3178
        db $8e,$ae,$31                         ; 0D7C  8502 $305A  stx $31AE
        db $8d,$ad,$31                         ; 0D7F  8502 $305D  sta $31AD
        db $ad,$08,$fd                         ; 0D82  8502 $3060  lda $FD08
        db $d0,$2b                             ; 0D85  8502 $3063  bne $3090
        db $8d,$00,$ff                         ; 0D87  8502 $3065  sta $FF00
        db $a2,$0b                             ; 0D8A  8502 $3068  ldx #$0B
        db $20,$c6,$ff                         ; 0D8C  8502 $306A  jsr $FFC6
        db $b0,$16                             ; 0D8F  8502 $306D  bcs $3085
        db $20,$cc,$ff                         ; 0D91  8502 $306F  jsr $FFCC
        db $20,$31,$31                         ; 0D94  8502 $3072  jsr $3131
        db $20,$99,$31                         ; 0D97  8502 $3075  jsr $3199
        db $a0,$00                             ; 0D9A  8502 $3078  ldy #$00
        db $20,$cf,$ff                         ; 0D9C  8502 $307A  jsr $FFCF  Receive one byte from CHRIN and store it in the sector buffer.
        db $91,$20                             ; 0D9F  8502 $307D  sta ($20),y
        db $c8                                 ; 0DA1  8502 $307F  iny
        db $d0,$f8                             ; 0DA2  8502 $3080  bne $307A
        db $4c,$cc,$ff                         ; 0DA4  8502 $3082  jmp $FFCC
        db $a9,$ff                             ; 0DA7  8502 $3085  lda #$FF
        db $2c                                 ; 0DA9  8502 $3087  BIT absolute consumes the alternate LDA #$0D below.
        db $a9,$0d                             ; 0DAA  8502 $3088  lda #$0D
        db $8d,$06,$fd                         ; 0DAC  8502 $308A  sta $FD06
        db $4c,$08,$30                         ; 0DAF  8502 $308D  jmp $3008
        db $a9,$00                             ; 0DB2  8502 $3090  lda #$00
        db $8d,$00,$ff                         ; 0DB4  8502 $3092  sta $FF00
        db $a2,$0f                             ; 0DB7  8502 $3095  ldx #$0F
        db $20,$c9,$ff                         ; 0DB9  8502 $3097  jsr $FFC9
        db $b0,$ec                             ; 0DBC  8502 $309A  bcs $3088
        db $a0,$06                             ; 0DBE  8502 $309C  ldy #$06
        db $b9,$bc,$31                         ; 0DC0  8502 $309E  lda $31BC,y
        db $20,$d2,$ff                         ; 0DC3  8502 $30A1  jsr $FFD2
        db $88                                 ; 0DC6  8502 $30A4  dey
        db $d0,$f7                             ; 0DC7  8502 $30A5  bne $309E
        db $20,$cc,$ff                         ; 0DC9  8502 $30A7  jsr $FFCC
        db $2c,$0d,$dc                         ; 0DCC  8502 $30AA  bit $DC0D
        db $ae,$bd,$31                         ; 0DCF  8502 $30AD  ldx $31BD
        db $20,$4f,$31                         ; 0DD2  8502 $30B0  jsr $314F
        db $29,$0e                             ; 0DD5  8502 $30B3  and #$0E
        db $d0,$d1                             ; 0DD7  8502 $30B5  bne $3088
        db $a0,$00                             ; 0DD9  8502 $30B7  ldy #$00
        db $20,$4f,$31                         ; 0DDB  8502 $30B9  jsr $314F
        db $91,$20                             ; 0DDE  8502 $30BC  sta ($20),y
        db $c8                                 ; 0DE0  8502 $30BE  iny
        db $d0,$f8                             ; 0DE1  8502 $30BF  bne $30B9
        db $e6,$21                             ; 0DE3  8502 $30C1  inc $21
        db $ca                                 ; 0DE5  8502 $30C3  dex
        db $d0,$ea                             ; 0DE6  8502 $30C4  bne $30B0
        db $ad,$00,$dd                         ; 0DE8  8502 $30C6  lda $DD00
        db $29,$ef                             ; 0DEB  8502 $30C9  and #$EF
        db $8d,$00,$dd                         ; 0DED  8502 $30CB  sta $DD00
        db $60                                 ; 0DF0  8502 $30CE  rts
        db $a9,$0f                             ; 0DF1  8502 $30CF  lda #$0F
        db $8d,$06,$fd                         ; 0DF3  8502 $30D1  sta $FD06
        db $4c,$08,$30                         ; 0DF6  8502 $30D4  jmp $3008
        db $a9,$0f                             ; 0DF9  8502 $30D7  lda #$0F
        db $18                                 ; 0DFB  8502 $30D9  clc
        db $20,$c3,$ff                         ; 0DFC  8502 $30DA  jsr $FFC3
        db $a9,$0f                             ; 0DFF  8502 $30DD  lda #$0F
        db $8d,$08,$fd                         ; 0E01  8502 $30DF  sta $FD08
iec_command_device:
        db $a2,$08                             ; 0E04  8502 $30E2  ldx #$08  IEC command channel device at $30E3. Our boot sector patches the RAM copy.
        db $a8                                 ; 0E06  8502 $30E4  tay
        db $20,$ba,$ff                         ; 0E07  8502 $30E5  jsr $FFBA
        db $a9,$00                             ; 0E0A  8502 $30E8  lda #$00
        db $8d,$1c,$0a                         ; 0E0C  8502 $30EA  sta $0A1C
        db $aa                                 ; 0E0F  8502 $30ED  tax
        db $20,$68,$ff                         ; 0E10  8502 $30EE  jsr $FF68
        db $a9,$04                             ; 0E13  8502 $30F1  lda #$04
        db $a2,$b8                             ; 0E15  8502 $30F3  ldx #$B8
        db $a0,$31                             ; 0E17  8502 $30F5  ldy #$31
        db $20,$bd,$ff                         ; 0E19  8502 $30F7  jsr $FFBD
        db $20,$c0,$ff                         ; 0E1C  8502 $30FA  jsr $FFC0
        db $b0,$d0                             ; 0E1F  8502 $30FD  bcs $30CF
        db $20,$b7,$ff                         ; 0E21  8502 $30FF  jsr $FFB7
        db $2a                                 ; 0E24  8502 $3102  rol a
        db $b0,$ca                             ; 0E25  8502 $3103  bcs $30CF
        db $2c,$1c,$0a                         ; 0E27  8502 $3105  bit $0A1C
        db $70,$26                             ; 0E2A  8502 $3108  bvs $3130
        db $a9,$0b                             ; 0E2C  8502 $310A  lda #$0B
        db $18                                 ; 0E2E  8502 $310C  clc
        db $20,$c3,$ff                         ; 0E2F  8502 $310D  jsr $FFC3
        db $a9,$0b                             ; 0E32  8502 $3110  lda #$0B
iec_data_device:
        db $a2,$08                             ; 0E34  8502 $3112  ldx #$08  IEC data channel device at $3113. Our boot sector patches the RAM copy.
        db $a0,$08                             ; 0E36  8502 $3114  ldy #$08
        db $20,$ba,$ff                         ; 0E38  8502 $3116  jsr $FFBA
        db $a9,$00                             ; 0E3B  8502 $3119  lda #$00
        db $8d,$08,$fd                         ; 0E3D  8502 $311B  sta $FD08
        db $aa                                 ; 0E40  8502 $311E  tax
        db $20,$68,$ff                         ; 0E41  8502 $311F  jsr $FF68
        db $a9,$01                             ; 0E44  8502 $3122  lda #$01
        db $a2,$bc                             ; 0E46  8502 $3124  ldx #$BC
        db $a0,$31                             ; 0E48  8502 $3126  ldy #$31
        db $20,$bd,$ff                         ; 0E4A  8502 $3128  jsr $FFBD
        db $20,$c0,$ff                         ; 0E4D  8502 $312B  jsr $FFC0
        db $b0,$9f                             ; 0E50  8502 $312E  bcs $30CF
        db $60                                 ; 0E52  8502 $3130  rts
        db $20,$a4,$31                         ; 0E53  8502 $3131  jsr $31A4
        db $a0,$0d                             ; 0E56  8502 $3134  ldy #$0D
        db $b9,$ab,$31                         ; 0E58  8502 $3136  lda $31AB,y
        db $20,$d2,$ff                         ; 0E5B  8502 $3139  jsr $FFD2
        db $88                                 ; 0E5E  8502 $313C  dey
        db $d0,$f7                             ; 0E5F  8502 $313D  bne $3136
        db $20,$cc,$ff                         ; 0E61  8502 $313F  jsr $FFCC
        db $20,$89,$31                         ; 0E64  8502 $3142  jsr $3189
        db $f0,$05                             ; 0E67  8502 $3145  beq $314C
        db $a9,$0d                             ; 0E69  8502 $3147  lda #$0D
        db $8d,$06,$fd                         ; 0E6B  8502 $3149  sta $FD06
        db $4c,$cc,$ff                         ; 0E6E  8502 $314C  jmp $FFCC
        db $78                                 ; 0E71  8502 $314F  sei  Acknowledge on CIA2 and wait for the CIA1 serial interrupt flag.
        db $ad,$00,$dd                         ; 0E72  8502 $3150  lda $DD00
        db $49,$10                             ; 0E75  8502 $3153  eor #$10
        db $8d,$00,$dd                         ; 0E77  8502 $3155  sta $DD00
        db $a9,$08                             ; 0E7A  8502 $3158  lda #$08
        db $2c,$0d,$dc                         ; 0E7C  8502 $315A  bit $DC0D
        db $f0,$fb                             ; 0E7F  8502 $315D  beq $315A
        db $ad,$0c,$dc                         ; 0E81  8502 $315F  lda $DC0C
        db $60                                 ; 0E84  8502 $3162  rts
        db $ad,$0d,$dc                         ; 0E85  8502 $3163  lda $DC0D  Interrupt exit for the bootstrap mapping.
        db $ad,$0d,$dd                         ; 0E88  8502 $3166  lda $DD0D
        db $a9,$0f                             ; 0E8B  8502 $3169  lda #$0F
        db $8d,$19,$d0                         ; 0E8D  8502 $316B  sta $D019
        db $68                                 ; 0E90  8502 $316E  pla
        db $8d,$00,$ff                         ; 0E91  8502 $316F  sta $FF00
        db $68                                 ; 0E94  8502 $3172  pla
        db $a8                                 ; 0E95  8502 $3173  tay
        db $68                                 ; 0E96  8502 $3174  pla
        db $aa                                 ; 0E97  8502 $3175  tax
        db $68                                 ; 0E98  8502 $3176  pla
        db $40                                 ; 0E99  8502 $3177  rti
        db $d8                                 ; 0E9A  8502 $3178  cld  Convert a track or sector number to two decimal command digits.
        db $a2,$30                             ; 0E9B  8502 $3179  ldx #$30
        db $38                                 ; 0E9D  8502 $317B  sec
        db $e9,$0a                             ; 0E9E  8502 $317C  sbc #$0A
        db $90,$03                             ; 0EA0  8502 $317E  bcc $3183
        db $e8                                 ; 0EA2  8502 $3180  inx
        db $b0,$f9                             ; 0EA3  8502 $3181  bcs $317C
        db $69,$3a                             ; 0EA5  8502 $3183  adc #$3A
        db $60                                 ; 0EA7  8502 $3185  rts
        db $20,$d7,$30                         ; 0EA8  8502 $3186  jsr $30D7
        db $a2,$0f                             ; 0EAB  8502 $3189  ldx #$0F
        db $20,$c6,$ff                         ; 0EAD  8502 $318B  jsr $FFC6
        db $b0,$f6                             ; 0EB0  8502 $318E  bcs $3186
        db $20,$cf,$ff                         ; 0EB2  8502 $3190  jsr $FFCF
        db $c9,$30                             ; 0EB5  8502 $3193  cmp #$30
        db $60                                 ; 0EB7  8502 $3195  rts
        db $20,$0a,$31                         ; 0EB8  8502 $3196  jsr $310A
        db $a2,$0b                             ; 0EBB  8502 $3199  ldx #$0B
        db $20,$c6,$ff                         ; 0EBD  8502 $319B  jsr $FFC6
        db $b0,$f6                             ; 0EC0  8502 $319E  bcs $3196
        db $60                                 ; 0EC2  8502 $31A0  rts
        db $20,$d7,$30                         ; 0EC3  8502 $31A1  jsr $30D7
        db $a2,$0f                             ; 0EC6  8502 $31A4  ldx #$0F
        db $20,$c9,$ff                         ; 0EC8  8502 $31A6  jsr $FFC9
        db $b0,$f6                             ; 0ECB  8502 $31A9  bcs $31A1
        db $60                                 ; 0ECD  8502 $31AB  rts

disk_commands:
        db $0d,$73,$73,$20,$74,$74,$20,$30,$20,$38,$3a,$31 ; 0ECE
        db $55,$30,$4c,$00                     ; 0EDA
        db $23,$01,$00,$00,$00,$30,$55         ; 0EDE

switch_from_8502:
        db $78                                 ; 0EE5  8502 $FFD0  sei
        db $a9,$3e                             ; 0EE6  8502 $FFD1  lda #$3E
        db $8d,$00,$ff                         ; 0EE8  8502 $FFD3  sta $FF00
switch_8502_fast:
        db $a9,$b0                             ; 0EEB  8502 $FFD6  lda #$B0
        db $8d,$05,$d5                         ; 0EED  8502 $FFD8  sta $D505
        db $ea                                 ; 0EF0  8502 $FFDB  nop  RAM $FFDB. 8502 resumes after relinquishing the bus.
switch_8502_resume_jump:
        db $4c,$00,$30                         ; 0EF1  8502 $FFDC  jmp $3000
        db $ea                                 ; 0EF4  8502 $FFDF  nop

switch_from_z80:
        di                                     ; 0EF5
        ld a,03eh                              ; 0EF6
        ld (0ff00h),a                          ; 0EF8
switch_z80_fast:
        ld bc,0d505h                           ; 0EFB
        ld a,0b1h                              ; 0EFE
        out (c),a                              ; 0F00
        nop                                    ; 0F02
switch_z80_resume:
        rst 8                                  ; 0F03  RAM $FFEE. Initial RST $08 starts CP/M; subsequent calls return here.

switch_end:

; The Commodore 1581 loader copies this exact span from ROM. Disk code
; also calls the +6 entries and patches the two resume instructions in RAM.
        if (switch_from_8502 != $0ee5) || (switch_end != $0f04) || (switch_ram != $ffd0)
        .error CPU switch template moved or changed length
        endif
        if (switch_8502_fast != $0eeb) || (switch_8502_resume_jump != $0ef1)
        .error 8502 switch entry or resume jump moved
        endif
        if (switch_from_z80 != $0ef5) || (switch_z80_fast != $0efb) || (switch_z80_resume != $0f03)
        .error Z80 switch entry or resume instruction moved
        endif

unassigned_gap:
        db $9e,$ff,$bd,$58,$6f,$ce             ; 0F04  CXROMK.ASM advances ORG here. MAC omits these six bytes from its HEX file.

color_conversion:
        db $00,$0f,$08,$07,$0b,$04,$02,$0d,$0a,$0c,$09,$06,$01,$05,$03,$0e ; 0F0A

glyph_rows:
        db $00,$60,$30,$18,$0c,$06,$03,$00     ; 0F1A
        db $18,$3c,$66,$00,$00,$00,$00,$00     ; 0F22
        db $00,$00,$00,$00,$00,$00,$7f,$00     ; 0F2A
        db $60,$30,$18,$00,$00,$00,$00,$00     ; 0F32
        db $1c,$30,$30,$60,$30,$30,$1c,$00     ; 0F3A
        db $18,$18,$18,$18,$18,$18,$18,$00     ; 0F42
        db $38,$0c,$0c,$06,$0c,$0c,$38,$00     ; 0F4A
        db $00,$1b,$2a,$66,$00,$00,$00,$00     ; 0F52
        db $00,$00,$00,$00,$00,$41,$7f,$00     ; 0F5A

encoded_credits:
        db $00,$f2,$5b,$39,$01,$4e,$65,$37     ; 0F62  Rolling XOR, initial accumulator $FF. See the decoded credits in the guide.
        db $06,$03,$1e,$07,$0b,$68,$4b,$34     ; 0F6A
        db $17,$01,$44,$62,$2d,$18,$12,$0b     ; 0F72
        db $63,$59,$31,$17,$00,$0b,$59,$72     ; 0F7A
        db $2b,$18,$0f,$63,$00,$4f,$2b,$05     ; 0F82
        db $4c,$68,$2d,$17,$16,$69,$49,$25     ; 0F8A
        db $17,$13,$45,$68,$29,$18,$17,$07     ; 0F92
        db $0c,$68,$4b,$34,$13,$0f,$05,$4b     ; 0F9A
        db $70,$31,$0d,$0d,$08,$08,$6c,$0d     ; 0FA2

mmu_defaults:
        db $3f,$3f,$7f,$3e,$7e,$b0,$0b,$00,$00,$01,$00 ; 0FAA  Eleven register values for $D500 through $D50A.

skew_21:
        db $00,$05,$0a,$0f,$14,$04,$09,$0e,$13,$03,$08,$0d,$12,$02,$07,$0c,$11,$01,$06,$0b,$10 ; 0FB5  Four sector permutations, one per track zone.

skew_19:
        db $00,$05,$0a,$0f,$01,$06,$0b,$10,$02,$07,$0c,$11,$03,$08,$0d,$12,$04,$09,$0e ; 0FCA

skew_18:
        db $00,$05,$0a,$0f,$02,$07,$0c,$11,$04,$09,$0e,$01,$06,$0b,$10,$03,$08,$0d ; 0FDD

skew_17:
        db $00,$05,$0a,$0f,$03,$08,$0d,$01,$06,$0b,$10,$04,$09,$0e,$02,$07,$0c ; 0FEF

; Addresses embedded in the disk BIOS, boot sectors and the Z80 RST encoding.
        if (reset != 0) || (cpm_cold_start != 8) || (jump_display_inline != $10) || (jump_fixed_inline != $18)
        .error Reset or inline RST vector moved
        endif
        if (call_display != $20) || (dispatch != $28) || (rom_date != $30) || (interrupt_vector != $38)
        .error ROM dispatch, date or interrupt vector moved
        endif
        if (compare_hl_de != $fa) || (services != $100) || (write_vdc_memory != $180)
        .error Compare entry or ROM service table bounds moved
        endif
        if (read_vdc_memory != $183) || (set_vdc_address != $186) || (select_vdc_register != $189) || (init_charset != $5bd)
        .error Fixed VDC entry moved
        endif
        if (install_loader_switch != $1a6) || (disk_helper_8502 != $d22) || (switch_from_8502-disk_helper_8502 != $1c3)
        .error Disk bootstrap resume address or 8502 driver span changed
        endif
        if (color_conversion != $f0a) || (mmu_defaults != $faa) || ($ != $1000)
        .error Fixed color table, 1581 MMU defaults or ROM window size changed
        endif
        if ($3000 + iec_command_device + 1 - disk_helper_8502 != $30e3) || ($3000 + iec_data_device + 1 - disk_helper_8502 != $3113)
        .error Relocated IEC device operand moved
        endif

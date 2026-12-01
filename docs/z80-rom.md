# What the C128 Z80 ROM does

The C128 uses this 4 KiB three times for different purposes. At power-on, the Z80 chooses the machine mode and releases the 8502. During a 1541/1571 CP/M boot, the disk bootstrap hands control back to the Z80 and the ROM loads the operating system. After boot, the disk BIOS continues calling ROM services to display characters, move the cursor and operate the VDC. The resident display and terminal code alone occupies 2,036 bytes at `$0526–$0D19`. [Complete annotated disassembly](z80-rom.asm)

## From RESET to a running command

1. **Hardware RESET enters at $0000.** The Z80 samples GAME and EXROM through the MMU at $D505, then scans the Commodore key through CIA1 if both cartridge lines are inactive. An asserted cartridge line or a held Commodore key takes the C64 path at $0054. On the native path, the Z80 initializes eleven MMU registers, puts eight bytes of 8502 code at $1100 and installs the CPU switch at $FFD0. It sets the 8502 RAM vectors to $1100 and transfers control. The 8502 stub maps the native ROM and executes `JMP ($FFFC)`. The native KERNAL now runs its own reset and disk autoboot sequence.
2. **The boot sector chooses the next stage.** Our 1571 sector runs on the 8502 at $0B00. It takes the IEC device number from $BA and installs a Z80 shim at $2000. The shim repeats the beginning of the stock ROM cold entry at $0008, including copying a 451-byte 8502 disk helper from $0D22 to $3000. It changes the two hard-coded device-8 operands in that RAM copy at $30E3 and $3113, then jumps back into ROM at $01A6. This explains how a small change on disk can make the ROM loader boot from unit 9. The Commodore 1581 format instead carries a replacement loader on its system track, with its own geometry and device-selection code. [1571 sector and shim](../tools/boot/1571.asm) · [1581 system-track handling](../tools/d81.py)
3. **The ROM finds and loads CPM+.SYS.** On the 1541/1571 path, the 8502 side reads sectors through KERNAL channels or burst serial, and the Z80 side interprets the disk. It checks the boot sector for `CBM`, translates logical sectors through the four GCR skew tables, and scans 32-byte directory entries for user zero and `CPM+    SYS`. It collects the allocation blocks, reads the file header and places the data tables, common code, banked code and disk-supplied 8502 BIOS code at their respective destinations. At $02CE it reads the entry address from the saved header. At $02D1 it executes `JP (HL)`. The 8502 helper from ROM can therefore read the system file *before* the system's own 8502 BIOS exists in RAM.
4. **The installed BIOS calls back into the ROM.** For a printable byte our console path puts the character in D and executes `TJMP FR$wr$char`. This expands to `RST $10` followed by selector $00. In 80-column mode the ROM jumps to $0684, which writes the character and updates the VDC cursor. The disk supplies the command processor as a separate file. A diagnostic replacing this entire ROM window also replaces these callable services, even if it draws text successfully by itself. [Console caller](../bios/CXEM.ASM) · [ROM interface definitions](../bios/CXEQU.LIB)

## CPU switch addresses are part of the disk interface

Keep the **31-byte ROM template at $0EE5–$0F03** as well as its **common-RAM destination at $FFD0–$FFEE**. This is a software compatibility requirement. The MMU changes ownership when a processor writes $D505. It does not fetch a new PC from $FFD0. Each CPU resumes its own instruction stream, and the disk and BIOS code agree on where those streams are. [Commodore 128 Programmer’s Reference Guide, MMU Mode Configuration Register](https://www.pagetable.com/docs/Commodore%20128%20Programmer%27s%20Reference%20Guide.pdf)

The strongest evidence is on the Commodore 1581 system track. At file offset $0613 the bytes `21 E5 0E 11 D0 FF 01 1F 00 ED B0` load HL=$0EE5, DE=$FFD0, BC=$001F and execute LDIR. Updating the two symbolic references inside the ROM would leave this loader copying from the old ROM address. The D64/D71 shim also copies the separate 451-byte helper from $0D22 and re-enters the ROM at $01A6. [1581 system track](../assets/1581-system-track.bin) · [D64/D71 boot sector](../tools/boot/1571.asm)

| ROM | Executes in RAM | Caller or modification |
| --- | --- | --- |
| $0EE5 | $FFD0 | 8502 entry. Selects the mapping, then hands the bus to the Z80. |
| $0EEB | $FFD6 | The installed 8502 BIOS jumps directly here after preparing the mapping itself. |
| $0EF1 | $FFDC | 8502 absolute JMP on resumption. Reset and the loader replace its operand at $FFDD/$FFDE. |
| $0EF5 | $FFE0 | Z80 entry. The ROM loader calls here for 8502 disk service. |
| $0EFB | $FFE6 | The installed Z80 BIOS calls this shorter entry after preparing the mapping. |
| $0F03 | $FFEE | Z80 continuation. Cold start uses RST $08, the ROM loader installs RET, and our disk shim temporarily installs a three-byte JP extending through $FFF0. |

The annotated assembly now fails if the template bounds or any of these internal entries move. The assembler also checks the reset and RST slots, the compare entry, service-table bounds, VDC jumps and charset entry, the disk bootstrap resume point and 8502 helper span, the color table, the MMU defaults and the end of the 4 KiB window. Two additional checks pin the IEC device operands to $30E3 and $3113 in the relocated helper, where the disk shim patches them. [8502 caller](../bios/FAST8502.ASM) · [Z80 caller](../bios/CXIO.ASM) · [BIOS equates](../bios/CXEQU.LIB) · [Assembly checks](z80-rom.asm)

## Reading the listing

All addresses in the listing's margin are offsets in the 4 KiB window as seen by the Z80. For the 8502 sections, the additional address next to each mnemonic is the address where the instruction executes after copying to RAM. The source uses Pasmo syntax and emits the embedded 8502 instructions as bytes with their decoded mnemonics alongside.

| ROM address | Contents |
| --- | --- |
| $0000–$00FF | Reset, cold boot and service dispatch vectors, date string, mode selection and small directory/compare helpers. The directory scan begins at $00B4. |
| $0100–$017F | 64 little-endian service pointers. The display services come in 80/40-column pairs. Unassigned selectors point to the same return-zero routine. |
| $0180–$018B | Four fixed jumps for VDC character/attribute access, update-address setup and register selection with a ready wait. |
| $018C–$0525 | System loader, extent and record handling, disk geometry, error messages and retry handling. |
| $0526–$0D19 | Message output, ASCII font installation, 80-column VDC and 40-column VIC display services, editing, scrolling, color translation and the SID bell. The 40-column code maintains a window into an 80-column logical screen. |
| $0D1A–$0D21 | Native 8502 reset stub, executed at $1100. |
| $0D22–$0EE4 | 8502 read-only bootstrap disk driver and its command data, copied to $3000–$31C2. |
| $0EE5–$0F03 | Common-RAM switch. The 8502 half runs at $FFD0 and the Z80 half at $FFE0. The byte copied to $FFEE is initially RST $08. The loader changes it to RET for later round trips. |
| $0F04–$0F09 | Six bytes left unspecified by the historical assembly. The physical ROM image contains 9E FF BD 58 6F CE. These also match the last six entries of the status color table in the disk BIOS (CX80.ASM). |
| $0F0A–$0FA9 | VIC color to VDC RGBI conversion, nine extra glyphs, then the encoded credits at $0F62. |
| $0FAA–$0FFF | MMU initialization values and four logical-to-physical sector tables for 21, 19, 18 and 17 sectors per track. |

The dispatchers support both calls and tail jumps. At $0020 and $0028 the caller passes a byte offset in L and keeps its return address. At $0010 and $0018 the dispatcher pops the return address left by RST and reads the selector byte there. The selected routine returns directly to the preceding caller. The $0010/$0020 pair checks the display flag at $FD0F and adds two to the selector for the 40-column entry. The $0018/$0028 pair uses the offset unchanged. For example, selector $00 resolves to $0684 on the VDC and $096E on the VIC.

The credits illustrate why some apparent glyph data makes little visual sense. The 80-column insert-line routine at $07DC points DE at $0F62. When invoked on row 24, column 24 (both zero-based), it branches to the message decoder with an initial XOR accumulator of $FF. Each decoded byte becomes the key for the next. The text names Von Ertwine, Fred Bowen, Terry Ryan, Bil Herd, Dave Haynie and Frank Palaia. This CP/M Easter egg was documented previously. [Earlier demonstration](https://commodore128.mirkosoft.sk/cpm.html)

## Original source and verification

The [extracted modules and historical build instructions](../archive/cxrom/README.md) are included in this repository. On disk **622-5002336**, CP/M user area 2 contains `MAKEROM.DOC`, `CXROM.SUB`, the macro libraries and five assembly files. The submission joins them in this order: `CXROM1.ASM` (reset, dispatch and loader), `CXROMINT.ASM` (font installation), `CXROM80.ASM` (display and terminal services), `CXROM02.ASM` (8502 helper) and `CXROMK.ASM` (CPU switch and fixed data). The MAC build produces Intel HEX. Comparing the addresses it actually defines gave **4,090 matching bytes out of 4,090**. The only gap is the six bytes before the color table. [Archived Commodore source disk](https://www.zimmers.net/anonftp/pub/cbm/demodisks/c128/cpm.622-5002336.d81.gz)

The listing here reproduces **all 4,096 bytes** of the U35 window in the international `318020-05` image. In the diagnostic project's 16 KiB U35 layout the window begins at file offset $1000. In its 32 KiB U32 layout it begins at offset $5000. The 4 KiB slices of VICE's 315078-03, 318034-01 and 325172-01 images also matched byte for byte. To check a local U35 image from the repository root:

```sh
tmpdir=$(mktemp -d)
dd if=/usr/local/share/vice/C128/kernal-318020-05.bin of="$tmpdir/reference.bin" bs=4096 skip=1 count=1 status=none
pasmo --bin docs/z80-rom.asm "$tmpdir/listing.bin"
cmp "$tmpdir/reference.bin" "$tmpdir/listing.bin" && sha256sum "$tmpdir/listing.bin"
```

Expected SHA-256 is `39c7656b326e4ad724ff4b50c995cb3b2b8ff9ed3bb2b4d277eb0ecd3cac062f`. [C128 firmware archive](https://www.zimmers.net/anonftp/pub/cbm/firmware/computers/c128/)

A runtime check used VICE x128 3.8 SVN r44935, the standard D71, a true-drive 1571 on unit 8 and the 80-column display. Successive execution breakpoints hit the loader at $01A6, the jump into the system at $02D1, then the ROM's 80-column character routine at $0684. Finally the command processor executed the test transient's HALT at $1234. This checks the boot path and an actual ROM call after handoff. The byte comparisons above cover the whole window. [Boot test harness](../tests/bootmedia.py)

## Runtime optimization audit

| Operation after boot | Path from the disk BIOS | Performance implication |
| --- | --- | --- |
| Printable character | ADM-31 and VT handlers dispatch selector $00 to $0684 in 80-column mode. A character and its attribute occupy separate VDC planes. The routine writes both and updates the cursor. | Register selection and ready polling repeat for nearly every character. The experiment below changes this common operation. |
| Insert, delete, erase and scroll | Both terminal handlers dispatch selectors $1C–$30. The 80-column block-fill and block-move routines already use VDC registers 24 and 30–33. | A Z80 LDIR operates on CPU-addressable memory. VRAM uses the $D600/$D601 ports. Backwards overlapping copies and attributes need separate handling. |
| Disk geometry and recognition | CXDISK calls $03E3 (selector $50) for Commodore GCR translation and $046B ($52) to recognize CBM media. | These routines serve installed CP/M as well as the loader. The first does repeated 16-bit subtraction and a skew lookup. A cached last track could help sequential accesses. Its benefit on whole-file reads remains unmeasured. |

On the standard disk BIOS with the page-one XMOVE update, an x128 execution trace limited to the two console markers in BENCH.COM counted **1,024 entries at $0684**, **1,024 at $0907** (write the character and attribute) and **8,192 at $0945** (select a VDC register). The guest printed 1,024 X characters through BDOS function 2. Both ROMs ran the same disk and guest. In separate runs without tracepoints the original used 2,011,345 cycles and the VDC-only overlay used 1,966,345, saving 45,000 cycles, or 43.95 per character (2.24%). This timing includes BDOS, BIOS and the guest loop. It applies to the 80-column console. Programs driving the VDC ports directly can bypass these ROM calls. [Guest loop and markers](../tests/BENCH.ASM) · [Measured overlay](../tests/experiments/rom/vdc.asm)

For a measured example, replace the 14 bytes at Z80 $0945 (U35 image offset $1945) **in a test ROM** with the following equal-size routine. The original saves AF, reads status into A, rotates bit 7 into carry, then reloads AF. This version uses documented Z80 instructions. IN sets the sign flag from the status byte and leaves carry intact. Restoring C before the branch ensures each retry addresses $D600. On exit A still holds the register number, BC is $D601 and the final INC C sets the same flags as the original.

```asm
        ld bc,$d600
poll:   in c,(c)
        ld c,0
        jp p,poll
        out (c),a
        inc c
        ret
```

Original bytes: `F5 01 00 D6 ED 78 17 30 FB F1 ED 79 0C C9`. Test bytes: `01 00 D6 ED 48 0E 00 F2 48 09 ED 79 0C C9`. The historical source and annotated listing preserve the original bytes.

VICE x128 3.8 r44935, PAL, 80 columns, true-drive 1571, standard 58K image, identical `tests/vice.py standard` workload. With stock firmware, output of 1,024 characters through BDOS took **2,012,000** emulated system cycles. Selecting the test KERNAL with x128's `-kernal` option gave **1,992,123**, saving **19,877 cycles (0.99%)**. Both runs passed cursor-register, printer and disk checks. The 12 KiB first/repeated reads took 6,885,095/1,208,939 and 6,905,096/1,208,969 cycles respectively. The measured gain applies to console output on this emulator. Physical VDC timing remains untested.

### Two further in-place experiments

The VDC experiment combines the READY loop above with three changes in the printable-character path. At $0695 the original reloads HL from the software cursor address. The preceding character/attribute write preserves HL, so the new code reuses it. The column-79 branch still runs the wrap/scroll routine. When selecting VDC cursor registers 14/15 and update registers 18/19 in succession, the second selection also reuses the port base in B and increments the register number in A. Every selection still polls READY. [VDC overlay](../tests/experiments/rom/vdc.asm)

The GCR experiment chooses the skew table while it identifies the track zone. The original walks the zones a second time after dividing. The replacement also switches the repeated subtraction from 16-bit HL to 8-bit A as soon as the remaining dividend fits in a byte. The four original skew tables, reserved-sector skips, side offset, service address and caller-visible results are preserved. [GCR overlay](../tests/experiments/rom/gcr.asm)

| ROM on the same standard D71 | 1,024 BDOS characters | First 12 KiB read | Repeated 12 KiB read |
| --- | ---: | ---: | ---: |
| Original | 2,012,000 | 6,885,095 | 1,208,939 |
| READY change alone, previous experiment | 1,992,123 | 6,905,096 | 1,208,969 |
| READY plus cursor and register reuse | 1,966,582 | 6,930,619 | 1,209,025 |
| GCR change alone | 2,012,091 | 6,885,017 | 1,208,940 |
| Both new overlays | 1,966,374 | 6,930,830 | 1,209,022 |

The display changes saved **2.26%** on the console workload relative to the original ROM. The GCR result depends on what is timed. In x128, calling the real ROM service for each of the 1,360 logical sector numbers took **480,611 cycles with stock firmware and 419,971 with the replacement**, including identical loop overhead (12.62% fewer cycles). The first file read saved only 78 cycles, and the repeated read differed by one cycle. This provides no practical disk-throughput gain on the measured 1571 workload.

Run `make test-rom-runtime` with Pasmo on PATH, or set `PASMO=/path/to/pasmo`. Set `C128_KERNAL` to the original international 16 KiB U35 image if it is outside the default VICE installation. The test uses temporary ROMs and the stock disk BIOS. For every sector it compares AF, BC, DE, HL, the side offset and the physical track/sector against the original. It times each replacement running from ROM. A separate guest compares character and attribute memory for all 24 user rows and reads VDC cursor registers 14/15 immediately before a wrap and again after scrolling reverse-video text. The combined ROM also booted D64 and D81 from IEC unit 9 in x128. Measurements use the same PAL x128 revision and true-drive settings as above. Hardware timing on the 8563/8568 remains unverified. [Experiment harness](../tests/rom_runtime.py)

### Inserting a character with VDC block copy

The ADM-31 handler sends ESC Q to ROM selector $24. The replacement uses 56 of the 57 bytes between the public entries at $0791 and $07CA. The original copies the row backwards one byte at a time. A single forward VDC copy to source+1 would overwrite the next character before reading it. The replacement calls Commodore's existing two-plane copy at $08C5 twice. It stages the suffix in off-screen VDC RAM, then copies it back one column to the right. For a one-byte suffix the ranges are disjoint, so one copy suffices. Column 79 takes the blank-only path. The routine restores R24, including its previous block-copy/fill mode. [Insert overlay](../tests/experiments/rom/insert.asm)

**The optional firmware reserves VDC RAM $1000–$104E and $1800–$184E** for the two temporary suffixes. The stock 16 KiB text layout places the character plane at $0000, attributes at $0800 and the font at $2000. A program using those off-screen bytes for its own data must account for this when invoking the ROM insert service. There is no allocation in CP/M main RAM. [Commodore display memory layout](../archive/cxrom/CXEQU.LIB)

The test also exposed an attribute bug. The original blanks the cursor cell after moving the characters and before moving the attributes. The character shifted immediately to the right inherits the current drawing attribute. The replacement preserves that character's original attribute and assigns the current attribute to the new space.

| Zero-based column | Characters shifted | Stock U35 | Insert change alone | Display ROM before block changes |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 79 | 92,825 | 5,983 | 5,537 |
| 39 | 40 | 48,592 | 5,640 | 5,569 |
| 78 | 1 | 4,879 | 4,396 | 4,389 |
| 79 | 0 | 3,085 | 3,130 | 2,831 |

Figures are PAL x128 3.8 r44935 system cycles for one complete ESC Q sent through BDOS function 9. IRQs remain enabled, so small differences at the right margin include interrupt timing. The guest redraws a patterned row with alternating reverse-video attributes before every insert. The test checks all 80 columns against a software shift, compares all 16 KiB of VDC RAM including the scratch bytes, and verifies cursor registers 14/15 and R24 in both initial copy/fill modes. The packaged firmware passed the same 80-column sweep with x128 VDC revisions 0 and 1 at 16 KiB and revision 2 at 64 KiB. Timing on physical 8563 and 8568 chips remains unmeasured. [Guest](../tests/experiments/rom/insert_guest.asm) · [VRAM checks](../tests/rom_insert.py)

Build with `make rom-vdc`. Pasmo must be on PATH or supplied as `PASMO=/path/to/pasmo`. Set `C128_KERNAL=/path/to/kernal-318020-05.bin` to use a local copy of the international U35. The output `build/kernal-318020-05-vdc.bin` combines the printable-character, insert, block-copy and block-fill changes and can be selected with x128's `-kernal` option. Disk images work with stock firmware as before.

The historical source also contains a switch named `fixed$8563` that bypasses verification and repair after block fill. The archived source sets it to false. This overlay retains that repair. [Commodore's insert and fill routines](../archive/cxrom/CXROM80.ASM)

### Block copy and fill in the 80-column console

Scroll, insert line and delete line already use the VDC block mover in Commodore's ROM. Each copy programmed destination registers R18/R19, selected the CPU data register R31 and waited, then selected R24 to enter block-copy mode. The new routine goes straight from the destination address to setting up the copy. It shares the cursor routine's high/low register writer for both R18/R19 and source registers R32/R33. Each register selection still polls READY. The general block service retains its original chunk order and character/attribute layout. Both replacements fit in their original ROM slots and use no additional temporary VRAM. [Block overlay](../tests/experiments/rom/block.asm)

The fill routine still reads back the destination pointer to catch an incomplete VDC fill. It now reuses the port address for the second pointer register. We also found a defect in Commodore's repair loop. After setting the VDC data port in BC, the ROM pops the fill value into BC, so the following OUT uses the wrong port address. The new loop recovers the fill byte in A and writes through BC while it still addresses $D601. In the regression test, the monitor leaves three incorrect bytes on each plane and moves the VDC update pointer back by three before the ROM reads it. The previous display ROM left $5A at $036D instead of a space. The new ROM repairs all six cells and preserves the rest of VRAM. This models the short fill independently of whether a particular VDC produces it. [VRAM and short-fill tests](../tests/rom_block.py)

| 32 consecutive terminal operations | Previous display ROM | With block changes | Cycle reduction |
| --- | ---: | ---: | ---: |
| Clear one line from column 0 (ESC T) | 119,503 | 119,567 | −0.05% |
| Clear 24 user rows from home (ESC Y) | 491,459 | 484,457 | 1.42% |
| Delete line at row 10 (ESC R) | 370,822 | 350,125 | 5.58% |
| Insert line at row 10 (ESC E) | 675,621 | 619,225 | 8.35% |
| Scroll upwards from the last user row (LF) | 487,318 | 455,676 | 6.49% |

These are PAL x128 3.8 SVN r44935 system cycles with the standard D71, 80 columns, true-drive 1571 and interrupts enabled. The previous image already includes the printable-character and insert-character optimizations. The guest drives the console through BDOS function 9. The monitor seeds distinct characters and attributes, checks all 16 KiB of VRAM after one command and times a separate batch of 32 repeats. The full-ROM regression also compares the font after boot. The command and forced-repair tests passed with VICE VDC revisions 0 and 1 at 16 KiB and revision 2 at 64 KiB. Physical hardware timing remains unverified. [Guest workload](../tests/experiments/rom/block_guest.asm)

### Row-interleaved text in Z64K

An 80-column VDC text screen can store each character row next to its attributes. Use R1 = 80, display base R12/R13 = $0000, attribute base R20/R21 = $0050, and row increment R27 = $50. Fetching 80 cells and then skipping 80 bytes advances both display streams by 160 bytes. Character (x,y) lives at 160y+x and its attribute at 160y+x+80. Row 0 occupies $0000–$009F, row 1 starts at $00A0, and the status row's characters and attributes start at $0F00 and $0F50. All 25 rows fit below $0FA0. The font at $2000 and the optional insert buffers at $1000 and $1800 still fit. Commodore describes the same row increment for a wider virtual screen. [Commodore 128 Programmer's Reference Guide, 80-column virtual screens](https://www.pagetable.com/docs/Commodore%20128%20Programmer%27s%20Reference%20Guide.pdf)

The test boots CP/M from a disposable D81 in Z64K v3 and installs the candidate ROM at a guest checkpoint before exercising it. A Z80 transient writes an 80×25 screen with row-dependent glyphs and 15 foreground colors. The emulator's VDC video output for the standard and interleaved layouts matched pixel for pixel. Leaving the same interleaved data in VRAM and resetting R27 to zero produced a different image. Both 16 KiB and 64 KiB configurations passed. The capture uses the VDC renderer because Z64K's command-line exit screenshot selects the VIC-II. [Z64K](https://www.z64k.com/) · [Guest and renderer harness](../tests/z64k/)

For a scroll up, the user area moves 23 rows, or 3,680 bytes including attributes. The test streams consecutive R30 commands after setting up each address pair. The planar operation copies two spans of 1,840 bytes in 16 commands. The interleaved one copies one span of 3,680 bytes in 15. Both wait for completion and verify the resulting memory, including the untouched status row. The last-row clear, cursor update and BDOS dispatch are outside this measurement.

| Mean CIA2 system cycles, 32 samples | Z64K 16 KiB | Z64K 64 KiB |
| --- | ---: | ---: |
| Batched planar copy | 9,472 | 9,414 |
| Batched interleaved copy | 8,818 | 8,848 |
| Reduction for the copy alone | 6.9% | 6.0% |

The shipped disk and ROM keep the standard layout. Whole-row moves benefit most. A printable character still needs two writes, a horizontal insertion still has two overlapping suffixes, and a clear still needs distinct space and attribute bytes. The optional firmware now batches R30 writes in the standard layout for scroll-up and delete-line.

A program using BDOS or BIOS console output can keep its existing terminal commands with a suitably adapted driver. The change extends beyond a few VDC registers. The ROM calculates row×80 for cursor positioning, adds $0800 for attributes and uses linear byte counts for erase and scroll. The disk BIOS saves, restores and writes the status line from 24×80. Absolute ROM memory services, direct-port utilities and software saving screens with a fixed layout can observe the physical mapping. Such callers need translation or an explicit compatibility contract. [ROM console](../archive/cxrom/CXROM80.ASM) · [Disk BIOS status line](../bios/CX80.ASM) · [Public ROM entries](../bios/CXEQU.LIB)

The same guest exercised ESC T/Y/R/E/Q and LF through BDOS in the standard layout, comparing 4 KiB of VRAM with the expected result. In a 16 KiB Z64K run the previous and current display ROMs took approximately 24,537 and 21,306 cycles per ESC E, and 19,563 and 19,539 per LF. Interrupts stay enabled during console calls, so the small LF difference does not establish a meaningful speedup there. With an injected short fill on the two planes of row 10, the current repair passed and the previous ROM left $52 instead of $20 at $036D. The injection changes the R30 count only in a disposable test ROM. Physical-chip timings remain unmeasured.

Run `make test-z64k-vdc Z64K_JAR=/path/to/Z64K.jar`. The default jar location is `build/Z64K.jar`. The harness uses Java 11 with source-file launching, a graphical display available to Java, Pasmo and Python Pillow. PNGs are written to `build/z64k-vdc/`. For the 64 KiB or short-fill tests use `python3 -B tests/z64k/vdc.py build/Z64K.jar --vdc-kib 64` or `--short-fill` after building the firmware and disk. The tested v3 JAR has SHA-256 `2bbb8276ae1580bf42c0649d3102600c42ed7ea10e17eca5c4f4036a7ccbe0a4`.

### Batched planar scroll and delete-line

The optional U35 programs the source and destination once for each plane when scrolling up or deleting at least 256 bytes per plane. The VDC advances both pointers after each R30 transfer. A full scroll copies seven 256-byte pages and a 48-byte tail per plane. Each additional command waits for READY. An exact page multiple skips the tail because writing zero to R30 would copy another 256 bytes. Both moves read 80 bytes ahead of the destination. The general ROM block service retains its chunk order for arbitrary addresses, and insert-line still works from the bottom up. The implementation fits in the 4 KiB window by expressing the original eleven font initialization operations as a table. [Block overlay](../tests/experiments/rom/block.asm)

| Complete BDOS terminal command | Z64K 16 KiB, before → after | Fewer cycles | Z64K 64 KiB, before → after | Fewer cycles |
| --- | ---: | ---: | ---: | ---: |
| LF on the last user row | 19,029 → 12,853 | 32.5% | 19,052 → 13,151 | 31.0% |
| ESC R at row 10 | 13,132 → 10,466 | 20.3% | 13,177 → 10,523 | 20.1% |

Each cell gives mean CIA2 cycles over 32 commands on an 80-column Z64K v3 C128 booted from a 1581 D81, including BDOS dispatch, the last-row clear and cursor handling. Console calls run with interrupts enabled. The baseline is the previous optional U35 with the same register-pair writer and fill repair (SHA-256 prefix `9e9145f6459b`). As a control, insert-line at row 10 took 21,212 and 21,173 cycles on the 16 KiB configuration. The guest compared all 4,096 bytes of the two screen planes, including their unused tails and the status row. Additional delete-line cases covered 1,280, 320, 240, 80 and zero bytes per plane. In x128, seeding the font area at entry to the charset initializer gave identical results for all 8,192 bytes after boot. Physical VDC timing remains unmeasured. [Z64K test](../tests/z64k/) · [ROM regression](../tests/rom_runtime.py)

### Scrolling by moving the display origin

For full-screen upward scrolling, the VDC can advance both the display start (R12/R13) and the attribute start (R20/R21) by 80. Rows still have an 80-byte stride. The old status row becomes the new last user row and must be cleared with spaces and the active attribute. The driver must also reproduce the status characters and their attributes one row farther down, update the hardware cursor (R14/R15), and coordinate the base writes with frame refresh. When the visible window reaches the end of either plane, it can copy the 23 retained user rows to the beginning and restore the blank and status rows. Deleting a line in the middle still requires a copy below the cursor. Commodore documents moving the two start addresses for virtual screens. [Programmer's Reference Guide, 80-column virtual screens](https://www.pagetable.com/docs/Commodore%20128%20Programmer%27s%20Reference%20Guide.pdf)

Two 8 KiB planes would occupy all VRAM on a 16 KiB machine. CP/M uses $2000–$3FFF for character definitions. A possible 16 KiB layout would give each plane 4 KiB below the font and move the two 79-byte insert buffers to the ends of the planes. With 25 visible rows and 80 bytes reserved per plane for scratch, 25 consecutive origin increments fit: 2,000 visible bytes + 25 × 80 = 4,000 bytes. The 26th scroll would compact the window. A 64 KiB VDC can accommodate two 8 KiB planes plus fonts and scratch elsewhere. These counts describe memory capacity; the cost per command has not been measured for this design.

The disk BIOS saves, restores and writes status cells at fixed addresses. The ROM also assumes a fixed attribute displacement in character I/O, cursor and block services. A moving-origin implementation would need a shared origin for the disk BIOS and ROM, separate handling for public absolute VRAM operations, and a way to preserve the stock-ROM boot path. Programs that address the original screen planes directly would see stale rows after the first scroll. For the first release the measured batched-copy implementation keeps that compatibility. [BIOS status line routines](../bios/CX80.ASM) · [Commodore display routines](../archive/cxrom/CXROM80.ASM)

Two disk BIOS modules need the displayed origin. In CX80, `?stat`, `?save` and `?recov` form the offset `24 * 80 + column` and use ROM entries $0180/$0183 for reads and writes. Those entries take a character address and derive the attribute address by adding $0800. A BIOS compatible with both firmware layouts could read R12/R13 and R20/R21 once per status operation, add the offset to each base and access each plane separately. The save and restore loops can reuse the addresses for the entire span. In CXKEY, the F0 printer screen dump programs the VDC update pointer R18/R19 to zero and reads 2,000 characters. It would need to initialize that pointer from R12/R13 once per dump. Neither path needs to move the terminal cursor or feed its escape parser. [Status operations](../bios/CX80.ASM) · [Printer screen dump](../bios/CXKEY.ASM)


### Hardware confirmation and disk BIOS startup investigation

On 2026-12-01 Maciej reported successful operation of the patched ROM with stock CP/M on a physical C128. This confirms compatibility in that hardware test. The individual timing figures above remain emulator measurements.

On the same machine, the project's standard and expanded disks reset to C128 BASIC or hang just after the BIOS banner. The setup has internal banks 2/3, a SwiftLink-compatible ACIA permanently at $D700, an Ultimate running firmware 3.11 as boot device 10, SD2IEC at 8 and no device 9. Both REU-enabled and REU-disabled attempts fail. Both stock and patched C128 ROMs show the failure. Maciej supplied a working BIOS R6 D71 privately for comparison. Its full disk image is byte-identical to the historical attic/c128cpm/cpm+128-biosr6.d71, with SHA-256 d7ff40c0b5e02f207dc1b613b80c44c9abfc2e052e217f47ecffce640ddaf44d.

The working R6 image and the generated standard/expanded images contain byte-identical CCP.COM files. Their CPM+.SYS load maps differ. R6 has common BIOS at $F000 and banked BIOS at $CA00, with resident/banked BDOS at $EA00/$9C00. Standard has BIOS at $EF00/$C400 and BDOS at $E900/$9600. Expanded has BIOS at $EF00/$C300 and BDOS at $E900/$9500. All report a 58K TPA. This comparison identifies different BIOS builds and allocations, without establishing the cause of the hardware failure. The reference disk remains in the Git-ignored private-roms directory.


The most relevant differences from that R6 baseline are the FastCPM CPU handoff and console changes, subsequent changes preserving interrupt state during port reads, RAM IRQ/NMI vectors, RAM-disk initialization and boot-device selection. The new BIOS initializes the 8502 and installs its interrupt vectors after printing the banner, before returning to the drive-initialization loop. That loop precedes the first CCP file read. Consequently a stop without further disk activity can occur before loading CCP.COM. The physical $D700 ACIA is present even in a build made with ACIA=n, which selects no ACIA driver. Its presence alone does not establish that it caused the failure.

The inter-bank XMOVE comparison disabled exactly five bytes at the fast-path entry and preserved all addresses. It did not change CCP backup/reload, which uses a separate 4 KiB/8 KiB common-memory switch. Both mechanisms therefore need to be distinguished during further fault isolation. At this stage the hardware startup cause was unresolved; the later 1 MHz return fix and hardware confirmation are recorded below.


Maciej clarified that the working R6 image boots from SD2IEC on IEC 8, while the failing integrated images were booted from the Ultimate on IEC 10. The R6 loader requires unit 8. These runs differ in both BIOS version and boot device. A same-device comparison with the integrated standard D71 on SD2IEC unit 8 is still required before attributing the failure to the common BIOS startup code or the Ultimate/unit-10 path.


Maciej also confirmed the physical C128 uses SRAM with random power-on contents and that the integrated standard D64 and D71 fail from SD2IEC at unit 8 too. The boot device is therefore insufficient to explain the failure. A standard D71 boot with VICE per-byte random initial RAM and an emulated ACIA at $D700 completed PROFILE.SUB. This does not reproduce the physical SRAM failure.

Temporary startup-trace images were built in build/boot-trace and later removed during build cleanup. They retain the normal XMOVE and insert console markers after the banner (A), before/after 8502 initialization (B/C), after general initialization (D), before/after each disk initialization (E/F), before loading CCP (G), and after loading/backing up CCP (H). The standard trace D71 completed startup with randomized RAM and ACIA at $D700 in VICE. Its exact source patch accompanies the generated images. Normal source and images were restored after building it. The diagnostic inserts output and changes code placement, so its physical result must be distinguished from the uninstrumented build.


On the physical machine the startup trace stops at B and never reaches C. This brackets the first call to ?fun65 with command 0. No disk driver has been initialized and no CCP read has started at that point. The bracket includes the software RS-232 busy wait, MMU low-page changes, the 8502 command dispatcher, initialization of its interrupt vectors, enabling the KERNAL, KERNAL CLALL, and switching back to the Z80. It does not yet identify which of those operations failed.

A second temporary image was built in build/cpu-trace, later removed during cleanup. It added Z80 checkpoints B1 through B5 and direct VDC markers a through e from the 8502. It preserves the stack-free processor-port exit and omits HELP.HLP to leave space for the larger system file. Its D71 completed startup with per-byte random initial RAM and an emulated ACIA at $D700 in VICE. The subsequent successful hardware comparison is recorded below.


Maciej reports modified CPU-port $00/$01 defaults on the same 256 KiB SRAM machine. Binary inspection of both private ROM files later established that they are identical. In both C128 regions, the LDA immediate before STA $00 at logical addresses $E13C and $E24F loads $07, replacing the stock $2F. The neighboring initialization writes $E3 to $01 in both the stock and private ROM. The hardware role of the changed DDR bits remains outside this binary comparison. In the first 8502 initialization, both the working R6 source and the current source enable KERNAL by writing zero to MMU $FF00. Neither en$kernal routine sets the CPU DDR or data port. The current driver's command 13 reads $00/$01, while command 14 writes explicitly supplied values. A dependency on the modified port state is therefore plausible, but the shared en$kernal code and successful R6 boot do not identify it as the cause. The CPU trace brackets entry into the 8502, enabling KERNAL and CLALL without forcing stock CPU-port values.


### Private ROM and The Servant regression setup

The Servant 4.85 is pinned to ytmytm/c128-theservant-sd2iec commit b2dabdba8923b5b92277089dd20a71ed806589ca. Its 32 KiB function ROM has SHA-256 3b503af367d81f28494c68432e7eb40a533998e2b8c326f04bbecac0847495ac. The test target downloads this public binary and verifies its digest. The owner's 64 KiB ROM stays in private-roms and is split only in temporary test storage. Each 32 KiB half supplies C64 BASIC, C64 KERNAL and the 16 KiB C128 editor/Z80/KERNAL image. [Servant source](https://github.com/ytmytm/c128-theservant-sd2iec/tree/b2dabdba8923b5b92277089dd20a71ed806589ca)

Run make test-servant, with PRIVATE_ROM64 and SERVANT_ROM overrides available. The test covers standard and expanded D71 images on IEC 8 and 10 for each private ROM half, with four RAM banks, per-byte randomized power-on RAM and an ACIA at $D700. It executes both the original menu boot handler and Return followed by BASIC BOOT or BOOT U10. The monitor supplies a raw key index after Servant's keyboard scanner and feeds the BASIC command through the C128 keyboard buffer at its first CHRIN. This exercises the original handlers and CPU/MMU transitions while bypassing physical keyboard scanning. Each run must execute DONE.COM from PROFILE.SUB.

All 16 private-ROM/Servant D71 startup combinations passed in VICE x128 3.8 r44935 on 2026-12-01, with the REU disabled. This reproduces the modified DDR and function-ROM startup paths but does not reproduce the physical failure between checkpoints B and C.


### Return from the first 8502 initialization

The physical CPU trace reaches B1, B2 and B3, and the 8502 writes the lowercase marker e. The software RS-232 wait therefore completed, and the 8502 returned from KERNAL CLALL. B4 has not appeared. This brackets the failure to the return from the initialization handler, the BIOS exit sequence, the CPU switch, or execution of the first Z80 trace after the switch. Because B4 itself invokes console output, its absence alone does not prove that the Z80 never resumes.

The R6 baseline does not force the 8502 to 2 MHz on each command entry. FastCPM added this behavior. A temporary comparison image was built in build/exit-1mhz and added LDX #0 / STX $D030 immediately before the final JMP $FFD6 back to Z80. It retains the normal entry speed selection, MMU setup, interrupt handling and XMOVE. Both its D64 and D71 booted in VICE with the private ROM, Servant's menu boot, randomized RAM, four RAM banks, a 16 MiB REU and ACIA at $D700. The subsequent hardware result and production integration are recorded below. The temporary comparison files were removed after integration.

### Alternative emulator startup checks

The startup harness now supports Kernal64 1.9.0 (October 15 2026) and Z64K v3. Run make test-startup-kernal64 KERNAL64_LIB=/path/to/kernal64/lib or make test-startup-z64k Z64K_JAR=/path/to/Z64K.jar. The Python entry point tests/alt_startup.py also accepts --profile expanded, --bank 1 and --media d71. Default media is D81. Each run extracts the C128 ROM from the local private image, installs Servant 4.85 and selects four RAM banks. The guest must write a four-byte completion signature from a transient executed by PROFILE.SUB.

The harness modifies a temporary copy of Servant's key decoder to select option 0 without modifiers and executes its original boot handler. Kernal64 receives the function ROM through its MMU API before cold initialization. Its command-line NORMAL loader reports a Scala MatchError, and installing it through an extra hard reset can disturb the early VDC initialization. Z64K receives the two function-ROM arrays through its ROM API, since its command-line handling did not load the supplied VICE -intfrom path. Four banks are selected explicitly with setRamMask(3). A run with its default RAM mask cannot validate the expanded image.

Kernal64 completed the standard and expanded D71/D81 runs. Z64K completed standard and expanded D81 runs and the expanded D71 run after explicit four-bank configuration. These checks use the modified C128 DDR initialization and Servant's original boot handler. The alternative-emulator harness currently uses the native emulator RAM initialization, with REU and ACIA disabled. The randomized-RAM, REU and D700 checks above were performed in VICE. The observed physical failure has not been reproduced by these checks.


### Hardware-confirmed CPU return fix

Maciej confirmed that the uninstrumented standard D64 and D71 from the 1 MHz exit experiment both boot on the previously failing physical machine. These images retain the accelerated inter-bank XMOVE. The production BIOS now includes the same LDX #0 / STX $D030 immediately before JMP $FFD6. Its standard CPM+.SYS is byte-identical to the successful comparison image. The expanded profile includes the same shared 8502 exit change. This establishes a working return-speed requirement for the reported machine, without identifying the underlying electrical or CPU-clock timing mechanism.

The 8502 still selects 2 MHz on ordinary command entry and 1 MHz for REU commands. All exits, including the stack-free processor-port read used by CAPS LOCK, select 1 MHz before returning to Z80. The regression guest deliberately sets $D030=1, exercises the DI port-read path, and checks bit zero after return. It also sets 2 MHz inside an ordinary 8502 user function, exercises RAM BRK/NMI vectors and checks the exit speed. The added assertion fails against the old BIOS and passes for both rebuilt profiles.


The production fix passed make test for standard, expanded and expanded without REU, make test-interrupts on both hardware profiles, make test-multio, the nine default D64/D71/D81 boots on units 8/9/10, and the QTERM/BDOS AUX loopback suite with ACIA at $D700. The 20 KiB before/after benchmark differences were below 0.01% for console output and both reads. [Measured workload](performance.md#cpu-return-at-1-mhz)


After the production rebuild, Maciej confirmed that the current expanded-d700 boot images also work on the physical 256 KiB SRAM C128 with modified CPU-port defaults, The Servant and the permanent SwiftLink-compatible ACIA at $D700. This confirms the production images following the earlier successful standard D64/D71 comparison. The accelerated XMOVE is enabled. The temporary diagnostic images were removed from build after the fix was integrated.

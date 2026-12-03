# D81 application inputs

The project owner requested these programs on the D81 system disk. The build reads the explicit file list in `manifest.json`; this directory is not imported wholesale. COM/OVR/MSG/DTA input bytes are preserved and checked against the manifest. Personal Pascal sources, databases and WordStar documents are excluded.

- **Turbo Pascal 3.00A**, Borland, 1985: compiler, overlays, messages, TINST and TLIST extracted from the owner's `attic/c128cpm/turbo.d64`.
- **WordStar 3.00**, MicroPro, 1981: WS.COM, WSMSGS.OVR, WSOVLY1.OVR and MAILMRGE.OVR extracted from `attic/c128cpm/ws.d64`.
- **Microsoft BASIC-80 5.21**, Microsoft, 1977–1981: MBASIC.COM from XmikeX's [ZPM3 BootDisk V6.2b](https://csdb.dk/release/?id=171699), supplied locally as `attic/zpm3.16mREU.zip`. Original D81 SHA-256: `e2655a19c3acbbed7855edaf9d439b8c1686c231d10a45e8608c40564bf50235`.
- **README.TXT**: original project guide. Stored as ASCII/LF, packaged with CRLF and a CP/M EOF marker.

The builder applies two checked installation deltas in memory. The original executable inputs remain intact:

- `turbo-terminal.json` records the output of the archived TINST.COM: screen installation 15, Lear-Siegler ADM-31, unchanged terminal definition, 2 MHz delay setting. The archived compiler was configured for ANSI.
- `wordstar-terminal.json` records the C128 ADM-31 terminal installation, replacing the archived Spectrum +3 VT52 settings. It selects ESC = cursor addressing, ESC T erase-to-end-of-line, ESC R/E delete/insert line, ESC )/( highlighting and ESC * initialization/exit clear. Extra terminal delays are zero because the BIOS completes VDC operations synchronously. The fields are documented in MicroPro's [WordStar 3.0 Installation Manual, May 1981, Appendix E](https://altairclone.com/downloads/manuals/WordStar%203%20Installation.pdf); the matching control codes are in `bios/CXEM.ASM`.

The performance harness also makes temporary input adapters for Turbo Pascal and WordStar. These adapters are never shipped: they supply deterministic keys while retaining normal output, overlays, compilation, editing and disk I/O. Their hashes are recorded separately in benchmark results.

## Curated XmikeX utilities

Seventeen additional files are imported byte for byte from the same original D81. They are placed in user area 0 so the ordinary CCP can find them without the original M1: path/startup arrangement. Their exact input hashes are in the manifest.

| Files | Purpose / identification |
| --- | --- |
| VDE.COM | VDE 2.66 (1988), E. Meyer; archived terminal installation identifies Commodore 128 |
| SUPERZAP.COM | SUPERZAP 3.3 file/sector editor; W. M. Davidson and H. J. Sheldrake credited in binary |
| GREP.COM, SORT.COM, WC.COM | Standalone text search, sorting and counts |
| CRCK.COM, CRCK.DOC | Legacy CP/M checksum utility and its original instructions |
| PMARC.COM, PMEXT.COM | PMarc 2.00 (Yoshihiko Mino) and PMext 2.22; create and extract PMA archives |
| UNARC.COM | CP/M Archive File Extractor 1.6, 27 March 1987 |
| UNZIP.COM | UNZIP 1.8, DPG; works with the ordinary CCP despite its Z3ENV header |
| UNARJ.COM | CPM-UNARJ 1.00, P. R. Hunt; credits ideas from R. K. Jung's UNARJ 2.10 |
| UNZOO.COM | Barebones Ooz 1.02 (1988), Rahul Dhesi |
| UUENCODE.COM, UUDECODE.COM | Binary/text transfer encoding pair |
| RDCBM.COM | Rob Tillotson's RDCBM 2.1, TurboPenguin Software; Commodore DOS/GEOS to CP/M transfer |
| TRANS128.COM | C128/1571 MS-DOS/CP/M transfer utility |

The original BIOS/CCP, fixed-16-MiB REU startup, serial programs, formatters and DISKINFO are not imported over the project versions. DIFF explicitly requires ZCPR 3.3 or later and is included only in ZCCP-enabled D81 builds. ZDT12+ is a Z-System **Day Timer**, not a debugger. The archive's SORT.DOC describes a different PCW sorting interface; it is not shipped with this SORT.COM. Other omitted programs remain available on the original XmikeX disk; no second project tools disk is produced.

`make test-toolkit` verifies synthetic text filtering/sorting, WC output, checksum-file creation, stored ZIP extraction, PMA creation/extraction and uuencode/decode data. Both hardware profiles passed with the default CCP and with ZCCP. Interactive VDE/SUPERZAP operation, the other archive compression methods and actual RDCBM/TRANS128 media transfers are outside this automated test's coverage. No new terminal patches are applied to these utility inputs.

## Conditional DIFF

`DIFF.COM` is DIFF 3.0 from XmikeX's disk (user area 1); it also matches `attic/c128cpm/releases/zpmmin/diff.com` byte for byte. Its author is not identified in the embedded banner. SHA-256: `d4b722201add299f33a3cb57937743ca01508ef6ad6992e945fa79296708f11e`.

This is a Z-System type-3 program loaded at 6000h, not an ordinary COM loaded unchanged at 0100h. The existing ZCCP loader handles it. The manifest's `requires: zccp` keeps it off ordinary-CCP disks; the D81 packer recognizes the ZCCP startup files in the source D71. It occupies 3,712 bytes, one directory entry and 4 KiB of allocation space.

`make test-diff ZCCP=y` compares identical files, then checks the exact offsets and hex/decimal byte values for four differences. Both standard and expanded D700 builds passed and returned to CP/M. This is a byte comparison tool, useful for checking binary copies and locating changed bytes; `/I` ignores timestamps and `/V` enables verbose results.

## RAM preload command search

ZCCP builds additionally include **SETPATH Version 1.0**, shipped as SETPTH10.COM, byte for byte from the historical R6/ZPM `releases/zpmmin/setpth10.com`. The input hash is in the manifest. [Archived input](https://github.com/ytmytm/c128cpm/blob/ea765e4fe82b642e70150e95e604432875f88224/releases/zpmmin/setpth10.com) · [Winchester's Z-System startup description](https://www.neperos.com/article/pqo01c9e98a34255)

The project generates RAM512.SUB, RAMBIG.SUB and RAMN128.SUB from the actual installed tool list. SETDEF is the existing Digital Research CP/M Plus utility. SETPTH10 sets ZCCP's separate Z-System path; SETDEF sets the CP/M SCB command-search order. SUBMIT expands `$$$$` in the script to the literal `$$` current-drive/current-user path entry. Both paths search the chosen RAM drive first, the current drive second and boot A: last. [Profiles and verification](../../docs/ram-cache.md)

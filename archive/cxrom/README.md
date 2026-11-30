# Commodore C128 CP/M ROM sources

These are the original CP/M files from user area 2 of Commodore disk **622-5002336**. The extraction preserves names, record lengths, CRLF, CP/M EOF bytes and padding. The uncompressed 819,200-byte D81 has SHA-256 `5d803c0222f15cac76a6cfd7a2f15c2db13a99a5489cf1a0ebfb26a024b58819`. [Source disk](https://www.zimmers.net/anonftp/pub/cbm/demodisks/c128/cpm.622-5002336.d81.gz)

| Module | Role |
| --- | --- |
| [CXROM1.ASM](CXROM1.ASM) | Reset, machine-mode selection, ROM entry table, CP/M loader and messages |
| [CXROMINT.ASM](CXROMINT.ASM) | VDC character-set installation |
| [CXROM80.ASM](CXROM80.ASM) | Terminal operations, both screen drivers and SID bell |
| [CXROM02.ASM](CXROM02.ASM) | Embedded 8502 bootstrap disk driver |
| [CXROMK.ASM](CXROMK.ASM) | CPU switch code, color table, glyphs, encoded credits, MMU defaults and sector skew |

[MAKEROM.DOC](MAKEROM.DOC) describes the guest build. [CXROM.SUB](CXROM.SUB) joins the five modules with PIP and runs MAC. The four accompanying macro libraries come from the same user area. Run `make verify-cxrom` from the repository root to reproduce the assembly locally. The historical source specifies 4,090 bytes. The check fills its six-byte gap with the values read from U35 and verifies the complete window's digest. [Annotated disassembly and verification](../../docs/z80-rom.md)

The source files were already catalogued individually by Peter Dassow. Michael Steil's public Commodore source collection contains the 318020-05 C128 KERNAL and editor. Its complete tree at `01bd60f` contains none of the five CXROM module names. The two files named `z80com` belong to CBM-II KERNALs. This comparison covers the published cbmsrc revision. [Earlier CXROM file catalogue](https://z80.eu/c128.html) · [mist64/cbmsrc at the checked revision](https://github.com/mist64/cbmsrc/tree/01bd60f162ef92212ef0cb67546ae8f42be34168)

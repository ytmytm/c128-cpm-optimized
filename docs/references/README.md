# C128 CP/M reference archive

These are historical source documents. Use the [current serial instructions](../building.md#qterm-and-swiftlink) for the settings in these disk images. The text copies below use LF line endings and omit trailing spaces. They are separate from the disk build.

## SwiftLink and QTERM

- [SwiftLink-232 Developer's Notes (full)](swiftlink.txt) — Craig Bruce, [comp.sys.cbm, 30 March 1995](https://groups.google.com/g/comp.sys.cbm/c/38bqCri1DqQ). Bruce transcribed Creative Micro Designs' *SwiftLink-232 Application Notes*, version 1.0, with CMD's permission. This copy includes his introduction and the complete text through the end marker. The header records the source. Google Groups masks the email address. Sections 3.3 and 4 cover RTS, CTS, the clock and the C128 address options.
- [QTERM 4.2g](../QTERM.DOC) and [chat scripts](../QTCHAT.DOC) — David Goodenough. The [C128 package notes](../../assets/programs/READ.ME) credit Kent Sullivan and Goodenough, 10 July 1990. The archive source is [system_german.d64](https://github.com/ytmytm/c128cpm/blob/bf6a9c4498afe5ef50dce6ee124b65a02b75c117/releases/system_german.d64). Compare the [original SwiftLink patch](../../assets/programs/QT-C128X.Z) and [INITACIA source](../../assets/programs/INITACIA.Z) with the [local interrupt hook](../../bios/QTERMIRQ.ASM).

## Command shell and editor

- [C= Hacking, issue 5](C=Hacking05.txt) — 7 March 1993, downloaded from the [Zimmers archive](https://www.zimmers.net/anonftp/pub/cbm/magazines/c=hacking/C=Hacking05.txt). The magazine's distribution notice calls for the complete issue. Randy Winchester's [article on ZPM3 and ZCCP](C=Hacking05.txt#L2543) explains the separate roles of BDOS and the command shell.
- [Quick Reference for VDE 2.66](vde266.txt) — [VDE266.QRF from the Vektor-06C archive](https://www.vektor-06c.ru/upload/iblock/1eb/vovcxalwulizp61m63kjg2ip995326z7/VDE266.QRF). The card has no byline. CP/M end-of-file padding was removed.

## REU

- [Programming the 17xx RAM expansion units](programming-reu.txt) — Richard Hable's mailing-list notes, from [programming.reu](https://www.zimmers.net/anonftp/pub/cbm/documents/chipdata/programming.reu). These describe the 1764 on the C64.
- [8726 register map](reu-registers.txt) — [reu.registers](https://www.zimmers.net/anonftp/pub/cbm/documents/chipdata/reu.registers), also from the Zimmers archive. No author is named in the file.
- For C128-specific DMA restrictions see Commodore's [1700/1750 RAM Expansion Module User’s Guide](https://www.zimmers.net/anonftp/pub/cbm/manuals/peripherals/1700re10.txt), section 5.4, transcribed by Frank Kontros for Project 64 in November 1997.

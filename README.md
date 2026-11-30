# CP/M Plus for the Commodore 128

An 80-column C128 system with the FastCPM console shortcuts, ZPM3 BDOS, BIOS R6 disk support and an optional RAM disk in internal banks 2 and 3. All boot images use the FastCPM command processor and utilities. Use the VDC display. A: follows the IEC unit selected by the C128 KERNAL, including a manual BASIC 7.0 boot such as `BOOT U9`. If the selected unit is 9, B: addresses unit 8. The same swap applies to C: or D: for units 10 or 11.

| Boot disk | Target hardware | RAM drives |
| --- | --- | --- |
| `build/standard.d64`, `build/standard.d71`, `build/standard.d81` | Stock 128 KiB C128, including machines with an REU | M: when an REU is present |
| `build/expanded.d64`, `build/expanded.d71`, `build/expanded.d81` | 256 KiB C128 with MMU-addressable banks 2 and 3 | N: in internal RAM and M: when an REU is present |

**Select the expanded image only on a machine with banks 2 and 3.** Its driver takes ownership of both banks at boot. An external REU alone calls for the standard image. The expanded driver preserves a recognized N: directory across reinitialization. Removing power loses its contents. Its 128 KiB hold 126 KiB of file data and 64 directory slots, one used for the volume label.

## Build and boot

On Linux, install GNU Make 4.3 or later, C and C++ compilers, ncurses development headers, ACME, GNU objcopy and Python 3.9 or later. From the Linux shell, Make compiles RunCPM and ctools. RunCPM executes the guest build script `bios/CZ.SUB`. RMAC/MAC assemble the BIOS, LINK builds the relocatable BIOS, GENCPM AUTO applies GENCPM.DAT, and ADDBIOS produces CPM+.SYS. The native ctools executable installs that file in a copy of the FastCPM D71. It runs offline. Every profile produces a D71 for a 1571 and a Commodore-format D81 for a 1581, with the same system, CP/M user areas, utilities and file attributes. Every profile also produces a single-sided D64 for a 1541. It includes the system, startup script, file utilities, both disk formatters and the tools selected by the hardware profile. The larger help files and additional utilities are available on D71 and D81. The stock D64 leaves 42 KiB free. Build output also includes a standalone `CPM+.SYS` and the guest build log under each profile directory.

```sh
make help
make -j2
x128 -default -80col -drive8type 1541 -drive8truedrive -8 build/standard.d64
x128 -default -80col -drive8type 1571 -drive8truedrive -8 build/standard.d71
x128 -default -80col -c128fullbanks -drive8type 1571 -drive8truedrive -8 build/expanded.d71
```

M: detects REU capacities from 128 KiB to 16 MiB. Run `make test-reu` to check all eight sizes. Add `-reu -reusize 512` to emulate a 512 KiB REU. At the A> prompt, use `DIR [SYS]` to list the system utilities. On the expanded image try `PIP N:DEMO.COM=A:PIP.COM[OR]`. The R option lets PIP read the system file. The system uses the R6 keyboard definitions assembled into the BIOS by ADDBIOS.

The D64 and D71 boot stub selects the IEC device in both SETLFS calls of the relocated C128 ROM loader. The D81 selects it in both disk-resident loader stages. Its reserved 5 KiB on cylinder 40 comes from the Commodore May 1987 system disk (uncompressed SHA-256 `5d803c0222f15cac76a6cfd7a2f15c2db13a99a5489cf1a0ebfb26a024b58819`). [Commodore D81](https://www.zimmers.net/anonftp/pub/cbm/demodisks/c128/cpm.622-5002336.d81.gz)

## Hardware options

Use `make image` to build one configuration. `BANK23=n` selects the stock machine and `BANK23=y` enables the internal N: RAM disk. `ACIA=n` is the default. With `ACIA=y`, set `ACIA_ADDR` to `de00` (the default), `df00` or `d700`. The image filename includes the active port.

```sh
make image BANK23=y ACIA=y ACIA_ADDR=d700
x128 -default -80col -c128fullbanks -acia1 -acia1mode 1 -acia1base 0xd700 \
    -drive8type 1571 -drive8truedrive -8 build/expanded-d700.d71
make test ACIA=y ACIA_ADDR=d700
```

Use `ZCCP=y` to boot the archived ZCPR-compatible command processor with Simeon Cran's ZPM3. For example, `make image BANK23=y ZCCP=y` builds all three media for the expanded C128. Startup loads the C128 80-column terminal definition and runs PROFILE.SUB on A:. The installation also works on a stock machine with no cartridge. The ZCCP images omit CONF.HLP and KEYFIG.HLP to make room for the installer and terminal tools.

For a battery-backed GeoRAM of at least 512 KiB, build with `GEORAM=y`. This assigns M: to GeoRAM and detects 512 KiB, 1 MiB, 2 MiB and 4 MiB cartridges. N: remains available with `BANK23=y`. A simultaneous SwiftLink requires `ACIA_ADDR=d700` because GeoRAM uses both cartridge I/O regions. At startup the BIOS checks the versioned signature. With a missing or mismatched signature it automatically formats M: by clearing its directory and then writing the signature. M: is available immediately. A matching signature preserves the existing volume. The 512 KiB layout has 506 KiB for files. An existing 512 KiB signature keeps this geometry on a larger cartridge. New larger volumes use the detected size and have 256 directory entries.

All three addresses assume a SwiftLink-compatible double-speed crystal. The BIOS provides a polled `6551` character device, initially at 9600 baud, 8N1. Assign it with `DEVICE AUXIN:=6551` and `DEVICE AUXOUT:=6551`. QTERM sets its own baud rate and installs its receive hook on entry. Run `QTERM` for terminal mode or pass a chat script. `INITACIA OFF` drops DTR, and `INITACIA` enables the interface again. ACIA images include the July 1990 QTERM 4.2g patch with the corrected erase-to-end-of-screen sequence. The build relocates the register accesses in QTERM and INITACIA together with the BIOS. The ACIA images omit INITDIR.COM to make room. The original utility is on `assets/cpmfast.d71`. The archived package includes a [QTERM manual](docs/QTERM.DOC) and [chat script reference](docs/QTCHAT.DOC).

**Use DE00 or D700 when an REU is installed.** A cartridge at DF00 shares hardware registers with the REU. The DF00 BIOS omits M: and the emulator test disables the REU. N: is independently selectable at every port.

## Formatting a 1581 disk

Both formatters and DISKINFO.COM are on every system disk. With the boot disk in IEC device 8 and a writable work disk in device 9, use one of these procedures. Formatting replaces the contents of the selected disk.

| Layout | CP/M procedure |
| --- | --- |
| Commodore | Run `FORMAT`, select drive B: and **Commodore 1581 (Double Sided)**, then confirm with `$`. If B: is already current, run `A:FORMAT`. |
| Gene Pizzetta | Run `FORMAT81 B:` and confirm with `$`. At the BIOS format prompt, select **1581 GP** with the horizontal cursor keys and press Return. Ctrl+Return locks the selection for that drive. |

The Commodore layout reserves space for its DOS structures. GP has 796 KiB for CP/M files. The BIOS distinguishes foreign MFM media at login and offers geometry choices when two formats match. The build patches FORMAT81 v1.1 to open the target drive's command channel before formatting and preserve the other drives' fast-mode flags.

## Integration choices

[MW0.9 research and integration notes](docs/mw09.md)

| Source | What the build uses |
| --- | --- |
| Commodore May 1987 | Banked CP/M BIOS interfaces, disk geometry and the original MAC/RMAC, LINK, GENCPM and ADDBIOS generation chain. The earlier 1985 and localized disks in the archive are comparison material. |
| Randy Winchester's BIOS R6 release 2 | 80-column configuration, drive table, official 1581 format and additional selectable disk formats, REU on M: and warm-start keyboard settings. See [the R6 notes](docs/BIOS-R6.DOC). |
| Linards Ticmanis's FastCPM | Fast console dispatch, VDC rendering and banked CCP backup from the 2022 integration. The original distribution D71 supplies its boot sector, command processor, utilities and file attributes. See [the original release notes](docs/CPMFAST.md). |
| Simeon Cran's ZPM3 | Banked and resident BDOS segments from the R6/ZPM tree. The default FastCPM CCP and the optional ZCPR startup both work on a bare 128 KiB system. |
| Maciej Witkowiak's banks 2/3 driver | Dedicated N: drive, independent of the REU vector. The 8502 transfers a 256-byte page by relocating stack page 1 and using PHA/PLA. It restores the stack, mapping and interrupt state. Formatting clears the 2 KiB directory. |

The BIOS sources descend from the historical checkout at `ea765e4`, including the R6 import at `c8f42f9` and FastCPM merge at `616c516`. The separate experimental branch at `650320a` tried using expansion banks for buffers. The expanded build dedicates them to N: instead. The POSIX build uses RunCPM `0d17e35` and ctools `9c0a0a2`. Copyright and attribution remain with the original authors.

The historical checkout includes Carsten Elton Sørensen's build repository at `bf6a9c4`. Its master branch combines the Ticmanis FastCPM changes with Kerberos SRAM support. Our boot template is byte-identical to its `releases/cpmfast.d71` (Git blob `af54c209b027492a35d25260a9abcd27428b911d`). Our build regenerates the BIOS and uses the integrated R6 and internal RAM drivers. [Upstream repository at the verified revision](https://github.com/csoren/c128cpm/tree/bf6a9c4498afe5ef50dce6ee124b65a02b75c117)

Both the initial backup of the command processor and its warm reload briefly reduce the common area from 8 KiB to 4 KiB. The BIOS copies 16 bytes at a time with maskable interrupts disabled, then restores the normal mapping and enables interrupts between chunks. In VICE the previous build entered the IM2 vector at $FDFD with $D506 equal to $09 during a warm reload (HL = $E033, DE = $0133). The emulator test now stops on that condition. [Original bug report](https://web.archive.org/web/20260223225000/https://c-128.freeforums.net/thread/915/0000-bios-bugs-finally-solved)

The 40-column driver was removed in R6. The packaged disk omits SCREEN40.COM. The D71 boot sector sends FastCPM's verify-setting command to the selected device, and the BIOS skips the VDC track/sector update on each transfer.

## Verification

Tests additionally need GNU objcopy and VICE x128 with C128 and drive ROMs. Set `X128` and `VICE_DATA` for a non-default installation. Tests operate on disposable copies. Failure output gives the directory containing the disks and monitor logs.

```sh
make test
make test-boot
make test-georam
make benchmark-ram
make benchmark            # 20 KiB file, FastCPM and both profiles
make benchmark KIB=24     # exceed the floppy data cache
make test-1581 D81=/path/to/c128-cpm.d81
make test-formats D81=/path/to/c128-cpm.d81
```

The standard test boots with two banks and the REU disabled. The expanded test uses four banks and a 512 KiB REU. It moves an 84,736-byte file through N: and a different file of the same name through M:, copies both to B: and compares the extracted bytes. A second expanded run disables the REU and verifies the file through N: alone. The optional 1581 test writes and reads a file on a copy of the official CP/M D81 as device 9. The reference from the sibling pico-1581 harness has SHA-256 `5d803c0222f15cac76a6cfd7a2f15c2db13a99a5489cf1a0ebfb26a024b58819`. Other selectable MFM geometries and physical expansion boards still need hardware or format-specific testing.

For a 720 KiB Amstrad PCW data disk, select **PCW 720K** with Right from Slicer and press Return. Both geometries match the sector inquiry. The PCW profile uses nine 512-byte sectors on each head, alternating heads for 160 logical tracks, with the first logical track reserved. Its 256-entry directory occupies four 2 KiB blocks. The sibling pico-1581 test boots a disposable copy of the standard D81, reads the JOYCE utilities disk as B: and compares the PIP copy of UTILS.TXT with the original. [JOYCE utilities disk](https://github.com/fdivitto/joyce-custom/blob/0ebcd9fa9eba034b853509e07def0960f2109c01/share/utils.dsk)

See [buffer configuration and benchmark results](docs/performance.md).

The VICE serial test runs INITACIA, has QTERM send and match a byte in a chat script, then uses the CP/M AUX assignments to echo a second byte. It checks both bytes on the host. The ordinary character path in the console now draws printable bytes directly, and the printer returns readiness status for IEC devices 4 and 5.

### Additional 1581 reference disk

XmikeX's 2018 ZPM3 BootDisk V6.2b provides an independent ZPM3/ZCCP system for an 80-column C128, a 1581 and a 16 MiB REU. Its archive includes instructions for patching the REU size. The original boots to interactive date entry in VICE with unit 8 set to a true-drive 1581 and `-reu -reusize 16384`. [Release and download](https://csdb.dk/release/?id=171699)

Run `make test-1581 D81=/path/to/zpm3.16mREU.d81` to test our BIOS against its disk. The test recognizes the original image by SHA-256, reads its FORMAT81.COM, and compares the bytes with our archived copy. Its directory is full, so the test frees space on the temporary D81 before the 12 KiB write/read check. This interoperability test boots our stock system from A: and mounts the reference on B:.

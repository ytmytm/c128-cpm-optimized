# CP/M Plus for the Commodore 128

Boot a Commodore 128 into an 80-column CP/M system with Linards Ticmanis's FastCPM console improvements, Randy Winchester's R6 disk support and Simeon Cran's ZPM3 BDOS. The disks run with the stock C128 ROM. The separate [ROM companion](https://github.com/ytmytm/c128-z80-rom-optimized) accelerates the 80-column terminal further. [First release notes](RELEASE-NOTES.md) · [Improvements and their origins](docs/improvements.md)

See the [integration report](docs/bios-optimization-integration.md) for selected flags and current measurements, [before/after assembly](docs/bios-optimization-changes.md) for code and cycle costs, and the [earlier merge review](docs/bios-optimization-review.md) for the original research decision.

## Performance highlights

Measured on PAL VICE x128 3.8 r44935, 80 columns, 16 KiB VDC and matched true-drive 1581s. Times include program loading, command processing and I/O, in seconds **first / repeated**. Stock is official Commodore CP/M 3.0, 28 May 1987 (622-5002336). Stock, ours and the speedup column use the original ROM; the last column shows the additional optimized-ROM effect.

| Workload | Stock, seconds | Ours, seconds | Speedup over stock | Ours + optimized ROM, seconds |
| --- | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | 22.91 / 25.41 | 19.93 / 20.56 | 1.15× / 1.24× | 19.97 / 20.56 |
| Turbo Pascal compile/run | 21.05 / 23.51 | 17.66 / 18.29 | 1.19× / 1.28× | 17.63 / 18.25 |
| WordStar edit/save | 41.00 / 46.06 | 33.20 / 36.92 | 1.24× / 1.25× | 32.92 / 36.62 |
| TYPE README.TXT [NOPAGE] | 42.39 / 44.98 | 24.92 / 25.19 | 1.70× / 1.79× | 24.03 / 24.22 |

The seven selected BIOS optimizations also reduce these runtime costs relative to the **same BIOS with all seven OPT_* flags off**, holding the original ROM fixed. These are incremental gains, separate from the stock-system comparison above. Runtime tests use a true-drive 1571 boot disk; RAM-read rows show the first verified 20 KiB grouped read.

| Workload | Flags off, cycles | Default flags on, cycles | Fewer cycles |
| --- | ---: | ---: | ---: |
| 1,024 console characters | 2,011,342 | 1,855,322 | 7.8% |
| GeoRAM M: grouped read | 1,272,051 | 1,101,917 | 13.4% |
| Internal N: grouped read | 1,316,937 | 1,097,933 | 16.6% |

The application inputs are fixed, including a frozen README for TYPE. Our eight application/ROM combinations and all four flag/ROM file-benchmark combinations reproduced their cycle counts exactly on repeat. Results depend on the workload and disk rotation; the full report includes small regressions too. [Workloads, all ROM/reference-system comparisons, exact cycles and image hashes](docs/bios-optimization-integration.md)

## Choose a boot disk

| C128 hardware | 1541, single-sided | 1571, double-sided | 1581, 3½-inch |
| --- | --- | --- | --- |
| Stock 128 KiB, with or without an REU | `standard.d64` | `standard.d71` | `standard.d81` |
| 256 KiB with internal MMU banks 2 and 3 | `expanded.d64` | `expanded.d71` | `expanded.d81` |

Use **standard** for a stock machine even if it has a large external REU. **Expanded** takes ownership of internal banks 2 and 3 for drive N:. D71 and D81 contain the full utility set for the selected profile. D64 carries the system, startup files, core utilities and both 1581 formatters in a smaller file set.

Select the 80-column display, insert the disk and boot the C128. To start from IEC device 9, enter `BOOT U9` in BASIC 7.0. The same image boots from the selected device and presents it as A:. For example, when device 9 boots as A:, device 8 becomes B:. The loader and BIOS support units 8–11. The automated boot test executes a CP/M transient from each disk format on units 8, 9 and 10. At the CP/M prompt, `DIR [SYS]` lists system utilities.

## Build on Linux

Install GNU Make 4.3 or later, C and C++ compilers, ncurses development headers, ACME, GNU objcopy and Python 3.9 or later. The disk build runs offline with the source tree and its bundled tools.

```sh
make help
make -j2                      # all six default boot disks in build/
make -j2 family               # complete eight-variant family, 24 boot disks
make image                    # standard profile, all three disk formats
x128 -default -80col -drive8type 1571 -drive8truedrive -8 build/standard.d71
```

Make builds RunCPM and ctools on the host. RunCPM runs the original RMAC/MAC, LINK, GENCPM and ADDBIOS toolchain via `bios/CZ.SUB`. The build installs the resulting `CPM+.SYS` into the FastCPM template and generates the other two media. The standalone system file and build log are in each profile's build directory.

`make family` builds the complete release family below. Each name has `.d64`, `.d71` and `.d81` versions in `build/` (24 disks total):

| Hardware | FastCPM CCP + ZPM3 | ZCCP/Z-System + ZPM3 |
| --- | --- | --- |
| Stock C128, REU M: | `standard` | `standard-zccp` |
| Stock C128, REU M:, SwiftLink at D700 | `standard-d700` | `standard-d700-zccp` |
| 256 KiB C128, REU M:, internal N: | `expanded` | `expanded-zccp` |
| 256 KiB C128, REU M:, internal N:, SwiftLink at D700 | `expanded-d700` | `expanded-d700-zccp` |

The family target selects these fixed variants, with the default 58K layout and REU driver. Use `make image` for other configurations. Every ZCCP disk includes the ZCPR 3.3-compatible command processor, environment installer, startup alias, LOADSEG and the C128 terminal definition; D81 also supplies DIFF and SETPTH10. `make test-family` boots all 24 disks and checks the installed terminal record and Z-System CPU-speed field on the ZCCP variants. Plain `make` continues to build both profiles with the selected configuration flags.

## Configure an image

| Make option | Effect |
| --- | --- |
| `BANK23=y` | Build the expanded profile. The default hybrid N: driver uses the 8502 for bank-0 buffers and Z80 copies for eligible bank-1 buffers. N: holds 126 KiB of file data and can coexist with M:. |
| `GEORAM=y` | Use a 512 KiB, 1 MiB, 2 MiB or 4 MiB GeoRAM for M:. The default M: driver detects REUs from 128 KiB to 16 MiB and triggers DMA on the 8502 at 1 MHz. |
| `ACIA=y ACIA_ADDR=de00` | Include the SwiftLink-compatible 6551 driver, QTERM and INITACIA. Select `de00` (default), `df00` or `d700`. |
| `ZCCP=y` | Boot the ZCPR 3.3-compatible ZCCP, load the C128 terminal definition and run PROFILE.SUB. D81 also includes DIFF 3.0. The default uses the FastCPM command processor. Both use ZPM3 BDOS. |
| `REU_MOVE=y` | Experimental REU-assisted interbank MOVE, disabled by default. Fresh REUs of at least 512 KiB reserve 64 KiB outside M:. Incompatible with GeoRAM and ACIA at DF00. |
| `TPA60=y` | Select the 60K GENCPM layout. The default 58K layout has a faster common-memory console path and more floppy data buffers. |

The six switches default to `n`. For example, these commands build a stock SwiftLink system and a four-bank system with battery-backed GeoRAM, serial and ZCCP.

```sh
make image ACIA=y                         # build/standard-de00.d64, .d71, .d81
make image BANK23=y GEORAM=y ACIA=y ACIA_ADDR=d700 ZCCP=y
# build/expanded-d700-geo-zccp.d64, .d71, .d81
```

**D81 applications.** The 1581 images additionally include Turbo Pascal 3.00A with its compiler/installer files, WordStar 3.00 with overlays, Microsoft BASIC-80 5.21, selected XmikeX utilities and `README.TXT`. Turbo Pascal and WordStar are configured for C128 ADM-31 output. Run `TYPE README.TXT [NOPAGE]` for the tool guide and a repeatable text/scrolling workload. D64/D71 retain their smaller utility sets. The additional tools cover text search/sorting, checksums, legacy archives, uuencoding and Commodore/MS-DOS file transfer. [Application origins](assets/d81/ORIGINS.md)

In the Turbo Pascal editor, press **Ctrl-K, then D** to return to its main menu, **S** to save the source to disk, and **Q** to exit to CP/M (**E** resumes editing). Ctrl-K D alone leaves the edits in memory without saving them. [Turbo Pascal 3.0 manual, editor commands](https://bitsavers.trailing-edge.com/pdf/borland/turbo_pascal/Turbo_Pascal_Version_3.0_Reference_Manual_1986.pdf#page=44)

VDE 2.66 uses WordStar-style commands: **Ctrl-K S** saves and continues editing, **Ctrl-K X** saves and exits to CP/M, **Ctrl-K Q** quits without saving, and **Ctrl-K D** saves and loads another file. Press Ctrl-K, release Ctrl, then press the second letter. [VDE 2.66 quick reference](https://www.vektor-06c.ru/upload/iblock/1eb/vovcxalwulizp61m63kjg2ip995326z7/VDE266.QRF)

**RAM disks.** On GeoRAM, startup formats the directory of a cartridge with a missing or mismatched signature. A recognized signature preserves the volume across cold boots, including an existing 512 KiB layout on a larger cartridge. Internal N: preserves a recognized directory on reinitialization and loses its contents when power goes away. The standard and expanded default profiles both use two floppy directory buffers and twenty data buffers. [Buffer tuning and RAM transfer measurements](docs/performance.md)

**Optional REU MOVE.** Use `make image REU_MOVE=y` (or add `BANK23=y`) to build `standard-reumove` / `expanded-reumove` images. Normal builds retain full M: capacity on fresh media and include no REU MOVE acceleration code. The benefit depends on the program: sequential 128-byte reads use MOVE often, whereas PIP's grouped transfers largely bypass it. Existing full-capacity volumes are never shrunk. Both builds recognize an existing reserved-layout volume and preserve its files and smaller geometry; turning the option off does not automatically reclaim its 64 KiB. Older BIOS releases may not recognize this experimental label. [Frequency and measured benefit](docs/bios-path-research.md#reu-move-frequency-and-default-policy)

**RAM preload scripts on D81.** From user 0, run `SUBMIT RAM512` for a 512 KiB REU/GeoRAM, `SUBMIT RAMBIG` for a volume of at least 1 MiB, or `SUBMIT RAMN128` for internal N:. The scripts copy selected programs from A:, then use `SETDEF M:,*,A:` (or N:) to search RAM before the current drive and A:. ZCCP builds also set their Z-System path with SETPTH10. The working drive stays unchanged. Scripts refresh named files and preserve other GeoRAM files; they require enough free space and never format the volume. [Contents, capacity and overlay handling](docs/ram-cache.md)

**Serial.** GeoRAM occupies both cartridge I/O regions, so use `d700` for a simultaneous ACIA. Use `de00` or `d700` with an REU. The `df00` ACIA build omits REU M:. All addresses assume the SwiftLink double-speed crystal. The BIOS starts at 9600 baud, 8N1. Use `DEVICE AUXIN:=6551` and `DEVICE AUXOUT:=6551` for CP/M AUX, or run `QTERM` directly. ACIA-enabled D71 and D81 images include the corrected QTERM and INITACIA for the selected address. The QTERM receive hook also supports the lower TPA left by SUBMIT. `INITACIA OFF` drops DTR and `INITACIA` enables the interface again. [QTERM manual](docs/QTERM.DOC) · [Chat scripts](docs/QTCHAT.DOC)

**Transient program space.** The 60K configuration gives a program starting at $0100 61,184 bytes below resident BDOS. With ZCCP the installed environment takes another 1 KiB. The default layout offers better compatibility for programs that access BIOS data directly. [60K compatibility and measurements](docs/mw09.md#60-kib-tpa)

## Select runtime optimizations

The recommended runtime paths default to `y`. Each accepts `y` or `n`:

| Switch | Enabled path | Conditions |
| --- | --- | --- |
| `OPT_CONST` | Common keyboard state and empty-poll shortcut | All profiles; KEYFIG/CONF compatibility checked |
| `OPT_AUXIST` | Direct status dispatch for an ACIA-only AUX vector | ACIA builds; mixed vectors retain scanning |
| `OPT_GEORAM` | Direct 8502 bank-0 and native Z80 bank-1/MULTIO | GeoRAM builds; 60K omits the native common engine |
| `OPT_BANK23` | Hybrid N: with forward sectors | Expanded builds; 60K retains forward 8502 transfers |
| `OPT_MOVE_LDI` | Bank-1 staged copies in sixteen-LDI bursts | 58K only; 60K retains LDIR to preserve resident space |
| `OPT_ADM31` | Literal-base default terminal entry | The general public ADM31 entry remains available |
| `OPT_PRINTER` | Shorter dispatch to the IEC printers | Removes thirteen banked code bytes |

For example, `make family OPT_MOVE_LDI=n` rebuilds the release family without that helper. Flags stage selected patches into private build sources; they do not edit `bios/`. Changing them rebuilds the existing image names. Each build records requested flags and applied patches in `build/<variant>/optimizations.json`, effective equates in `CXEQU.LIB`, and assembler listings in `listings/`. Keep different configuration builds sequential and copy images before comparative tests.

`REU_MOVE` remains a separate opt-in, default `n`, reserving 64 KiB on eligible fresh REUs. GCR endpoints, OUTI, fixed-sector LDI, twenty-buffer GeoRAM, UART bypass, directory initialization and boot packing remain outside the selected defaults. [Before/after code and cycle costs](docs/bios-optimization-changes.md)

`make test-optimizations` runs the functional matrix with the original and public optimized U35 ROM from the companion project. `make benchmark-optimizations OPT_STATE=on` (then `off`) measures both configurations with both ROMs; preserve results under `build/optimization-validation/`. `make benchmark-apps` now pairs every BASIC/Pascal/WordStar/TYPE workload and each OS with both ROMs (`ROM_PAIR=n` selects only the original). `TEST_ROM=/path/to/U35.bin` selects a ROM for individual VICE test/benchmark targets; explicitly selected fixture ROMs take precedence.

## Formatting a 1581 disk

Both formatters and DISKINFO.COM are on every system disk. With the boot disk in IEC device 8 and a writable work disk in device 9, use one of these procedures. Formatting replaces the contents of the selected disk.

| Layout | CP/M procedure |
| --- | --- |
| Commodore | Run `FORMAT`, select drive B: and **Commodore 1581 (Double Sided)**, then confirm with `$`. If B: is already current, run `A:FORMAT`. |
| Gene Pizzetta | Run `FORMAT81 B:` and confirm with `$`. At the BIOS format prompt, select **1581 GP** with the horizontal cursor keys and press Return. Ctrl+Return locks the selection for that drive. |

The Commodore layout reserves space for its DOS structures. GP has 796 KiB for CP/M files. The BIOS distinguishes foreign MFM media at login and offers geometry choices when two formats match. The build patches FORMAT81 v1.1 to open the target drive's command channel before formatting and preserve the other drives' fast-mode flags.

On an empty disk the Commodore layout offers 790 KiB. GP formats 6.5% sooner in the measured VICE setup, while the Commodore layout completed the 32 KiB PIP write 4.1% sooner. For Amstrad PCW 720K media, select **PCW 720K** in the BIOS geometry selector (Right from Slicer). [1581 format measurements](docs/performance.md#commodore-and-gene-pizzetta-1581-formats) · [PCW interoperability test](docs/improvements.md#1581-and-foreign-disks)

## ROM companion project

Modified ROMs, original CXROM sources, EPROM packaging and ROM-specific tests are maintained in [c128-z80-rom-optimized](https://github.com/ytmytm/c128-z80-rom-optimized). This repository builds and distributes CP/M disk images only; the original C128 ROM remains supported. The companion builds regional 16/32 KiB ROMs and keeps private 64 KiB inputs and outputs out of its public release.

The companion ROM is a recommended optional upgrade for faster 80-column terminal operations. Its gains are independent of the disk BIOS improvements. Functional checks and performance workloads run with both ROMs. Headline disk-BIOS speedups hold the original ROM fixed; paired results show the additional ROM effect separately. ROM implementation and VDC-specific measurements remain in the companion project.

## Hardware test status

The patched ROM has been tested successfully with stock CP/M on a physical C128. A startup hang/reset on a 256 KiB SRAM C128 was traced to the first 8502-to-Z80 return. Setting $D030 to zero immediately before switching back resolved the hardware test for both standard D64 and D71. The fix is included in both BIOS profiles. The owner subsequently confirmed that the current expanded-d700 images work on the same physical C128. The 8502 still selects its command-specific speed on entry, and the accelerated XMOVE remains enabled. [Hardware report and resolution](docs/cpu-startup.md#hardware-confirmed-cpu-return-fix)

### Remaining hardware validation

The owner has confirmed startup of the current images on IEC 8. Physical boot from another unit remains pending. The emulator suite covers units 8, 9 and 10. The next comparison is the same image on unit 10 using Servant's C=+0 or BASIC BOOT U10.

Further physical reports can validate file transfers through M:/N:, GeoRAM persistence across power cycles, QTERM/AUX transfers and formatting/remounting both 1581 layouts. These workloads have emulator coverage. The proposed VDC display-origin scrolling remains a documented future experiment. It is outside the first-release implementation.

## Verification and credits

`make test` boots the two profiles in VICE x128 and exercises the console, printer and disk drivers. `make test-boot` checks the media and IEC units. Use `make test-reu`, `make test-georam` and `make test ACIA=y ACIA_ADDR=d700` for expansion hardware. `make test-qterm-irq ACIA=y ACIA_ADDR=d700` also checks receipt from both memory banks. For the private dual-bank ROM and The Servant 4.85 startup paths, run `make test-servant`. It checks menu and BASIC boots on units 8 and 10 with randomized RAM and ACIA at $D700. The first run downloads the public Servant ROM and needs curl. [Private ROM and Servant setup](docs/cpu-startup.md#private-rom-and-the-servant-regression-setup)

For an independent CPU-handoff check, use `make test-startup-kernal64 KERNAL64_LIB=/path/to/kernal64/lib` or `make test-startup-z64k Z64K_JAR=/path/to/Z64K.jar`. These use the local private C128 ROM and Servant menu boot. [Emulator setup and scope](docs/cpu-startup.md#alternative-emulator-startup-checks)

`make benchmark-apps ROM_PAIR=y` times BASIC-80, Turbo Pascal, WordStar and TYPE on stock Commodore CP/M, reference ZPM and our BIOS with both original and optimized ROMs. `make test-diff ZCCP=y` verifies identical files and byte-difference offsets with DIFF. `make test-toolkit` checks text processing, checksum output, stored ZIP extraction and PMA/uu round trips on temporary D81s. `make test-media-contents ACIA=y ACIA_ADDR=d700` verifies D71/D81 file preservation, application additions and free space. `make test-app-basic D81=/path/to/zpm3.16mREU.zip` runs BASIC-80 arithmetic and disk write/readback against our BIOS. [Application inventory and results](docs/application-testing.md) · [D81 toolkit and application TODO](TODO.md)

ROM/VDC regressions run in the companion project. Run `make help` for the remaining targets. VICE tests require C128 and drive ROMs and operate on temporary disk copies. [Performance tests](docs/performance.md) · [ROM companion](docs/z80-rom.md) · [Further Z80 BIOS optimization research](docs/z80-bios-research.md)

This project builds on Commodore's May 1987 system and Maciej Witkowiak's earlier R6/FastCPM integration. The FastCPM disk template matches the one preserved by Carsten Elton Sørensen. The improvements register credits individual drivers, utilities, reports and local fixes and records how each was verified. [Historical build repository](https://github.com/csoren/c128cpm/tree/bf6a9c4498afe5ef50dce6ee124b65a02b75c117) · [Origins and verification](docs/improvements.md)
### Additional 1581 reference disk

XmikeX's 2018 ZPM3 BootDisk V6.2b provides an independent ZPM3/ZCCP system for an 80-column C128, a 1581 and a 16 MiB REU. Its archive includes instructions for patching the REU size. The original boots to interactive date entry in VICE with unit 8 set to a true-drive 1581 and `-reu -reusize 16384`. [Release and download](https://csdb.dk/release/?id=171699)

Run `make test-1581 D81=/path/to/zpm3.16mREU.d81` to test our BIOS against its disk. The test recognizes the original image by SHA-256, reads its FORMAT81.COM, and compares the bytes with our archived copy. Its directory is full, so the test frees space on the temporary D81 before the 12 KiB write/read check. This interoperability test boots our stock system from A: and mounts the reference on B:.

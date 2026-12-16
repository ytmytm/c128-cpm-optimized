# CP/M Plus for the Commodore 128

A faster, ready-to-boot CP/M system for the **Commodore 128**, supplied as **D64, D71 and D81** disk images. It combines FastCPM's fast 80-column console, Winchester R6 disk support and ZPM3 BDOS with additional performance and reliability fixes. It runs with the **original C128 ROM**.

Compared with Commodore's CP/M and the older FastCPM/R6/ZPM releases, this integration adds:

- Faster console handling, memory copies and RAM-disk transfers, with tuned disk buffers.
- Booting from IEC units **8–11**, with the selected boot disk always becoming A:.
- **REU or battery-backed GeoRAM on M:** and optional **internal banks 2/3 on N:**.
- Optional **SwiftLink-compatible ACIA at DE00, DF00 or D700**, with corrected QTERM.
- Both **Commodore and Gene Pizzetta 1581 formats**, PCW 720K support and disk/interrupt/banking fixes.
- Optional **ZCCP/Z-System**, plus a D81 toolkit and scripts to run frequently used programs from RAM.

[Release notes](https://github.com/ytmytm/c128-cpm-optimized/releases) · [Every improvement, its source and verification](docs/improvements.md) · [VDC demo slideshow](docs/demo.md)

## Measured speedups

Times are seconds, including program loading and I/O. Speedups compare against official Commodore CP/M 3.0 (28 May 1987, 622-5002336) with the original ROM. **Ours** uses the default standard build and original ROM; **ours + ROM** adds the optional optimized ROM.

| Workload | Speedup: ours | Speedup: ours + ROM | Stock (s) | Ours (s) | Ours + ROM (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | **1.24×** | **1.24×** | 25.41 | 20.56 | 20.56 |
| Turbo Pascal compile/run | **1.28×** | **1.29×** | 23.51 | 18.29 | 18.25 |
| WordStar edit/save | **1.25×** | **1.26×** | 46.06 | 36.92 | 36.62 |
| TYPE text/scrolling | **1.79×** | **1.86×** | 44.98 | 25.19 | 24.22 |

Measured in emulated PAL time on VICE x128 3.8 r44935, 80 columns, 16 KiB VDC and matched true-drive 1581s. These are workload-specific emulator results. [Method, cycles, ZPM comparison and paired-ROM results](docs/bios-optimization-integration.md). The optional [optimized C128 ROM](https://github.com/ytmytm/c128-z80-rom-optimized) provides a separate improvement, particularly for screen output.

![C128 CP/M: D81 boot, REU preload, Pascal, WordStar and SwiftLink](docs/images/c128-cpm-demo.gif)

## Install and boot

Use release images or download `c128-cpm-disk-images` from a successful GitHub Actions build.

Choose `.d64` for a 1541, `.d71` for a 1571, or `.d81` for a 1581. Write the image to a matching floppy or mount it in a drive emulator.

| Machine | Image name, before the extension |
| --- | --- |
| Stock 128 KiB C128, optional REU/GeoRAM M: | `standard` |
| 256 KiB C128, internal banks 2/3 as N:, optional REU/GeoRAM M: | `expanded` |
| Either profile with SwiftLink at DE00 or D700 | Add `-de00` or `-d700` |
| Any of these with ZCCP/Z-System | Add `-zccp` after any address suffix |

For example, choose `standard.d81` or `expanded-d700-zccp.d71`. **Use standard on a 128 KiB machine.** Expanded assumes banks 2 and 3 are present and can hang without them.

**M:** uses either **REU or GeoRAM**. The default family supports REU; for GeoRAM build with `make image GEORAM=y` (image names include `-geo`). **Expanded** additionally provides **N:** using internal banks 2/3 on a **256 KiB C128**. This does not exclude REU/GeoRAM: **M: and N: can be used together**. Add `BANK23=y` to a GeoRAM build for both disks. An external REU/GeoRAM alone does not require expanded. [Build options and compatible ACIA addresses](docs/building.md#configure-an-image).

Select the **80-column display**, mount the disk and enter `BOOT` in BASIC 7.0, or `BOOT U10` for unit 10. Use `DIR [SYS]` to list system utilities. Startup is hardware-confirmed on unit 8; other units have emulator coverage.

The BIOS swaps the boot unit with #8; it does not shift the other devices or skip absent ones:

| Boot command | A: | B: | C: | D: |
| --- | --- | --- | --- | --- |
| `BOOT` (unit 8) | #8 | #9 | #10 | #11 |
| `BOOT U9` | #9 | #8 | #10 | #11 |
| `BOOT U10` | #10 | #9 | #8 | #11 |
| `BOOT U11` | #11 | #9 | #10 | #8 |

For example, without a device #9, B: still refers to #9.

## Tools and RAM disks

**D81** includes Turbo Pascal 3.00A, WordStar 3.00, BASIC-80 (`MBASIC`), VDE, text/archive/transfer utilities and a `README.TXT` guide. Serial builds include QTERM. **D71** carries the system utilities; **D64** is the smaller core set. Run `TYPE README.TXT [NOPAGE]` on D81 for the full tool guide.

From user area 0 on the D81, preload programs into RAM:

| Command | Destination |
| --- | --- |
| `SUBMIT RAM512` | M:, 512 KiB REU/GeoRAM volume |
| `SUBMIT RAMBIG` | M:, volume of at least 1 MiB |
| `SUBMIT RAMN128` | N:, internal banks 2/3 |

The scripts copy tools using RAM-resident PIP and set RAM-first search paths. Existing unrelated files are preserved. GeoRAM retains recognized volumes across boots; an unrecognized signature initializes its directory. [Capacity, free-space requirements and overlays](docs/ram-cache.md).

### Editor essentials

Press **Ctrl-K**, release Ctrl, then press the second letter.

| Editor | Save and keep editing | Save and exit | Exit without saving |
| --- | --- | --- | --- |
| WordStar / VDE (`WS file.txt` / `VDE file.txt`) | Ctrl-K S | Ctrl-K X | Ctrl-K Q |
| Turbo Pascal (`TURBO`, then W/E) | Ctrl-K D, then S, then E | Ctrl-K D, then S, then Q | Ctrl-K D, then Q; decline a save prompt if shown |

Turbo Pascal's **Ctrl-K D only returns to the menu**; use **S** to save. VDE's Ctrl-K D saves and loads another file.

### ACIA / SwiftLink essentials

The original **CMD SwiftLink-232 defaults to $DE00**; $DF00 is its alternative hardware setting. Match the image to the address actually decoded by your interface:

| ACIA address | Build command | Example output |
| --- | --- | --- |
| **$DE00** (original SwiftLink default) | `make image ACIA=y ACIA_ADDR=de00` | `build/standard-de00.d81` |
| **$DF00** (relocated interface) | `make image ACIA=y ACIA_ADDR=df00` | `build/standard-df00.d81` |
| **$D700** (C128-specific relocation/internal interface) | `make image ACIA=y ACIA_ADDR=d700` | `build/standard-d700.d81` |

Add `BANK23=y` for expanded hardware or `ZCCP=y` for Z-System. Each command produces all three disk formats; both `-de00` and `-d700` variants are in the default family. `make image ACIA=y` selects DE00; plain `standard`/`expanded` images have **ACIA disabled**.

The build configures the BIOS, QTERM and INITACIA together; it does **not** change the hardware address. D700 requires an interface already decoding D700 (a hardware modification on an original SwiftLink). The driver expects the SwiftLink double-speed crystal. With REU use DE00 or D700; with GeoRAM use D700. DF00 disables REU M:. [CMD hardware instructions](https://retro-bobbel.de/zimmers/cbm/manuals/cmd/CMD-SwiftLink-232.pdf#page=4) · [D700 developer notes](https://groups.google.com/g/comp.sys.cbm/c/38bqCri1DqQ).

Run **`QTERM`** for the serial terminal. In this C128 version, commands start with **Ctrl-O**, followed by:

| Key | Action |
| --- | --- |
| `?` | Show help |
| `B` | Set baud/format, e.g. `9600 8N1` |
| `Q` | Return to CP/M |
| `,` | Hang up by briefly dropping DTR |

For CP/M programs using AUX, run `DEVICE AUXIN:=6551` and `DEVICE AUXOUT:=6551`; the BIOS defaults to **9600 baud, 8N1**. `INITACIA` enables the interface; `INITACIA OFF` drops DTR. QTERM uses its own serial driver. [Serial setup](docs/building.md#configure-an-image) · [QTERM commands](docs/QTERM.DOC).

## Build on Linux

Install GNU Make ≥4.3, C/C++ compilers, ncurses headers, ACME, GNU binutils, Git and Python ≥3.9. On Debian/Ubuntu:

```sh
sudo apt-get install build-essential libncurses-dev acme binutils git python3
make help
make -j2             # default family: 36 boot disks in build/
```

`make family` builds the same set: standard/expanded, no ACIA/DE00/D700, ordinary CCP/ZCCP, each as D64/D71/D81. DF00 remains a custom build.

For a custom image, for example:

```sh
make image BANK23=y GEORAM=y ACIA=y ACIA_ADDR=d700 ZCCP=y
```

Bundled RunCPM and ctools run the original CP/M toolchain; no emulator or ROM is needed. Recommended `OPT_*` flags default to `y` and accept `n`. [Detailed build guide: every y/n option, defaults, combinations and examples](docs/building.md#configure-an-image). GitHub Actions **builds images only** and uploads them with checksums.

## Technical documentation

- [Release notes](https://github.com/ytmytm/c128-cpm-optimized/releases) and [improvements with attribution](docs/improvements.md)
- [Before/after assembly, instruction cycles and rationale](docs/bios-optimization-changes.md)
- [Measurements and optimization acceptance](docs/bios-optimization-integration.md) · [buffer tuning and disk formats](docs/performance.md)
- [Hardware startup fixes](docs/cpu-startup.md) · [release tests](docs/release-testing.md) · [application coverage](docs/application-testing.md) · [remaining work](TODO.md)

## Sources and manuals

Built on work by Commodore, Linards Ticmanis (FastCPM), Randy Winchester (R6), Simeon Cran (ZPM3), Maciej Witkowiak and the authors credited in the [improvements register](docs/improvements.md) and [application origins](assets/d81/ORIGINS.md).

- [Historical C128 CP/M sources and releases](https://github.com/csoren/c128cpm) · [earlier local integration](https://github.com/ytmytm/c128cpm)
- [XmikeX's ZPM3 BootDisk V6.2b](https://csdb.dk/release/?id=171699) — reference system and source of selected utilities
- [CP/M Plus command reference](https://www.cpm.z80.de/manuals/cpm3-cmd.pdf) · [FastCPM notes](docs/CPMFAST.md) · [R6 notes](docs/BIOS-R6.DOC)
- [Turbo Pascal 3 manual](https://bitsavers.trailing-edge.com/pdf/borland/turbo_pascal/Turbo_Pascal_Version_3.0_Reference_Manual_1986.pdf) · [WordStar 3 manual](https://www.bitsavers.org/pdf/microPro/Wordstar_3.0/Wordstar_3.0_Reference_Manual_May81.pdf) · [VDE 2.66 quick reference](https://www.vektor-06c.ru/upload/iblock/1eb/vovcxalwulizp61m63kjg2ip995326z7/VDE266.QRF)
- [QTERM manual](docs/QTERM.DOC) · [QTERM chat scripts](docs/QTCHAT.DOC) · [optional optimized-ROM project](https://github.com/ytmytm/c128-z80-rom-optimized)

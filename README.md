# CP/M Plus for the Commodore 128

I built this version of **CP/M Plus for the Commodore 128** around FastCPM's 80-column console, Winchester R6 disk support and Simeon Cran's ZPM3 BDOS. It runs on the original C128 ROM. My BIOS changes speed up console output, memory copies and RAM-disk transfers, and tune the floppy cache for repeated reads.

- **Boot from any IEC drive 8–11.** The boot disk becomes A:.
- The **M:** driver automatically detects the size of an REU (128 KiB–16 MiB) or GeoRAM (512 KiB–4 MiB). Choose the matching driver in the filename.
- **N:** uses internal banks 2 and 3 on a 256 KiB C128. You can use M: and N: together.
- For **serial I/O**, use an internal SwiftLink-compatible ACIA at `$D700` or an external SwiftLink-232 at `$DE00` or `$DF00`. Serial images include QTERM.
- On a **1581**, use FORMAT for Commodore disks or FORMAT81 for Gene Pizzetta’s layout. The BIOS also supports PCW 720K disks.

For faster 80-column output and scrolling, I also offer an optional [optimized C128 ROM](https://github.com/ytmytm/c128-z80-rom-optimized).

[Release notes](https://github.com/ytmytm/c128-cpm-optimized/releases) · [Every improvement, its source and verification](docs/improvements.md) · [VDC demo slideshow](docs/demo.md)

## Measured speedups

I compared the 128 KiB REU build with Commodore CP/M 3.0 (28 May 1987, disk 622-5002336) on an emulated 128 KiB C128 with no cartridge attached. The first speedup uses the original ROM. The second includes the ROM upgrade. Both use the same stock baseline.

| Workload | CP/M speedup | With [optimized ROM](https://github.com/ytmytm/c128-z80-rom-optimized) | Stock (s) | Optimized CP/M (s) | CP/M + [optimized ROM](https://github.com/ytmytm/c128-z80-rom-optimized) (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | **1.24×** | **1.24×** | 25.41 | 20.56 | 20.56 |
| Turbo Pascal compile/run | **1.28×** | **1.29×** | 23.51 | 18.29 | 18.25 |
| WordStar edit/save | **1.25×** | **1.26×** | 46.06 | 36.92 | 36.62 |
| TYPE text/scrolling | **1.79×** | **1.86×** | 44.98 | 25.19 | 24.22 |

Times include loading and I/O in emulated PAL seconds on VICE x128 3.8 r44935, with 80 columns, 16 KiB VDC and matched true-drive 1581s. [Method, cycles, ZPM comparison and paired-ROM results](docs/bios-optimization-integration.md)

![C128 CP/M: D81 boot, REU preload, Pascal, WordStar and SwiftLink](docs/images/c128-cpm-demo.gif)

## Install and boot

Download a [release image](https://github.com/ytmytm/c128-cpm-optimized/releases/latest) and mount it in a drive emulator or write it to a floppy.

**For a stock C128 with a 1581, start with `128k-reu.d81`.** It works without a RAM cartridge. For a 1541 or 1571, change the extension to `.d64` or `.d71`.

Read the filename from left to right, for example **`256k-georam-d700-zccp.d81`**.

| Part | Choose for your machine |
| --- | --- |
| `128k` or `256k` | Internal RAM. Use `256k` only with physical banks 2 and 3 for N:. An external cartridge alone still uses `128k`. |
| `reu`, `georam` or `no-m` | M: driver. Pick `reu` for an REU or no cartridge. Pick `georam` for GeoRAM. Only `no-m-df00` disables M:. |
| Optional `-de00`, `-df00` or `-d700` | Match your ACIA address. Omit for no serial driver. REU allows DE00 or D700. GeoRAM allows D700 only. |
| Optional `-zccp` | ZCCP with the Z-System environment. Omit for the FastCPM command processor. Both use ZPM3. |
| `.d64`, `.d71` or `.d81` | 1541, 1571 or 1581 respectively. D81 has the full application toolkit. |

The example uses a 256 KiB C128 with GeoRAM on M:, internal RAM on N:, an ACIA at `$D700`, ZCCP and a 1581.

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

The original **CMD SwiftLink-232 defaults to `$DE00`**. Match the filename to the address decoded by the hardware. The BIOS, QTERM and INITACIA all use that address.

| Hardware | Example release image | M: |
| --- | --- | --- |
| External SwiftLink at `$DE00` | `128k-reu-de00.d81` | Optional REU |
| External SwiftLink set to `$DF00` | `128k-no-m-df00.d81` | Disabled |
| Internal ACIA at `$D700` | `128k-reu-d700.d81` or `128k-georam-d700.d81` | REU or GeoRAM |

The driver expects the SwiftLink double-speed crystal. An original SwiftLink needs a hardware modification for D700. [CMD hardware instructions](https://retro-bobbel.de/zimmers/cbm/manuals/cmd/CMD-SwiftLink-232.pdf#page=4) · [D700 developer notes](https://groups.google.com/g/comp.sys.cbm/c/38bqCri1DqQ) · [Custom builds](docs/building.md#configure-an-image)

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
make -j2             # default family: 72 boot disks in build/release/
```

`make family` produces the same files and `SHA256SUMS`. For custom builds, `make image` keeps the internal `standard` (128 KiB) and `expanded` (256 KiB) names in `build/`.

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

I’m Maciej Witkowiak. I built this system on work by Commodore, Linards Ticmanis (FastCPM), Randy Winchester (R6), Simeon Cran (ZPM3) and the authors credited in the [improvements register](docs/improvements.md) and [application origins](assets/d81/ORIGINS.md).

- [Historical C128 CP/M sources and releases](https://github.com/csoren/c128cpm) · [earlier local integration](https://github.com/ytmytm/c128cpm)
- [XmikeX's ZPM3 BootDisk V6.2b](https://csdb.dk/release/?id=171699) — reference system and source of selected utilities
- [CP/M Plus command reference](https://www.cpm.z80.de/manuals/cpm3-cmd.pdf) · [FastCPM notes](docs/CPMFAST.md) · [R6 notes](docs/BIOS-R6.DOC)
- [Turbo Pascal 3 manual](https://bitsavers.trailing-edge.com/pdf/borland/turbo_pascal/Turbo_Pascal_Version_3.0_Reference_Manual_1986.pdf) · [WordStar 3 manual](https://www.bitsavers.org/pdf/microPro/Wordstar_3.0/Wordstar_3.0_Reference_Manual_May81.pdf) · [VDE 2.66 quick reference](https://www.vektor-06c.ru/upload/iblock/1eb/vovcxalwulizp61m63kjg2ip995326z7/VDE266.QRF)
- [QTERM manual](docs/QTERM.DOC) · [QTERM chat scripts](docs/QTCHAT.DOC) · [optional optimized-ROM project](https://github.com/ytmytm/c128-z80-rom-optimized)

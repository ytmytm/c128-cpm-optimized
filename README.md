# CP/M Plus for the Commodore 128

This edition combines FastCPM’s 80-column console, Winchester R6 disk support and Simeon Cran’s ZPM3 BDOS. With the original C128 ROM, the four [benchmarks](#measured-speedups) ran **1.37× to 1.83× as fast** as Commodore CP/M 3.0 on the second pass.

- **Reuse cached directory entries.** After the BIOS confirms the disk hasn’t changed, [ZPM3](docs/performance.md#what-changed-in-zpm3) can reopen files and search the directory without rereading it from disk. [Compare timings with the ZPM3 optimizations on and off](https://github.com/ytmytm/c128-cpm-optimized/blob/v20261218/docs/bios-optimization-integration.md#incremental-zpm3-effect).
- **Read several sectors in one command** on native 1581 disks. The BIOS groups consecutive reads up to the next head boundary.
- **Boot from any IEC drive 8–11.** The boot disk becomes A:.
- The **M:** driver automatically detects the size of an REU (128 KiB–16 MiB) or GeoRAM (512 KiB–4 MiB). Choose the matching driver in the filename.
- **N:** uses internal banks 2 and 3 on a 256 KiB C128. You can use M: and N: together.
- For **serial I/O**, use an internal SwiftLink-compatible ACIA at `$D700` or an external SwiftLink-232 at `$DE00` or `$DF00`. Serial images include QTERM.
- On a **1581**, use FORMAT for Commodore disks or FORMAT81 for Gene Pizzetta’s layout. The BIOS also supports PCW 720K disks.

For faster 80-column output and scrolling, I also offer an optional [optimized C128 ROM](https://github.com/ytmytm/c128-z80-rom-optimized).

[Release notes](https://github.com/ytmytm/c128-cpm-optimized/releases) · [Every improvement, its source and verification](docs/improvements.md) · [VDC demo slideshow](docs/demo.md)

## Measured speedups

I compared the 128 KiB REU build with Commodore CP/M 3.0 (28 May 1987, disk 622-5002336) on an emulated 128 KiB C128 with no cartridge attached. The table shows the **second run** of each task in the same session. The first speedup uses the original ROM. The second includes the ROM upgrade. Both use the same stock baseline.

| Workload | CP/M speedup | With [optimized ROM](https://github.com/ytmytm/c128-z80-rom-optimized) | Stock (s) | Optimized CP/M (s) | CP/M + [optimized ROM](https://github.com/ytmytm/c128-z80-rom-optimized) (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | **1.50×** | **1.50×** | 25.41 | 16.91 | 16.91 |
| Turbo Pascal compile/run | **1.47×** | **1.47×** | 23.51 | 16.03 | 15.99 |
| WordStar edit/save | **1.37×** | **1.38×** | 46.06 | 33.59 | 33.29 |
| TYPE text/scrolling | **1.83×** | **1.91×** | 44.98 | 24.53 | 23.60 |

Times include loading and file I/O in emulated PAL seconds on VICE x128 3.8 r44935, with 80 columns, 16 KiB VDC and matched true-drive 1581s. [First runs, cycles, ZPM3 changes and paired-ROM results](docs/bios-optimization-integration.md)

![C128 CP/M: D81 boot, REU preload, Pascal, WordStar and SwiftLink](docs/images/c128-cpm-demo.gif)

## Install and boot

Download a [release image](https://github.com/ytmytm/c128-cpm-optimized/releases/latest) and mount it in a drive emulator or write it to a floppy.

**For a stock C128 with a 1581, start with `128k-reu.d81`.** It works without a RAM cartridge. For a 1541 or 1571, change the extension to `.d64` or `.d71`.

Read the filename from left to right.

| Filename part | Required? | What it means |
| --- | --- | --- |
| `128k` or `256k` | Yes | Internal RAM. Only choose `256k` if you have banks 2 and 3 for N:. A cartridge alone still uses `128k`. |
| `reu`, `georam` or `no-m` | Yes | M: driver. Pick `reu` for an REU or no cartridge, `georam` for GeoRAM. Only `no-m-df00` disables M:. |
| `-de00`, `-df00` or `-d700` | Optional | Selects the ACIA address. **CP/M boots without an ACIA** even with this suffix. Omit it for no serial driver. |
| `-zccp` | Optional | Enhanced command shell for ZCPR 3.3 and Z-System applications. Omit for the classic CP/M shell. Both use the same ZPM3 BDOS. |
| `.d64`, `.d71` or `.d81` | Yes | 1541, 1571 or 1581 respectively. D81 has the full application toolkit. |

For example, **`256k-georam-d700-zccp.d81`** means a 256 KiB C128 with GeoRAM on M:, internal RAM on N:, ACIA support at `$D700`, ZCCP and a 1581.

Select the **80-column display**, mount the disk and enter `BOOT` in BASIC 7.0, or `BOOT U10` for unit 10. Use `DIR [SYS]` to list system utilities. Startup is hardware-confirmed on unit 8; other units have emulator coverage.

The BIOS swaps the boot unit with #8; it does not shift the other devices or skip absent ones:

| Boot command | A: | B: | C: | D: |
| --- | --- | --- | --- | --- |
| `BOOT` (unit 8) | #8 | #9 | #10 | #11 |
| `BOOT U9` | #9 | #8 | #10 | #11 |
| `BOOT U10` | #10 | #9 | #8 | #11 |
| `BOOT U11` | #11 | #9 | #10 | #8 |

For example, without a device #9, B: still refers to #9.

All 72 images use the **58K TPA** layout. The exact space available to a program depends on the BIOS and shell. ZCCP reserves 1 KiB. [Program memory by configuration](docs/building.md#transient-program-area)

**When changing floppies**, save and close files before ejecting. Reset the drive and reopen files on the new disk before writing. The new [ZPM3 media checks](docs/performance.md#changing-floppies) can mark a replacement read-only to protect it from writes through an old file handle.

## Tools and RAM disks

**D81** includes Turbo Pascal 3.00A, WordStar 3.00, BASIC-80 (`MBASIC`), VDE, text/archive/transfer utilities and a `README.TXT` guide. Serial builds include QTERM. **D71** carries the system utilities; **D64** is the smaller core set. Run `TYPE README.TXT [NOPAGE]` on D81 for the full tool guide.

From user area 0 on the D81, preload programs into RAM:

| Command | Destination |
| --- | --- |
| `SUBMIT RAM512` | M:, 512 KiB REU/GeoRAM volume |
| `SUBMIT RAMBIG` | M:, volume of at least 1 MiB |
| `SUBMIT RAMN128` | N:, internal banks 2/3 |

The scripts copy tools using RAM-resident PIP and set RAM-first search paths. Existing unrelated files are preserved. Back up cartridge data before first use. An unrecognized signature triggers directory initialization.

**Rebooting CP/M** preserves recognized REU and GeoRAM volumes on M: and an intact N: in banks 2 and 3. Powering off loses standard REU and internal RAM contents. Battery-backed GeoRAM can retain files without power. [Capacity, free-space requirements and overlays](docs/ram-cache.md).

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

The driver expects a SwiftLink double-speed crystal. An original SwiftLink needs a hardware modification for D700. [CMD hardware instructions](https://retro-bobbel.de/zimmers/cbm/manuals/cmd/CMD-SwiftLink-232.pdf#page=4) · [SwiftLink developer notes](docs/references/swiftlink.txt)

At the CP/M prompt, press Return after each command.

```text
INITACIA
QTERM
```

QTERM starts at **2400 baud, 8N1**. Press **Ctrl-O**, release Ctrl, then press a key below.

| Key | Action |
| --- | --- |
| `B` | At `Baud rate?`, type `19200 8N1` and press Return. For 9600 baud, enter `9600 8N1`. |
| `?` | Show help |
| `,` | Hang up by briefly dropping DTR |
| `Q` | Return to CP/M. Run `INITACIA OFF` there to drop DTR and RTS. |

**Getting `Error: invalid baud rate`?** Earlier downloads of v20261203 stopped at 9600 baud. Download the [updated image](https://github.com/ytmytm/c128-cpm-optimized/releases/tag/v20261203) for your ACIA address and use its QTERM.COM.

**RTS/CTS** has no on/off command in this QTERM. The 6551 honors CTS automatically. QTERM keeps RTS asserted during normal reception, even when its buffer fills. [Flow control, BIOS AUX and available speeds](docs/building.md#qterm-and-swiftlink)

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

Bundled RunCPM and ctools run the original CP/M toolchain; no emulator or ROM is needed. Recommended `OPT_*` flags default to `y` and accept `n`. [ZPM3 patch sources and offsets](zpm3/README.md). [Detailed build guide: every y/n option, defaults, combinations and examples](docs/building.md#configure-an-image). GitHub Actions **builds images only** and uploads them with checksums.

## Technical documentation

- [Release notes](https://github.com/ytmytm/c128-cpm-optimized/releases) and [improvements with attribution](docs/improvements.md)
- [Before/after assembly, instruction cycles and rationale](docs/bios-optimization-changes.md)
- [Measurements and optimization acceptance](docs/bios-optimization-integration.md) · [buffer tuning and disk formats](docs/performance.md)
- [Hardware startup fixes](docs/cpu-startup.md) · [release tests](docs/release-testing.md) · [application coverage](docs/application-testing.md) · [remaining work](TODO.md)

## Sources and manuals

I’m Maciej Witkowiak. I built this system on work by Commodore, Linards Ticmanis (FastCPM), Randy Winchester (R6), Simeon Cran (ZPM3) and the authors credited in the [improvements register](docs/improvements.md) and [application origins](assets/d81/ORIGINS.md).

- [Historical C128 CP/M sources and releases](https://github.com/csoren/c128cpm) · [my C128 CP/M fork](https://github.com/ytmytm/c128cpm)
- [XmikeX's ZPM3 BootDisk V6.2b](https://csdb.dk/release/?id=171699) — reference system and source of selected utilities
- [CP/M Plus command reference](https://www.cpm.z80.de/manuals/cpm3-cmd.pdf) · [FastCPM notes](docs/CPMFAST.md) · [R6 notes](docs/BIOS-R6.DOC)
- [Turbo Pascal 3 manual](https://bitsavers.trailing-edge.com/pdf/borland/turbo_pascal/Turbo_Pascal_Version_3.0_Reference_Manual_1986.pdf) · [WordStar 3 manual](https://bitsavers.trailing-edge.com/pdf/microPro/Wordstar_3.0/Wordstar_3.0_Reference_Manual_May81.pdf) · [VDE 2.66 quick reference](docs/references/vde266.txt)
- [Local reference archive and credits](docs/references/README.md) · [QTERM manual](docs/QTERM.DOC) · [QTERM chat scripts](docs/QTCHAT.DOC) · [optional optimized-ROM project](https://github.com/ytmytm/c128-z80-rom-optimized)

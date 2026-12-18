# Building and configuring C128 CP/M

See the [project README](../README.md) for choosing and booting a disk. This guide covers build options, applications, serial setup and 1581 formatting.

## Build on Linux

Install GNU Make 4.3 or later, C and C++ compilers, ncurses development headers, ACME, GNU binutils (objcopy), Git and Python 3.9 or later. On Debian/Ubuntu:

```sh
sudo apt-get install build-essential libncurses-dev acme binutils git python3
```

The disk build runs offline with the source tree and its bundled tools. No C128 ROM, VICE or separately installed cpmtools package is required to build images. VICE is needed only for the optional local emulator tests.

```sh
make help
make -j2                      # default family: 72 boot disks in build/release/
make -j2 family               # same 24 variants, 72 boot disks
make -j2 all                  # both profiles with selected configuration flags
make image                    # 128 KiB by default, all three disk formats
x128 -default -80col -drive8type 1571 -drive8truedrive -8 build/release/128k-reu.d71
```

**Two naming schemes.** Choose release files by RAM size in `build/release/`. The Make targets, assembler and tests still use `standard` for 128 KiB and `expanded` for 256 KiB. For example, `make image` alone creates `build/standard.d71` and its D64/D81 counterparts. The VICE example above uses the output of `make family`.

Make builds RunCPM and ctools on the host. RunCPM runs the original RMAC/MAC, LINK, GENCPM and ADDBIOS toolchain via `bios/CZ.SUB`. The build installs the resulting `CPM+.SYS` into the FastCPM template and generates the other two media. The standalone system file and build log are in each profile's build directory.

## Release filenames

`make family` writes 72 disk images and `SHA256SUMS` to `build/release/`. The release directory is reserved for these outputs. The build combines two internal RAM sizes, six compatible cartridge and serial configurations, two command processors and three disk formats. Each name follows `<ram>-<driver>[-<acia>][-zccp].<format>`.

1. Choose `128k` for a normal C128, including one fitted with an external RAM cartridge. Choose `256k` to use internal banks 2 and 3 for N:.
2. Choose a row below for M: and serial I/O. Use `reu` if you have no cartridge. The REU and GeoRAM drivers detect the size of their respective hardware.
3. Add `-zccp` for the enhanced ZCPR 3.3-compatible shell and Z-System applications. Omit it for the classic CP/M shell from FastCPM. Both use the same ZPM3 BDOS and 58K TPA layout.
4. Choose `.d64` for a 1541, `.d71` for a 1571 or `.d81` for a 1581.

| M: driver | ACIA | 128 KiB, FastCPM CCP, 1581 | 256 KiB, ZCCP, 1571 |
| --- | --- | --- | --- |
| REU or absent | Off | `128k-reu.d81` | `256k-reu-zccp.d71` |
| REU or absent | DE00 | `128k-reu-de00.d81` | `256k-reu-de00-zccp.d71` |
| REU or absent | D700 | `128k-reu-d700.d81` | `256k-reu-d700-zccp.d71` |
| GeoRAM | Off | `128k-georam.d81` | `256k-georam-zccp.d71` |
| GeoRAM | D700 | `128k-georam-d700.d81` | `256k-georam-d700-zccp.d71` |
| Disabled | DF00 | `128k-no-m-df00.d81` | `256k-no-m-df00-zccp.d71` |

For example, `build/expanded-d700-geo-zccp.d81` and `build/release/256k-georam-d700-zccp.d81` are byte-identical after a family build. Custom builds can overwrite working files. Rebuild the family to refresh the packaged copies.

Every ZCCP disk includes the ZCPR 3.3-compatible command processor, environment installer, startup alias, LOADSEG and the C128 terminal definition; D81 also supplies DIFF and SETPTH10. `make test-family` boots all 72 disks and checks the installed terminal record and Z-System CPU-speed field on the ZCCP variants. Plain `make` builds this family. Use `make all` to build both profiles with selected configuration flags, or `make image` for the selected hardware profile.

## Configure an image

Pass options on the Make command line as `NAME=y` or `NAME=n`. Use **lowercase** `y`/`n`; `Y`, `N`, `yes`, `no`, `0` and `1` are rejected. Omitted options use the defaults below. Options apply to that invocation; they are not saved as a user configuration file.

### Choose the build target

| Command | Output | How options apply |
| --- | --- | --- |
| `make` or `make family` | Fixed 72-image release family | Both RAM sizes, all six driver/ACIA combinations and both CCPs at 58K. Use `OPT_*` to select runtime paths. |
| `make image` | One profile, as D64/D71/D81 | All configuration options below; `BANK23` selects 128 or 256 KiB. |
| `make all` | Both profiles, six images | Shared configuration options; builds both RAM sizes regardless of `BANK23`. |
| `make standard` | 128 KiB, three images | Shared configuration options; ignores `BANK23`. |
| `make expanded` | 256 KiB, three images | Shared configuration options; ignores `BANK23`. |

Use **`make image` or `make all` for custom hardware/layout choices**. Adding `GEORAM=y`, `TPA60=y` or another hardware option to the fixed `family` target does not select a custom release family. The individual-image defaults below are distinct from the family, which explicitly builds several hardware and CCP choices at once.

### Hardware, memory and command processor

| Option | Default | With `y` | With `n` |
| --- | --- | --- | --- |
| `BANK23` | `n` | For `make image`, select 256 KiB and add N: on internal MMU banks 2/3. Requires a C128 with 256 KiB internal RAM. N: holds 126 KiB of file data. | For `make image`, select 128 KiB without N:. External RAM cartridges work with either profile. |
| `GEORAM` | `n` | Use GeoRAM on M:, supporting 512 KiB, 1 MiB, 2 MiB and 4 MiB cartridges. Recognized persistent volumes survive cold boots. | Use the REU driver on M:, detecting 128 KiB to 16 MiB. No REU is required to boot. |
| `ACIA` | `n` | Include the SwiftLink-compatible 6551 BIOS driver, corrected QTERM and INITACIA at `ACIA_ADDR`. | Omit the ACIA software; setting `ACIA_ADDR` alone does not enable it. |
| `ZCCP` | `n` | Include the ZCPR 3.3-compatible ZCCP and its Z-System environment/startup files. D81 also receives DIFF and SETPTH10. | Use the FastCPM command processor. Both choices use ZPM3 BDOS. |
| `TPA60` | `n` | Select the 60K GENCPM layout for more transient program space, at the cost of common-memory acceleration and some disk buffers. | Use the recommended 58K layout, with faster common-memory console handling and more disk buffers. |
| `REU_MOVE` | `n` | Experimental interbank MOVE acceleration. On an eligible fresh REU of at least 512 KiB, reserve 64 KiB outside M: for scratch DMA. | Omit that accelerator; fresh REU volumes retain full capacity. Existing reserved volumes remain recognized. |

**M: and N: are independent.** A 256 KiB C128 can use N: together with either REU M: or GeoRAM M:. There is no separate `REU=y` switch: select REU with `GEORAM=n` (the default), or GeoRAM with `GEORAM=y`. REU and GeoRAM are alternative backends for M:.

### ACIA address and allowed combinations

`ACIA_ADDR` is an address choice, not a y/n switch. It accepts exactly `de00` (default), `df00` or `d700`, and is used only when `ACIA=y`. Original CMD SwiftLink hardware defaults to DE00. An ACIA is optional at boot. To use serial I/O, match the address to the hardware. The build configures BIOS, QTERM and INITACIA together but cannot move the interface electrically.

| Configuration | Allowed ACIA setting | M: |
| --- | --- | --- |
| `GEORAM=n`, `ACIA=n` | Address ignored | REU, if detected |
| `GEORAM=n`, `ACIA=y` | DE00 or D700 | REU, if detected |
| `GEORAM=n`, `ACIA=y` | DF00 | REU M: disabled because of the I/O address conflict; internal N: is still available on 256 KiB machines |
| `GEORAM=y`, `ACIA=n` | Address ignored | GeoRAM |
| `GEORAM=y`, `ACIA=y` | D700 only | GeoRAM |

The Makefile rejects GeoRAM plus ACIA at DE00/DF00. It also rejects `REU_MOVE=y` with GeoRAM or an enabled DF00 ACIA. N: is unaffected by these cartridge I/O conflicts. `TPA60=y` omits the native common-memory GeoRAM/N: engines and the extra LDI helper even when their `OPT_*` switches request `y`, preserving the 60K layout.

### Custom build examples and working filenames

All commands below generate `.d64`, `.d71` and `.d81`; the comments show the shared filename stem:

```sh
make image                                   # build/standard.*
make image ACIA=y ACIA_ADDR=de00              # build/standard-de00.*
make image ACIA=y ACIA_ADDR=d700              # build/standard-d700.*
make image ACIA=y ACIA_ADDR=df00              # build/standard-df00.*; no REU M:
make image BANK23=y                          # build/expanded.*; REU M: + internal N:
make image GEORAM=y                          # build/standard-geo.*; GeoRAM M:
make image BANK23=y GEORAM=y                 # build/expanded-geo.*; GeoRAM M: + N:
make image BANK23=y GEORAM=y ACIA=y ACIA_ADDR=d700 ZCCP=y
# build/expanded-d700-geo-zccp.*
make image BANK23=y TPA60=y ZCCP=y            # build/expanded-tpa60-zccp.*
make image REU_MOVE=y ACIA=y ACIA_ADDR=de00   # build/standard-reumove-de00.*
make all GEORAM=y ZCCP=y                     # build/standard-geo-zccp.* and expanded-geo-zccp.*
make image ACIA=n ZCCP=n GEORAM=n TPA60=n REU_MOVE=n BANK23=n
# Explicit defaults: build/standard.*
```

Names use this order: `standard` or `expanded`, then optional `-tpa60`, `-reumove`, `-de00`/`-df00`/`-d700`, `-geo`, `-zccp`. Runtime `OPT_*` switches do **not** add a suffix: changing one rebuilds the same image names, so save copies before comparisons.

The installed system, build log and source/listing metadata are under `build/<image-stem>/`. `make clean` removes generated build files. Rebuilding does not require cleaning first.

**D81 applications.** The 1581 images additionally include Turbo Pascal 3.00A with its compiler/installer files, WordStar 3.00 with overlays, Microsoft BASIC-80 5.21, selected XmikeX utilities and `README.TXT`. Turbo Pascal and WordStar are configured for C128 ADM-31 output. Run `TYPE README.TXT [NOPAGE]` for the tool guide and a repeatable text/scrolling workload. D64/D71 retain their smaller utility sets. The additional tools cover text search/sorting, checksums, legacy archives, uuencoding and Commodore/MS-DOS file transfer. [Application origins](../assets/d81/ORIGINS.md)

In the Turbo Pascal editor, press **Ctrl-K, then D** to return to its main menu, **S** to save the source to disk, and **Q** to exit to CP/M (**E** resumes editing). Ctrl-K D alone leaves the edits in memory without saving them. [Turbo Pascal 3.0 manual, editor commands](https://bitsavers.trailing-edge.com/pdf/borland/turbo_pascal/Turbo_Pascal_Version_3.0_Reference_Manual_1986.pdf#page=44)

VDE 2.66 uses WordStar-style commands: **Ctrl-K S** saves and continues editing, **Ctrl-K X** saves and exits to CP/M, **Ctrl-K Q** quits without saving, and **Ctrl-K D** saves and loads another file. Press Ctrl-K, release Ctrl, then press the second letter. [VDE 2.66 quick reference](references/vde266.txt)

**RAM disks.** CP/M reuses a recognized M: on REU or GeoRAM, including an existing 512 KiB GeoRAM layout on a larger cartridge. Back up other data before the first boot. An unknown signature causes directory initialization. N: survives a reboot if banks 2 and 3 remain intact. Power loss erases N: and a standard REU. Battery-backed GeoRAM can retain its volume. Both default RAM profiles use two floppy directory buffers and twenty data buffers. [Buffer tuning and RAM transfer measurements](performance.md)

**Optional REU MOVE.** Use `make image REU_MOVE=y` (or add `BANK23=y`) to build `standard-reumove` / `expanded-reumove` images. Normal builds retain full M: capacity on fresh media and include no REU MOVE acceleration code. The benefit depends on the program: sequential 128-byte reads use MOVE often, whereas PIP's grouped transfers largely bypass it. Existing full-capacity volumes are never shrunk. Both builds recognize an existing reserved-layout volume and preserve its files and smaller geometry; turning the option off does not automatically reclaim its 64 KiB. Older BIOS releases may not recognize this experimental label. [Frequency and measured benefit](bios-path-research.md#reu-move-frequency-and-default-policy)

**RAM preload scripts on D81.** From user 0, run `SUBMIT RAM512` for a 512 KiB REU/GeoRAM, `SUBMIT RAMBIG` for a volume of at least 1 MiB, or `SUBMIT RAMN128` for internal N:. The scripts copy selected programs from A:, then use `SETDEF M:,*,A:` (or N:) to search RAM before the current drive and A:. ZCCP builds also set their Z-System path with SETPTH10. The working drive stays unchanged. Scripts refresh named files and preserve other GeoRAM files; they require enough free space and never format the volume. [Contents, capacity and overlay handling](ram-cache.md)

## ZPM3 build selection

`OPT_ZPM3=y` selects the integrated `mfmdir` path. The historical field
`zpm3_experiment` in the build manifest identifies that path even on
normal images. The [ZPM3 patch installer](../zpm3/README.md) checks both SPR hashes,
assembles the fixed patches and edits private copies. After GENCPM it checks
the linked code, resolves BIOS calls and assembles the buffer search at
the selected BDOS address. The original SPR files stay intact. The optimization
works with the classic CCP and ZCCP.

The disk-change and verification routines run in bank 0 on 128 KiB,
GeoRAM and 60K builds. On 256 KiB REU layouts the routines use common
space to leave room for data buffers. The byte comparison itself stays
in common memory so it can check DMA in either bank. For 60K the write
setup and final status wait run in bank 0 around the common transfer
loop. GENCPM must report the requested TPA before installation.
See [buffer allocation](performance.md#current-buffer-allocation) for
the cost of ACIA and REU MOVE.

## Transient program area

**GENCPM reports `58K TPA` for all 72 release images.** This is the memory layout label. To find the space available to a COM program, read the jump at `$0005` after startup. Take the start of the page containing its destination and subtract `$0100`, where the program loads. ZCCP reserves four pages (1 KiB) for its environment.

| Layout and hardware | Classic CCP vector | Program bytes | ZCCP vector | Program bytes |
| --- | --- | ---: | --- | ---: |
| 58K, `128k-reu` or `128k-no-m` | `$E906` | 59,392 | `$E506` | 58,368 |
| 58K, `128k-georam` or any `256k` | `$E806` | 59,136 | `$E406` | 58,112 |
| 60K, custom `TPA60=y` on either RAM size | `$F006` | 61,184 | `$EC06` | 60,160 |

For example, 59,392 bytes is exactly **58 KiB** (58 × 1,024). The custom 60K build with ZCCP leaves **58.75 KiB**, which rounds to 59 KiB. Keep the GENCPM label separate from rounded application sizes. A resident tool such as SUBMIT can reduce the available space further.

I checked the generated memory maps and probed the running BDOS vectors and last writable bytes in VICE with both U35 ROMs. The default layout offers better compatibility with programs that access BIOS data directly. [60K compatibility and measurements](mw09.md#60-kib-tpa)

## QTERM and SwiftLink

All ACIA-enabled D64, D71 and D81 images include INITACIA and QTERM 4.2g for the [selected hardware address](#acia-address-and-allowed-combinations). The BIOS and both programs assume a double-speed SwiftLink crystal.

1. At the CP/M prompt, run `INITACIA` to assert DTR and RTS. Then run `QTERM`. INITACIA is useful for explicitly enabling the port after `INITACIA OFF`. QTERM also initializes the port itself, so a direct launch works.
2. QTERM starts at **2400 baud, 8N1**. To select **19200 8N1**, press **Ctrl-O**, release Ctrl, then press **B**. At `Baud rate?`, enter `19200 8N1` and press Return. Check for `Baud rate set to 19200` and `Mode set to 8,N,1`. A number alone keeps the current format. The enabled rates are 300, 600, 1200, 2400, 4800, 9600 and 19200.
3. For a Hayes-compatible modem, type `AT` and press Return. Expect `OK` if result codes are enabled. Check the address, speed and cable if the modem stays silent.
4. **Ctrl-O ?** opens help. **Ctrl-O ,** briefly drops DTR to hang up. **Ctrl-O Q** exits. Back in CP/M, `INITACIA OFF` deasserts DTR and RTS.

**Earlier downloads of v20261203** reject 19200 with `Error: invalid baud rate`. Download the [updated serial disk](https://github.com/ytmytm/c128-cpm-optimized/releases/tag/v20261203) or build one with `make image ACIA=y ACIA_ADDR=d700`. Substitute `de00` or `df00` if needed. Boot that disk or copy its `QTERM.COM` to a work disk and run it from there. The address must match your hardware. No BIOS or ROM upgrade is required. Changing the CP/M DEVICE rate alone cannot override QTERM's own settings.

**RTS/CTS.** There is no hardware flow-control toggle in this build. The 6551 automatically pauses transmission if the peer withdraws CTS. The C128 receive hook leaves RTS asserted during normal operation and cannot tell the sender to pause as the input buffer fills. If you see dropped characters, lower the sender's speed or use a paced transfer protocol such as XMODEM. The `+` option at the baud prompt selects software stop/start characters for text capture (normally Ctrl-S/Ctrl-Q). It does not configure RTS/CTS.

**BIOS AUX.** For programs using CP/M AUX, run `DEVICE AUXIN:=6551` and `DEVICE AUXOUT:=6551`. BIOS initialization defaults to **9600 baud, 8N1**. QTERM uses its own driver and does not need these assignments. Its Ctrl-O prefix replaces the generic manual's Ctrl-backslash.

[SwiftLink hardware notes](references/swiftlink.txt) · [QTERM manual](QTERM.DOC) · [Chat scripts](QTCHAT.DOC) · [C128 patch](../assets/programs/QT-C128X.Z) · [Receive hook](../bios/QTERMIRQ.ASM) · [INITACIA](../assets/programs/INITACIA.Z)

## Select runtime optimizations

The eight recommended runtime switches all default to **`y`**. Set an individual switch to `n` to use its baseline path. Keep `OPT_ZPM3=y` on removable media because it also enables the disk-change safeguards. Hardware-specific switches only take effect in applicable variants.

| Switch | Default | With `y` | With `n` / applicability |
| --- | --- | --- | --- |
| `OPT_CONST` | `y` | Common keyboard state and empty-poll shortcut; KEYFIG/CONF compatibility checked. | Use the baseline console-status path. Applies to both profiles. |
| `OPT_AUXIST` | `y` | Direct status dispatch for an ACIA-only AUX vector. | Use generic vector scanning. Requires ACIA; mixed vectors always retain scanning. |
| `OPT_GEORAM` | `y` | Direct 8502 bank-0 and native Z80 bank-1/MULTIO transfers. | Use the baseline buffered GeoRAM driver. Requires GeoRAM; 60K omits the native common engine. |
| `OPT_BANK23` | `y` | Hybrid N: transfers with forward sectors. | Use the baseline 8502 N: driver. Requires banks 2 and 3. The 60K layout keeps forward 8502 transfers but omits the native engine. |
| `OPT_MOVE_LDI` | `y` | Copy staged bank-1 data in sixteen-LDI bursts. | Retain LDIR. Effective in 58K only; 60K always omits the helper. |
| `OPT_ADM31` | `y` | Literal-base default terminal entry. | Use the general terminal entry. The public ADM31 entry remains available with either setting. |
| `OPT_PRINTER` | `y` | Shorter IEC-printer dispatch, removing thirteen banked code bytes. | Retain the baseline dispatch. Applies to both profiles. |
| `OPT_ZPM3` | `y` | Optimize the ZPM3 buffer list, directory checks and console path. Group native 1581 reads and protect replacement disks. | Restore the previous BDOS and disk paths for comparison. This also disables the [exchange and MFM write fixes](performance.md#changing-floppies). |

```sh
make image ACIA=y OPT_AUXIST=n               # Disable only the ACIA status shortcut
make image BANK23=y OPT_BANK23=n             # Use the baseline internal RAM-disk path
make image GEORAM=y OPT_GEORAM=n             # Use the baseline GeoRAM path
make family OPT_MOVE_LDI=n                   # Disable the LDI helper throughout the family
```

For an all-off control image, specify all eight switches explicitly:

```sh
make image OPT_CONST=n OPT_AUXIST=n OPT_GEORAM=n OPT_BANK23=n \
    OPT_MOVE_LDI=n OPT_ADM31=n OPT_PRINTER=n OPT_ZPM3=n
```

For example, `make family OPT_MOVE_LDI=n` rebuilds the release family without that helper. Flags stage selected patches into private build sources; they do not edit `bios/`. Changing them rebuilds the existing image names. Each build records requested flags and applied patches in `build/<variant>/optimizations.json`, effective equates in `CXEQU.LIB`, and assembler listings in `listings/`. Keep different configuration builds sequential and copy images before comparative tests.

`REU_MOVE` remains a separate opt-in, default `n`, reserving 64 KiB on eligible fresh REUs. GCR endpoints, OUTI, fixed-sector LDI, twenty-buffer GeoRAM, UART bypass, directory initialization and boot packing remain outside the selected defaults. [Before/after code and cycle costs](bios-optimization-changes.md)

`make test-optimizations` runs the functional matrix with the original and public optimized U35 ROM from the companion project. `make benchmark-optimizations OPT_STATE=on` (then `off`) measures both configurations with both ROMs; preserve results under `build/optimization-validation/`. `make benchmark-apps` now pairs every BASIC/Pascal/WordStar/TYPE workload and each OS with both ROMs (`ROM_PAIR=n` selects only the original). `TEST_ROM=/path/to/U35.bin` selects a ROM for individual VICE test/benchmark targets; explicitly selected fixture ROMs take precedence.

## Formatting a 1581 disk

Both formatters and DISKINFO.COM are on every system disk. With the boot disk in IEC device 8 and a writable work disk in device 9, use one of these procedures. Formatting replaces the contents of the selected disk.

| Layout | CP/M procedure |
| --- | --- |
| Commodore | Run `FORMAT`, select drive B: and **Commodore 1581 (Double Sided)**, then confirm with `$`. If B: is already current, run `A:FORMAT`. |
| Gene Pizzetta | Run `FORMAT81 B:` and confirm with `$`. At the BIOS format prompt, select **1581 GP** with the horizontal cursor keys and press Return. Ctrl+Return locks the selection for that drive. |

The Commodore layout reserves space for its DOS structures. GP has 796 KiB for CP/M files. The BIOS distinguishes foreign MFM media at login and offers geometry choices when two formats match. The build patches FORMAT81 v1.1 to open the target drive's command channel before formatting and preserve the other drives' fast-mode flags.

On an empty disk the Commodore layout offers 790 KiB. GP formats 6.5% sooner in the measured VICE setup, while the Commodore layout completed the 32 KiB PIP write 4.1% sooner. For Amstrad PCW 720K media, select **PCW 720K** in the BIOS geometry selector (Right from Slicer). [1581 format measurements](performance.md#commodore-and-gene-pizzetta-1581-formats) · [PCW interoperability test](improvements.md#1581-and-foreign-disks)

## Verification

GitHub Actions only builds the 72-image family and uploads disk images with SHA-256 checksums. It does not install emulators, use private ROMs or run tests.

Run `make test-release` for the [paired-ROM release checks and reports](release-testing.md). Local verification remains available through `make help`, including `make test`, `make test-boot`, `make test-reu`, `make test-georam` and `make test-ramcache`. Emulator tests operate on temporary media and require the appropriate C128 and drive ROMs. [Application workloads](application-testing.md), [startup and hardware reports](cpu-startup.md) and [optimization acceptance results](bios-optimization-integration.md) describe their scope.

## Publishing releases

Use a date tag such as `v20261203`. Before building, set the same date in both startup strings in `bios/CXIO.ASM` and refresh the [VDC demo](demo.md). Wait for the GitHub Actions image build to succeed, then attach its 72 disk images and SHA256SUMS to the GitHub Release. Release notes belong in the GitHub Release description; a temporary local RELEASE-NOTES.md is ignored by Git and removed after publication.

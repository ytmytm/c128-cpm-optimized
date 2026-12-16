# RAM preload scripts

Every production D81 contains three manually invoked SUBMIT files. Boot it as logical A: and use user area 0. IEC unit 8 is not required. The selected RAM disk must already be installed with enough free space.

| Command | Destination and minimum volume | Selected programs |
| --- | --- | --- |
| `SUBMIT RAM512` | M:, 512 KiB REU or GeoRAM | Pascal, WordStar, MBASIC, VDE, common CP/M commands, text/archive utilities, QTERM when installed and the guide |
| `SUBMIT RAMBIG` | M:, at least 1 MiB REU or GeoRAM volume | All installed user-zero utilities and application companions, excluding boot/startup files |
| `SUBMIT RAMN128` | N:, internal banks 2/3 | Pascal and its runtime companions, MBASIC, VDE, PIP, SUBMIT, SETDEF, TYPE and CRCK; DIFF/SETPTH10 on ZCCP images |

From another working drive, use `A:SUBMIT A:RAM512`, for example. N: requires a `256k` image and physical banks 2 and 3. ACIA at DF00 disables REU M:. A large GeoRAM retaining a recognized legacy 512 KiB volume still needs RAM512; cartridge capacity alone does not enlarge an existing volume.

Every script first runs `A:PIP M:=A:PIP.COM[ORW]`, then uses `M:PIP M:=A:NAME.EXT[ORW]` for the remaining files (N: for RAMN128). RAMBIG also puts PIP first. The explicit RAM prefix avoids repeated floppy loads and works before the final search-path setup, including when invoked from B:. They overwrite named cache files, including read-only copies, and preserve other files. They never format or erase a volume. Existing unrelated GeoRAM files consume space; check free capacity first. CP/M reuses an intact N: after reboot. Loss of power erases N: and a standard REU. Battery-backed GeoRAM can preserve M: across power cycles. Run only the profile needed for the installed RAM disk.

The generated lists include optional programs only when shipped. The build rounds each file to the destination allocation block size and rejects growth beyond the profile's budget. RAM512 permits 416 KiB, RAMBIG 832 KiB and RAMN128 114 KiB. These M: limits also fit volumes with the optional 64 KiB REU MOVE reservation. Current D700 builds consume about 400/408 KiB for RAM512, 756/744 KiB for RAMBIG and 102/110 KiB for RAMN128 (default CCP/ZCCP). GeoRAM builds add their own initialization utility to RAMBIG. Exact counts vary with build options; RAMN128 leaves at least 12 KiB for work files.

## Search order and overlays

The last command runs the copied utility: `M:SETDEF M:,*,A:` or `N:SETDEF N:,*,A:`. This changes program lookup to RAM, current drive, A: while preserving the working drive and temporary-file drive. Run `A:SETDEF` to display the order. [Digital Research CP/M Plus command reference](https://www.cpm.z80.de/manuals/cpm3-cmd.pdf)

ZCCP has a separate Z-System path. Its scripts first run `M:SETPTH10 /C M0 $$$$ A0` (or N0). SUBMIT converts `$$$$` to the literal `$$` current drive/user entry. SETDEF then sets the matching CP/M path. SETPTH10 is included only with ZCCP. [Utility origin](../assets/d81/ORIGINS.md#ram-preload-command-search)

If both RAM disks have been populated, set both paths manually:

```text
SETDEF N:,M:,*,A:
SETPTH10 /C N0 M0 $$ A0
```

The second command applies only to ZCCP. These are interactive commands; inside a SUB file, double the dollar signs.

SETDEF changes command lookup, not application data/overlay opens. To make applications use their copied overlays reliably, log the RAM disk (`M:` or `N:`) and use explicit A: filenames for disk sources/documents. The working drive remains unchanged by the preload scripts so they do not silently redirect data files.

## Verification

```sh
make test-ramcache ACIA=y ACIA_ADDR=d700 RAMCACHE=reu512
make test-ramcache ACIA=y ACIA_ADDR=d700 ZCCP=y RAMCACHE=reu1m
make test-ramcache BANK23=y ACIA=y ACIA_ADDR=d700 RAMCACHE=n128
make test-ramcache GEORAM=y ACIA=y ACIA_ADDR=d700 RAMCACHE=geo1m
```

Modes are `n128`, `reu512`, `reu1m`, `geo512` and `geo1m`. Each test executes the actual SUBMIT script on a fresh emulator, compares every cached file against the D81, and launches an identifiable program present under the same name on RAM, A: and working B:. The RAM version must win, the working drive must remain B:, and separate B:-only and A:-only commands must still launch. Script inspection requires exactly one A:PIP bootstrap first, RAM-prefixed PIP thereafter and a RAM-prefixed final SETDEF. GeoRAM tests cold-boot a recognized volume containing an unrelated file and a read-only cache copy, checking the signature and preserved file afterwards. Both CCP variants are covered.

The large-cache test exposed a REU correctness bug: DMA crossing 512 KiB wraps its 19-bit counter within the current window, overwriting low addresses. The driver now clips each group at the boundary. `make test-reu` separately checks physical bytes and readback across 512 KiB and 1 MiB; symmetric read/write tests alone would miss this corruption. This fix does not change the on-disk format.

Verification used VICE x128 3.8 SVN r44935, PAL C128, original ROM and the standard 80-column/16 KiB VDC layout. The direct BIOS test used a true-drive 1571 and a 512 KiB REU; the SUBMIT tests used a true-drive 1581 with a 1571 working disk. After the boundary fix, the 16 KiB direct-BIOS write test measured 390,999 / 352,672 cycles for singles / MULTIO on standard-d700 and 390,947 / 352,415 on expanded-d700. These are driver checks, not whole-application or RAM-preload speedup claims.

`make benchmark ACIA=y ACIA_ADDR=d700` also completed the existing console and disk workload, preserving cold/repeated measurements:

| Image | Console cycles | First 20 KiB read | Repeated read | 64 lookups | Eight directory scans |
| --- | ---: | ---: | ---: | ---: | ---: |
| Archived FastCPM (secondary baseline) | 2,676,996 | 10,249,984 | 9,654,436 | 25,190,694 | 22,089,194 |
| 128k-reu-d700 | 2,012,013 | 9,977,318 | 2,216,629 | 25,084,125 | 17,355,409 |
| 256k-reu-d700 | 2,011,378 | 9,978,553 | 2,214,398 | 25,085,403 | 17,356,686 |

These post-fix checks used true-drive 1571s and the original ROM. They do not replace the [official Commodore application baseline](application-performance.md), which remains the source for release headline speedups.

## RAM executable bootstrap and GeoRAM low TPA

The first command must load PIP from A: to create the cache's PIP.COM. Every later copy uses M:PIP or N:PIP directly; relying on bare PIP would depend on the caller's old search path because SETDEF is changed only at the end. The final SETDEF and optional SETPTH10 also execute from their newly copied RAM files. RAMBIG explicitly reorders its complete tool list to put PIP first.

This change exposed a native GeoRAM driver defect. Its I/O-visible bank-1 map exposes color RAM at Z80 1000–13FF. Loading an executable into low TPA addresses could therefore corrupt it, although the original 4800h data-transfer tests passed. The driver now stages buffers below 1400 through the existing I/O-hidden path. An added public-BIOS write/wipe/readback test fails with the old guard and checks 0F80, 1080, 1380 and 1480 with the fix, outside the measured transfer loop. GeoRAM's persistent format is unchanged.

The preload tests clear old monitor and screen captures before each cold boot. This prevents a previous successful DONE trace from being mistaken for completion of a later run in a reused workspace.

On 2026-12-03, all 20 preload combinations passed: five expansion modes, both CCPs and both original/optimized companion ROMs. Fourteen additional paired-ROM GeoRAM/profile commands covered runtime benchmarks, persistence from 512 KiB to 4 MiB, low-TPA buffers and MOVE/MULTIO. The shared low-TPA guest also passed on N: with both ROMs. The matched no-ACIA GeoRAM transfer loop remained 673,553 cycles before/after; its new untimed check failed before the guard fix and passed afterwards. The whole-SUBMIT time saving was not measured. All 24 default family images were rebuilt and media-content checks passed. [Recorded validation](benchmarks/ram-preload-bootstrap-2026-12-03.json).

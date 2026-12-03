# Application performance against Commodore CP/M and ZPM

The [selected-optimization integration report](bios-optimization-integration.md) contains newer production results and the expanded original/optimized-ROM matrix for **all four workloads and all systems**. This page preserves the historical pre-selection measurements and their frozen input hashes.

## Method and reference systems

Measured on 2026-12-03 with VICE x128 3.8 SVN r44935: PAL C128, 128 KiB RAM, 80-column display, 16 KiB VDC, original U35 318020-05. REU, GeoRAM and extra internal banks were disabled. Unit 8 and unit 9 were true-drive 1581s. Each trial boots a fresh emulator with a disposable native OS disk on 8 and an identical application D81 on 9. Timings use emulated machine cycles, not host wall time in warp mode. PAL-time equivalents divide cycles by 985,248 per second.

The stock baseline is Commodore's **28 May 1987 CP/M 3.0**, official 1581 disk 622-5002336. Its unchanged image SHA-256 is `5d803c0222f15cac76a6cfd7a2f15c2db13a99a5489cf1a0ebfb26a024b58819`. The ZPM comparison uses the unchanged `Commodore_ZPM_System.d81`, SHA-256 `404d03ec390627eaec79231f6791d1ee4b7e0dbeafcbe29f3d4acd2a41df2fe5`. [Original reference URLs and hashes](../assets/baselines/manifest.json)

Our comparison is `standard.d81`, default 58K layout, ZPM3 BDOS and FastCPM CCP, with optional research switches off. The result artifact records the exact generated-image and ROM hashes. All three operating systems use identical application-disk bytes for each workload. The ZPM reference is distinct from XmikeX's REU-configured system; XmikeX supplied MBASIC, not the baseline BIOS for this comparison.

The recorded table is a snapshot from before the later XmikeX utility additions. The benchmark pins the original application list and README text against the recorded hashes; its README source is preserved in `assets/baselines/application-readme-2026-12-03.txt`. The current shipped guide is longer. Rebuilding a later OS image may change its boot-image hash, so use the recorded hashes to identify the measured build. Adding tools does not rewrite these historical results.

## Workloads and timing boundaries

Each command sequence runs twice in one session. A transient marker starts the first timer before application loading; the next marker stops it after returning through the CCP and starts the second timer. Times include program/source loading, overlays, actual output/file operations, normal warm return, SUBMIT/CCP processing and loading the ending marker. Boot, initial command injection and human typing delays are excluded. A first run is cold with respect to the application, after the application drive's directory was logged in by the start marker. A repeated run keeps the OS/drive caches and filesystem state left by the first command; it is not guaranteed to be faster. Rotational position, command loading and cache eviction still matter.

- **BASIC-80 5.21:** compute 100 squares, overwrite a pre-existing text file, close it, reopen it and check every value. A separate counter reaches two only after both passes complete their readback. The host checks both the counter and saved numbers.
- **Turbo Pascal 3.00A:** select a synthetic Pascal source, compile it in memory, run it, overwrite/reread 100 squares and return to CP/M. The guest and host verify data and a two-pass completion counter. Both compilation and execution are timed.
- **WordStar 3.00:** load a 100-line, 6,100-byte document, delete its first character, reinsert the same character and save/exit. The repeated command performs the same edit. The host checks all logical text and the backup file. WordStar may mark page boundaries with the high bit of LF; that document metadata is ignored when comparing the text.
- **TYPE:** execute the same TYPE.COM against the shipped README.TXT with `[NOPAGE]`, exercising text output and scrolling without page prompts. The final guide text must be visible at completion. This is an end-to-end TYPE command measurement, rather than a console-only microbenchmark.

Turbo Pascal and WordStar use direct BIOS input, which bypassed the attempted GET redirection. The harness therefore supplies deterministic input in temporary application copies: a small Pascal input routine and WordStar's documented user status/input hooks. Compiler/editor logic, output, overlays and disk operations remain intact. Pascal's adapter occupies installation padding and an unused binary copyright-text field; the displayed copyright remains intact. These adapters are never shipped. The exact benchmark executable hashes are recorded per workload, separately from the terminal-configured programs on the release disks. [Input harness](../tests/app_performance.py) · [Shipped installation provenance](../assets/d81/ORIGINS.md)

The bootstrap waits for the initialized CCP, supplies `B:SUBMIT B:RUN` through a temporary input vector and restores the original vector before timing. Register-qualified markers are validated against the executed RET opcode. A bare $0100 breakpoint can catch the CCP itself, and a monitor memory-bank peek can disagree with Z80 execution mapping.

## Results

Cycles are **first / repeated**; speedup is stock time divided by our time. Every row passed its data/output checks. Two complete independent matrix runs produced identical cycle counts.

| Workload | Commodore CP/M 3.0 cycles | Reference ZPM cycles | Our CP/M cycles | Our speedup over stock |
| --- | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | 22,569,942 / 25,031,489 | 22,435,606 / 24,618,390 | 19,729,452 / 20,119,865 | 1.14x / 1.24x |
| Turbo Pascal compile/run | 20,739,982 / 23,158,422 | 20,562,234 / 22,687,962 | 17,442,328 / 17,750,772 | 1.19x / 1.30x |
| WordStar edit/save | 40,399,910 / 45,380,022 | 39,948,525 / 44,452,116 | 32,709,330 / 36,137,570 | 1.24x / 1.26x |
| TYPE README.TXT [NOPAGE] | 41,760,598 / 44,319,046 | 38,208,759 / 40,517,701 | 26,030,095 / 26,058,892 | 1.60x / 1.70x |

PAL-time equivalents in seconds, **first / repeated**. Empty cells indicate combinations that were not measured.

| Workload | Stock CP/M | Reference ZPM | Our CP/M | Our CP/M + optimized ROM |
| --- | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | 22.91 / 25.41 | 22.77 / 24.99 | 20.02 / 20.42 |  |
| Turbo Pascal compile/run | 21.05 / 23.51 | 20.87 / 23.03 | 17.70 / 18.02 |  |
| WordStar edit/save | 41.00 / 46.06 | 40.55 / 45.12 | 33.20 / 36.68 |  |
| TYPE README.TXT [NOPAGE] | 42.39 / 44.98 | 38.78 / 41.12 | 26.42 / 26.45 | 25.54 / 25.51 |

Speedup relative to stock CP/M, **first / repeated**, calculated from the recorded cycles as stock time divided by the tested system's time. The optimized-ROM column includes both the OS and ROM gains; it is separate from the OS-only comparison.

| Workload | Stock CP/M | Reference ZPM | Our CP/M | Our CP/M + optimized ROM |
| --- | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | 1.00x / 1.00x | 1.01x / 1.02x | 1.14x / 1.24x |  |
| Turbo Pascal compile/run | 1.00x / 1.00x | 1.01x / 1.02x | 1.19x / 1.30x |  |
| WordStar edit/save | 1.00x / 1.00x | 1.01x / 1.02x | 1.24x / 1.26x |  |
| TYPE README.TXT [NOPAGE] | 1.00x / 1.00x | 1.09x / 1.09x | 1.60x / 1.70x | 1.66x / 1.76x |

These are results for the stated workloads and 1581 setup. They do not establish the same speedups on every application, RAM disk, 1541/1571 or physical machine. Application I/O remains part of the measured task: the BASIC/Pascal results are not interpreter/compiler CPU-only measurements.

## Separate optimized-ROM pair

Only TYPE is repeated with the companion's optimized U35 318020-05. The OS disk, application disk and hardware remain identical; the ROM is the single changed factor. These gains are excluded from the OS-only speedup figures above; the explicitly labeled optimized-ROM column includes them.

Original ROM: **26,030,095 / 26,058,892 cycles**. Optimized ROM: **25,165,134 / 25,131,297 cycles**, or 25.54 / 25.51 seconds. This reduces this command's time by 3.3% / 3.6%.

## Reproduction

```sh
make benchmark-apps TYPE_ROM_PAIR=y
make benchmark-apps APP_WORKLOADS="basic pascal wordstar type"
# Original ROM can be supplied independently of the companion checkout:
make benchmark-apps STOCK_ROM=/path/to/kernal.318020-05.bin
```

The default ROM input is `../c128-z80-rom-optimized/assets/roms/kernal.318020-05.bin`; its checksum is pinned. Set `ROM_PROJECT` for a different companion path. `TYPE_ROM_PAIR=y` additionally requires its existing public optimized 16 KiB build. `APP_WORKLOADS` selects a subset. Trial disks, monitor logs, display captures and per-trial results remain in `build/application-benchmark/`; `results.json` contains the selected matrix. [Recorded full result artifact](benchmarks/applications-2026-12-03.json)

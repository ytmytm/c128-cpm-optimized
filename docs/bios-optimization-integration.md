# Selected BIOS optimizations: integration and paired-ROM results

The current build enables eight independent optimizations. The application tables below include the ZPM3 disk changes. [Technical notes](bios-optimization-changes.md) describe the first seven BIOS changes. [Disk performance and exchange safety](performance.md) describes the eighth switch.

## Selected defaults

| Switch | Default | Effective implementation |
| --- | --- | --- |
| OPT_CONST | y | Common keyboard state and empty-poll shortcut |
| OPT_AUXIST | y | Guarded single-ACIA AUXIST in ACIA builds |
| OPT_GEORAM | y | Hybrid direct 8502 bank-0 / native Z80 bank-1 MULTIO |
| OPT_BANK23 | y | Hybrid N: with forward physical sectors |
| OPT_MOVE_LDI | y | Bank-1 staged 16-LDI bursts, 58K only |
| OPT_ADM31 | y | Literal-base default terminal entry; general entry retained |
| OPT_PRINTER | y | Remove identity-conversion dispatch; thirteen fewer code bytes |
| OPT_ZPM3 | y | ZPM3 buffer lookup, directory reuse, disk-change checks, native 1581 grouped reads and 1571 MFM verification |
| REU_MOVE | n | Separate opt-in 64 KiB reservation, as previously agreed |

GeoRAM/native N: engines are omitted from common RAM with TPA60; direct bank-0 GeoRAM and forward-order 8502 N: remain. The extra LDI helper is also omitted with TPA60 to preserve the 60K allocation. GCR endpoints, OUTI, fixed-sector LDI, cache20, UART bypass and boot packing stay outside the selected production paths.

The builder stages selected patches in a private copy and never edits bios/. A content-sensitive optimization-flags dependency rebuilds existing image names when a flag changes. Per-image optimizations.json records requested/effective selection; CXEQU.LIB and PRN/SYM listings describe what was assembled. Build different flag selections sequentially in one checkout, or use independent copies. The application controls used sequential builds and immutable D81 snapshots.

## Measurement method

The [application archive](benchmarks/applications-zpm3.json) contains 40 trials across five disk configurations, four tasks and two U35 ROMs. Each trial starts a fresh PAL x128 3.8 SVN r44935 instance with a 128 KiB C128, 80 columns, 16 KiB VDC and no RAM cartridge. True-drive 1581s on 8 and 9 hold the system and application disks. The local image is `128k-reu.d81` with the classic CCP. All three local builds use identical hardware settings.

The unchanged reference is [Commodore CP/M 3.0, 28 May 1987, 622-5002336](https://www.zimmers.net/anonftp/pub/cbm/demodisks/c128/cpm.622-5002336.d81.gz). The archive records the source image hash, both ROM hashes, the independent ZPM reference, the three local build manifests and application disk hashes. Each workload used identical input bytes across systems. TYPE reads the frozen README with NOPAGE. See the [application method](application-performance.md) for input adapters and output checks.

Each trial times two complete runs after startup, including program loading and disk I/O. The first run starts after SUBMIT has initialized. The repeat retains system state. The README uses the repeat as in earlier editions. Seconds are emulated cycles divided by 985,248. Ratios use unrounded cycles. These are individual runs. Disk rotation can affect the result even when a CPU path gets shorter.

## Application times

Seconds, first / repeat. The first three columns use the original U35.

| Workload | Stock | Reference ZPM | Current CP/M | Current CP/M + companion ROM |
| --- | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | 22.91 / 25.41 | 22.77 / 24.99 | 17.06 / 16.91 | 17.02 / 16.91 |
| Turbo Pascal compile/run | 21.05 / 23.51 | 20.87 / 23.03 | 15.10 / 16.03 | 15.06 / 15.99 |
| WordStar edit/save | 41.00 / 46.06 | 40.55 / 45.12 | 28.87 / 33.59 | 28.57 / 33.29 |
| TYPE text/scrolling | 42.39 / 44.98 | 38.78 / 41.12 | 23.58 / 24.53 | 22.69 / 23.60 |

Speed relative to Commodore CP/M with its original U35, first / repeat. The last column includes the independent ROM upgrade.

| Workload | Reference ZPM | Current CP/M | Current CP/M + companion ROM |
| --- | ---: | ---: | ---: |
| BASIC-80 file I/O | 1.01× / 1.02× | 1.34× / 1.50× | 1.35× / 1.50× |
| Turbo Pascal compile/run | 1.01× / 1.02× | 1.39× / 1.47× | 1.40× / 1.47× |
| WordStar edit/save | 1.01× / 1.02× | 1.42× / 1.37× | 1.44× / 1.38× |
| TYPE text/scrolling | 1.09× / 1.09× | 1.80× / 1.83× | 1.87× / 1.91× |

Seconds with the companion U35 on every system, first / repeat.

| Workload | Stock | Reference ZPM | Current CP/M |
| --- | ---: | ---: | ---: |
| BASIC-80 file I/O | 22.89 / 25.41 | 22.73 / 24.93 | 17.02 / 16.91 |
| Turbo Pascal compile/run | 20.91 / 23.31 | 20.71 / 22.93 | 15.06 / 15.99 |
| WordStar edit/save | 40.70 / 45.74 | 40.24 / 44.82 | 28.57 / 33.29 |
| TYPE text/scrolling | 41.26 / 43.76 | 37.68 / 39.90 | 22.69 / 23.60 |

## Incremental ZPM3 effect

Both local controls still use Simeon Cran's ZPM3. The first disables all eight switches. The second keeps the seven BIOS switches enabled and sets only `OPT_ZPM3=n`. The current build enables all eight. These columns show seconds, first / repeat, on the original U35.

| Workload | All off | Only ZPM3 optimizations off | Current CP/M |
| --- | ---: | ---: | ---: |
| BASIC-80 file I/O | 20.04 / 20.68 | 19.95 / 20.58 | 17.06 / 16.91 |
| Turbo Pascal compile/run | 17.71 / 18.31 | 17.75 / 18.29 | 15.10 / 16.03 |
| WordStar edit/save | 33.20 / 36.98 | 33.24 / 36.98 | 28.87 / 33.59 |
| TYPE text/scrolling | 26.46 / 26.73 | 24.88 / 25.19 | 23.58 / 24.53 |

Time saved by enabling only the ZPM3 changes under each ROM, first / repeat. BASIC and Pascal benefit most on this disk pair. TYPE spends much of its time on console output.

| Workload | Original U35 | Companion U35 |
| --- | ---: | ---: |
| BASIC-80 file I/O | 14.5% / 17.8% | 14.7% / 17.8% |
| Turbo Pascal compile/run | 14.9% / 12.4% | 14.8% / 12.4% |
| WordStar edit/save | 13.1% / 9.1% | 13.4% / 9.1% |
| TYPE text/scrolling | 5.2% / 2.6% | 5.4% / 2.7% |

Seconds for the local controls with the companion U35, first / repeat.

| Workload | All off | Only ZPM3 optimizations off | Current CP/M |
| --- | ---: | ---: | ---: |
| BASIC-80 file I/O | 20.04 / 20.66 | 19.95 / 20.58 | 17.02 / 16.91 |
| Turbo Pascal compile/run | 17.65 / 18.26 | 17.68 / 18.26 | 15.06 / 15.99 |
| WordStar edit/save | 32.96 / 36.68 | 32.98 / 36.63 | 28.57 / 33.29 |
| TYPE text/scrolling | 25.52 / 25.80 | 23.98 / 24.25 | 22.69 / 23.60 |

## Verification of the integrated build

The 72 packaged images use 24 hardware and shell builds. All 24 report
58K TPA. The benchmark image matches the packaged `128k-reu.d81` byte
for byte. The build preserves the $E906 classic CCP vector for 128 KiB
REU and no-M: machines, with $E806 on GeoRAM and 256 KiB machines.
The [memory table](building.md#transient-program-area) gives actual program sizes.

The integration check covered both U35s with `make test`, `make benchmark`,
`make test-multio` and `make test-formats` (Commodore and GP with fresh
readback). The apps, ram and irq groups of `make test-release` passed
20 checks. These are selected groups from the release suite. A custom
60K ACIA $D700 run hit the emulator timeout on the original U35 and
passed on a separate rerun. IBM-8 DS write and cold readback tests used
a stock 1571 with the [private VICE fixture](vice-1571-mfm.md) on standard,
expanded GeoRAM with ACIA and 60K standard with ACIA. These checks cover
the different bank placements of the write and verify paths.

## Runtime paths, cycles

The following low-level tables and the 118-command acceptance record describe the earlier seven-switch integration. The current application tables above supersede its application results.

The same ROM is held fixed within each off/on pair. “Sequential” uses 128-byte BDOS reads; “grouped” uses distinct per-page patterns and verifies both the 16 KiB and 4 KiB groups. Read times are first / repeated.

| Workload | Off, original | On, original | Off, optimized | On, optimized |
| --- | ---: | ---: | ---: | ---: |
| 4,096 empty CONST polls | 1,060,116 | 487,444 | 1,060,116 | 487,444 |
| 4,096 ACIA AUXIST polls | 2,215,956 | 892,948 | 2,215,956 | 892,948 |
| GeoRAM 64 write/read pairs, bank 0 | 935,193 | 548,081 | 936,699 | 548,131 |
| GeoRAM 64 write/read pairs, bank 1 | 934,731 | 673,553 | 936,476 | 673,575 |
| GeoRAM sequential 20 KiB | 2,146,786 / 2,145,874 | 1,897,088 / 1,895,062 | 2,137,690 / 2,146,179 | 1,896,930 / 1,898,851 |
| GeoRAM grouped 20 KiB | 1,272,051 / 1,279,793 | 1,101,917 / 1,107,288 | 1,274,115 / 1,280,135 | 1,101,947 / 1,107,341 |
| N: 64 write/read pairs, bank 0 | 533,824 | 489,524 | 533,580 | 488,984 |
| N: 64 write/read pairs, bank 1 | 939,087 | 631,728 | 938,838 | 631,720 |
| N: sequential 20 KiB | 1,916,508 / 1,918,158 | 1,863,799 / 1,868,448 | 1,906,689 / 1,919,861 | 1,868,263 / 1,868,440 |
| N: grouped 20 KiB | 1,316,937 / 1,325,746 | 1,097,933 / 1,104,518 | 1,319,077 / 1,323,878 | 1,097,963 / 1,104,571 |

The console and rotating-file benchmark must be read as a sequence:

| Standard, 20 KiB workload | Off, original | On, original | Off, optimized | On, optimized |
| --- | ---: | ---: | ---: | ---: |
| 1,024 console characters | 2,011,342 | 1,855,322 | 1,966,073 | 1,811,300 |
| Following first A: read | 10,122,528 | 10,278,103 | 10,167,797 | 10,124,649 |
| Reopened A: read | 1,687,560 | 1,675,365 | 1,687,570 | 1,675,802 |
| 64 file lookups | 25,084,126 | 25,097,229 | 25,084,109 | 25,097,095 |
| Eight directory scans | 17,368,081 | 17,367,769 | 17,368,343 | 17,368,139 |
| Console + first read | 12,133,870 | 12,133,425 | 12,133,870 | 11,935,949 |

Console work improves, while the subsequent first-read wait shifts with drive rotation. With the original ROM the console+read sum differs by only 445 cycles; with the optimized ROM it falls by 197,921 cycles (about 0.20 s). Crossing a rotational waiting boundary is not evidence of faster media transfer. The warm-read reduction is small and repeatable. The 64-lookup workload is 13,103 cycles (0.052%) slower with the original ROM, so this selection is not a universal win for every operation. Printer dispatch is selected for code size rather than a claimed print-throughput improvement. The complete JSON also records expanded-profile file results and MOVE/MULTIO timings.

## Earlier seven-switch acceptance

The acceptance runner has recorded **118 individual acceptance commands**, with **0 failures**; each workload/configuration is paired with both ROMs. Six supplemental commands cover optional REU MOVE and 60K+ZCCP, giving **124 commands / 62 ROM pairs** overall, plus the ROM-independent negative build check. The full acceptance sequence completed and rebuilt the default family.

The native N: bank-0/1 driver guests also reject read/write DMA at FF00 and verify MMU restoration. The matrix covers both hardware profiles/no REU; all three ACIA addresses and actual QTERM IRQ/ring access; KEYFIG/CONF current and system-file restoration; CONST input states; native/legacy RAM byte order and grouped transfers; CPU return and interrupts; GeoRAM persistence across four capacities; all eight REU sizes and DMA-boundary/ownership cases; N: full-volume readback; 58K/60K layouts; D64/D71/D81 and boot units; tool/archive tests, DIFF and RAM preload scripts with both CCPs; every individual off switch and all-off operation. Supplemental runs exercise optional REU MOVE and 60K+ZCCP with both ROMs.

The all-off disks rebuilt in the main workspace match the independent control images byte for byte for both profiles. The final default family retains all seven requested y values and the same program contents as the immutable images used for the on measurements. Four CCP pairs have identical BIOS/BDOS systems; only the installed CCP/environment differs. Image hashes and layouts are included in the result artifact.

The build checks emitted Z80 relative-branch displacements against symbols, as well as existing 8502 branches and fixed QTERM addresses. A host-only negative test reconstructs the known overflowing LDI exits in an isolated source tree and confirms rejection before installing a disk image. Production source bytes remain untouched by the staging/negative-test mechanisms.

Physical-machine validation remains distinct from this emulator matrix. This integration does not remove the earlier hardware-confirmed 1 MHz CPU-return fix. The forward N: layout is volatile and reinitializes the old reverse-order volume; GeoRAM keeps its persistent representation and signature policy.

## Reproduction

To reproduce the application tables, first build and save a separate
`standard.d81` and `standard/optimizations.json` for each control.
Use `make build/standard.d81 OPT_ZPM3=n` for the one-switch control and
the [all-off flags](building.md#select-runtime-optimizations) for the other.
Run the command below once per saved image, with a different output path.
Then rebuild the default family and run the paired comparison.

```sh
python3 -B tests/app_performance.py --image "$IMAGE" --systems ours \
  --workloads basic pascal wordstar type --optimized-rom --output "$RESULTS"
```

```sh
make -j2 family
make test-build-branches
make test-optimizations
make benchmark-optimizations OPT_STATE=on
# Finish the first configuration before switching flags in the same checkout.
make benchmark-optimizations OPT_STATE=off
make family  # restore all recommended defaults
make benchmark-apps ROM_PAIR=y APP_WORKLOADS="basic pascal wordstar type"
```

The eight flags can be disabled independently, for example `make family OPT_CONST=n`. Inspect each image's build manifest before comparing it. Use immutable snapshots and separate result directories for on/off application trials; `tests/app_performance.py --image ... --systems ours --optimized-rom --output ...` supplies that path. The earlier [merge review](bios-optimization-review.md) and [research result archive](benchmarks/bios-research-review-2026-12-03.json) retain the historical independent-candidate evidence; the measurements on this page supersede those numbers for the selected combined production configuration.

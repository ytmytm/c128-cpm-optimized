# Selected BIOS optimizations: integration and paired-ROM results

The owner approved promotion of the recommended candidates with independent y/n selection and defaults of y. This report supersedes the earlier research-only selection status. The before/after assembly and nominal instruction costs remain in [the technical changes](bios-optimization-changes.md). Measurements here exercise the production switches, including their combined layout.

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
| REU_MOVE | n | Separate opt-in 64 KiB reservation, as previously agreed |

GeoRAM/native N: engines are omitted from common RAM with TPA60; direct bank-0 GeoRAM and forward-order 8502 N: remain. The extra LDI helper is also omitted with TPA60 to preserve the 60K allocation. GCR endpoints, OUTI, fixed-sector LDI, cache20, UART bypass, directory reuse and boot packing stay outside the selected production paths.

The builder stages selected patches in a private copy and never edits bios/. A content-sensitive optimization-flags dependency rebuilds existing image names when a flag changes. Per-image optimizations.json records requested/effective selection; CXEQU.LIB and PRN/SYM listings describe what was assembled. Build different flag selections sequentially in one checkout, or use independent copies. The all-off control here used a separate source copy and immutable image snapshots.

## Measurement method

PAL VICE x128 3.8 SVN r44935, 80 columns, 16 KiB VDC. The runtime-path suite uses true-drive 1571; the 1541/1581 and startup tests use their named drive models. Application trials use matched true-drive 1581s on 8 and 9, with REU/GeoRAM off and 128 KiB C128. Our timed application image uses the standard profile and default FastCPM CCP; ZCCP and expanded/GeoRAM combinations have separate functional/runtime coverage, not a full application cross-product. Original and public optimized U35 ROM hashes are stored in the [complete result data](benchmarks/optimization-integration-2026-12-03.json).

Every VICE acceptance/performance workload runs with both ROMs. Application figures include both ROMs on stock Commodore CP/M 3.0 (28 May 1987, 622-5002336), reference ZPM and our production BIOS. Frozen application binaries, scripted data and the historical README remain identical across systems. Times are emulated cycles divided by 985,248, not host warp time. Each application executes twice (first/repeated); our complete eight-case on/ROM application matrix was repeated independently and reproduced every cycle count exactly. Each file-benchmark flag/ROM combination also reproduced its two complete passes exactly.

## Application times

Seconds, first / repeated. The first three data columns hold the original ROM fixed. The fourth explicitly includes the independent ROM improvement.

| Workload | Stock | Reference ZPM | Ours, selected flags on | Ours + optimized ROM |
| --- | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | 22.91 / 25.41 | 22.77 / 24.99 | 19.93 / 20.56 | 19.97 / 20.56 |
| Turbo Pascal compile/run | 21.05 / 23.51 | 20.87 / 23.03 | 17.66 / 18.29 | 17.63 / 18.25 |
| WordStar edit/save | 41.00 / 46.06 | 40.55 / 45.12 | 33.20 / 36.92 | 32.92 / 36.62 |
| TYPE frozen README [NOPAGE] | 42.39 / 44.98 | 38.78 / 41.12 | 24.92 / 25.19 | 24.03 / 24.22 |

Throughput relative to stock with the original ROM, first / repeated. The last column is a combined BIOS+ROM result and is excluded from disk-BIOS headline claims.

| Workload | Stock | Reference ZPM | Ours | Ours + optimized ROM |
| --- | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | 1.00× / 1.00× | 1.01× / 1.02× | 1.15× / 1.24× | 1.15× / 1.24× |
| Turbo Pascal compile/run | 1.00× / 1.00× | 1.01× / 1.02× | 1.19× / 1.28× | 1.19× / 1.29× |
| WordStar edit/save | 1.00× / 1.00× | 1.01× / 1.02× | 1.24× / 1.25× | 1.25× / 1.26× |
| TYPE frozen README [NOPAGE] | 1.00× / 1.00× | 1.09× / 1.09× | 1.70× / 1.79× | 1.76× / 1.86× |

The optimized ROM was also tested on the reference systems, not only ours:

| Workload | Stock + optimized ROM | ZPM + optimized ROM | Ours + optimized ROM |
| --- | ---: | ---: | ---: |
| BASIC-80 file I/O | 22.89 / 25.41 | 22.73 / 24.93 | 19.97 / 20.56 |
| Turbo Pascal compile/run | 20.91 / 23.31 | 20.71 / 22.93 | 17.63 / 18.25 |
| WordStar edit/save | 40.70 / 45.74 | 40.24 / 44.82 | 32.92 / 36.62 |
| TYPE frozen README [NOPAGE] | 41.26 / 43.76 | 37.68 / 39.90 | 24.03 / 24.22 |

## Incremental all-off → all-on application comparison

These controls include the same shipped correctness fixes. They isolate selection of the seven runtime flags, rather than comparing against the older master snapshot or attributing historical FastCPM improvements to this integration.

| Workload | Off, original ROM | On, original ROM | Off, optimized ROM | On, optimized ROM |
| --- | ---: | ---: | ---: | ---: |
| BASIC-80 file I/O | 20.02 / 20.66 | 19.93 / 20.56 | 20.03 / 20.66 | 19.97 / 20.56 |
| Turbo Pascal compile/run | 17.68 / 18.29 | 17.66 / 18.29 | 17.67 / 18.24 | 17.63 / 18.25 |
| WordStar edit/save | 33.28 / 36.93 | 33.20 / 36.92 | 32.97 / 36.69 | 32.92 / 36.62 |
| TYPE frozen README [NOPAGE] | 26.44 / 26.69 | 24.92 / 25.19 | 25.52 / 25.79 | 24.03 / 24.22 |

Full-command timings need not improve monotonically with the ROM. A shorter console phase can reach a rotating disk at another phase. Use complete commands and cold/repeated results, rather than treating an isolated wait segment or a bare LDIR loop as application throughput.

## Runtime paths, cycles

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

## Acceptance and merge status

The acceptance runner has recorded **118 individual acceptance commands**, with **0 failures**; each workload/configuration is paired with both ROMs. Six supplemental commands cover optional REU MOVE and 60K+ZCCP, giving **124 commands / 62 ROM pairs** overall, plus the ROM-independent negative build check. The full acceptance sequence completed and rebuilt the default family.

The native N: bank-0/1 driver guests also reject read/write DMA at FF00 and verify MMU restoration. The matrix covers both hardware profiles/no REU; all three ACIA addresses and actual QTERM IRQ/ring access; KEYFIG/CONF current and system-file restoration; CONST input states; native/legacy RAM byte order and grouped transfers; CPU return and interrupts; GeoRAM persistence across four capacities; all eight REU sizes and DMA-boundary/ownership cases; N: full-volume readback; 58K/60K layouts; D64/D71/D81 and boot units; tool/archive tests, DIFF and RAM preload scripts with both CCPs; every individual off switch and all-off operation. Supplemental runs exercise optional REU MOVE and 60K+ZCCP with both ROMs.

The all-off disks rebuilt in the main workspace match the independent control images byte for byte for both profiles. The final default family retains all seven requested y values and the same program contents as the immutable images used for the on measurements. Four CCP pairs have identical BIOS/BDOS systems; only the installed CCP/environment differs. Image hashes and layouts are included in the result artifact.

The build checks emitted Z80 relative-branch displacements against symbols, as well as existing 8502 branches and fixed QTERM addresses. A host-only negative test reconstructs the known overflowing LDI exits in an isolated source tree and confirms rejection before installing a disk image. Production source bytes remain untouched by the staging/negative-test mechanisms.

Physical-machine validation remains distinct from this emulator matrix. This integration does not remove the earlier hardware-confirmed 1 MHz CPU-return fix. The forward N: layout is volatile and reinitializes the old reverse-order volume; GeoRAM keeps its persistent representation and signature policy.

## Reproduction

```sh
make -j2 family
make test-build-branches
make test-optimizations
make benchmark-optimizations OPT_STATE=on
# Finish the first configuration before switching flags in the same checkout.
make benchmark-optimizations OPT_STATE=off
make family  # restore all recommended defaults
make benchmark-apps ROM_PAIR=y
```

The seven flags can be disabled independently, for example `make family OPT_CONST=n`. Inspect each image's build manifest before comparing it. Use immutable snapshots and separate result directories for on/off application trials; `tests/app_performance.py --image ... --systems ours --optimized-rom --output ...` supplies that path. The earlier [merge review](bios-optimization-review.md) and [research result archive](benchmarks/bios-research-review-2026-12-03.json) retain the historical independent-candidate evidence; the measurements on this page supersede those numbers for the selected combined production configuration.

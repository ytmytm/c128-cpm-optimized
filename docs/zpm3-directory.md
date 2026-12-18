# ZPM3 directory and resident code experiments

Local follow-up to [the 20 KiB trials](zpm3-20k.md) on branch `experiment/zpm3-optimization`. [Raw cycles, image hashes, options and ROM hashes](benchmarks/zpm3-directory.json). The baseline is the local ZPM3 build with the usual BIOS optimizations. No production defaults changed.

## Why one open costs so much

The existing 1571 BENCH.COM repeatedly opens and closes TIMING.BIN using a fresh FCB. On the original U35, 64 pairs took 25,097,104 cycles. OPEN took 24,762,880 cycles, CLOSE took 305,178 and the guest loop accounted for the balance. All 64 BIOS READ calls occurred inside OPEN. They consumed 23,563,691 cycles (93.9%). The 1,533,413 remaining cycles include the guest, other BIOS routines and BDOS. Disk rotation can hide a CPU gain by extending the subsequent wait.

The new trace measures from the BIOS READ vector to the instruction after the banked CALL at $0E8A. It counts calls to directory buffer invalidation at $11BF. At $1E99 ZPM3 consults $1160, which tests the high bit at $2807 and searches the function list at $2837. On these floppies OPEN, CLOSE and Search First are in that list. Search Next is absent. The 64 pairs enter invalidation 128 times. The eight wildcard scans enter it eight times across eight Search First and 792 Search Next calls. A call to invalidate can find nothing left to discard.

| 1571, original U35 | 64 pairs, cycles | READ calls | 8 scans, cycles | READ calls |
|---|---:|---:|---:|---:|
| 2 directory + 20 data | 25,097,104 | 64 | 17,368,499 | 32 |
| 4 directory + 18 data | 25,196,309 | 64 | 17,370,317 | 32 |
| 2 + 20 with fixed media simulation | 1,723,879 | 1 | 15,674,651 | 24 |
| 4 + 18 with fixed media simulation | 1,811,686 | 1 | 9,475,448 | 3 |

The **fixed** diagnostic replaces the first three function numbers in bank 0 with duplicates of $13 during the lookup and scan loops, then restores them. This affects all users of the list, including HOME and hash decisions. It assumes the same disks stay mounted. The BIOS can report a disk change during physical I/O (see CXDISK.ASM, test$error). Skipping the read can leave a stale directory after a swap. Do not ship this change for removable drives. No such patch is installed on any image.

GENCPM rejected 4 + 20 for lack of buffer space. With 4 + 18, the second 20 KiB read went from 1 to 21 READ calls and from 1,675,483 to 9,654,458 cycles. Keep 2 + 20. Both layouts retained 58 KiB TPA and N: on expanded.

## Application impact

VICE 3.8 r44935, PAL C128 256 KiB, 80 columns, 16 KiB VDC, ACIA D700, REU and GeoRAM off, two true-drive 1581s. Original U35 seconds (cycles / 985248), first / repeated pass. The diagnostic applies from BEG to DONE on disposable disks with normal application writes and no disk swaps. The application input D81 hashes match within each row. The harness checks output files, readback, program completion and local QTERM echo as applicable.

| Workload | Usual 2 + 20 | Same layout with fixed media simulation | Time saved across both |
|---|---:|---:|---:|
| Turbo start and quit | 9.22 / 11.16 | 8.20 / 10.08 | 10.3% |
| QTERM | 7.05 / 8.36 | 5.11 / 7.17 | 20.3% |
| PIP 32 KiB | 28.56 / 30.66 | 27.86 / 29.90 | 2.5% |
| Pascal and BASIC | 36.52 / 35.30 | 31.48 / 31.26 | 12.7% |
| Add WordStar | 68.63 / 72.51 | 60.44 / 65.08 | 11.1% |
| All five | 102.88 / 112.32 | 94.77 / 103.15 | 8.0% |

With companion U35 the full two-pass total went from 214.50 to 197.02 seconds. With 4 + 18 the fixed diagnostic took 196.93 seconds on original U35 and 196.04 on companion. The 14.56x speedup in the repeated lookup loop is specific to that loop. These are individual emulated pairs.

## Resident prototypes

* `hash` updates the entry and remaining count in DE and BC on a rejected hash slot at RESBDOS3 $035A. The loop retains HL and avoids exchanging the stack top twice. Putting TIMING.BIN last raised skipped slots from 2,176 to 6,336. Time outside READ dropped from 2,218,966 to 2,130,676 cycles, while total cycles changed from 25,096,764 to 25,096,824. A full application session took 215.54 s versus 215.20 s.
* `cpir` searches the five BDOS 2 control codes with CPIR at $00E9. The 1,024-character loop fell from 1,855,231 to 1,844,513 cycles and TYPE from 50.11 to 49.99 s over two passes. The controls probe checks both exits with A, codes 08, 09, 11, 13, 7F and B. The mixed session took 215.31 s. Neither prototype justifies a default change.

Both relative branches were checked in linked images ($0348 and $0117). All builds passed standard and expanded checks with both ROMs, including distinct files through M: and both N: banks. In the 1571 JSON arrays the five entries are console, first read, second read, lookups and scans. Profiled normal timings matched the ordinary expanded benchmark exactly.

## Reproduction

`make disassemble-zpm3` uses z80dasm on both original SPR payloads, stripping headers and relocation maps. The listings under build/zpm3 cover 1,536 resident and 11,776 banked bytes. Addresses are module offsets. Add $100 for the SPR file offset. Known tables and workspace are marked, but this is linear disassembly and some inline data can still appear as instructions.

Run in Bash with ROM_PROJECT set to the companion checkout. The extra profiles use default build flags.

```bash
make -j3 all build/{standard,expanded}-{cpir,hash,dir4}.d71 \
    build/{expanded,expanded-cpir,expanded-hash,expanded-dir4}-d700.d{71,81}
for rom in "$ROM_PROJECT/assets/roms/kernal.318020-05.bin" \
           "$ROM_PROJECT/build/public/C128-U35-318020-05-Z80-optimized-16K.bin"; do
    make benchmark TEST_ROM="$rom"
    for suffix in '' -hash -cpir -dir4; do
        make benchmark-directory suffix="$suffix" TEST_ROM="$rom"
        case "$suffix" in
            ''|-hash) make benchmark-directory suffix="$suffix" DIRECTORY=late TEST_ROM="$rom" ;;
        esac
        case "$suffix" in
            ''|-dir4) make benchmark-directory suffix="$suffix" DIRECTORY=fixed TEST_ROM="$rom" ;;
        esac
        PROFILE_SUFFIX="$suffix" TEST_ROM="$rom" X128="$PWD/tools/vice_with_rom.py" \
            python3 -B tests/vice.py standard expanded
    done
done
for v in expanded expanded-cpir expanded-hash expanded-dir4; do
    cmd=(python3 -B tests/app_performance.py --rom-project "$ROM_PROJECT" --systems ours
         --optimized-rom --image build/$v-d700.d81)
    tasks=(launch qterm pip switch edit session)
    "${cmd[@]}" --workloads "${tasks[@]}" --output build/app-$v
    case "$v" in
        expanded|expanded-dir4) "${cmd[@]}" --fixed-media --workloads "${tasks[@]}" --output build/fixed-$v ;;
    esac
    case "$v" in
        expanded|expanded-cpir) "${cmd[@]}" --workloads controls type --output build/console-$v ;;
    esac
done
```

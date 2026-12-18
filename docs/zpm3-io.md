# Reducing physical I/O in ZPM3

Local experiment following [the BDOS profile](zpm3-review.md). Compare to `-lookup` at 26bd12e with the same U35. Keep the 2 KiB directory and 20 KiB data buffers, N: on expanded machines and 58 KiB TPA. Three opt-in suffixes isolate two changes. This measurement predates the [default switch and error tests](zpm3-crc.md).

## Directory reuse (-keep)

A register trace of the five-app session on two Commodore-format 1581 drives showed 39 of 196 first-pass and 47 of 210 repeated BIOS reads in the four directory sectors (track zero, sectors 0–3). DELETE, MAKE and RENAME could read the same sector repeatedly. ZPM3's table at banked $2837 already routed these operations through the linked media check at $1E9C. Even after receiving a zero drive latch the previous handler discarded the directory except on OPEN and CLOSE.

Return immediately on a confirmed unchanged native disk for all operations selected by the table. This removes nine bytes from that path. The probe still runs. Changed media, errors, A:/E: prompting, foreign formats, dirty data and the pre-write check keep their existing paths. This includes Search First and retains normal CLOSE error reporting. The earlier -clean shortcut is absent.

This saves 51 KiB of reading over two passes without enlarging the directory. Its main risk is extending reliance on the drive change latch to operations that modify metadata. An external writer, an unreported swap, or a program clearing the drive indication behind CP/M can leave stale entries. The write guard uses the same indication. Keep the change experimental until tested on actual drives.

## Native 1581 reads (-burst)

MULTIO already describes a contiguous sequence to the BIOS. On this geometry each BIOS sector is 1 KiB and each head exposes five BIOS sectors. The existing firmware command accepts a count of 512-byte sectors. Send twice the smaller of the remaining BIOS count and the space to the head boundary. Use the original translation for every group, including crossing the reserved DOS half-track. The original loop advances HL through consecutive sectors and receives a status per sector.

The kernel limits @CNT to 64 and clears it on SELDSK. Bit 7 records that a group has started. Subsequent READ calls for data already placed at DMA return success. Sector zero starts another command. The last call clears the count. Disk write entry and disk errors cancel the run. Single calls and the other formats retain their individual transfers. Writes remain ungrouped to preserve checks and avoid committing future records ahead of the caller.

The contract requires consecutive sectors and DMA addresses for the full BIOS MULTIO run. A direct BIOS caller that abandons the run without resetting MULTIO or selecting a drive can receive stale data. A later sector error within a burst can be reported at the first READ of that group and leave partial DMA data. The [follow-up](zpm3-crc.md) injects both CRC and late status errors. This is the principal reason to evaluate this separately from directory reuse. D700 moves the banked module down a page to $9300.

## Results

[Cycles, ROM and disk hashes, options and checks](benchmarks/zpm3-io.json). PAL C128, 256 KiB, 80 columns, ACIA D700, REU and GeoRAM off. Two true 1581 drives. Turbo Pascal, BASIC-80, WordStar, QTERM and PIP with output checks. Total seconds for two passes at 985248 Hz. The combined build is `-stream`. Savings are relative to the first row within each U35 column. These are incremental results against a local build.

| VICE 3.8 r44935 | Original U35 | Saved | Companion U35 | Saved | First / repeat BIOS reads |
|---|---:|---:|---:|---:|---:|
| lookup | 202.418 | — | 201.617 | — | 196 / 210 |
| keep | 193.888 | 4.21% | 193.166 | 4.19% | 171 / 184 |
| burst | 199.979 | 1.21% | 199.262 | 1.17% | 196 / 210 |
| stream | 191.327 | 5.48% | 190.507 | 5.51% | 171 / 184 |

The profile counts commands at RDFAST and sectors at RDMULTISECT. With both changes the driver executes 81 and 94 read commands instead of 196 and 210. It transfers 342 and 368 physical sectors instead of 392 and 420. Grouping eliminates command overhead while the data still crosses IEC. The baseline repeat differed by up to 0.16 s from the earlier run. The JSON includes those earlier totals per pass. Small differences are sensitive to disk rotation.

| Separate workload | Original lookup → stream (s) | Companion lookup → stream (s) |
|---|---:|---:|
| Turbo start/quit | 18.398 → 17.857 | 18.335 → 17.852 |
| PIP 32 KiB | 59.817 → 55.804 | 59.758 → 55.882 |
| 96 KiB in 1 KiB batches | 49.894 → 50.056 | 49.895 → 50.094 |
| 96 KiB in 16 KiB batches | 49.417 → 47.636 | 49.319 → 47.636 |

The 1 KiB batch already fits one native BIOS sector, so grouping cannot help it. On a 1571 the expanded 20 KiB benchmark on original U35 goes from 17,285,691 to 15,650,767 cycles for eight directory scans (9.46% saved). The first and warm reads are practically unchanged. A directory larger than the two slots still causes evictions.

## RAMBoard directory

VICE 3.10 with the sibling project's RAM expansion support. Both units use the indicated drive firmware. Only directory from 05a37cc was selected for RAMBoard. Compare within this emulator.

| Drive firmware | U35 | lookup (s) | keep (s) | stream (s) | Total saved |
|---|---|---:|---:|---:|---:|
| Factory | Original | 197.359 | 188.907 | 186.268 | 5.62% |
| Factory | Companion | 196.223 | 187.985 | 185.410 | 5.51% |
| Directory | Original | 220.494 | 211.792 | 209.554 | 4.96% |
| Directory | Companion | 219.391 | 210.676 | 208.554 | 4.94% |

**Controller correction.** The above executable lacked the WD177x and J1 switches. Its 12.5% penalty does not generalize to a correctly paired controller and jumper. The [controlled rerun and executable hashes](benchmarks/zpm3-controller.json) use a separate VICE 3.10 x128 linked from the current objects. Set both drive8wd177x and drive9wd177x to the specified controller and both J1 options to -1 (automatic). The step control uses directory/stock-step with WD1772_FAST=0. All cases issued 171 then 184 BIOS reads. JSON pairs are first and repeated cycles. The hits rows use the old executable with drive traces. Stock means factory DOS.

| Controller | Firmware | Original U35 (s) | Companion U35 (s) |
|---|---|---:|---:|
| WD1770 | Factory | 178.866 | 178.007 |
| WD1770 | Directory, stock step | 179.646 | 178.465 |
| WD1770 | Directory | 179.646 | 178.465 |
| WD1772 | Factory | 186.468 | 185.410 |
| WD1772 | Directory, stock step | 186.785 | 185.747 |
| WD1772 | Directory | 175.491 | 174.491 |

In the original traced directory run the two drives reached $DDA0 (candidate accepted) 8 and 24 times per pass, with zero hits at $DDA8. The CP/M directory starts at byte zero. The ROM extension caches logical DOS reads on its active directory track. The BIOS uses physical burst jobs $B2 and $B4. The WD1772 timing benefit tracks the faster step setting. Keep drive firmware changes separate from OS gains.

## Verification

* The combined build passed make test and make benchmark on both U35s, including distinct files on M: and both banks of N:, and N: with REU off. The three default D71 hashes and all nine experimental D71 hashes matched after rebuilding. In the linked standard, expanded and expanded D700 builds, checked 22 Z80 relative branches involving the media, burst and error paths and four 8502 branches per build. The longest forward JR to test$error has only two bytes of margin.
* [Linked command test](../tests/zpm3_burst.py) checks every starting sector and counts 0–64 from track 77, including the reserved head boundary for longer runs. All 325 cases per layout passed. This stops immediately before the IEC command or on the successful short return. The separate VICE multi128 guest reads 96 KiB in six 16 KiB batches, checking every word. The 1 KiB control uses the existing multi workload.
* The combined system passed 56 exchanges. The matrix covers 1541, 1571, 1581 factory and 1581 directory, both U35s and seven cases each. The clean payload case checks identical directories with different data. Dirty cases call CLOSE, OPEN, FLUSH, DELETE, MAKE or Search First after the swap. Each must see $01FF, leave the replacement image unchanged and recover all 12 KiB on reopen and after reset. JSON swap keys encode drive, U35 (0 original, 1 companion) and operation. Values count BIOS reads.
* On each U35 the standard system formatted Commodore and GP media, copied 32 KiB, then read the file in a fresh emulator and compared every byte. Format timings are format, write and read cycles. The native shortcut does not apply to GP. No new PCW or 1571 MFM results are claimed.

## Reproduction

Use absolute ROM_PROJECT and RAMEXP paths as in the [drive tests](zpm3-drive-rom.md). For application timings, leave X128 unset for VICE 3.8. For the separate VICE 3.10 runs export X128=$PWD/tests/drive_rom.py, DRIVE_MODEL=1581 and DRIVE_ROM=stock or directory with RAMEXP set. Use the same drive firmware on both units.

```sh
for v in lookup keep burst stream; do
    make all suffix=-$v build/expanded-$v-d700.d71 build/expanded-$v-d700.d81
    python3 -B tests/app_performance.py --rom-project "$ROM_PROJECT" --systems ours \
        --optimized-rom --image build/expanded-$v-d700.d81 --workloads session \
        --profile-zpm --output build/io/profile-$v
done
# Python z80 1.2.0
python3 -B tests/zpm3_burst.py
for rom in "$ROM_PROJECT/assets/roms/kernal.318020-05.bin" \
           "$ROM_PROJECT/build/public/C128-U35-318020-05-Z80-optimized-16K.bin"; do
    export TEST_ROM="$rom" X128="$PWD/tools/vice_with_rom.py"
    make test benchmark suffix=-stream KIB=20
    PROFILE_SUFFIX=-stream make test-formats D81=build/expanded-stream.d81
    for d in 1541 1571 1581; do
        python3 -B tests/zpm3_swap.py "$d" stream build/check --payload
        for op in close open flush delete make search; do
            python3 -B tests/zpm3_swap.py "$d" stream build/check --dirty "$op"
        done
    done
done
```

For the RAMBoard swap cases repeat the 1581 loop with the directory wrapper. For individual application pairs replace the session and profile options with `--workloads launch pip multi multi128` and use separate output directories.

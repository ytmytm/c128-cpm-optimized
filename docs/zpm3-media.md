# Checking removable media before discarding the ZPM3 directory

Local experiment on `experiment/zpm3-optimization`. The [measurements](benchmarks/zpm3-media.json) include per-pass cycles, image and ROM hashes, build options and BIOS call counts. Baseline is the local ZPM3 system at 4d500dc. All variants keep 58 KiB TPA, 2 KiB directory and 20 KiB data buffers, and N: on expanded machines. Production defaults and original SPRs are unchanged.

## Three small changes together

`combined` applies the [BCB head fix](zpm3-20k.md), [resident hash loop and BDOS 2 CPIR](zpm3-directory.md) together in the private build. Both relative jumps still reach the original targets at resident offsets $0348 and $0117. The standard and expanded functional tests passed with both U35s, including distinct files on M: and both N: banks on expanded.

1571, expanded, original U35, BENCH.COM in JSON array order. Positive percentages mean fewer cycles.

| Work | Base | Combined | Saved |
|---|---:|---:|---:|
| Console | 1,855,231 | 1,844,292 | 0.59% |
| First 20 KiB | 10,278,678 | 10,091,637 | 1.82% |
| Second 20 KiB | 1,675,483 | 1,645,568 | 1.79% |
| 64 OPEN/CLOSE | 25,097,104 | 25,127,896 | −0.12% |
| Eight scans | 17,368,499 | 17,367,414 | 0.01% |

The second 20 KiB read also saved 1.77% with companion U35. The first read cost 0.10% more on that ROM. Disk rotation affects the result. Across two 1581 passes on original U35, TYPE saved 0.32%, controls 0.74%, single 0.76% and scatter 0.17%. The full session took 215.34 s vs 215.20 s, with two extra READs on the repeated pass. Individual loop gains cannot be added to predict application time.

## A different path through OPEN and CLOSE

The [earlier trace](zpm3-directory.md) placed most repeated OPEN time inside a physical directory read. M: and N: already declare permanent media (CKS $8000 in CXRAMDSK and CXRAM23D). Keep the existing format recognition, sector translation, error handling and RAM disk paths. For a removable disk, test whether the drive has seen a change before discarding directory buffers.

The monitor redirects the conditional CALL at banked offset $1E9C after checking its linked operand. Only B: OPEN and CLOSE take the experimental path. Other calls still reach $11BF, including Search First when selected by the original ZPM3 table. Through ?fun65 function 9, an 8502 fragment sends M-R for one byte on the existing logical file 16. Zero retains the buffers. Nonzero or a detected I/O error invokes the old invalidation routine. The probe never clears the drive flag.

The [1541 memory map](https://www.commodore.ca/wp-content/uploads/2018/11/the_complete_commodore_inner_space_anthology-www-commodore-ca.pdf#page=62) and [1571 DOS listing](https://oldcrap.org/wp-content/uploads/2024/02/commodore-1571-dos-and-controller-routines.pdf#page=9) associate $1C with write-protect changes. For 1581 the choice of $25 is empirical. In VICE, snapshots of drive RAM and the IEC replies both changed from 0 to 1. A write-protect transition does not uniquely identify a disk.

## Swap regression

PAL C128, VICE 3.8 r44935, 256 KiB, 80 columns, true drives. Boot A: on 1571 unit 8. B: unit 9 holds MEDIA.BIN with one 128-byte record. Time only the second OPEN/CLOSE with a fresh FCB. Eject and attach another disk of the same format with three records under the same name. Allow the drive door to settle. Probe again, then reset B: using BDOS 37 and probe once more. The two READ counts in JSON cover the timed repeat and the post-swap probe before reset.

| B: | Base cycles | Poll both | BIOS READs after swap, both variants |
|---|---:|---:|---:|
| 1541 GCR | 2,560,301 | 65,998 | 4 |
| 1571 GCR | 394,294 | 54,662 | 6 |
| 1581 Commodore | 155,066 | 54,272 | 6 |
| 1581 GP | 92,431 | 54,239 | 10 |

Original U35. Every baseline repeat needed one READ. Polling removed it. A preliminary read-only workload polling OPEN alone and bypassing CLOSE used 40,792 / 35,316 / 35,445 cycles on the first three formats. The retained prototype checks both operations because a real CLOSE may update the directory.

Normal and poll returned 1, 1, 3, 3. The earlier unconditional fixed-media simulation returned 1, 1, **1**, 3 on every format. Only explicit reset recovered the correct length there. GP requires reselecting the geometry after reset in the normal and poll runs. The separate standard-profile test-formats control formatted, wrote and read back 32 KiB after a fresh boot for both Commodore and GP with each ROM. JSON stores format, write and read cycles in that order, Commodore then GP. This control uses the ordinary system without the hook.

1571 MFM remains open. CXDISK has a separate MFM login path. In the VICE source examined, drive/driveimage.c accepts D81 for 1581, 2000 and 4000, while D71 exercises 1571 GCR. The GP result covers 1581 only.

## Application results

Two true-drive 1581s, ACIA D700, 16 KiB VDC, REU and GeoRAM off. Original U35, seconds for two passes at 985248 Hz. The harness uses identical input images, initialized CCP, temporary input adapters, output validation and QTERM loopback. Polling starts at BEG on disposable media. No swap occurs during these writes.

| Workload | Base | Combined | Poll | Both | Saved by poll alone |
|---|---:|---:|---:|---:|---:|
| Turbo start and quit | 20.39 | 20.39 | 18.39 | 18.39 | 9.77% |
| QTERM | 15.41 | 15.45 | 12.42 | 12.40 | 19.37% |
| PIP 32 KiB | 59.22 | 59.16 | 58.18 | 58.20 | 1.76% |
| Pascal and BASIC | 71.82 | 71.66 | 63.63 | 63.65 | 11.41% |
| Add WordStar | 141.14 | 140.92 | 126.63 | 126.45 | 10.28% |
| All five | 215.20 | 215.34 | 199.58 | 199.56 | 7.26% |

All five with polling went from 101,359,821 to 94,138,931 cycles on the first pass and 110,663,696 to 102,500,076 on the repeat. BIOS READs fell from 211 to 196 and from 223 to 209. Adding the small changes restored one READ. With companion U35 the baseline took 214.50 s, combined 214.73 s, poll 198.84 s and both 198.90 s. These are individual emulated pairs. The application percentages include application and CCP activity on B: and apply only to this fixture.

## Decision

Keep polling experimental. It recovered most of the [8% fixed-media saving](zpm3-directory.md) while detecting these swaps, including runs with unit 9 attached read-only (`ro` in JSON). The test assumes a specific drive DOS, open channel, unit mapping and spare 40-column screen RAM at $2000 and $2100 in bank 0. No space is reserved in a shipped BIOS. A zero from an unrelated firmware location or a change consumed by intervening I/O could leave stale data. Neither pending writes during a swap nor actual hardware have been validated.

A production design would put drive-specific change detection next to the BIOS login and I/O paths. Fall back to the full check for unknown firmware, ambiguous status, write operations and unverified geometries. Test swaps between formats, removal with no replacement and a change followed by unrelated I/O before trusting a retained directory. Measure writes separately. Polling has a real cost when the directory would have missed anyway.

## Reproduction

Use the companion checkout as ROM_PROJECT. The swap test needs ACME and objcopy in addition to the normal build tools. Each run prints one JSON record. The fixed case deliberately checks for the stale result.

```bash
make all build/standard-combined.d71 build/expanded-combined.d71 \
     build/expanded-d700.d81 build/expanded-combined-d700.d81
for rom in "$ROM_PROJECT/assets/roms/kernal.318020-05.bin" \
           "$ROM_PROJECT/build/public/C128-U35-318020-05-Z80-optimized-16K.bin"; do
    export TEST_ROM="$rom" X128="$PWD/tools/vice_with_rom.py"
    for suffix in '' -combined; do
        make benchmark benchmark-directory suffix="$suffix" KIB=20
        PROFILE_SUFFIX="$suffix" python3 -B tests/vice.py standard expanded
    done
    make test-formats D81="$PWD/build/expanded.d81"
    for d in 1541 1571 1581 gp; do
        for m in normal fixed poll; do
            python3 -B tests/zpm3_swap.py "$d" "$m" build/swap
        done
        python3 -B tests/zpm3_swap.py "$d" poll build/swap --read-only
    done
done
unset X128 TEST_ROM
for v in expanded expanded-combined; do
    cmd=(python3 -B tests/app_performance.py --rom-project "$ROM_PROJECT" --systems ours
         --optimized-rom --image "build/$v-d700.d81")
    tasks=(launch qterm pip switch edit session)
    "${cmd[@]}" --workloads "${tasks[@]}" type controls single scatter --output "build/apps-$v"
    "${cmd[@]}" --poll-media --workloads "${tasks[@]}" --output "build/poll-$v"
done
```

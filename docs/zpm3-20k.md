# ZPM3 with 20 KiB of data buffers

**Keep the original MULTIO policy and correct the buffer list head comparison.** On the original U35, forcing reads through the cache cut the second launch of an 8 KiB COM from 5.51 to 3.34 seconds. Across two passes of five programs it added 9.90 seconds. The two-byte list fix saved less than 0.1% in that session but removed redundant list updates.

This experiment used the local BIOS at `54298d2` on 2026-12-18. All four variants kept two directory buffers and twenty data buffers. On the native disks tested here each buffer holds 1 KiB. The [v20261218 release](improvements.md#changes-shipped-in-v20261218) includes the list fix. Both forced-buffering variants stayed experimental. See [current allocations](performance.md#current-buffer-allocation) for later changes to the D700 build and [application results](performance.md#what-changed-in-zpm3) for the full set of patches.

## Measurements

[Raw cycles, image and ROM hashes, build settings and traces](benchmarks/zpm3-20k.json). The baseline is the local build with its usual BIOS optimizations. Each experiment changes only the staged Simeon Cran ZPM3 BNKBDOS3.SPR. The 256 KiB builds retain N: with no preload. The BIOS and GENCPM settings stay fixed across each comparison.

VICE x128 3.8 r44935, PAL C128 256 KiB, 80 columns, 16 KiB VDC, ACIA D700, no REU or GeoRAM, true-drive 1581s on 8 and 9. A: boots and B: holds identical program and data disks across variants for each task. The [application harness](../tests/app_performance.py) runs each sequence twice on fresh media within one boot, including SUBMIT, return through CCP and command markers. It checks both language runtimes' results and completion counters, WordStar document and backup, QTERM local echo and both PIP copies. Turbo and WordStar use temporary input adapters. QTERM timing excludes INITACIA and remote traffic.

### 1581 application times

The baseline uses the original ZPM3 transfer policy. “Both directions” forces buffered MULTIO reads and writes. “Read only” forces buffered MULTIO reads. “List head” changes only the pointer comparison. A dash marks an unmeasured combination.

Seconds with original U35, first / repeated pass, calculated from emulated cycles at 985248 Hz. Small timing differences may reflect disk rotation. These are paired runs in the emulator.

| Task | Baseline | Both directions | Read only | List head |
|---|---:|---:|---:|---:|
| 8 KiB COM | 3.86 / 5.51 | 4.17 / 3.34 | 4.17 / 3.34 | 3.83 / 5.48 |
| QTERM | 7.05 / 8.36 | 7.64 / 5.34 | 7.64 / 5.34 | 7.05 / 8.40 |
| Turbo start and quit | 9.22 / 11.16 | 10.42 / 12.79 | 10.42 / 12.79 | 9.22 / 11.16 |
| PIP 32 KiB on B: | 28.56 / 30.66 | 31.03 / 33.83 | 30.17 / 32.49 | 28.51 / 30.69 |
| Turbo and BASIC-80 | 36.52 / 35.30 | 38.62 / 40.80 | 38.58 / 40.78 | 36.56 / 35.30 |
| Add WordStar | 68.63 / 72.51 | 71.39 / 75.25 | 71.39 / 75.23 | 68.55 / 72.42 |
| All five including QTERM and PIP | 102.88 / 112.32 | 108.07 / 118.24 | 107.79 / 117.30 | 102.81 / 112.30 |
| 96 KiB in 1 KiB batches | 26.08 / 27.67 | 29.60 / 32.01 | 29.60 / 32.01 | 26.08 / 27.67 |
| 16 KiB read, overwrite, flush and reread | 18.16 / 19.71 | 16.04 / 13.84 | 19.36 / 17.17 | 18.20 / 19.77 |
| Sequential 96 KiB, 128 B calls | 30.68 / 33.05 | 30.66 / 33.05 | 30.66 / 33.05 | 30.43 / 32.82 |
| Interleaved 96 KiB, 128 B calls | 66.59 / 68.94 | — | — | 66.56 / 68.95 |

Seconds with the companion U35, first / repeated pass.

| Task | Baseline | Both directions | Read only | List head |
|---|---:|---:|---:|---:|
| 8 KiB COM | 3.83 / 5.48 | 4.16 / 3.34 | 4.15 / 3.36 | 3.83 / 5.48 |
| QTERM | 6.96 / 8.33 | 7.56 / 5.26 | 7.50 / 5.26 | 6.96 / 8.33 |
| Turbo start and quit | 9.22 / 11.12 | 10.42 / 12.79 | 10.40 / 12.74 | 9.22 / 11.12 |
| PIP 32 KiB on B: | 28.49 / 30.61 | 31.01 / 33.89 | 30.13 / 32.45 | 28.51 / 30.63 |
| Turbo and BASIC-80 | 36.46 / 35.20 | 38.54 / 40.74 | 38.54 / 40.74 | 36.40 / 35.20 |
| Add WordStar | 68.27 / 72.09 | 70.91 / 74.86 | 70.95 / 74.86 | 68.23 / 72.12 |
| All five including QTERM and PIP | 102.48 / 112.02 | 107.77 / 117.86 | 107.32 / 116.92 | 102.46 / 111.94 |
| 96 KiB in 1 KiB batches | 26.08 / 27.63 | 29.63 / 32.00 | 29.58 / 31.95 | 26.08 / 27.63 |
| 16 KiB read, overwrite, flush and reread | 18.12 / 19.77 | 16.00 / 13.81 | 19.38 / 17.25 | 18.12 / 19.75 |
| Sequential 96 KiB, 128 B calls | 30.67 / 33.02 | 30.67 / 33.02 | 30.67 / 32.98 | 30.43 / 32.80 |
| Interleaved 96 KiB, 128 B calls | 66.56 / 68.89 | — | — | 66.56 / 68.89 |

Two five-program passes took 215.20 s on baseline, 226.32 s with both directions buffered (+5.17%), 225.09 s with only reads buffered (+4.60%) and 215.12 s with the list fix. Companion U35 totals in the same order were 214.50, 225.63, 224.24 and 214.40 s.

### Which workloads avoided disk reads?

BIOS READ calls, first / repeated pass. Both U35s gave identical counts. The harness recorded these calls for the eight tasks below. A BIOS call can be served by the drive’s own cache.

| Task | Baseline | Both directions | Read only | List head |
|---|---:|---:|---:|---:|
| 8 KiB COM | 11 / 12 | 11 / 4 | 11 / 4 | 11 / 12 |
| Turbo and BASIC-80 | 86 / 81 | 86 / 87 | 86 / 87 | 86 / 81 |
| Add WordStar | 142 / 146 | 142 / 146 | 142 / 146 | 142 / 146 |
| All five including QTERM and PIP | 211 / 223 | 211 / 223 | 211 / 223 | 211 / 223 |
| 96 KiB in 1 KiB batches | 101 / 101 | 101 / 102 | 101 / 102 | 101 / 101 |
| 16 KiB read, overwrite, flush and reread | 40 / 40 | 24 / 8 | 40 / 24 | 40 / 40 |
| Sequential 96 KiB, 128 B calls | 101 / 102 | 101 / 102 | 101 / 102 | 101 / 102 |
| Interleaved 96 KiB, 128 B calls | 101 / 102 | — | — | 101 / 102 |

The repeated COM launch avoided eight BIOS reads. The five-program session still needed 434 reads across both passes in every variant. The 96 KiB sequential scan in 1 KiB batches exceeded the 20 KiB pool and forced buffering added one read on the second pass.

## MULTIO experiments

* `both` changes the immediate at SPR offset $1AD0 from 2 to 129. The shared comparison keeps legal counts on the short-transfer path for reads and writes. The BDOS still completes the requested record count.
* `read` replaces six bytes at $1A7C plus one relocation bit at $3230. The read caller uses the buffered path for nonzero physical sector masks. Writes retain the regular direct transfer path.

The small COM benefits from reuse. Its second launch drops from 12 to 4 BIOS READ calls. All three builds make 211 then 223 READ calls in the mixed session, so forcing the extra buffering adds work without saving calls there. The overwrite guest is a special case. After CLOSE and FLUSH, immediate readback goes from 17 READ calls to 1 with both directions buffered. The timed write segment itself takes slightly longer and still makes 17 BIOS WRITE calls. The guest compares the data in a different DMA buffer and the host verifies the final on-disk bytes.

## Checking the first buffer on a hit

Local finding in the ZPM3 binary. The list walk at module offset $2AE5 reads the low byte into E and high byte into D. The move-to-front code writes that same order at $2AB7. After a match the test at $2AD1 instead loads D first, comparing a byte-swapped head pointer with the matching buffer control block (BCB). A match at the front therefore usually takes the relinking path again. The experiment swaps the two load opcodes at SPR offsets $2BD1 and $2BD3 (`56 23 5E` to `5E 23 56`). The linked CPM+.SYS differs at exactly two bytes for each tested profile. The replacement policy and allocation remain unchanged.

On the D700 build the harness resolves the relocated comparison from the linked image. It counts RET Z at $BEDF and the fall-through JR at $BEE0. Sequential 96 KiB reads showed 677 comparisons per pass and 677 relinks before, zero relinks after. To exercise hits away from the head, the random-read guest alternates records 0, 256, 512, 1, 257, 513 and so on. It showed 1439 comparisons per pass, with relinks dropping from 1439 to 672. Both guests verify every word. BIOS READ counts remained 101 then 102 in both tests.

## 1571 results on both memory profiles

The true-drive 1571 benchmark reads the same 20 KiB file twice in one process. The table gives emulated cycles. “Saved” compares the second read with `base` on the same machine and U35. The raw archive also includes the console loop. These runs use the standard and expanded builds without ACIA.

| U35 and RAM | Variant | First read | Second read | Saved | 64 lookups | 8 directory scans |
|---|---:|---:|---:|---:|---:|---:|
| Original 128K | base | 10,278,121 | 1,675,394 | — | 25,096,886 | 17,368,007 |
| Original 128K | both | 10,278,134 | 1,675,354 | 0.00% | 25,096,917 | 17,368,047 |
| Original 128K | read | 10,277,888 | 1,663,884 | 0.69% | 25,108,847 | 17,368,057 |
| Original 128K | head | 10,276,604 | 1,645,994 | 1.75% | 25,127,995 | 17,366,799 |
| Original 256K | base | 10,278,678 | 1,675,483 | — | 25,097,104 | 17,368,499 |
| Original 256K | both | 10,278,744 | 1,675,474 | 0.00% | 25,097,128 | 17,368,493 |
| Original 256K | read | 10,278,245 | 1,663,662 | 0.71% | 25,109,395 | 17,368,518 |
| Original 256K | head | 10,277,492 | 1,645,834 | 1.77% | 25,128,142 | 17,367,333 |
| Companion 128K | base | 10,124,655 | 1,675,794 | — | 25,097,087 | 17,368,094 |
| Companion 128K | both | 10,124,623 | 1,675,787 | 0.00% | 25,097,134 | 17,368,064 |
| Companion 128K | read | 10,123,946 | 1,663,876 | 0.71% | 25,109,576 | 17,368,007 |
| Companion 128K | head | 10,123,606 | 1,646,097 | 1.77% | 25,128,279 | 17,366,808 |
| Companion 256K | base | 10,125,426 | 1,675,256 | — | 25,096,768 | 17,368,650 |
| Companion 256K | both | 10,125,655 | 1,675,218 | 0.00% | 25,096,825 | 17,368,632 |
| Companion 256K | read | 10,125,166 | 1,663,482 | 0.70% | 25,109,026 | 17,368,665 |
| Companion 256K | head | 10,124,238 | 1,645,596 | 1.77% | 25,127,879 | 17,367,419 |

On the 256 KiB C128 with original U35, `head` saved 29,649 cycles on the second read (1.77%) but added 31,038 cycles to 64 lookups (0.12%). The first read changed by less than 0.02%. The list fix helps most when the requested data is already at the front of the buffer list.

All four builds passed the separate standard and expanded 1571 checks with each U35. The expanded run copied different files through M: and both banks of N: and verified the returned bytes. The two list probes reproduced the same cycle counts on an independent rerun of the head variant with both ROMs.

## Reproduction

Use experiment commit `48989c5`, which adds the test variants to `54298d2`. Run the commands from that checkout with its default BIOS flags. Current defaults already enable the full ZPM3 patch set and would change the baseline. Set ROM_PROJECT to the companion checkout. Run the application harness directly so it selects each U35.

```bash
make -j3 all build/{expanded,expanded-both,expanded-read,expanded-head}-d700.d{71,81} \
    build/{standard,expanded}-{both,read,head}.d71
for suffix in '' -both -read -head; do
    tasks=(launch com qterm pip switch edit session multi overwrite single)
    if [[ -z $suffix || $suffix == -head ]]; then tasks+=(scatter); fi
    python3 -B tests/app_performance.py --systems ours --rom-project "$ROM_PROJECT" \
        --image build/expanded$suffix-d700.d81 --output build/apps$suffix \
        --optimized-rom --workloads "${tasks[@]}"
done
for rom in "$ROM_PROJECT/assets/roms/kernal.318020-05.bin" \
           "$ROM_PROJECT/build/public/C128-U35-318020-05-Z80-optimized-16K.bin"; do
    make benchmark TEST_ROM="$rom"
    for suffix in '' -both -read -head; do
        export PROFILE_SUFFIX="$suffix" TEST_ROM="$rom" X128="$PWD/tools/vice_with_rom.py"
        if [[ -n $suffix ]]; then python3 -B tests/vice.py --benchmark-kib 20 standard expanded; fi
        python3 -B tests/vice.py standard expanded
        unset PROFILE_SUFFIX TEST_ROM X128
    done
done
```

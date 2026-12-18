# ZPM3 with 20 KiB of data buffers

Local experiments on 54298d2, 2026-12-18. Keep the existing MULTIO policy. A separate two-byte fix avoids redundant work in the buffer list. Its effect on the five-program session was below 0.1%. No release changes.

## Measurements

[Raw cycles, image and ROM hashes, build settings and traces](benchmarks/zpm3-20k.json). The baseline is the local build with its usual BIOS optimizations. Each experiment changes only the staged Simeon Cran ZPM3 BNKBDOS3.SPR. The 256 KiB builds retain N: with no preload. The BIOS and GENCPM settings stay fixed across each comparison.

VICE x128 3.8 r44935, PAL C128 256 KiB, 80 columns, 16 KiB VDC, ACIA D700, no REU or GeoRAM, true-drive 1581s on 8 and 9. A: boots and B: holds identical program and data disks across variants for each task. The [application harness](../tests/app_performance.py) runs each sequence twice on fresh media within one boot, including SUBMIT, return through CCP and command markers. It checks both language runtimes' results and completion counters, WordStar document and backup, QTERM local echo and both PIP copies. Turbo and WordStar use temporary input adapters. QTERM timing excludes INITACIA and remote traffic.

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

Two five-program passes took 215.20 s on baseline, 226.32 s with both directions buffered (+5.17%), 225.09 s with only reads buffered (+4.60%) and 215.12 s with the list fix. Companion U35 totals in the same order were 214.50, 225.63, 224.24 and 214.40 s.

## MULTIO experiments

* `both` changes the immediate at SPR offset $1AD0 from 2 to 129. The shared comparison keeps legal counts on the short-transfer path for reads and writes. The BDOS still completes the requested record count.
* `read` replaces six bytes at $1A7C plus one relocation bit at $3230. The read caller uses the buffered path for nonzero physical sector masks. Writes retain the regular direct transfer path.

The small COM benefits from reuse. Its second launch drops from 12 to 4 BIOS READ calls. All three builds make 211 then 223 READ calls in the mixed session, so forcing the extra buffering adds work without saving calls there. The overwrite guest is a special case. After CLOSE and FLUSH, immediate readback goes from 17 READ calls to 1 with both directions buffered. The timed write segment itself takes slightly longer and still makes 17 BIOS WRITE calls. The guest compares the data in a different DMA buffer and the host verifies the final on-disk bytes.

## Checking the first buffer on a hit

Local finding in the ZPM3 binary. The list walk at module offset $2AE5 reads the low byte into E and high byte into D. The move-to-front code writes that same order at $2AB7. After a match the test at $2AD1 instead loads D first, comparing a byte-swapped head pointer with the matching buffer control block (BCB). A match at the front therefore usually takes the relinking path again. The experiment swaps the two load opcodes at SPR offsets $2BD1 and $2BD3 (`56 23 5E` to `5E 23 56`). The linked CPM+.SYS differs at exactly two bytes for each tested profile. The replacement policy and allocation remain unchanged.

On the D700 build the harness resolves the relocated comparison from the linked image. It counts RET Z at $BEDF and the fall-through JR at $BEE0. Sequential 96 KiB reads showed 677 comparisons per pass and 677 relinks before, zero relinks after. To exercise hits away from the head, the random-read guest alternates records 0, 256, 512, 1, 257, 513 and so on. It showed 1439 comparisons per pass, with relinks dropping from 1439 to 672. Both guests verify every word. BIOS READ counts remained 101 then 102 in both tests.

For the separate true-drive 1571 benchmark, the JSON arrays give console, first 20 KiB read, second read in the same process, 64 lookups and 8 directory scans in cycles. On expanded hardware the second read dropped from 1,675,483 to 1,645,834 cycles (1.77%) with original U35 and from 1,675,256 to 1,645,596 with companion U35. First read time changed by less than 0.02%. The lookup loop took 0.12% longer on original U35. This is a narrow optimization.

All four builds passed the separate standard and expanded 1571 checks with each U35. The expanded run copied different files through M: and both banks of N: and verified the returned bytes. The two list probes reproduced the same cycle counts on an independent rerun of the head variant with both ROMs.

## Reproduction

Use the default BIOS optimization flags. Set ROM_PROJECT to the companion checkout. Run the application harness directly so it selects each U35.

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

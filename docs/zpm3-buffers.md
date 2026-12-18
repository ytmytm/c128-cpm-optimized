# Directory buffer sizing with ZPM3 drive polling

**Keep two directory buffers and twenty data buffers.** The extra directory slot saves about one second across two passes of the five-application session on 1581. Losing a data slot costs about eight seconds on a repeated 20 KiB read on 1571. The crossover depends on the workload. This is a local follow-up to [the media experiment](zpm3-media.md), with [raw cycles, hashes and build flags](benchmarks/zpm3-buffers.json).

## Allocation

The numbers are counts of shared floppy buffers in GENCPM. M: and N: retain their own pool. GENCPM rejected 3+20 on standard, expanded and expanded D700 with `Unable to allocate Data deblocking buffer space`. The four layouts below keep a total of 22 and 58 KiB TPA. A/B hashing stays on. PCW's 256-entry allocation in CXDISK is independent of the number of cached directory sectors.

The format changes how many bytes are useful per buffer. The D71 and Commodore D81 DPBs use 1024-byte records, so two directory buffers can hold 64 entries. GP and PCW use 512-byte records, so two hold 32 entries. A complete 256-entry PCW directory spans 16 such records. An OPEN can use the hash to select a single record.

## OPEN and CLOSE polling

VICE 3.8 r44935, PAL C128 256 KiB, 80 columns, true drives, original U35. The 1571 benchmark polls A: on unit 8. The 1581 applications poll B: on unit 9 using the D700 build. The test hook is active in emulator RAM only. Timings are seconds at 985248 Hz. The application rows sum first and repeat. All application inputs match within a row.

| Workload | 1+21 | 2+20 | 3+19 | 4+18 |
|---|---:|---:|---:|---:|
| 1571 first 20 KiB | 8.85 | 8.85 | 8.85 | 8.85 |
| 1571 repeat 20 KiB | 1.39 | 1.39 | 9.40 | 9.40 |
| Turbo start and quit | 18.95 | 18.39 | 18.39 | 18.39 |
| QTERM | 13.09 | 12.42 | 12.70 | 12.40 |
| PIP 32 KiB | 58.22 | 58.18 | 58.30 | 58.24 |
| Pascal and BASIC | 67.24 | 63.63 | 63.67 | 63.67 |
| Add WordStar | 129.79 | 126.63 | 126.67 | 126.47 |
| All five | 202.54 | 199.58 | 198.52 | 198.55 |
| All five, companion U35 | 201.88 | 198.84 | 197.84 | 197.84 |

At 2+20 the 1571 repeat makes zero BIOS READs. With 19 or 18 data slots the second forward pass evicts the remaining records and needs all 20 READs again. The 64 repeated OPEN/CLOSE pairs need zero READs for every layout. Eight scans still need 32 READs because each Search First invalidates the directory. On 1581 the full session at 2+20 makes 196 and 209 READs. At 3+19 and 4+18 it makes 196 and 206. One directory buffer raises those counts to 199 and 212.

## PCW 720K on 1581

The [JOYCE utilities disk](https://github.com/fdivitto/joyce-custom/blob/0ebcd9fa9eba034b853509e07def0960f2109c01/share/utils.dsk) runs on the sibling pico-1581 linked VICE 3.10 fixture, using the 318045-02 DOS and the PCW720 profile. Compare within this fixture. The 720 KiB raw image has nine 512-byte sectors per head and one reserved logical track. The guest selects PCW 720K, reads UTILS.TXT twice, performs 64 fresh OPEN/CLOSE pairs, scans eight times and runs PIP. The extracted copy on A: matches all 12,160 bytes. B: stays mounted read-only. This does not test PCW swaps or writes.

* Original disk, 26 occupied entries, 18 in user 0. With 2+20 on original U35, polling cuts 64 pairs from 6,262,295 to 3,651,087 cycles and from 64 READs to zero. The repeat of UTILS.TXT still needs 24 data READs at every tested size. Even 21 slots fall short. Eight scans need 16 READs at every size.
* The dense scratch copy adds 34 empty files, for 60 occupied entries across four sectors. With OPEN/CLOSE polling, eight scans need 32 READs for every layout. The extra slots cannot bridge invalidation at the start of each scan.

## Also checking before Search First

A separate monitor-only variant includes function 17. Search Next remains unchanged. Eight scans on original U35 give the following cycle counts and BIOS READ counts.

| Test | 2+20 | 4+18 |
|---|---:|---:|
| 1571, 99 matches per pass | 15,738,247 / 24 | 9,663,399 / 3 |
| 1581 PCW, 52 matches per pass | 7,102,249 / 31 | 6,048,034 / 17 |

The five-application session with this extension took 199.73 and 198.48 seconds respectively (198.84 and 197.75 with companion U35). At 2+20 the dense PCW scan actually took slightly longer despite one fewer READ. The additional IEC check has a cost. A scan-heavy setup might benefit from 4+18 with this extension. The [firmware and media-change limitations](zpm3-media.md) still apply. No production policy changes follow from these single emulated pairs.

## Reproduction

Use an absolute ROM_PROJECT path. PICO points to a built pico-1581 checkout with the linked VICE tree recorded in build/link-work-path. Convert the pinned JOYCE source using libdsk. The test checks the raw SHA-256 before making a scratch copy.

```bash
make all
dsktrans -format pcw720 -itype dsk -otype raw utils.dsk build/pcw.img
for s in -dir1 '' -dir3 -dir4; do
    v=expanded$s
    make "build/standard$s.d71" "build/$v.d71" "build/$v-d700.d81"
    for rom in "$ROM_PROJECT/assets/roms/kernal.318020-05.bin" \
               "$ROM_PROJECT/build/public/C128-U35-318020-05-Z80-optimized-16K.bin"; do
        export TEST_ROM="$rom"
        make benchmark suffix="$s" KIB=20
        X128="$PWD/tools/vice_with_rom.py" PROFILE_SUFFIX="$s" python3 -B tests/vice.py standard expanded
        make benchmark-directory suffix="$s" DIRECTORY=poll KIB=20
        pcw=(python3 -B tests/zpm3_pcw.py "$PICO" build/pcw.img "$v")
        "${pcw[@]}" --poll
        "${pcw[@]}" --poll --dense
        if [[ -z "$s" ]]; then "${pcw[@]}"; fi
        if [[ -z "$s" || "$s" == -dir4 ]]; then
            make benchmark-directory suffix="$s" DIRECTORY=poll-search KIB=20
            "${pcw[@]}" --poll-search --dense
        fi
    done
    unset TEST_ROM
    app=(python3 -B tests/app_performance.py --rom-project "$ROM_PROJECT" --systems ours
         --optimized-rom --image "build/$v-d700.d81")
    "${app[@]}" --poll-media --workloads launch qterm pip switch edit session --output "build/$v-poll"
    if [[ -z "$s" || "$s" == -dir4 ]]; then
        "${app[@]}" --poll-search --workloads session --output "build/$v-search"
    fi
done
```

In JSON, poll and poll-search arrays and the PCW baseline contain [cycles, BIOS READs] for first read, repeat, 64 pairs and eight scans. The first PCW timer starts when the selector accepts Return. The standard and expanded controls use ordinary BENCH.COM with console cycles first and no hook. Application arrays hold first and repeat cycles followed by first and repeat READ counts when traced.

# ZPM3 media checks in the linked C128 system

The local `-media` build on `experiment/zpm3-optimization` combines the [three small fixes](zpm3-media.md) with a banked CXDISK handler and FAST8502 command 20. It boots directly from disk. No monitor patch, fixed B: channel or screen RAM is needed. The measured builds retain 58 KiB TPA, two directory buffers, twenty data buffers and the expanded N: RAM disk. The three default D71 builds (standard, expanded and expanded D700) reproduced their previous SHA-256 values.

## What changed

The [1571 regression](zpm3-drive-rom.md) reproduced with both U35s on the unmodified local ZPM3. Replacing a disk with an identical directory but different file data returned the entire old 12 KiB, even after clearing the destination in guest memory. One BIOS READ refreshed the directory. All file data came from ZPM3 buffers.

The build checks and redirects the conditional CALL at BNKBDOS offset $1E9C after GENCPM. ZPM3's own table still decides which directory operations need checking. The handler obtains the drive mask and format from the selected extended DPH. FAST8502 uses the existing command channel with the BIOS boot-unit mapping and reads $1C on native GCR or $25 on native 1581 via M-R. Permanent drives stay on their original path. Foreign geometries and the A:/E: prompt path retain the ordinary directory check.

* Only a zero reply on OPEN or CLOSE permits retaining the directory. Other directory operations still invalidate it. A failed IEC probe reports an error.
* On a change, inspect the selected drive's data buffers for a pending write at BCB+4. The link is at BCB+13. Call the original ZPM3 routines at $11BA and $11BF to invalidate that drive's data and directory entries. A pending write or interrupted CLOSE reports a disk error. The unsaved change is lost. No old record should reach the replacement.
* A BIOS write to a native filesystem checks again, including a write from BDOS 48. ZPM3 handles BIOS $FF as media change and can return success from FLUSH at $0EB5. Returning BIOS error 1 for a refused write made the guest see $01FF in return-error mode. Raw Type0 operations bypass this guard. Commodore FORMAT uses those writes to put the header on track 40 immediately after formatting.
* The original SPR files are unchanged. The build checks instruction signatures and relocates the handler's five references to the linked BDOS. The new 8502 code ends below the VIC screen at $2C00. In each of the three linked systems I verified the destinations of 13 new Z80 and four 8502 relative branches against the private build symbols.

## Timings

[Cycles, ROM hashes, image hashes and flags](benchmarks/zpm3-linked.json). PAL C128, VICE 3.8 r44935, 256 KiB, 80 columns, true drives. Baseline is [local ZPM3](benchmarks/zpm3-media.json) with the same BIOS options. This measures the incremental disk change. Each comparison keeps U35 constant.

Two 1581 drives, D700, REU and GeoRAM off. Seconds for first and repeated passes together at 985248 Hz. Positive savings mean less time. The full session includes Turbo Pascal, BASIC-80, WordStar, QTERM and PIP. Separate workload rows use their own runs.

| Work | Original base | Original media | Saved | Companion base | Companion media | Saved |
|---|---:|---:|---:|---:|---:|---:|
| Turbo start/quit | 20.39 | 18.42 | 9.65% | 20.34 | 18.40 | 9.55% |
| QTERM | 15.41 | 11.68 | 24.18% | 15.29 | 11.46 | 25.04% |
| PIP 32 KiB | 59.22 | 60.00 | −1.31% | 59.10 | 59.96 | −1.45% |
| Full session | 215.20 | 202.82 | 5.75% | 214.50 | 202.22 | 5.72% |

Rebuilding the base reproduced both passes exactly on both U35s. The full session on original U35 used 95,600,411 and 104,225,431 cycles vs 101,359,821 and 110,663,696. The monitor prototype saved 7.26% and omitted the BIOS write guard. It also checked only B: after BEG. These differences prevent attributing the full gap to a single cause.

BENCH.COM on a 1571 with original U35, expanded profile. JSON arrays follow the order below. Disk rotation affects individual results.

| Work | Base cycles | Media cycles | Saved |
|---|---:|---:|---:|
| Console | 1,855,231 | 1,844,042 | 0.60% |
| First 20 KiB | 10,278,678 | 8,730,013 | 15.07% |
| Repeat 20 KiB | 1,675,483 | 1,337,679 | 20.16% |
| 64 OPEN/CLOSE | 25,097,104 | 3,885,647 | 84.52% |
| Eight scans | 17,368,499 | 17,421,893 | −0.31% |

## Verification and limits

The swap guest changes unit 9 at a qualified checkpoint. Length tests expect 1, 1, 3, 3 records. Payload tests compare the cold, repeated, post-exchange and post-reset reads byte for byte. The dirty tests first select BDOS return-error mode, modify a single 128-byte record, then verify an actual dirty B: buffer in bank 0 before exchange. The first call after exchange must return $01FF. The test compares the entire replacement image and both subsequent reads. Swap arrays count BIOS reads on repeat and after exchange, with a leading cold count for payload runs. Dirty runs include the extra work of preparing the write.

The 80 swap cases ran with both U35s, 40 per ROM. On 1571 and 1571CR with factory DOS or TrackCache, the clean payload test made 12 cold reads, zero repeated reads and 13 after exchange. The normal read succeeded before BDOS 37. The dirty cases cover OPEN, CLOSE and FLUSH. The 1541-II factory and RAMBOard cases and the native stock 1581 exercise the same paths. Read-only tests use the stock 1541, 1571 and 1581. GP exercises the fallback. The format tests write 32 KiB and verify after a fresh boot for both Commodore and GP. JSON format rows contain format, write and read cycles in that order. The [PCW fixture](zpm3-buffers.md) uses its own linked VICE 3.10 and checks a read-only file and PIP copy.

Keep this opt-in. The drive latch is a firmware convention and can be consumed by unrelated I/O. Testing covers same-format exchanges at the stated boundaries. There is no continuous monitoring while reading an already open file, firmware identification, guarantee against a swap between probe and transfer, or validation of removal without replacement, format changes, 1571 MFM or real hardware. Close files before exchange and reset the drive when changing disks. The [1581 cylinder and combined](zpm3-drive-rom.md) firmware defects remain separate.

## Reproduction

Use absolute paths for ROM_PROJECT and RAMEXP as in the [drive tests](zpm3-drive-rom.md). Run each case on both U35s.

```bash
make all suffix=-media build/expanded-media-d700.d71 build/expanded-media-d700.d81
for rom in "$ROM_PROJECT/assets/roms/kernal.318020-05.bin" \
           "$ROM_PROJECT/build/public/C128-U35-318020-05-Z80-optimized-16K.bin"; do
    export TEST_ROM="$rom" X128="$PWD/tools/vice_with_rom.py"
    make test benchmark suffix=-media KIB=20
    PROFILE_SUFFIX=-media python3 -B tests/formats.py build/expanded-media.d81
    python3 -B tests/zpm3_pcw.py "$PICO" build/pcw.img expanded-media
    for d in 1541 1571 1581 gp; do
        python3 -B tests/zpm3_swap.py "$d" media build/check
        python3 -B tests/zpm3_swap.py "$d" media build/check --payload
        if [ "$d" != gp ]; then
            python3 -B tests/zpm3_swap.py "$d" media build/check --payload --read-only
            for op in open close flush; do
                python3 -B tests/zpm3_swap.py "$d" media build/check --dirty "$op"
            done
        fi
    done
    DRIVE_MODEL=1571cr DRIVE_ROM=track VICE_X128=/usr/local/bin/x128 \
        X128="$PWD/tests/drive_rom.py" python3 -B tests/zpm3_swap.py 1571 media build/check --dirty flush
done
unset X128 TEST_ROM
python3 -B tests/app_performance.py --rom-project "$ROM_PROJECT" --systems ours \
    --optimized-rom --image build/expanded-media-d700.d81 --workloads session launch qterm pip \
    --output build/apps-media
```

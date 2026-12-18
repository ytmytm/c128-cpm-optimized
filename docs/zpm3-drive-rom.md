# Drive RAM expansion and ZPM3 media checks

Local experiment following [the directory buffer trials](zpm3-buffers.md). [Raw cycles, image and firmware hashes](benchmarks/zpm3-drive-rom.json). The disk system remains the expanded local build at da51584, 2+20 buffers and 58 KiB TPA. No firmware or production image was changed. Timings compare complete drive ROMs, including any decoder, step rate or controller changes.

## What survives a swap

PAL C128, 256 KiB, 80 columns, true drives. The first test changes MEDIA.BIN from one to three 128-byte records on unit 9. Normal ZPM3 and the monitor-only OPEN/CLOSE probe both returned 1, 1, 3, 3 before, on repeat, after exchange and after BDOS 37. Every poll observed 0 then 1. This passed on 1541-II, 1571, 1571CR and both 1581 geometries below with factory and expanded firmware and both U35s. PCW has a separate read-only fixture.

The second test keeps the same name, length, directory and disk layout. Every byte of a 12 KiB file changes. The guest reads 96 records with BDOS 20 and the host compares all bytes on all four passes. The first timed read follows a directory-only open to exclude initial login. The test deliberately fails on a mismatch. The same-directory test exposed failures invisible to the first test.

| Unit 9 | ROM | Data after exchange |
|---|---|---|
| 1541-II GCR | Factory and track | Correct |
| 1571 and 1571CR GCR | Factory and track | Old file until explicit BDOS 37 on completed runs |
| 1581 Commodore and GP | Factory and directory | Correct |
| 1581 Commodore and GP | Cylinder and combined | Incorrect on the first read, even before a swap |

**1571** returned the entire old file after the flag changed, even with a cleared guest destination. Only one BIOS READ occurred between exchange and verification. The new directory looked identical and all 12 data records remained cached. Explicit reset of B: recovered every byte. This also happens on the factory ROM without the ZPM3 patch. The probe currently invalidates only directory buffers. A reliable fix must also handle cached data and dirty buffers on media change. Until then reset the drive in CP/M after exchanging disks. No write across a swap was attempted.

**1581** cylinder and combined failed on the same offsets in every 12 KiB pass, 1024 through 5632 and 11264 through 11776 in steps of 512. The file begins at byte 4096 of the disk, so the first failure starts exactly 5120 bytes into a cylinder. In the boot test the expected JP at $EE00 was replaced by three $1A bytes with both U35s. Exclude these variants from timing comparisons.

On the [JOYCE PCW720 fixture](zpm3-buffers.md), PIP returned the right length but nine incorrect 512-byte chunks at offsets 4096 through 8192 on both cylinder variants. UTILS.TXT starts at allocation block 25. Adding the reserved track, 4608 + 25 × 2048 + 4096 = 13 × 4608, again a head boundary. This points to side selection or cache addressing on burst reads. The exact firmware defect remains unconfirmed. Factory and directory passed the 12,160-byte comparison. PCW media exchange and 1571 MFM were not tested.

## Timings

Original U35, VICE 3.10 from the 1581 checkout, cycles with ZPM3 OPEN/CLOSE polling. One pair per condition. For 1571 the first two reads are valid before the swap failure.

| Drive | Factory first 12 KiB | Expanded first | Time saved | Factory repeat | Expanded repeat |
|---|---:|---:|---:|---:|---:|
| 1541-II | 33,366,557 | 31,791,252 | 4.7% | 764,075 | 764,241 |
| 1571 | 4,845,582 | 4,459,096 | 8.0% | 753,987 | 754,259 |
| 1571CR | 4,845,817 | 4,115,324 | 15.1% | 754,212 | 754,187 |
| 1581 directory | 3,140,347 | 3,156,029 | −0.5% | 755,155 | 754,986 |
| 1581 GP directory | 3,340,354 | 3,357,845 | −0.5% | 3,673,108 | 3,707,967 |

A 1541-II monitor trace confirmed four $A052 cache hits and zero $A0DE fills during the repeated OPEN/CLOSE without polling. That pair still took 2,560,361 cycles vs 2,560,444 stock. With polling, no drive data read was needed and the pair took about 66,000 cycles on either ROM.

For the 1571 BENCH.COM comparison use VICE 3.8 r44935, which completed both ROM pairs. Original U35, cycles on A:.

| Work | Factory | Track | Factory + poll | Track + poll |
|---|---:|---:|---:|---:|
| First 20 KiB | 10,278,678 | 8,964,516 | 8,721,022 | 7,605,172 |
| Repeat | 1,675,483 | 1,860,481 | 1,369,048 | 1,369,453 |
| 64 OPEN/CLOSE | 25,097,104 | 12,640,528 | 3,917,633 | 3,920,291 |
| Eight scans | 17,368,499 | 15,793,437 | 17,357,564 | 16,116,650 |

Track caching saved 12.8% on the first read with polling (15.0% with companion U35). The 1571CR results in 3.8 were similar. Without polling, repeated lookups saved 49.6% but the repeat file read cost 11% more. On the local 3.10 binary with companion U35 and standalone 1571 track ROM, both BENCH.COM modes reported disk I/O errors on TIMING.BIN. The payload poll also failed to finish. The 1571CR track poll benchmark did not complete there either. The swap test for CR uses a stock boot drive on 8 and CR on 9. An exploratory configuration with two patched CR drives also failed to complete reliably. These are emulator observations, without a hardware diagnosis.

On two 1581s, VICE 3.10, D700, the five-application session used identical input images. Seconds for both passes at 985248 Hz.

| U35 | Factory | Directory | Factory + poll | Directory + poll |
|---|---:|---:|---:|---:|
| Original | 209.90 | 239.83 | 194.12 | 217.51 |
| Companion | 208.74 | 238.82 | 193.19 | 216.43 |

The directory ROM targets Commodore DOS directory sectors. CP/M has its own layout. The application session made exactly the same BIOS READ counts on the two ROMs (434 without polling, 405 with polling). With polling the directory firmware added 12.0% on original U35. Keep stock 1581 firmware for these workloads.

## Reproduction and data key

Use the local 15x1-ramexp-github directory as RAMEXP. Tested 1541-RAMBOard-FirstBank dd0b3b8 ($8000), 1571-TrackCacheROM 5c5e18f ($6000), 1581-RAMBOard-FirstBank 51ee365 ($2000). Use absolute paths. Build once before running cases.

```bash
make all build/expanded-d700.d81
export RAMEXP=/mnt/batibat/Maciejdev/15x1-ramexp-github
export X128="$PWD/tests/drive_rom.py"
export TEST_ROM="$ROM_PROJECT/assets/roms/kernal.318020-05.bin"
export DRIVE_MODEL=1571 DRIVE_ROM=track
python3 -B tests/zpm3_swap.py 1571 poll build/swap
python3 -B tests/zpm3_swap.py 1571 poll build/swap --payload
VICE_X128=/usr/local/bin/x128 python3 -B tests/vice.py --directory poll --benchmark-kib 20 expanded
export DRIVE_MODEL=1581 DRIVE_ROM=directory
python3 -B tests/app_performance.py --rom-project "$ROM_PROJECT" --systems ours --optimized-rom \
    --image build/expanded-d700.d81 --output build/app-directory --workloads session --poll-media
```

Repeat with stock, with normal instead of poll, and with TEST_ROM pointing to the companion build. DRIVE_MODEL 1541 selects 1541-II. For 1571cr use the same 1571 guest. For 1581 use 1581 or gp in the swap test and stock, directory, cylinder or combined. VICE applies the firmware to all matching units. The wrapper enables RAM on each. For PCW use the previous fixture with PCW_ROM pointing to the patched DOS and PCW_PEER pointing to a private build of rom_peer.so. In a scratch copy of pico-1581 12c9cad, pass true as the fifth argument of drive::reset in tests/burst_link/rom_peer.cpp and rebuild the shared object using tests/burst_link/rom_test.sh. Only the peer on unit 9 changes.

JSON records pair cycles and READ counts before and after the length change. Payload arrays contain first and repeat cycles followed by first, repeat and post-swap READ counts. The reset is excluded. The 3.10 results use the local x128 binary identified by SHA-256. The 3.8 controls are payload38, vice38 and cr38. BENCH.COM arrays follow console, first, repeat, lookups, scans. Apps store first and repeat cycles then both READ counts. PCW stores the four cycle counts followed by the four READ counts in first, repeat, lookups, scans order.

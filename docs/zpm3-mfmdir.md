# 1571 MFM directory caching, open FCBs and application workloads

The local `-mfmdir` experiment keeps directory buffers when a recognized
1571 reports unchanged MFM media. The cost of the M-R probe remains.
Unknown firmware still takes the existing directory refresh path.
`-mfm` is the matched control with directory refresh. Both include the
write fixes below. The [integrated build](building.md#zpm3-build-selection) now uses this path by default. The results here describe the original experimental images.

[Measurements, build flags and SHA-256 hashes](benchmarks/zpm3-mfmdir.json).
These are incremental comparisons on local ZPM3. All figures are PAL
emulated cycles. U35 index 0 is 318020-05, index 1 is the companion ROM.

## Exchange safety

The original [MFM guard](zpm3-mfm-guard.md) stopped pending writes, but
a second OPEN could acknowledge an exchange while another FCB still held
old block numbers. A guest opened X, exchanged disks with matching directories,
opened Y and wrote one record through X's old FCB. WRITE and FLUSH both
reported success. The replacement changed by 128 bytes in all 12 cases
(1541, 1571 GCR, native 1581 and three 1571 MFM layouts, both U35s).

When the directory hook detects a change, both experimental profiles
invalidate buffers and invoke ZPM3's write-protect routine (BDOS 28,
BNKBDOS3+$113E) before acknowledging it. The build checks the dispatch
vector and the routine's reference to the current drive and read-only
vector before relocating the call. The replacement remains readable.
All 12 repeats returned $02FF on the stale WRITE with BDOS 45 return
errors enabled. FLUSH had nothing to commit. BDOS 29 showed B: protected
and then clear after BDOS 37. The guest checked the replacement payload
before and after reset and the host compared the full image.

**Close files and flush on the original medium. Discard old FCBs after
an exchange, reset the drive (BDOS 37, DE=2 for B:) and reopen files.**
A program resetting a drive and reusing an old FCB can still bypass this
protection. Disk changes between the last check and transfer, ongoing
cached reads through open files, unknown firmware, A:/E: prompts and
real hardware remain outside the guarantee. The read-only state also
applies after a clean detected exchange. It can require an extra reset
before a legitimate write. Unsaved changes can be lost on eject.

The 144 expanded guest runs cover three formats, both U35s and four
1571 ROM images (including a development snapshot). Each combination ran same-disk CLOSE and a fresh emulator
readback, dirty OPEN/CLOSE/FLUSH on exchange and a full-cache clean swap.
All 72 dirty exchanges returned $01FF without a WD write. Full-cache
reads after login, repeat and exchange took 20, 0 and 21 BIOS READs.
The single extra read after exchange is the directory. Separate tests with stock firmware covered 30 more dirty
FLUSH cases across both U35s. Six removed the disk, six changed MFM
to GCR, six changed GCR to MFM and twelve covered every directed pair
of different MFM geometries. Each failed safely before attempting
another OPEN. The tests compare the old and replacement images and
stop after the rejected FLUSH. They do not automatically remount the
new geometry. The hybrid x128 logs the selected layout on each attach.

## Bank 1 and drive firmware

The first 32 KiB PIP workload exposed a nonrecoverable write error.
Status 7 recovery previously excluded bank 1. The ordinary Burst read
path already maps the selected DMA bank. The comparison loop now uses
the existing common clock byte instead of pushing on the stack while
bank 1 is mapped. Recovery still requires a recognized 1571, a single
sector, identical data, successful read and unchanged latch. All six
deliberately altered responses failed with $01FF on the original drive
ROM. The two PIP copies were verified byte for byte in every app run.

The drive firmware was updated independently during this experiment.
The archive identifies the original TrackCache build as `track` (493b…,
retrieved from 5c005bc), a development snapshot as `dev` (5930…)
and commit ee1a75b of 1571-TrackCacheROM as `fixed` (ee74…).
The latter avoids the BIOS readback on successful writes. With original
U35 the timed CLOSE and reopen phase on IBM took 3,492,737 versus
3,008,808 cycles. KayPro took 2,782,266 versus 2,296,752 and Maxi took
2,974,665 versus 2,223,001. These timings include reopening and reading
the 8 KiB file. The firmware comparison uses a stock 1571CR on unit 8.
The earlier dual TrackCache boot issue remains untested here.

Twelve additional PIP trials used the same `expanded-mfmdir-d700` and
the same work images as the application comparison. Only the TrackCache
ROM changed between 5c005bc and ee1a75b. The latter replaces three bytes
at $8F0F–$8F11 with NOP and CPX #1 to convey the result via carry.
Each pass verified a separate 32 KiB copy. These firmware savings are
independent of the directory comparison below.

| 32 KiB PIP | Old ROM, original U35 | Fixed ROM, original U35 | Reduction, original U35 | Reduction, companion U35 |
|---|---:|---:|---:|---:|
| IBM | 75,797,299 / 77,331,669 | 49,192,407 / 50,725,995 | 35.10% / 34.40% | 35.10% / 34.40% |
| KayPro | 74,768,655 / 76,745,186 | 48,557,275 / 50,140,803 | 35.06% / 34.67% | 35.06% / 34.67% |
| Maxi | 44,806,312 / 46,403,762 | 34,754,687 / 36,944,292 | 22.43% / 20.39% | 22.09% / 20.39% |

## Performance

64 OPEN/CLOSE pairs immediately after initial login, stock drive and
original U35, 20 data entries and two directory entries. BIOS directory
reads fell from 64 to zero. Eight directory scans fell from eight to zero.

| Format | Refresh | Keep directory | Reduction |
|---|---:|---:|---:|
| IBM-8 DS | 25,225,510 | 3,468,600 | 86.2% |
| KayPro IV | 12,614,146 | 3,469,845 | 72.5% |
| Maxi 1571 | 25,225,551 | 3,468,898 | 86.2% |

### Applications

VICE 3.10 157e7449f5 with the [local MFM fixture](vice-1571-mfm.md),
PAL 256 KiB C128, 80 columns, 16 KiB VDC, REU and GeoRAM off. Stock
1581 boot and stock 1571 work drive. The two D700 ACIA builds retain
58 KiB TPA and two directory buffers. Expanded ACIA exceeded GENCPM's
banked buffer space with 20 data entries. The ACIA experiment uses 19
in both arms. The non-ACIA test images retain 20. The pairs use identical
application disk hashes and U35. These are single paired observations.

Percent fewer cycles, first pass / repeat, original U35. Launch enters
and exits Turbo. The Pascal workload compiles and runs the program.
The full session runs Turbo Pascal, BASIC-80, WordStar, QTERM and PIP.
WordStar resets the disk system. The monitor confirms the remembered
format when the 512-byte menu returns during a timed run. Each case
checks the guest RET markers and the applicable output files or serial
bytes. First pass starts after SUBMIT and the initial format selection.

| Workload | IBM-8 DS | KayPro IV | Maxi 1571 |
|---|---:|---:|---:|
| Launch | 3.78 / 4.51 | 2.59 / 3.52 | 9.53 / 6.74 |
| Pascal | 9.01 / 11.87 | 8.61 / 9.07 | 12.12 / 11.83 |
| WordStar | 6.90 / 10.46 | 6.10 / 6.73 | 11.82 / 11.29 |
| PIP | 2.78 / 2.97 | 2.32 / 2.50 | 6.57 / 5.99 |
| Session | 6.95 / 7.37 | 5.99 / 6.42 | 9.23 / 9.06 |

| Session | Refresh, original U35 | Keep, original U35 | Keep, companion U35 | Reduction within companion U35 |
|---|---:|---:|---:|---:|
| IBM | 190,102,840 / 197,744,803 | 176,898,510 / 183,161,454 | 176,307,263 / 182,570,155 | 6.97% / 7.49% |
| KayPro | 184,344,416 / 193,415,907 | 173,307,825 / 180,999,637 | 172,716,504 / 180,408,644 | 6.11% / 6.53% |
| Maxi | 138,809,301 / 147,894,933 | 125,999,153 / 134,494,424 | 125,802,494 / 134,100,682 | 8.98% / 8.84% |

Both ROMs saved 40 / 39 BIOS reads on IBM and KayPro and 37 / 37 on
Maxi. The capacities and sector sizes differ between layouts. Compare
within a column when estimating the directory change.

## Rejected grouped read experiment

A temporary build used the MULTIO count and clipped each Burst command
to the remaining sectors on one head. It skipped already transferred
READ calls and restarted at each head boundary. Only recognized MFM
drives were eligible. The extra code needed 19 data entries on expanded.
The test read a known 8 KiB file spanning a head boundary and compared
all bytes. The JSON records the final WD reads as cylinder/sector/head.

In DOS 310654-05 the next sector calculation at $8877 adds $3C, initially
5. The original setting produced 4,088 wrong bytes on IBM and 5,120 on
Maxi on both U35s. KayPro failed to complete. Forcing $3C to 1 from the
VICE monitor after login restored IBM and Maxi. KayPro IV uses IDs 10–19
on head 1 but drive RAM $60/$61 held 0/9. After ID 18 the ROM wrapped
to 9 and the guest never completed. With original U35 the successful
IBM read took 4,192,880 cycles versus 4,160,951 individually. Maxi took
2,394,192 versus 2,372,800. Both files fit either buffer allocation.
There is no demonstrated gain to justify changing drive state. The
grouping prototype and forced interleave are excluded from both builds.
The native 1581 grouping path is unchanged.

## Regression coverage

Both U35s passed `make test`, `make benchmark` and `make test-formats`
using `-mfmdir` on x128 3.8 r44935, including M: and both N: banks,
REU off, and fresh-boot Commodore and GP 32 KiB readback. ACIA $D700
passed the ordinary QTERM and BDOS loopbacks and `test-qterm-irq` on
standard and expanded machines. Linked images passed 110 relative
branch checks in CXDISK for each tested directory build. Other ACIA
addresses, GeoRAM and TPA60 combinations were not measured.

## Reproduction

Build the [fixture](vice-1571-mfm.md) and export the environment from
the [guard tests](zpm3-mfm-guard.md). Set ROM_PROJECT to the companion
checkout. Use stock drive firmware for the applications. Choose the
matching VICE_X128 and MFM_FORMAT for each layout.

```bash
for v in mfm mfmdir; do
    make all suffix=-$v
    make build/expanded-$v-d700.d81
    python3 -B tests/app_performance.py --systems ours --optimized-rom \
        --rom-project "$ROM_PROJECT" --image build/expanded-$v-d700.d81 \
        --mfm "$MFM_FORMAT" --workloads launch pascal wordstar pip session \
        --output "build/apps-$v-$MFM_FORMAT"
done
out=$(mktemp -d)
for op in stale empty gcr from-gcr mismatch; do
    python3 -B tests/zpm3_mfm.py expanded-mfmdir 8 "$op" "$out/$op"
done
```

Repeat the guard matrix with expanded-mfmdir and use the original drive
ROM for fault injection. With the ordinary x128 and U35 wrapper, run
`tests/zpm3_swap.py 1571 mfmdir WORK --stale` in a fresh directory,
also substituting 1541 and 1581. Set TEST_ROM for each U35.

To change MFM layout, build the mixed x128 and use the exact format
names. For example, with the stock 1571 and the previously exported
environment, run

```bash
MFM_FORMAT=ibm VICE_X128=$PWD/build/mfm/mixed/x128 \
    python3 -B tests/zpm3_mfm.py expanded-mfmdir 8 to-kaypro "$out/to-kaypro"
```

For firmware-only PIP comparisons use DRIVE_ROM=track with each binary
pinned under RAMEXP/1571-TrackCacheROM/1571-rom.310654-05-patched.bin,
preserving VICE_DATA and VICE_X128. Run only the pip workload with
expanded-mfmdir-d700 and a separate output directory per ROM. The three
fixed-layout binaries used the original patch from d6dcfe0. The mixed
binary used the extended patch. Both patch hashes are in the archive.

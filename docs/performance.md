# GENCPM buffers and C128 performance

The shipped configuration uses four directory buffers and sixteen data buffers for A:. B: through E: share these pools. M: and N: each use one of each when included. Directory hashing is enabled for the defined drives. GENCPM reads the counts in hexadecimal, so `NDTARECA = 10` requests sixteen. The parameter file is [bios/GENCPM.DAT](../bios/GENCPM.DAT).

## What the counts buy

BDOS applications read 128-byte logical records. The D71 BIOS presents 1,024-byte records to BDOS and handles the underlying 256-byte drive sectors. Each data buffer can therefore retain eight application records on this format. Sixteen buffers can hold the data for a 12 KiB sequential read. Eight buffers run out before the end. On a second forward pass, fetching early records can evict the late records still in cache. File size, access order and other users of the shared pool all matter.

The D71 has 128 directory entries of 32 bytes each. Its entire 4 KiB directory fits in four 1 KiB directory buffers. The directory hash helps locate a name. A repeated open of the same file touches a much smaller working set than a scan across many names. RAM disks also need deblocking for their 256-byte records, but a missed buffer there incurs a memory copy. Allocating a large private cache to a RAM disk consumes space that could hold floppy data. The BDOS buffer roles and GENCPM questions are described in sections 3.3 and 5.1 of the [Digital Research CP/M 3 System Guide](https://www.bitsavers.org/pdf/digitalResearch/cpm_plus/CPM_Plus_System_Guide_Jan83.pdf).

## Measurements

VICE x128 3.8 SVN r44935, PAL default, 80-column VDC, true-drive 1571 with DOS 310654-05. The stopwatch measures emulated cycles inside a guest COM program. The first read opens a freshly staged file after boot and console output. The second reopens it and reads the same records. Each lookup opens and closes the same file. Counts include guest BDOS and BIOS overhead. The test program, input file, boot disk template and temporary disk edits were the same for the three integrated configurations.

| System | 1,024 console characters | First 12 KiB read | Second 12 KiB read | 64 lookups |
| --- | ---: | ---: | ---: | ---: |
| Archived FastCPM | 2,676,718 | 7,029,164 | 6,503,001 | 25,257,240 |
| Integrated, 1 directory / 8 data | 2,166,129 | 6,943,571 | 6,502,406 | 25,262,531 |
| Integrated, 6 directory / 8 data | 2,166,012 | 6,944,016 | 6,502,380 | 25,262,591 |
| Shipped standard, 4 directory / 16 data | 2,166,312 | 6,944,213 | 1,206,219 | 25,237,631 |

Increasing the directory pool from one to six changed the 64-lookup measurement by just 60 cycles. With sixteen data buffers the second 12 KiB read took about 81% fewer cycles than with eight. The first read stayed close to 6.94 million cycles. The integrated console used about 19% fewer cycles than FastCPM on this workload.

The expanded build also succeeded with four directory buffers and sixteen data buffers. With four and eighteen, GENCPM reported insufficient data deblocking space for the expanded build. The N: configuration keeps the full 128 KiB in banks 2 and 3 available to the RAM-disk driver.

Run `make benchmark` to repeat the archived and shipped measurements. For a buffer experiment, edit the two A: counts, rebuild, and rerun. Disk placement and rotational phase affect first-read timings. These measurements apply to this x128 build and workload. Physical C128, 1571 and expansion-board timings remain unmeasured.

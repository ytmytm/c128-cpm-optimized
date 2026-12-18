# GENCPM buffers and C128 performance

For the promoted default-y OPT_* paths, matched all-off controls and both-ROM measurements, see the [production integration report](bios-optimization-integration.md). The measurements below retain their original scope and baselines.

The [real-application comparison](application-performance.md) provides the identified official Commodore CP/M 3.0 and independent ZPM baselines, with absolute times for BASIC, Pascal, WordStar and TYPE. Historical entries below sometimes use “stock” to mean our 128 KiB hardware profile; those are not measurements of the unmodified Commodore system.

## What changed in ZPM3

### Application times with and without the ZPM3 patches

Both builds use Simeon Cran’s ZPM3 with the same seven BIOS optimizations enabled. Only `OPT_ZPM3` changes. **Off** disables the [ZPM3 patches and associated BIOS changes](improvements.md#changes-shipped-in-v20261218). **On** enables the full set shipped in v20261218. Each row keeps the U35 ROM fixed.

| U35 | Workload | First off (s) | First on (s) | Saved | Repeat off (s) | Repeat on (s) | Saved |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | BASIC-80 file I/O | 19.95 | 17.06 | 14.5% | 20.58 | 16.91 | 17.8% |
| Original | Turbo Pascal compile/run | 17.75 | 15.10 | 14.9% | 18.29 | 16.03 | 12.4% |
| Original | WordStar edit/save | 33.24 | 28.87 | 13.1% | 36.98 | 33.59 | 9.1% |
| Original | TYPE text/scrolling | 24.88 | 23.58 | 5.2% | 25.19 | 24.53 | 2.6% |
| Companion | BASIC-80 file I/O | 19.95 | 17.02 | 14.7% | 20.58 | 16.91 | 17.8% |
| Companion | Turbo Pascal compile/run | 17.68 | 15.06 | 14.8% | 18.26 | 15.99 | 12.4% |
| Companion | WordStar edit/save | 32.98 | 28.57 | 13.4% | 36.63 | 33.29 | 9.1% |
| Companion | TYPE text/scrolling | 23.98 | 22.69 | 5.4% | 24.25 | 23.60 | 2.7% |

On the original U35, BASIC-80 saved 3.67 seconds on the repeat. TYPE saved 0.65 seconds because it spends much of its time displaying text.

Each trial started in a fresh VICE x128 3.8 r44935 session on a PAL 128 KiB C128 with 80 columns, 16 KiB VDC, no RAM cartridge and two emulated 1581 drives. Both runs include loading and disk I/O. The repeat uses the same session. Savings use unrounded cycles from a single pair of runs per configuration. [Cycles and ROM hashes](benchmarks/applications-zpm3.json) · [Comparison with Commodore CP/M 3.0](bios-optimization-integration.md#application-times)

### Directory reuse and grouped reads measured separately

An [earlier 1581 experiment](zpm3-io.md#results) isolated two changes on a 256 KiB C128 with ACIA at `$D700`. Each time covers two passes through Turbo Pascal, BASIC-80, WordStar, QTERM and PIP. The baseline already included the faster BDOS lookups. Each percentage compares with the first row under the same ROM.

| Changes to the lookup build | Original U35 (s) | Saved | Companion U35 (s) | Saved | BIOS reads, first / repeat |
| --- | ---: | ---: | ---: | ---: | ---: |
| Neither change | 202.418 | — | 201.617 | — | 196 / 210 |
| Directory reuse only | 193.888 | 4.21% | 193.166 | 4.19% | 171 / 184 |
| Grouped reads only | 199.979 | 1.21% | 199.262 | 1.17% | 196 / 210 |
| Both changes | 191.327 | 5.48% | 190.507 | 5.51% | 171 / 184 |

Directory reuse eliminated 51 BIOS reads across the two passes. Grouping reduced the number of commands sent to the drive for the same BIOS reads. The application results above already include both changes.

### How the changes work

A directory hash narrows the search for a filename. ZPM3 still needs the directory record to confirm a match. Previously it could discard the directory buffer before checking a name, even on a disk that had stayed in the drive. The new path checks the drive first. A confirmed unchanged disk can satisfy repeated opens and searches directly from RAM. It also compares the buffer list head in the correct byte order, moves a hit to the front with less work and stops a sorted function search once the requested number has been passed. [BDOS analysis](zpm3-review.md)

On native 1581 disks, a consecutive MULTIO read can transfer several BIOS sectors in one Burst command. The BIOS restarts at each 5 KiB head boundary. [Fault injection](zpm3-crc.md) checks recovery after an error within a group. Writes remain individual. The 1571 MFM prototype returned sectors out of order with the factory interleave, so it remains excluded. [MFM formats and results](zpm3-mfmdir.md)

## Changing floppies

Save and close files and let pending writes finish before removing the disk. If the BIOS detects a change it invalidates stale buffers. The directory check can mark the replacement read-only to keep an old file control block from writing its previous disk's block numbers. A second check before physical writes also covers a pending FLUSH. Unsaved changes can be lost when a disk is removed.

Programs should discard old file control blocks, reset the drive with BDOS 37 (`DE=2` for B:) and reopen files. Check CLOSE and FLUSH errors before ejecting. Reads through an already open file and removal during a transfer are still unsafe. These checks rely on tested drive firmware. On 1571 MFM, the BIOS verifies the 310654-05 latch routine before clearing the change flag. Other MFM firmware retains the conservative directory refresh. PCW and GP on a 1581 do not use the 1571 latch.

A verified 1571 write can still report error 7 with DOS 310654-05. For a single sector on recognized firmware the BIOS reads it back and compares every byte with the original DMA buffer in bank 0 or 1. A bad status, mismatched data or changed medium fails the check. The separate [TrackCacheROM results](zpm3-mfmdir.md#bank-1-and-drive-firmware) show the benefit of fixing the drive itself. The README figures use unmodified 1581 drive firmware.

## Current buffer allocation

A: through E: share two directory buffers and a pool of data buffers on both RAM sizes. The default 58K images allocate the following counts.

| Configuration | Data buffers |
| --- | ---: |
| REU without ACIA | 20 |
| REU or no M: with ACIA | 19 |
| GeoRAM without ACIA | 19 |
| GeoRAM with ACIA | 18 |

Custom 60K builds subtract two more data buffers. On a 256 KiB build with REU MOVE, the extra driver code uses the same one-buffer allowance as ACIA. Enabling both costs one buffer in total. With 20 entries the data pool holds 20 KiB of native 1 KiB BIOS sectors or 10 KiB of 512-byte MFM sectors.

M: has one private directory buffer and one private data buffer. The 256 KiB build gives the floppy drives the same budget and shares M:'s pair between M: and N:. Both RAM disks present 256-byte records to BDOS. Their buffers occupy system memory even when the optional REU is absent. The entire 128 KiB of expansion memory stays available to N:. In a DF00 SwiftLink build M: is absent. GENCPM gives N: its own pair on the expanded machine.

GENCPM reads the counts in hexadecimal. `NDTARECA = 14` requests twenty data buffers. For N:, the two zero counts and `ODIRDRVN = M`, `ODTADRVN = M` tell the generator which pool to share. The standard BIOS omits the N: drive header, so GENCPM skips those entries. GENCPM reserves space for 256 directory entries on each removable drive so that any of them can mount a PCW 720K disk. A: and B: retain directory hashing. C: through E: use directory scans. Without ACIA or REU MOVE, the standard REU configuration keeps twenty shared floppy data buffers and the GeoRAM configuration keeps nineteen. The parameter file is [bios/GENCPM.DAT](../bios/GENCPM.DAT).

## What the counts buy

BDOS applications read 128-byte logical records. The D71 BIOS presents 1,024-byte records to BDOS and handles the underlying 256-byte drive sectors. Each data buffer can therefore retain eight application records on this format. Sixteen buffers can hold the data for a 12 KiB sequential read. Eight buffers run out before the end. On a second forward pass, fetching early records can evict the late records still in cache. File size, access order and other users of the shared pool all matter.

The D71 has 128 directory entries of 32 bytes each. Its entire 4 KiB directory fits in four 1 KiB directory buffers. The directory hash helps locate a name. A repeated open of the same file touches a much smaller working set than a scan across many names. RAM disks also need deblocking for their 256-byte records, but a missed buffer there incurs a memory copy. Allocating a large private cache to a RAM disk consumes space that could hold floppy data. The BDOS buffer roles and GENCPM questions are described in sections 3.3 and 5.1 of the [Digital Research CP/M 3 System Guide](https://bitsavers.trailing-edge.com/pdf/digitalResearch/cpm_plus/CPM_Plus_System_Guide_Jan83.pdf).

## Initial 12 KiB measurements

The following tuning runs predate the integrated ZPM3 path. For current results see the [production report](bios-optimization-integration.md).

VICE x128 3.8 SVN r44935, PAL default, 80-column VDC, true-drive 1571 with DOS 310654-05. The stopwatch measures emulated cycles inside a guest COM program. The first read opens a freshly staged file after boot and console output. The second reopens it and reads the same records. Each lookup opens and closes the same file. Counts include guest BDOS and BIOS overhead. The test program, input file, boot disk template and temporary disk edits were the same for the three integrated configurations.

| System | 1,024 console characters | First 12 KiB read | Second 12 KiB read | 64 lookups |
| --- | ---: | ---: | ---: | ---: |
| Archived FastCPM | 2,676,718 | 7,029,164 | 6,503,001 | 25,257,240 |
| Integrated, 1 directory / 8 data | 2,166,129 | 6,943,571 | 6,502,406 | 25,262,531 |
| Integrated, 6 directory / 8 data | 2,166,012 | 6,944,016 | 6,502,380 | 25,262,591 |
| Previous standard, 4 directory / 16 data | 2,166,312 | 6,944,213 | 1,206,219 | 25,237,631 |

Increasing the directory pool from one to six changed the 64-lookup measurement by just 60 cycles. With sixteen data buffers the second 12 KiB read took about 81% fewer cycles than with eight. The first read stayed close to 6.94 million cycles. The integrated console used about 19% fewer cycles than FastCPM on this workload.

The current stock console takes 2,011,496 cycles for the same 1,024 printable characters. The ordinary output path now bypasses the control-character table for bytes at or above 0x20. This saves about 7% against the previous integrated console. Escape sequences still go through the active escape handler.

## Profile tuning

With the earlier BIOS memory layout and four floppy directory buffers, the standard build generated successfully with eighteen data buffers and failed at nineteen. The expanded build reached seventeen with private M: and N: buffers. Sharing the two RAM-disk buffers allowed eighteen, and GENCPM rejected nineteen. Both final systems report `58K TPA` in the generated load map. [Exact program space by BIOS and shell](building.md#transient-program-area)

The shipped split exchanges two of those four floppy directory buffers for two more 1 KiB data records. With a twenty-record sequential file the second pass fits. Two directory records also leave room to cache one record from each of two active floppy drives.

A separate stock test alternated 64 named Search First calls between identical boot disks in two 1571 drives. The 1 / 21 and 2 / 20 configurations both took 22.71 million cycles. The second directory buffer is headroom for mixed-drive workloads. On the workloads measured, both splits were competitive.

The following runs added 64 empty files to the disposable boot disk to spread the directory across more records. The guest read 160 logical records twice, then opened and closed the same file 64 times and enumerated the directory eight times using BDOS Search First / Search Next. Both hardware profiles ran without an REU for the timings. The separate RAM-disk regression also exercises simultaneous M: and N: use.

| Hardware | Directory / data buffers | First 20 KiB read | Second 20 KiB read | Eight directory scans |
| --- | ---: | ---: | ---: | ---: |
| Stock, original FastCPM D71 | upstream | 10,250,283 | 9,654,078 | 22,104,262 |
| Stock, previous build | 4 / 16 | 10,164,318 | 9,654,644 | 17,356,759 |
| Stock | 4 / 18 | 10,164,687 | 9,654,626 | 17,356,595 |
| Stock, shipped | 2 / 20 | 10,164,584 | 1,689,777 | 17,355,499 |
| Stock | 1 / 21 | 10,164,575 | 1,689,760 | 17,353,380 |
| 256 KiB, previous build | 4 / 16 | 10,164,824 | 9,654,728 | 17,356,931 |
| 256 KiB | 4 / 18 | 10,165,009 | 9,654,715 | 17,356,814 |
| 256 KiB, shipped | 2 / 20 | 10,165,034 | 1,690,012 | 17,355,460 |
| 256 KiB | 1 / 21 | 10,165,025 | 1,689,989 | 17,353,490 |

On both machines the second 20 KiB pass was about 5.7 times as fast as in the previous build. First-pass times changed by less than 0.01%. At **24 KiB** both shipped profiles took **11.23 million cycles** on the second pass. The previous stock configuration also took 11.23 million. Once the forward scan outgrows the pool, the disk must supply the data again.

Run `make benchmark` to reproduce the 20 KiB comparison against archival FastCPM. Use `make benchmark KIB=24` for the larger working set. Changing NDIRRECA and NDTARECA in GENCPM.DAT rebuilds both images on the next invocation. Disk placement and rotational phase affect timings. These numbers describe the tested VICE build and workload. Physical C128 timings remain unmeasured.

## Commodore and Gene Pizzetta 1581 formats

The same stock 128 KiB build ran both tests on VICE x128 3.8 r44935, PAL, 80 columns, with a true-drive 1571 on A: and a true-drive 1581 on B:. Each formatter started with its own copy of the reference D81. The test supplies the menu keystrokes to a disposable copy of each utility. Three separate emulator boots format the disk, write a 32 KiB file with PIP and read it back. The host compares every byte of the returned file. On each GP mount the test selects and verifies the named BIOS geometry.

| Layout | File capacity on empty disk | Format cycles | PIP A: → B: | PIP B: → A: after reboot |
| --- | ---: | ---: | ---: | ---: |
| Commodore | 790 KiB | 109,022,848 | 36,121,753 | 52,468,627 |
| 1581 GP | 796 KiB | 101,927,516 | 37,653,716 | 52,665,684 |

GP formatting took 6.5% fewer cycles and gained three 2 KiB allocation blocks. The Commodore layout took 4.1% fewer cycles for the write and 0.4% fewer for the cold read. These are end-to-end command times, including the 1571, CCP and program loading. The 32 KiB results give little reason to choose GP for transfer speed. Use GP for the extra capacity or Commodore for automatic recognition. Physical-drive timing remains unmeasured.

The comparison exposed an R6 login error. The selector read the previous type byte from the drive header when it should have stored the chosen MFM type. Choosing GP could therefore install its DPB and still dispatch transfers through another geometry. The corrected store and the FORMAT81 channel inquiry are exercised by `make test-formats D81=/path/to/c128-cpm.d81`.

## RAM disk sector transfers

`make benchmark-ram` compares 64 pairs of 256-byte writes and reads on VICE x128 3.8 r44935 (PAL C128, 80 columns, four banks). Each alternative uses the same common-memory buffer and sector. The stopwatch includes register setup, the loop and both CPU handoffs on the 8502 path. It excludes CP/M file calls and disk caching. Before and after timing, the test wipes the buffer between writing the pattern and reading it back. The host also checks physical RAM bank 2 or the saved cartridge image.

| Target | 8502 cycles per pair | Native Z80 cycles per pair | Implementation in the system image |
| --- | ---: | ---: | --- |
| 512 KiB REU | 1,568 | 860 | Z80 programs the REU registers, 8502 issues DMA at 1 MHz |
| Internal banks 2/3 | 5,273 | 6,341 | 8502 relocates its stack page and copies with PHA/PLA |
| 512 KiB GeoRAM | 5,146 | 10,933 | 8502 indexes the cartridge window at $DE00 |

These counts are emulator system cycles, rounded to the nearest cycle per pair. The Z80 internal-bank test maps page 1 while bank 1 is selected and uses LDIR. The GeoRAM comparison uses fixed-buffer indexed 8502 loads and stores versus Z80 IN/OUT with an incrementing port address. Both select a page for each sector. The production GeoRAM driver also derives the two selector bytes from the BIOS track and stages BDOS buffers as needed.

These kernel timings exclude that staging and do not establish the fastest complete BIOS path. The [whole-path follow-up](bios-path-research.md) measures removing the unnecessary bank-0 GeoRAM copy: 42.3% fewer cycles in a public-BIOS sector workload and about 11.4% fewer in a 20 KiB BDOS file read. This remains an experimental patch.

VICE completed a Z80-triggered REU transfer. The REU programming documentation requires 8502 control and 1 MHz for a DMA request. The shipped driver clears $D030 before REU register setup and again on the 8502 before issuing the command. Physical C128 timings have not been measured. [Commodore 1700/1750 User’s Guide, §5.4, Important operating notes](https://www.zimmers.net/anonftp/pub/cbm/manuals/peripherals/1700re10.txt) · [Local REU programming notes and register map](references/README.md#reu)


## CPU return at 1 MHz

The physical SRAM C128 startup fix clears $D030 immediately before switching from the 8502 back to the Z80. Ordinary 8502 command entry still selects 2 MHz. In the 20 KiB standard-profile workload on PAL x128 3.8 r44935, 80-column VDC and true-drive 1571, the preceding BIOS took 2,011,293 cycles for 1,024 console characters and 1,687,573 for the repeated read. With the exit fix these were 2,011,342 and 1,687,533 cycles. Both differences are below 0.01%. The cold reads took 10,122,579 and 10,122,545 cycles. The benchmark gives no measurable throughput penalty at this resolution. Hardware timing remains to be measured.

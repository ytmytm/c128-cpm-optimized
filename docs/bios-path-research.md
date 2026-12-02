# Whole-path BIOS optimization research

This follows the [instruction-level audit](z80-bios-research.md), against the
production BIOS at `c1668f4`. The first audit was too narrow to establish that
the system had no further worthwhile optimizations. This pass follows complete
operations across BDOS, BIOS dispatch, banking, staging and device code.

The patches in `tests/experiments/z80-bios/` are separate experiments. None is
applied to the production BIOS or default configuration. Measurements below
test each change independently; their speedups cannot simply be added.

## Measured opportunities

All measurements use PAL VICE x128 3.8 SVN r44935, 80-column VDC and a true-drive
1571 boot disk. Counts are emulated system cycles. The GeoRAM tests attach a
disposable 512 KiB cartridge; persistence tests also cover 1, 2 and 4 MiB.
Standard and expanded builds retain the normal 58K TPA.

| Change and workload | Baseline | Prototype | Result |
| --- | ---: | ---: | --- |
| Common keyboard state, 4,096 empty public CONST calls | 1,060,116 | 487,444 | 54.0% fewer cycles in this polling workload |
| Common keyboard state, 1,024 characters through BDOS, standard | 2,011,342 | 1,858,303 | 7.61% fewer cycles |
| Same console workload, expanded | 2,012,073 | 1,858,568 | 7.63% fewer cycles |
| Direct GeoRAM DMA, 64 public BIOS write/read pairs, bank 0 | 935,193 | 539,259 | 42.3% fewer cycles |
| Same GeoRAM sequence, bank 1 staging fallback | 934,731 | 939,700 | 0.53% more cycles for eligibility checks |
| Direct GeoRAM DMA, first 20 KiB file read through BDOS | 2,146,786 | 1,902,415 | 11.38% fewer cycles |
| Same file reopened and read again | 2,145,874 | 1,903,853 | 11.28% fewer cycles |
| Twenty rather than nineteen floppy data buffers in GeoRAM build, repeated 20 KiB A: read, standard | 8,276,708 | 1,691,130 | 4.89 times faster |
| Same cache comparison, expanded | 8,276,855 | 1,691,170 | 4.89 times faster |

### 1. Put frequently polled keyboard state in common RAM

CONST's normal shortcut still switches to the BIOS stack and bank 0, calls the
keyboard handler, and restores both, even when no key is available. The raw
keyboard queue and its pointers are common, but `key$buf` and `msgptr` are not:
CXEQU restarts allocation at `BANK$parm$blk` partway through the library. Those
two objects are at bank-0 addresses 2471 and 2489 in the current layout.

The corrected `const-empty.patch` allocates three bytes immediately after
`tick$vol` in the existing common parameter region, initializes them, and keeps
the old banked slots reserved so subsequent objects retain their offsets. It
can then answer an empty poll without changing bank or stack, or report a
previously translated character as ready. A pending macro or raw key takes the
normal handler. The shortcut checks the full keyboard-only input vector.

An initial experiment which tried the shortcut without relocating the state
was invalid: reading 2471/2489 from bank 1 does not inspect the keyboard state.
It also made the console benchmark about 2% slower. Do not retain that variant.

The dedicated guest tests empty input, a cached character, a pending macro,
a raw queued RETURN and consumption of its queue slot,
no selected input device, DI preservation and restoration of the bank mapping.
Both standard and expanded prototypes pass that guest and `make test`, including
console, file, M:/N: and expanded-without-REU checks.

This changes an internal memory interface. Supplied COM/ZPM files were scanned
for direct Z80 load/store/immediate-pointer references to 2471 and 2489; none
were found. That is not proof of compatibility with utilities that compute
addresses or write keyboard state directly. Keep the relocation experimental
until those interfaces, alternative console devices, KEYFIG/CONF and hardware
have been checked. The ROM's raw keyboard queue stays at its original address.

The first floppy read in the console benchmark appears slower: 10,122,545 to
10,275,572 cycles on standard. The preceding console phase finishes 153,039
cycles sooner, and console plus first read total 12,133,887 versus 12,133,875.
That near-exact cancellation is consistent with waiting for the same rotating
sector after an earlier start. This trial does not establish either faster disk
transfers or a stable new 1.5% disk-throughput regression.
Repeated reads remain essentially unchanged.

### 2. Remove an entire copy from the GeoRAM path

Current GeoRAM writes always copy DMA to FE00 with `?dkmov`, switch to the
8502, and copy FE00 to the cartridge. Reads do the reverse. This happens even
when DMA already addresses bank 0, where the 8502 can access the buffer directly.

`geo-direct.patch` passes a safe bank-0 DMA pointer to the 8502 and patches the
absolute indexed load/store operand once per transfer. The per-byte loop keeps
its indexed addressing. Bank 1, relocated low pages, the I/O area and buffers
crossing the MMU window retain staging. The direct range test is conservative;
it also leaves the boundary page CF on the established path.

The old `benchmark-ram` compared transfer kernels using a common buffer. Its
5,146-cycle 8502 versus 10,933-cycle Z80 GeoRAM pair excluded driver staging.
It established which tested kernel was faster, not which complete BIOS design
was fastest. The new public-BIOS test includes dispatch, staging, register
setup and CPU handoffs. The BDOS test additionally includes deblocking and
record delivery into a transient's bank-1 buffer.

The dedicated guest wipes DMA between writing and reading, verifies the returned
bytes, and checks the physical cartridge image. It exercises DMA banks 0 and 1.
The file guest reads every byte of a 20 KiB pattern twice, through ordinary BDOS
calls. `make test-georam` passes all four capacities, including first-boot
initialization, upper-bank file data, legacy-volume recognition and preservation
across cold boots. `make benchmark GEORAM=y` also runs both hardware profiles.

Before integration, add explicit DMA-boundary cases and check the other build
options and physical cartridge. Preserve the existing D030=0 CPU return and
page mappings. The prototype does not change the persistent volume format.

### 3. Recheck allocation policy for each current build

`tools/build.py` unconditionally subtracts one floppy data buffer for GeoRAM.
The current GeoRAM build successfully generates with twenty, on both hardware
profiles, while retaining the existing directory/hash settings and 58K TPA.
`geo-cache20.patch` removes this particular subtraction. The 60K and other
optional combinations need independent sizing; this is not a claim that every
profile can use twenty, or that twenty is the maximum possible value.

At nineteen 1 KiB records, the 20 KiB sequential workload does not fit. At
twenty it does. This explains the 4.89-times repeated-read improvement. First
reads barely change: standard 8,171,784 to 8,171,871 cycles, expanded 8,172,068
to 8,172,123. Ordinary non-GeoRAM builds already have twenty and gain nothing
from this patch. Larger files can still outgrow the cache.

The twenty-buffer prototypes pass GENCPM and `make test GEORAM=y` on both
hardware profiles, including N: readback. A combined M:/N: stress case and the
full optional-profile matrix remain part of integration, rather than assuming
that a successful generation proves every configuration safe.

## Trace actual operations before choosing the next change

`make trace-bios-paths` boots an expanded system with a disposable 512 KiB REU,
then arms tracing at a guest checkpoint. It copies A:HELP.HLP to N:HELP.BIN and
then N:HELP.BIN to M:COPY.BIN. Initial boot is excluded; command loading, output
and CCP reloads between commands remain included.

The trace counted 88 CONST, 81 CONOUT, 13 SELDSK, 468 READ, 700 WRITE,
35 MULTIO, 57 MOVE, 57 XMOVE and 3,115 IRQ entries. There were 863 actual
CPU handoffs. Counting only `?fun65` gives 741: floppy I/O enters at
`?fun65+3` and bypasses the first instruction. The tracer therefore samples
the common command-dispatch point and checks its count against the fixed
FFE6 trampoline. These are entry counts, not time samples. Internal direct
calls can also bypass a public BIOS entry. The tracer records A/BC histograms at CPU handoff,
MULTIO, MOVE and XMOVE so follow-up work can identify command types, announced
batch lengths, copy lengths and bank pairs rather than infer them from names.

| Dispatched 8502 command | Count |
| --- | ---: |
| 3 / 4: fast disk read/write setup | 121 / 1 |
| 10 / 11: ordinary REU read/write | 19 / 16 |
| 16 / 17: bank-2/3 read/write | 342 / 355 |
| 19: bank-1 REU write | 9 |

N: accounts for 697 of the 863 handoffs, about 81%, making its per-sector
transition overhead a concrete next target. All 57 observed MOVE calls copy
128 bytes; XMOVE selects bank 1 to 0 twelve times and bank 0 to 1 forty-five
times. MULTIO requests include six groups of 64, nine of 59, and smaller groups.
Associate those requests with the selected drive before implementing batching;
this mixed workload's histogram alone does not establish N:'s eligible runs.

An identical 65,536-iteration arithmetic loop takes 786,452 cycles under DI and
843,390 under EI at the normal 75-baud configuration. Interrupt work consumes
about 6.75% of that EI run. This bounds the entire IRQ cost; it does not mean
that removing software serial alone would save 6.75%, and disabling interrupts
would lose keyboard and serial operation.

## Further opportunities, in order of investigation

| Area | Work to remove or amortize | Evidence and next decision |
| --- | --- | --- |
| N: and GeoRAM request batching | Per-sector BIOS dispatch, CPU handoff and repeated MMU setup | REU already consumes MULTIO groups; N: and GeoRAM still handle individual sectors. Trace which real workloads announce useful groups. Preserve subsequent-call accounting, cancellation and errors, as the REU driver already does. |
| Larger physical RAM-disk records | Several 256-byte transfers and handoffs per allocation block | Compare 512/1,024-byte records with batching. Larger BDOS buffers consume memory and can change shared-pool sizing. Keep logical volume layout and persistent signatures compatible or explicitly version them. No speedup is measured yet. |
| Single-ACIA AUX routing | Device-vector scans, two banked dispatches, duplicate readiness checks | Current AUX paths use the generic scan, unlike keyboard/screen shortcuts. A guarded single-device path can call the polled ACIA handler directly. Retain XON/XOFF and redirection semantics. QTERM's private receive hook would not automatically benefit. |
| Idle software-UART interrupt path | Serial state-machine work while retaining keyboard scanning and start-bit detection | The 6.75% whole-IRQ bound makes this worth examining, but not a promise of that gain. An opt-in keyboard/ACIA-only build can remove software UART; a compatible idle shortcut must still receive unsolicited input. |
| Disk dispatch and geometry setup | Repeated DPH lookup, drive-mask decoding and invariant sector-size computation | Worth counting after RAM transfer costs fall. Cache only what remains valid across SELDSK, media changes and the MFM selector. The existing floppy driver already groups physical sectors within a 1 KiB request; it is not one IEC command per 128-byte BDOS record. |
| Larger floppy batches/read-ahead | Repeated command setup and CPU switching on long reads/writes | First examine MULTIO histograms and track boundaries. The gain depends on workload and burst protocol. A track cache uses several KiB which otherwise hold BDOS records, and can worsen repeated-file reads. |
| REU-assisted large inter-bank MOVE | Z80 copying plus staging | Requires scratch-space ownership, a measured size threshold, 8502 DMA at 1 MHz and preservation of M: data. It cannot be justified by comparing a bare DMA with a fully wrapped software copy. |

The existing bank-1 LDI and fixed-sector-copy candidates remain useful. They
are now below three demonstrated opportunities in the relevant configurations.
The next step should integrate and validate selected experiments one at a time,
not turn the entire list into simultaneous changes.

## Second source review at `4a46a3d`

Start with GCR translation for floppy workloads and the shared M:/N: buffer
pool for RAM-to-RAM copies. Both affect ordinary commands and can be tested
independently. For printer users the F0 screen dump has the clearest bounded
batching opportunity. The counts below come from source and image geometry.
Elapsed-cycle gains for these proposals are still open.

### Translate fewer GCR sectors per 1 KiB request

For native C128 GCR, `set$up$GCR` calls the stock ROM's `FR$trk$sect` four
times, writes four track/sector pairs, then scans the list. On a fast drive
the first burst only needs its starting pair and the number of sectors on
that track. Keep the four-sector command size. Translate the first and last
sector first. When their physical tracks match, issue the existing four-sector
burst directly. Physical **track** numbers increase monotonically across the
logical range, even though **sector** numbers follow a skew table. On a split,
resolve the middle sectors and use the existing split logic. Keep the full
list on the slow path, which consumes every pair. [GCR setup and consumers](../bios/CXDISK.ASM)

Grouping the native geometry into aligned sets of four gives 143 single-track
and 27 split requests on D64, or 286 and 54 on D71. These counts can be
reproduced by enumerating the 680 logical sectors per side through
`translate_c128_ss/ds` and counting distinct tracks in each group. A full
D71 sweep on a burst-capable drive could therefore avoid **572 of 1,360 ROM
translations** if split groups reuse their endpoint results. That is a call
budget. The actual elapsed time depends on IEC and drive rotation. Compare
the complete sequence of (track, starting sector, count, DMA offset) for all
340 requests against the current driver, then time cold reads and writes with
several rotational starting phases. Include the reserved sectors, zone changes,
both sides and 1541 fallback. This change belongs in the disk caller and can
use the original ROM throughout. [Host geometry oracle](../tools/ctools/bios.cc)

### Give a source and destination RAM disk independent deblocking buffers

In the default expanded build M: and N: share **one** 256-byte data buffer
and one directory buffer. During a copy a source read and a destination
write can evict each other's partially consumed or dirty record. This would
increase actual READ/WRITE requests even if each transfer kernel were already
optimal. PIP's chunk size and BDOS MULTIO can reduce the overlap, so the mixed
trace above cannot establish how often this happens. [GENCPM allocation and prior buffer tests](performance.md)

Count physical reads and writes by drive while copying M: to N: and back.
Pair PIP with a guest alternating one 128-byte source read and one destination
write. Compare the current pool, one extra shared data buffer and a private
data buffer per disk. Hold directory buffers fixed and record any floppy
buffers surrendered, generated TPA, cold/repeated A: timings and verified
destination bytes. This isolates eviction from the previously proposed larger
sectors and handoff batching. Check REU and GeoRAM separately.

### Batch F0 screen dumps where the producer owns the complete message

F0 reads 2,000 VDC cells. Each converted byte passes through `printer`,
`?pt$o$1/2` and `?fun65`; each CR and LF takes the same route. A complete dump
therefore makes **2,052 printer handoffs** in the current code. There are 25
line endings and a further CR/LF by fall-through after the last row. The 8502
`PRINT` command already accepts a pointer and a byte count and loops over
`K$chrout` before clearing the channel. Gather one row and its terminator in
bank 0, send it in one command, and measure 25 row submissions carrying the
same byte stream. Check buffer ownership across interrupts and disk use.
Ordinary LIST writes can retain immediate delivery and LISTST can still query
the device. [F0 producer](../bios/CXKEY.ASM) · [Printer driver](../bios/CXPRINTE.ASM) · [8502 consumer](../bios/FAST8502.ASM)

Capture all bytes for printers 4 and 5, including converted spaces and the
last blank line. Switch from printer 4 to 5 in the same session: the current
code patches `prt$ad` for 4, while the branch for 5 skips that store. Establish
routing independently of timing. The existing guest checks ready/absent and
a single output byte. Also test a disconnected printer and keyboard/serial
latency during a row. If 82 bytes monopolize the 8502 too long, compare smaller
chunks. Use Z64K for the VDC-side functional check. [Current printer regression](../tests/BENCH.ASM)

### Keep the 1541-compatible IEC write path out of the byte-wise MMU loop

On `wr$slow`, the Z80 stages each 256-byte sector in FE00. In `FAST8502.WRITE1`
the 8502 then selects all RAM to fetch **each byte**, restores the KERNAL
mapping and calls CHROUT. That makes 512 mapping stores per sector. Prototype
a bank-0 staging area readable under both mappings, or copy a small chunk into
proven free KERNAL-visible RAM before output. Account for the extra copy,
workspace ownership and the common-memory budget. The read path stores through
the mapping and has a different cost. [Slow-drive entry](../bios/CXDISK.ASM) · [KERNAL byte loop](../bios/FAST8502.ASM)

Time a 32 KiB verified write on a true 1541, with separate markers around
WRITE1 and the full PIP command. Keep the IEC commands, status/error handling,
retries and CPU return unchanged. Test a write-protected disk and repeat on
SD2IEC hardware if available. A faster host loop may save little once serial
bus time is included.

### Reduce boot work independently of steady-state I/O

- **Fresh RAM directories.** Both N: and REU M: build a labeled first page,
  then call `init$buffer` after every directory write, including the last.
  Each fill executes a 255-byte LDIR. Prepare the all-E5 page once after the
  label write and reuse it for the remaining pages, after verifying the write
  path preserves its input. N: has eight directory pages, so seven fills
  after writes can be removed. Count boot cycles on fresh and recognized
  media separately. Compare the physical directory and sentinel data outside
  it. GeoRAM has a separate persistence-aware formatter. [N: initializer](../bios/CXRAM23D.ASM) · [REU initializer](../bios/CXRAMDSK.ASM)
- **Boot-file placement.** In the current standard D71 directory, CPM+.SYS
  occupies allocation blocks 2–14, CCP.COM 15–16 and PROFILE.SUB 164. The
  standard D64 instead places PROFILE.SUB at block 32 immediately after CCP.
  Packing the D71 startup files together could reduce head travel before the
  first prompt. Trace actual physical reads and seeks during boot first,
  including SUBMIT and the programs invoked by the profile. Compare two D71s
  with identical file contents, attributes and loader, on the same unit and
  drive model. Measure loader-to-CCP and CCP-to-profile-completion separately.
  Repeat with ZCCP and boot units 8 and 10. A warm boot already restores a RAM
  copy of the CCP and is a separate workload. [Image build](../tools/build.py) · [D64 packing order](../tools/d64.py) · [CCP restore](../bios/CXIO.ASM)

### Bound the benefit before changing terminal or interrupt code

- **Active ADM31 output.** Each `?out$80` sets the 80-column parameter base
  and offset, masks the input, then jumps through the configurable emulator
  vector. ADM31 immediately reloads that base to find its continuation.
  Measure a specialized ADM31 entry that carries the known base in HL,
  retaining the vector path and workspace contract for custom handlers.
  Count cycles from public CONOUT to the ROM entry and through BDOS, for
  printable text and mixed cursor/attribute sequences split across calls.
  Compare screen, cursor and attributes on the stock ROM. ADM31 already
  bypasses the control table for printable text. The large VT100 scanner is
  disabled in the shipped build, and the per-sector status display starts
  disabled. Neither explains the default text or disk workload.
  [Terminal dispatch](../bios/CXEM.ASM) · [Build flags](../bios/CXEQU.LIB) · [Status initialization](../bios/CXIO.ASM)
- **Serial contention during disk and printer calls.** The previous idle-loop
  result measures IRQ overhead without traffic. Both `fun$di$wait` and
  `di$int$1` also spin while software serial is sending or receiving. Time
  entry-to-handoff, busy iterations, maximum interval between serviced IRQs
  and received-byte integrity during a file transfer, with the software UART
  idle and active at the same baud rate. Measure the same interval for any
  proposed RAM or printer batch size. A larger batch can shorten a copy yet
  delay the next received byte. Keep the busy checks and the hardware-required
  1 MHz CPU return in the baseline. [Wait loops](../bios/CXIO.ASM) · [Serial IRQ states](../bios/CXINTR.ASM)

## Reproduction

Run against the unmodified baseline, then apply one named patch and repeat.
Reverse it and rebuild before testing another experiment. All guest media and
cartridge data are disposable. The normal BIOS sources and generated images
were restored at the end of this audit.

```sh
make benchmark-bios-paths PATH_MODE=const
make benchmark-bios-paths PATH_MODE=idle
make trace-bios-paths

make benchmark-bios-paths GEORAM=y PATH_MODE=0
make benchmark-bios-paths GEORAM=y PATH_MODE=1
make benchmark-bios-paths GEORAM=y PATH_MODE=app
```

For `const-empty.patch`, run `make benchmark`, both standard/expanded CONST
guests, and `make test`. For `geo-direct.patch`, run both DMA-bank guests, the
BDOS app guest, `make benchmark GEORAM=y` and `make test-georam`. For
`geo-cache20.patch`, compare `make benchmark GEORAM=y` and run
`make test GEORAM=y`. The patches have not been tested together.

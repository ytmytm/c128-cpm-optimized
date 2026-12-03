# Whole-path BIOS optimization research

**Production update:** selected CONST, AUXIST, hybrid RAM drivers, staged LDI, ADM-31 and printer changes are now default-y OPT_* paths. See the [integration report](bios-optimization-integration.md) for the current flag table and fresh paired-ROM measurements. The experiments below retain their original independent/combined context; unselected patches remain research-only.

This follows the [instruction-level audit](z80-bios-research.md), against the
production BIOS at `c1668f4`. The first audit was too narrow to establish that
the system had no further worthwhile optimizations. This pass follows complete
operations across BDOS, BIOS dispatch, banking, staging and device code.

The patch files support independent experiments and, for the selected OPT_*
paths, private production-build staging. REU MOVE remains separately opt-in.
Measurements below retain their original per-candidate context; their speedups
cannot simply be added. The [technical merge review](bios-optimization-review.md)
and [before/after comparisons](bios-optimization-changes.md) record the decisions
and a defect in the unselected directory prototype. Use the integration report
for fresh measurements of the selected combined production configuration.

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

`make trace-bios-paths BANK23=y TRACE_WORKLOAD=ramcopy` boots an expanded system with a disposable 512 KiB REU,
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

Prioritize native C128 GCR translation on D64 and D71. The counts below
come from source and image geometry. Transfer-time gains remain unmeasured.

### Translate fewer GCR sectors per 1 KiB request

For native C128 GCR, `set$up$GCR` calls the stock ROM's `FR$trk$sect` four
times, writes four track/sector pairs, then scans the list. On a fast drive
the first burst only needs its starting pair and the number of sectors on
that track. Keep the four-sector command size. Translate the first and last
sector first. When their physical tracks match, issue the existing four-sector
burst directly. Physical **track** numbers increase monotonically across the
logical range, even though **sector** numbers follow a skew table. On a split,
resolve the middle sectors and use the existing split logic. The slow path consumes
all four pairs individually. [GCR setup and consumers](../bios/CXDISK.ASM)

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

For a D64 in a burst-capable 1571, the same endpoint shortcut can save
**286 of 680 translations** over the single side. On a 1541, `handle$1541`
supplies an explicit track/sector pair to each of four separate IEC commands.
For a same-track group, translate the endpoints and derive the two middle
sector numbers by adding five modulo the track width (21, 19, 18 or 17).
The four stock ROM skew tables follow this rule. Use full translation at
track boundaries. This retains the four IEC commands and can avoid the same
286 ROM calls. Compare all 680 generated pairs with the original on D64,
then time the same verified file read and write on a 1541 and a 1571 with
the stock ROM. Report translation cycles and whole-command cycles separately.
The C64 CP/M disk format follows a separate mapping path.
[Drive selection and sector consumption](../bios/CXDISK.ASM) · [Skew and zone widths](../tools/ctools/bios.cc)

### Scope decisions for RAM-disk copies and printing

- **M: to N: copies.** Keep the shared deblocking pool. Dedicated buffers
  would serve copies between two RAM disks on a 256 KiB C128 with an
  additional expansion attached. That use case has too few users to justify
  tuning the memory allocation. Existing M:/N: copy tests still check bank
  isolation. [Current buffer allocation](performance.md)
- **F0 screen dump.** Consider a rewrite only if the total assembled code
  becomes smaller. Compare the Z80 and 8502 code-byte totals before and
  after, and report any extra buffer RAM separately. Physical printing time
  makes handoff count a poor reason to change this path. If a smaller
  implementation emerges, compare captured output including converted spaces
  and the final CR/LF, and check printer selection when switching from 4 to
  5 in one session. The current code patches `prt$ad` on the device-4 branch.
  [F0 producer](../bios/CXKEY.ASM) · [Printer driver](../bios/CXPRINTE.ASM) · [8502 consumer](../bios/FAST8502.ASM)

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

## Sequential evaluation series

`make research-series` runs each selected prototype independently, with two
20 KiB workload measurements and functional checks on standard and expanded
builds. Raw output and generated allocation logs go to
`build/research-series/`. Select a subset with `EXPERIMENTS="baseline gcr"`.
The runner restores source bytes in a finally block and rebuilds the default
and GeoRAM images. Run it without another process building or editing BIOS
sources. Measurements use the original ROM. FastCPM remains a secondary
baseline in this harness. Headline comparisons against the official Commodore
CP/M disk remain pending.

The GCR guest checks all 1,360 generated track/sector pairs on the emitted
BIOS against four stock-ROM translations per block. It stops before the
driver consumes the list. This covers the shared setup used by 1541 and 1571.

The GCR prototype reuses endpoint translations for single-track groups and
falls back to the original four translations for split groups. The fallback
therefore pays for two extra translations on each split. Over a full D71
sweep this version saves 464 ROM calls, before accounting for its new dispatch
and derivation code. Whole-workload results determine whether that tradeoff
is worthwhile.

The directory prototype was intended to fill the E5 buffer once after writing
the label and reuse it for subsequent writes. The later merge review found
that its retained REU backedge jumps to `dirfirst`, resetting the track to 1;
its historical pass reports below do not qualify that exact patch for integration.
The printer prototype removes two indirect calls to an empty routine. It leaves the existing byte-output protocol in
place and saves thirteen assembled code bytes. The ACIA prototype guards the complete AUX input vector before using the
existing bank/stack wrapper to call the 6551 status handler. Mixed vectors
retain the generic scan. The fixed-sector prototype
unrolls `?dkmov` into sixteen LDI instructions per loop. These experiments
also require allocation checks because a code-size change can cross a page
boundary and reduce buffer space.

### Repeated measurements

The first five variants completed two benchmark passes each on VICE 3.8
SVN r44935, PAL, 80 columns, true-drive 1571, original ROM and 58K TPA.
Standard and expanded functional tests passed for every variant. The repeated
measurements reproduce the earlier console, staged MOVE and GeoRAM findings.
The GeoRAM prototype also passed cold-boot persistence at 512, 1,024, 2,048
and 4,096 KiB. These patches remain independent experiments.

| Experiment | Observation | Evaluation |
| --- | --- | --- |
| Common CONST state | Standard BDOS console 2,011,342 to 1,858,303 cycles; expanded 2,012,073 to 1,858,568 | Strong candidate, subject to the keyboard workspace compatibility checks above |
| Bank-1 staged LDI | Standard 64 interruptible 128-byte transfers 217,230 to 212,124 cycles; repeated 20 KiB A: read 1,687,533 to 1,675,445 | Small repeatable gain; the DI window path stays essentially unchanged |
| Direct GeoRAM | Standard BDOS first/repeated read 1,902,415 / 1,903,853 cycles; public bank-0 pairs 539,259; bank-1 fallback 939,700 | Strong candidate for bank-0 buffers; fallback eligibility has a small cost |
| GeoRAM twenty-buffer allocation | Standard repeated 20 KiB A: read 1,691,130; expanded 1,691,170 cycles | Useful at the tested cache-capacity boundary; check other sizes before setting allocation policy |
| GCR endpoints | First standard A: read 10,122,545 to 10,122,682; repeated read 1,687,533 to 1,687,557 cycles | Whole-file timing gives no demonstrated gain in this trial; setup needs its separate timer |
| Reuse E5 directory page | Reset through PROFILE.SUB/DONE with fresh 512 KiB REU, standard 34,336,696 to 34,336,700; expanded 35,124,814 to 35,124,738 cycles | Boot-time benefit is hidden at this resolution; the prototype adds code |
| Shorter printer dispatch | Removes two calls and one indirect jump, saving 13 banked code bytes; the standard and expanded benchmark counts match baseline | Meets the code-size criterion; ready/absent/output regression passes |
| Fixed-sector LDI | Adds 33 common bytes; standard and expanded benchmark counts match baseline | Keep experimental; the ordinary workload largely bypasses this staging copy |
| ACIA-only AUXIST | Standard 4,096 empty public polls 2,215,956 to 892,948 cycles | About 59.7% fewer cycles in this poll workload; QTERM uses its own receive hook |


The GCR setup-only timer, including a 340-iteration calling loop, measures
574,810 baseline and 414,230 prototype cycles in both profiles. The 160,580-cycle
saving is about 27.9%. The prototype adds 90 banked code bytes. Its verified
sweep including reference translations and comparison takes 1,188,698 versus
1,028,118 cycles. It retains the existing allocation and 58K TPA. Translation
cost falls, while the timed A: file workload remains rotationally constrained.

GCR passed both profiles' functional tests, all nine D64/D71/D81 and unit
8/9/10 boot combinations, and the N: disk-full/readback regression. The
emitted setup produced all 1,360 expected track/sector pairs in both profiles.
The directory prototype passed all eight REU geometries, including cross-boot
file readback, and the full N: test. Reset-to-command timing includes disk
rotation and cannot isolate the cycles removed from directory initialization.

### Startup placement, 1541 staging and terminal entry

Repacking a disposable D71 with CPM+.SYS, CCP.COM, PROFILE.SUB and SUBMIT.COM
first preserves all 33 files byte-for-byte and restores their filename
attributes. Two runs of each image produce these reset-to-DONE timings with
fresh 512 KiB REU attached.

| Profile | Existing order | Startup files first | Fewer cycles |
| --- | ---: | ---: | ---: |
| Standard | 34,336,696 | 31,919,825 | 7.04% |
| Expanded | 35,124,814 | 32,727,868 | 6.82% |

This is the harness profile ending in DONE. Its SUBMIT processing, command
loading and physical file positions contribute to the result. Check the full
release profile, ZCCP and another boot unit before adopting a packing policy.
Reproduce with `make benchmark-boot-placement` and
`make benchmark-boot-placement BANK23=y`.

The 1541 experiment copies FE00 to a KERNAL-visible 256-byte buffer once,
then calls CHROUT without changing the map per byte. The baseline PIP copy
of DISKINFO.COM to PROOF.COM and return to DONE takes 100,199,191 cycles in
each of two runs. An initial buffer appended to the 8502 image gives
100,199,068 in both runs, with verified output. That 123-cycle difference
is about 0.00012%. In the expanded build this buffer extends into the old
VIC screen reservation. Moving it to $3000 passes the ordinary 1571-based
suite but the D64 write hangs until the 180-second host timeout. The memory
ownership/mapping cause remains unresolved. Sources and default images were
restored. Reject this prototype for integration. It adds a copy and scratch
RAM without a demonstrated useful whole-command gain.

`slow-stage.patch` retains that failed $3000 experiment for investigation.
It is excluded from the default series; `EXPERIMENTS=slow` selects it
explicitly and reproduces the failure. The runner restores sources on failure.
`make benchmark-1541-write` checks the same disposable write workload against
the currently built D64. A prompt from the 1571 test alone missed this failure.

The ADM31 prototype adds a private default entry using a literal parameter-area
address and preserves the public ADM31 entry for callers supplying `parm$base`.
The default entry saves six nominal Z80 T-states before processing each
character and costs six banked bytes. Standard BDOS output drops from
2,011,342 to 2,007,119 cycles; expanded drops from 2,012,073 to 2,007,852.
Both benchmark runs agree and both profiles pass the functional suite. The
roughly 0.21% gain is small but the code cost is also small. Mixed terminal
sequences and custom emulation handlers still need dedicated compatibility
coverage before integration.

The corrected keyboard-only IRQ prototype keeps the dormant UART code and
its self-modified state symbols, and jumps around it. It adds five common
bytes. The first attempt deleted the call sites and left undefined operands
in dormant routines. Those measurements were discarded. RMAC reported
address-prefixed U diagnostics which the old build filter missed. The build
now rejects them. Corrected measurements are as follows.

| Workload | Baseline | UART bypass |
| --- | ---: | ---: |
| Standard 65,536 arithmetic iterations under DI | 786,452 | 786,452 |
| Same loop under EI | 843,390 | 826,103 |
| Expanded arithmetic loop under EI | 843,699 | 826,271 |
| Standard 1,024 BDOS console characters | 2,011,342 | 1,968,888 |
| Expanded console characters | 2,012,073 | 1,968,992 |

Both repeated benchmarks and profile regressions pass. The D700 QTERM/BDOS
AUX loopback and IRQ/NMI/CPU-return regression also pass. The roughly 2.1%
console improvement makes an explicit keyboard/ACIA configuration worth
considering. Integration must disable the advertised software RS-232 device
as well as its IRQ work. The research patch does not implement that complete
configuration. Software-serial traffic remains a separate required workload
for any compatible idle shortcut.

### Larger runtime designs

The later runtime experiments below now cover native RAM drivers, MULTIO
and REU-assisted MOVE. Keep the remaining designs separate from those
measured implementations.

- **N:/GeoRAM MULTIO and native transfers.** Independent and combined
  prototypes are described in [the runtime results](#native-ram-driver-and-reserved-reu-experiments).
  Larger physical records remain unimplemented; keep allocation block size
  fixed if that separate experiment is revisited.
- **Cached disk dispatch/geometry.** The current public drive table can be
  modified by utilities. Resolve invalidation before caching pointers or
  geometry; the trace's entry counts alone give no cycle saving.
- **Floppy read-ahead.** This still needs explicit cache ownership and a
  comparison against existing buffer space. REU-assisted MOVE now has its
  own reserved bank and measured prototype below.
- **Active software serial.** Measure maximum interrupt delay and received
  byte integrity with I/O. The keyboard-only experiment provides an opt-in
  bound and does not establish a safe compatible idle fast path.

## Runtime priorities after compatibility review

Boot-file packing and RAM-directory initialization are parked. Further work
prioritizes runtime operations. ACIA changes require both the polled BDOS
path and the independent QTERM receive hook. The AUXIST prototype has already
passed those loopbacks at DE00, DF00 and D700.

### CONST with the bundled configuration utilities

KEYFIG.COM SHA256 is
`faf9570986a3b859d04661b528ca3c7caef8069484215d3784849ae478a1633d`.
Its current-definition routines at 1459 and 1479 use the FD0B table pointer
and the BIOS user function to transfer 1,024 bytes between banks. Its 242B
workspace references address the transient's bank 1. They do not address the
bank-0 keyboard state being relocated by CONST.

The compatibility guest executes those original KEYFIG routines, imports the
current table, edits one definition, installs it, reads it back and verifies
it, then restores and compares all 1,024 bytes. CONF FEEL=1, REPEAT=3 and
BAUD=75 execute before the guest. The baseline and both CONST profiles pass.
The ordinary profile regression and console benchmark are repeated with CONST.
The tested paths need no utility binary patch. The guest also calls KEYFIG's original random-record disk routines at 13D0
and 13D5, edits the system-file table, reads it back and restores it. The
host verifies that the complete CPM+.SYS file is byte-identical afterwards.
Both baseline profiles and both CONST profiles pass this extended test.
Interactive menu editing has not been automated.
Reproduce with `make test-keyfig` and `make test-keyfig BANK23=y` on the
selected source variant.

### RAM-disk representation and record sizes

Native Z80 N: transfers may use a forward byte order when every read and write
path uses that same order, including initialization and boundary fallbacks.
Existing reversed PHA/PLA sectors must be recognized or the N: signature must
change so an old volume is reinitialized. A warm boot in the new BIOS must
preserve its own newly formatted volume. A partial driver conversion would
mix incompatible representations.

A physical record controls BIOS transfer and BDOS deblocking. The allocation
block controls disk-space rounding for a file. N: currently has 1 KiB allocation
blocks. A 128-byte file consumes a 1 KiB block with either a 256-byte or a 1 KiB
physical record. Larger physical records can increase buffer RAM and partial
write work while leaving the allocation block and disk capacity unchanged.
Keep allocation size fixed in any experiment. Prioritize GeoRAM MULTIO and
native Z80 paths before that experiment, and measure complete BDOS operations.

### REU scratch ownership

A REU-assisted interbank MOVE prototype must reserve exactly 64 KiB exclusively
for copying, and enable that route only after detecting at least 512 KiB.
Use the final 64 KiB of the detected capacity. M: must exclude those bytes in
its generated runtime geometry and persistence/signature policy. At the
current allocation sizes, the candidate DSM values are as follows.

| Physical REU | Allocation block | M: DSM with 64 KiB reserved |
| --- | ---: | ---: |
| 512 KiB | 2 KiB | 223 |
| 1 MiB | 4 KiB | 239 |
| 2 MiB | 8 KiB | 247 |
| 4 MiB | 16 KiB | 251 |
| 8 MiB | 16 KiB | 507 |
| 16 MiB | 16 KiB | 1019 |

128/256 KiB REUs retain their existing layouts and software MOVE. Verify M:
near its new upper limit, preserve it across repeated MOVE operations and
measure the full dispatch/8502-at-1-MHz/DMA path before selecting a threshold.
The independent `reu-move.patch` prototype implements this reservation;
its measurements and compatibility limits are recorded below.

## Native RAM-driver and reserved REU experiments

These are independent research patches. REU MOVE is available in explicitly
selected `REU_MOVE=y` images; the N:/GeoRAM performance backends remain
research-only and the default family enables none of them.
Measurements below use VICE 3.8 r44935, the original C128 ROM, 80-column
mode and a 1571 boot disk. Counts are emulated cycles. These incremental
comparisons use this branch's existing BIOS, not official Commodore CP/M;
they must not become stock-system release headline speedups.

### N: forward layout and hybrid backend

The all-Z80 prototype uses LDIR through the MMU page-1 window. That window
must run with bank 1 selected. Bank-0 DMA consequently needs staging in
common RAM. The complete driver loses more than the bare LDIR kernel gains.

| N: workload | Existing PHA/PLA driver | All Z80 | Hybrid |
| --- | ---: | ---: | ---: |
| 64 sector write/read pairs, bank-0 DMA | 533,819 | 1,030,252 | 488,757 |
| Same pairs, bank-1 DMA | 941,166 | 630,824 | 631,728 |
| BDOS sequential 20 KiB, first open | 1,916,508 | 2,187,364 | 1,875,584 |
| BDOS sequential 20 KiB, reopened | 1,918,158 | 2,193,709 | 1,880,034 |

`n-hybrid.patch` keeps 8502 transfers for bank-0 buffers and uses native Z80
for bank-1 buffers. Both backends use forward physical byte order. The new
` BANKS23 FWD` signature forces reinitialization of the old reverse-order
volume. Initialization and fallback accesses use the same representation. Native
requests wait for the software UART before masking interrupts and return
with EI, matching the existing disk backend. They do not sample IFF2 with
LD A,I.
The N: full-volume guest verifies returned data and physical bytes through
bank 3 page FF. Both hardware profiles, the no-REU profile, MOVE/MULTIO and
expanded interrupt tests pass. Rejecting DMA through FF00 is a required
boundary regression; a successful ordinary file copy cannot establish that.

The hybrid reduces these direct-driver workloads by 8.4% and 32.9%, but the
ordinary BDOS sequential workload by only about 2%. The all-Z80 version is
retained as a rejected performance comparison. The native helper is omitted
with `TPA60=y`; both DMA banks then use the forward-layout 8502 backend.
This preserves the common-code budget required for an actual 60 KiB TPA.

### GeoRAM native MULTIO and hybrid backend

| GeoRAM workload | Existing staging | All Z80 + MULTIO | Hybrid |
| --- | ---: | ---: | ---: |
| 64 sector write/read pairs, bank-0 DMA | 935,193 | 672,882 | 548,092 |
| Same pairs, bank-1 DMA | 934,731 | 673,394 | 673,530 |
| BDOS sequential 20 KiB, first open | 2,146,786 | 1,959,249 | 1,904,394 |
| BDOS sequential 20 KiB, reopened | 2,145,874 | 1,965,095 | 1,912,247 |

The hybrid uses the direct 8502 bank-0 path and the native INI/OUTI bank-1
engine. Native grouped transfers consume the announced MULTIO count and
skip the remaining BIOS callbacks, following the REU driver's contract.
Unsupported address ranges fall back to single-record staging. The port
loop leaves interrupts enabled; it does not remap stack page 1. Physical
records, allocation blocks and persistent volume representation are unchanged.
With `TPA60=y`, the native MULTIO engine is omitted and the direct 8502
bank-0 optimization remains, with staging for bank-1 DMA.

Both prototypes pass normal profile tests, the explicit GeoRAM MULTIO
regression and persistent-volume tests at 512 KiB, 1, 2 and 4 MiB. The native
engine reduces a 16 KiB grouped direct-BIOS write from 711,743 to 555,140
cycles. The stronger grouped-read guest uses distinct page patterns and
verifies both 16 KiB and 4 KiB groups. Its matched results are as follows.

| Grouped 20 KiB BDOS read | Existing driver | Hybrid |
| --- | ---: | ---: |
| GeoRAM, first open | 1,272,051 | 1,101,592 |
| GeoRAM, reopened | 1,279,793 | 1,107,613 |
| N:, first open | 1,316,937 | 1,098,205 |
| N:, reopened | 1,325,746 | 1,104,617 |

These runs reduce cycles by about 13.4% for GeoRAM and 16.6% for N:.
They supersede the earlier grouped-read fixture whose identical pages could
hide sector-order errors. Do not mix timings from the two verification loops.


Combined GeoRAM + D700 ACIA testing exposed an independent QTERM defect.
Under SUBMIT its ring was allocated at DFDC, below common RAM, while its IRQ
hook was at E0DE. The captured CPU still had interrupts enabled. The original
hook could consume the ACIA byte in an interrupt under bank 0 and update a
different ring from the one read by QTERM. In the expanded configuration the
hook itself moved to DFD1, making instruction fetch depend on the interrupted
bank. VICE eventually crashed in its undocumented DD CB opcode handler after
execution reached invalid guest code; that host crash is not a successful test.

The local QTERM patch explicitly selects bank 1 for ring access, preserving
AF/BC/DE/HL and the interrupted MMU mapping. The previously unused FDBA–FDF9 parameter-area gap holds a 64-byte common
code slot. The builder asserts its fixed address and bound below the FDFD
interrupt vector, and patches the original initialization's copy destination.
The same-port QTERM binary therefore uses the same slot across hardware and
TPA profiles, without growing the resident BIOS code allocation. The dynamic transient allocation now holds
only the BDOS jump and ring. `make test-qterm-irq ACIA=y` forces a DF00 queue
and calls the actual shipped hook from both banks with I/O visible and hidden,
checking bytes, registers, mapping and DI. The unmodified original hook fails
the same banked-ring test. Combined end-to-end profile tests supplement that regression.
The ordinary QTERM regression performs nine acknowledged one-character
exchanges spelling QTERM6551, followed by a distinct Z through BDOS AUX.
An unpaced nine-byte SEND/EXPECT echo did not complete under the VICE pipe
loopback with either the original or the fixed QTERM on the same FastCPM
system disk. Reproduce that separate open finding with
`make research-qterm-burst`; it is a probe, not a passing acceptance test.
The acknowledged exchanges establish functional compatibility, not maximum
continuous receive throughput or a QTERM file-transfer benchmark.


### REU-assisted interbank MOVE

`make image REU_MOVE=y` stages `reu-move.patch` in a temporary source copy.
The option defaults to `n`; ordinary images contain no acceleration code.
When enabled, it reserves the final 64 KiB of a newly initialized REU of at
least 512 KiB. It labels that layout ` C128MOVE  ` plus the capacity digit.
Recognized historical labels retain their full M: geometry and disable this
optimization, avoiding silent loss of existing files in the former last bank.
128/256 KiB REUs retain their original layouts and software MOVE.

Only interbank copies entered with interrupts enabled, at least 128 bytes
long, and fully within ordinary 1400–CFFF memory use the reserved bank.
Initialization selects the EI branch once: machines without a reserved bank
keep the original software branch and incur no per-MOVE ownership check.
Other requests retain the existing software path. CPU-to-REU and REU-to-CPU
DMA use the existing 8502 handoff and explicitly select 1 MHz. Public disk
request fields and pending MULTIO bookkeeping are not reused as scratch.
The REU register setup stays in bank-0 banked code, including with I/O visible;
it does not consume scarce resident code space in the 60 KiB layout.

| MOVE workload | Existing | Reserved REU |
| --- | ---: | ---: |
| 512 bytes, bank 1 to 0 | 11,873 | 2,928 |
| 512 bytes, bank 0 to 1 | 12,159 | 2,927 |
| 64 unaligned 128-byte transfers under EI | 217,230 | 127,417 |
| 512-byte unaligned write under DI | 6,927 | 6,927 |
| 512-byte unaligned read under DI | 6,908 | 6,908 |

Both profile MULTIO guests verify data, interrupt state and the reserved
bank independently of M:. Normal profile tests, workload benchmarks and the
interrupt/CPU-return regression pass. The REU geometry suite passes all eight
capacities, checks the mounted DPB, reads a file after a fresh boot and writes
near the new M: upper limit. The historical 512 KiB label is also mounted with a patterned final 64 KiB.
Eligible EI moves leave that entire tail intact, the mounted DPB retains its
full size, and file readback and a high-address write pass.

### REU MOVE frequency and default policy

The 4x kernel result does not predict an application's speedup. Measurements
on the standard profile, original ROM, PAL VICE 3.8 r44935, 80 columns, 1571
and a fresh 512 KiB REU show two quite different access patterns. Boot and
file preparation are excluded. Sequential reads check every returned byte.
The PIP trace includes command loading and warm reloads and verifies the
returned 20 KiB file.

| Workload | Public MOVE calls | REU-assisted calls | Bytes through scratch |
| --- | ---: | ---: | ---: |
| PIP 20 KiB A: to M: and back to A: | 9 | 8 | 1,024 |
| Two sequential 20 KiB M: reads, 128-byte BDOS requests | 320 | 320 | 40,960 |
| Two sequential 20 KiB A: reads, 128-byte BDOS requests | 320 | 320 | 40,960 |

Every observed MOVE in these traces is 128 bytes. PIP announces grouped
transfers and ordinarily uses the REU disk driver's direct DMA; its main
payload does not need the extra interbank scratch route. Sequential record
reads copy each buffered record from bank 0 to the transient in bank 1.

| Timed workload | Disabled | Enabled |
| --- | ---: | ---: |
| PIP round trip, total cycles | 47,453,007 | 47,452,649 |
| Two sequential M: reads, total cycles | 3,466,121 | 3,017,098 |
| A: first sequential read | 8,722,077 | 8,710,547 |
| A: reopened sequential read | 2,267,857 | 2,053,548 |

PIP has no material whole-command gain. Sequential reads from M: take about
13.0% fewer cycles; the reopened A: read takes about 9.5% fewer. The first
floppy read remains dominated by drive timing. These measurements establish
usefulness for some record-at-a-time programs, not a universal loading gain.

The 64 KiB reservation costs 12.5% of a 512 KiB REU, versus about 0.39% of a
16 MiB REU. Therefore **`REU_MOVE=n` remains the default**. With the feature
off, fresh media use the existing full-capacity format and the original MOVE
path, with no acceleration code or per-MOVE ownership test. Enabled builds
use the separate `-reumove` image suffix and still require at least 512 KiB.
Older full-capacity volumes are never shrunk to make room.

The ordinary REU driver recognizes ` C128MOVE  ` volumes even with the feature
off. It retains their reserved geometry, does not reformat their directory,
and does not use scratch DMA. Recovering that already-reserved space requires
recreating the RAM disk after preserving any files. This avoids silent data
loss when alternating enabled and disabled images. Both builds pass all eight
REU sizes, legacy-label mounts, and a preformatted reserved-volume test.

The bank is scratch space: MOVE overwrites the requested prefix, which may be
much larger than the 128-byte copies observed here. It cannot simultaneously
hold a persistent read cache without explicit ownership and invalidation.
No cache sharing is implemented, and no cache benefit is claimed. A smaller
scratch allocation with a software fallback for large MOVE requests is a
separate possible experiment.

```sh
make image REU_MOVE=y
make test REU_MOVE=y
make test-reu REU_MOVE=n
make test-reu REU_MOVE=y
make trace-bios-paths REU_MOVE=y TRACE_WORKLOAD=file
make trace-bios-paths REU_MOVE=y TRACE_WORKLOAD=seq
make trace-bios-paths REU_MOVE=y TRACE_WORKLOAD=seq-a
```

Compare each trace against `REU_MOVE=n`. The tracer counts the actual DMA
helper, not just public MOVE entries, and logs elapsed cycles separately from
entry counts. Research runners force the build switch off while applying
the patch directly, so an outer `REU_MOVE=y` cannot apply it twice.

## Combined runtime measurements

`make research-combined` applies CONST, AUXIST, hybrid N:, hybrid GeoRAM
and reserved-REU MOVE together. It checks both hardware profiles, all three
ACIA addresses, actual GeoRAM plus D700 hardware, both 60 KiB configurations,
KEYFIG current/system tables, interrupt state, MULTIO, all REU geometries and
legacy ownership, and full N: capacity. It restores baseline sources and
rebuilds each image family it touched, including after a failure. The final
combined run passed this entire matrix. Raw logs are in `build/research-series`;
the runner records input hashes and retains the linked build logs before
restoring baseline images.

The 60 KiB variants retain the forward N: layout and direct bank-0 GeoRAM
backend, while omitting the native common-code engines. With all selected
patches and ACIA, CODE SIZE is 05FB: five resident bytes remain below the
0600 limit. The generation guard and the guest's TPA boundary check must both
pass; accepting a smaller TPA silently would not satisfy `TPA60=y`.

The no-REU standard benchmark gives the following 20 KiB results against the
original branch baseline. These are incremental comparisons, not official
Commodore CP/M speedups.

| Workload, standard profile | Baseline | Combined |
| --- | ---: | ---: |
| 1,024 console characters | 2,011,342 | 1,858,763 |
| Following first file read | 10,122,545 | 10,275,111 |
| Console plus that first read | 12,133,887 | 12,133,874 |
| Reopened file read | 1,687,533 | 1,687,570 |

The console gains about 7.6%. Its earlier completion changes the starting
phase of the following rotating-disk operation: the two cold segments sum
to essentially the same time. The individual first-read figure cannot
establish an I/O regression or speedup independently of that phase. The
reopened read agrees within 37 cycles. Selecting the REU branch at mount
time avoids the roughly 43-cycle per-MOVE penalty of the first prototype
on machines without scratch ownership.

The promising implementation choices are CONST, the guarded AUXIST shortcut,
the hybrid RAM backends and reserved-REU MOVE. The all-Z80 N: backend loses
on normal applications and stays a comparison. The keyboard-only IRQ remains
a separate configuration design because it must also stop advertising the
software serial device. Other small prototypes retain their individual
measurements above. The default disk sources include the QTERM correctness fix. Production builds
now stage the approved OPT_* patches; unselected prototypes remain research-only.

## Reproduction

The series supports `baseline`, `baseline-geo`, `const`, `ldi`, `geo-direct`,
`geo-cache20`, `sector-ldi`, `gcr`, `directory`, `printer`, `adm31`,
`baseline-acia`, `acia`, `uart-off`, `geo-native`, `geo-hybrid`, `n-hybrid`,
`reu-move` and the explicitly selected failed
`slow` experiment. The slower `n-native` comparison is opt-in. Patches are
applied one at a time. The `uart-off`
experiment disables software serial operation while retaining keyboard IRQ
work. Evaluate it as a possible keyboard/ACIA configuration.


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
make benchmark-bios-paths GEORAM=y PATH_MODE=multiapp
make benchmark-bios-paths BANK23=y PATH_MODE=n0
make benchmark-bios-paths BANK23=y PATH_MODE=n1
make benchmark-bios-paths BANK23=y PATH_MODE=napp
make benchmark-bios-paths BANK23=y PATH_MODE=nmultiapp

make research-series EXPERIMENTS="n-hybrid reu-move geo-hybrid acia"
make research-combined
```

For `const-empty.patch`, run `make benchmark`, both standard/expanded CONST
guests, and `make test`. For `geo-direct.patch`, run both DMA-bank guests, the
BDOS app guest, `make benchmark GEORAM=y` and `make test-georam`. For
`geo-cache20.patch`, compare `make benchmark GEORAM=y` and run
`make test GEORAM=y`. The five selected runtime patches have a separate
combined runner; the other prototypes remain independent experiments.

The grouped 20 KiB guest uses a different XOR pattern for each 256-byte
page and verifies every byte in both groups. This checks sector order as
well as the 16 KiB plus 4 KiB MULTIO boundary.

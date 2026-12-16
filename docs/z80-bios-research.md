# Further Z80 optimizations in the disk BIOS

For the current branch status and a complete merge decision, see the
[technical review](bios-optimization-review.md) and
[side-by-side assembly with cycle counts](bios-optimization-changes.md).
This page retains the earlier isolated instruction audit and its measurements.

Research branch: `research/z80-bios-optimizations`. Baseline: `ef04972`.
This audit examines the current integrated BIOS, rather than the original
Commodore BIOS. The production assembly sources remain unchanged. The
[experimental patches from this first pass](../tests/experiments/z80-bios/) are independent proposals,
not released fixes. All proposals below are findings of this project; instruction
semantics and nominal timings come from Zilog's manual.

The first pass below focused on local instruction changes. It is not an
exhaustive optimization audit. The [whole-path follow-up](bios-path-research.md)
finds larger gains by changing state placement, removing redundant staging and
retuning GeoRAM's cache allocation: about 7.6% for the console, 11.4% for a BDOS
GeoRAM read, and 4.9 times faster repeated floppy reads at the 20 KiB cache boundary.

## Recommendation

Within the local instruction candidates, prioritize the interruptible staged MOVE path, then evaluate the smaller burst
write change. Most BIOS code already uses Z80 instructions. A wholesale rewrite
from the apparent 8080 syntax would duplicate existing work.

| Priority | Path | Proposal | Evidence / limitation |
| --- | --- | --- | --- |
| 1 | `CXIO.ASM`, `stage$copy` | Replace aligned bank-1 LDIR with groups of 16 LDI | Prototype and public BIOS regression below. Complements the existing bank-0 optimization; does not remap page one with interrupts enabled. |
| 2 | `CXDISK.ASM`, `clk$wait` | Replace load/output/increment with OUTI | Prototype below. Saves 9 nominal Z80 T-states per byte, but the drive handshake still limits throughput. |
| 3 | `CXDISK.ASM`, `?dkmov` / `dsk$read` | Unroll the fixed 256-byte LDIR, preferably sharing a common-memory helper | Static candidate. Saves 1,115 nominal T-states in the copy loop before any helper-call cost. Requires end-to-end floppy and RAM-disk measurements. |
| 4 | `CXIO.ASM`, `ccp$chunk` | Replace the fixed 16-byte LDIR with 16 LDI | Static candidate, 75 nominal T-states per chunk, 15,000 per 3,200-byte reload. Helps CCP reload rather than steady-state I/O. |
| 5 | `CXEM.ASM`, `?out$80` / `ADM31` | Specialize the active ADM-31 dispatch and load the continuation word directly | Architectural candidate, not an instruction substitution. Must retain terminal selection and escape-sequence state. Measure before implementing. |
| 6 | `CXINTR.ASM`, `scan$CIA` | Remove redundant STC before CPI | Static candidate, only 4 nominal T-states per CIA scan step. Adjust both self-modifying operand addresses. Low priority because of keyboard and software-serial timing. |

## What is already native Z80

`bios/Z80.LIB` supplies real Z80 opcodes to MAC/RMAC. Examples already present:

* LDIR for same-bank MOVE and sector copies; LDI bursts for the bank-0 half of
  staged inter-bank MOVE; MMU page-one copying when the caller already disabled
  interrupts and the address/mapping checks pass.
* INI in the burst-read byte loop, CPIR (`CCIR`) in terminal command searches,
  DJNZ loops, and direct 16-bit loads/stores (`LDED`, `SDED`, `LBCD`, `SBCD`,
  `SSPD`).
* BIT/RES/SET in device and interrupt handling. Indexed and alternate-register
  instructions are available, but are not automatically faster replacements.

The source dialect matters: `JP` in an 8080-style source is jump-positive, not
an unconditional Z80 JP. Use the actual macro expansion/opcode when calculating
timings or translating a routine.

## 1. Complete the staged MOVE optimization

The existing bank-0 `stage$half` uses 16 LDI instructions followed by a parity
branch when the count is divisible by 16. The bank-1 `stage$copy` still uses LDIR.
It runs in common memory because bank-0 banked code is unavailable during the
bank-1 half. A similar burst loop therefore has to live in common memory too.

For 128 bytes, LDIR costs `21 * 128 - 5 = 2,683` nominal T-states. Eight groups of
16 LDI plus eight JP PE instructions cost `16 * 128 + 10 * 8 = 2,128`. That is
555 T-states saved in the copy loop, before the alignment dispatch and exit jump.
This is not a 21% speedup of CP/M: only one half of a staged move changes, and
the call, mapping, staging and interrupt costs remain.

The patch tests `C & 15`, retains LDIR for other counts, and keeps each LDI
interruptible. The caller excludes zero-sized chunks before this helper.
Lengths of 256 have C=0 and correctly use the burst path. No new assumptions
about operand alignment are needed. Both implementations copy forwards.

The first prototype exposed a separate layout hazard. Adding 44 common bytes
put two relative branches to `exit$move` beyond their signed 8-bit reach. The
build completed and the file benchmark passed, but the public same-bank MOVE
test hung. The linked same-bank exit at F46D contained `18 85`, jumping backwards
instead of forwards to the intended exit; the nearby zero-count branch also
overflowed. The retained patch changes the three nearby exit branches to
absolute jumps, adding another three bytes. Re-run the regression on any later
layout; the current build's Z80 macro checks did not reject this experiment.

This path matters even with the MMU optimization: the earlier
[PIP trace](mw09.md#inter-bank-xmove-through-mmu-page-one) observed 64 inter-bank
128-byte calls with interrupts enabled, all using staged MOVE. Do not remove
the DI eligibility check to force those calls through page one: the interrupt
handler depends on the ordinary mapping.

## 2. OUTI for burst writes

In `wr$1571$data`, the byte loop currently executes:

```asm
        lxi     b,0dc0ch
        mov     a,m
        outp    a
        inx     h
```

The proposed replacement is:

```asm
        lxi     b,0dd0ch
        outi
```

OUTI decrements B **before** placing BC on the output address bus. Starting
at DD0C therefore writes CIA1 SDR at DC0C and leaves BC=DC0C, as required by the
following `INR C` to select DC0D. Starting at DC0C would write DB0C instead.
The C128 decodes the high address byte, so this distinction is essential.

MOV A,M + OUT (C),A + INC HL costs 7+12+6=25 nominal T-states, versus 16 for
OUTI. The byte sequence is one byte shorter. The following interrupt-control
register read overwrites A, and the polling AND overwrites the relevant flags;
neither the old A value nor OUTI's flags are used by the loop. DE remains the
transfer count; B is reloaded on the next iteration.

Keep the clock debounce, clock transition test and serial completion polling.
Saving CPU work can simply result in more time waiting for the same drive byte.
Successful emulator file transfers do not establish timing margin on a real
1571, 1581 or Ultimate.

## Other candidates and their constraints

### Fixed sector copies

`?dkmov` always sets BC=256, selects the DMA bank, performs LDIR and returns to
bank 0. A 16-LDI burst loop costs 4,256 nominal T-states rather than 5,371.
Unlike staged MOVE, it does not need a variable-count fallback at this entry.
Sharing a common-memory loop with `stage$copy` could avoid duplicating 32 bytes
of LDI instructions, but exported labels, map sizes and the return-to-bank-0
contract must remain explicit. This was not included in the measured patches.

### CCP reload

`ccp$chunk` copies exactly 16 bytes while the common area is temporarily reduced
to 4 KiB, then restores 8 KiB and enables interrupts. Sixteen LDI instructions
would reduce the duration of this existing critical section, without enlarging
it. Code grows by 30 bytes. Preserve the chunk boundaries, MMU restoration and
EI placement. This is worth considering after runtime copies, but will not
accelerate a program already running in its TPA.

### Console dispatch

Every output byte currently installs `parm$base`, loads `emulation$adr`, jumps
through it, then fetches the continuation word indirectly in ADM31. A specialized
entry could use a direct word load for the known 80-column parameter block.
Any shortcut must still honor a pending ESC handler, the 7-bit mask,
`fun$offset`, parameter-block state, and an alternative terminal installed via
`emulation$adr`. A guarded shortcut has its own cost. The already-shipped
printable-character bypass of the control table must not be counted again.
Use the console benchmark and full escape/cursor/attribute tests; use Z64K if
the proposal proceeds into VDC or ROM code.

### Keyboard interrupt scan

The STC at `scan$CIA` is followed by MVI, LXI, OUT and CPI FF before any rotate
uses carry. CPI determines carry on both paths, making STC redundant. Removing
it also moves the self-modified immediate byte: both `scan$CIA+1+1` stores must
change. Preserve the scan-state displacement and the code signature expected
by CONF. Saving four T-states per scan step is small, and a faster ISR can alter
software-serial phase. Do not prioritize this without keyboard and serial tests.

## Substitutions to avoid

* OTIR/INIR do not repeatedly access one full 16-bit C128 device address: B is
  both the counter and high port byte. A single carefully prepared OUTI is a
  different case. VDC accesses additionally require READY polling.
* EXX and EX AF,AF' do not provide free ISR storage. Transients can use the
  alternate register set; preserving it can erase the apparent saving.
* JP versus JR depends on branch frequency: JP cc is 10 T-states, while JR cc
  is 12 when taken and 7 otherwise. DEC B/JR NZ to DJNZ changes flags. Preserve
  flag-dependent callers and relative reach before replacing a loop.
* BIT is not inherently faster than AND. Including a pointer load can make a
  memory BIT slower than LDA/ANI, and carry behavior differs.
* IX/IY addressing is often more expensive than HL addressing. Do not replace
  direct HL access merely to make the code look more like Z80 assembly.
* Replacing 8502 RAM-disk code wholesale is not supported by the existing
  [sector measurements](performance.md#ram-disk-sector-transfers). Native Z80
  GeoRAM and internal-bank copies were slower in those tests. Keep REU DMA on
  the 8502 at 1 MHz.
* Keep the physical-machine fix which clears D030 immediately before returning
  to the Z80. Do not infer CPU-port defaults from power-on RAM. These are
  correctness requirements, not overhead available for removal.

## Measured workload results

VICE x128 3.8 SVN r44935, default PAL C128, 80-column VDC, true-drive 1571
(DOS 310654-05), normal 58K TPA, twenty data buffers. The expanded profile uses
four internal RAM banks. The file benchmark runs without REU; the separate
MOVE regression has a disposable 512 KiB REU. Timings are emulated system
cycles, not host wall time or nominal Z80 T-states. Each table entry is one
run; small differences are not evidence of a throughput improvement.

`make benchmark` stages a 20 KiB file and 64 directory filler entries. It measures
1,024 printable characters, a first sequential read, reopening and reading the
same file, 64 open/close lookups, and eight directory enumerations. The second
read fits the BIOS cache. The first is a fresh workload after startup, not a
guarantee that every sector is absent from the emulated drive's track cache.

| Profile / patch | Console | First read | Repeated read | 64 lookups | Eight scans |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standard baseline | 2,011,342 | 10,122,545 | 1,687,533 | 25,084,442 | 17,367,713 |
| Standard OUTI | 2,011,171 | 10,122,719 | 1,687,552 | 25,084,071 | 17,368,100 |
| Standard bank-1 LDI, corrected exits | 2,011,160 | 10,122,269 | 1,675,445 | 25,097,076 | 17,367,803 |
| Expanded baseline | 2,012,073 | 10,122,279 | 1,687,372 | 25,083,993 | 17,368,811 |
| Expanded OUTI | 2,012,086 | 10,122,260 | 1,687,383 | 25,083,934 | 17,368,892 |
| Expanded bank-1 LDI, corrected exits | 2,012,078 | 10,121,834 | 1,675,222 | 25,096,705 | 17,368,857 |

The corrected LDI patch reduces repeated-read cycles by 0.72% in each profile.
First reads change by less than 0.01%; lookups get about 0.05% slower. OUTI does
not improve this read-dominated workload. Console differences are below 0.01%.

The corrected LDI prototype also passes `make test`: console operations,
file readback, both physical banks of N:, distinct data on M:, and the expanded
machine without REU. The MOVE guest checks all source/destination bank pairs,
unaligned transfers, returned pointers, adjacent bytes, DI/EI state, a zero
count, a 17-byte tail and nonstandard MMU mappings. The first attempt to run
that harness on an expanded image ran out of disk space before executing the
guest. The harness now removes HELP.HLP from its disposable copy before
inserting MULTIO.COM; released images and their contents are unchanged.

| MOVE workload | Standard baseline | Standard LDI | Expanded baseline | Expanded LDI |
| --- | ---: | ---: | ---: | ---: |
| 64 unaligned 128-byte transfers, IRQs enabled | 217,230 | 212,124 | 217,276 | 212,223 |
| Unaligned 512-byte write, IRQs disabled | 6,927 | 6,928 | 6,927 | 6,928 |
| Unaligned 512-byte read, IRQs disabled | 6,908 | 6,909 | 6,908 | 6,909 |

The interruptible record series saves about 2.3%. The already optimized DI
window path is essentially unchanged. One-off 512-byte calls vary with
interrupt phase, so the longer series is more useful than ranking individual
short calls. An earlier corrected-prototype run measured 212,193 cycles for
the standard 64-record series, close to the final 212,124.

### Burst-write workload

The format suite boots from a 1571 on unit 8 and attaches a true-drive 1581 on
unit 9. It formats disposable media, writes a 32 KiB patterned file with PIP,
then boots a fresh emulator and reads the file back. Both geometries must
compare byte-for-byte, and DISKINFO must finish with the expected track count.
The command timers include program loading and both drives' I/O.

| Layout / patch | Format | 32 KiB PIP write | Fresh-boot PIP readback |
| --- | ---: | ---: | ---: |
| Commodore baseline | 109,002,259 | 35,912,993 | 51,088,589 |
| Commodore OUTI | 109,002,263 | 35,996,697 | 51,088,547 |
| GP baseline | 101,906,479 | 37,647,577 | 51,284,896 |
| GP OUTI | 101,906,472 | 37,601,475 | 51,284,949 |

Both OUTI round trips pass. The Commodore write takes 0.23% more cycles; the
GP write takes 0.12% fewer. Opposite small changes, with rotational scheduling
and handshake waits in the workload, do not establish an end-to-end speedup.
Keep this proposal below the measured MOVE optimization. A real drive/Ultimate
test and isolated repeated burst-write timing are still required before shipping.

## Timing reference

Instruction timings above are nominal Z80 T-states, excluding C128 memory/I/O
waits, bus ownership and interrupts. They are separate from VICE system-cycle
measurements. The primary reference is Zilog, *Z80 CPU User Manual*,
UM008011-0816: LDI/LDIR, conditional jumps and OUTI, especially the order of B
decrement and port addressing. [Zilog manual](https://bitsavers.trailing-edge.com/components/zilog/z80/UM008004-1204_Z80_Family_CPU_User_Manual_2004.pdf)
([accessible transcription](https://zany80.github.io/documentation/Z80/UserManual.html)).

## Reproducing the experiments

Use a checkout without unrelated edits to the BIOS sources. Apply only one
patch at a time; the measurements below do not combine them. The existing
Makefile targets supply the builds and guest regressions:

```sh
make -j2
make benchmark
make test-multio
make test-formats D81=build/standard.d81

git apply tests/experiments/z80-bios/outi.patch
make -j2
make benchmark
make test-formats D81=build/standard.d81
git apply -R tests/experiments/z80-bios/outi.patch
make -j2

git apply tests/experiments/z80-bios/bank1-ldi.patch
make -j2
make benchmark
make test-multio
python3 -B tests/multio.py build/expanded.d71
make test
git apply -R tests/experiments/z80-bios/bank1-ldi.patch
make -j2
```

If an experiment fails, still reverse its patch and rebuild before using the
normal boot images. Do not mix baseline and prototype runs while rebuilding:
the format suite starts several fresh emulators and reads the current build
at each stage. Use separate checkouts or finish a complete run before changing
the image. Test media are temporary copies; the reference D81 is not formatted.

The map check compares bytes 128–255 of each generated `CPM+.SYS` and the LINK
sizes in `build/<profile>/build.log`. Both prototypes retain the baseline 58K
TPA and GENCPM allocations: resident BIOS EF00/0D00, resident BDOS E900/0600;
banked BIOS C400/1C00 and BDOS 9600/2E00 on standard, C300/1D00 and 9500/2E00
on expanded. The corrected bank-1 patch adds 47 common code bytes (LINK code size C56 to
C85); it fits inside the existing page allocation, without reducing the
twenty floppy data buffers. Other build options still need their own map check.

Before integrating either patch, extend the checks to TPA60, ACIA (especially
the physical D700 machine), GeoRAM and ZCCP configurations, then verify on
hardware. The tested default-profile results justify the next implementation
step; they do not qualify every configuration for a release.

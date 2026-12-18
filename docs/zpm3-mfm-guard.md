# 1571 MFM media changes and write verification

The [directory and open-FCB follow-up](zpm3-mfmdir.md) extends both experimental builds to protect replacements and verify bank-1 writes. This page records the initial implementation.

The optional `make all suffix=-mfm` experiment extends the ZPM3 stream
build. The [earlier exchange tests](zpm3-mfm.md) reproduced stale reads
and writes to the next disk. The [current default](zpm3-mfmdir.md) incorporates the follow-up fixes.
Keep the original disk inserted until CLOSE and FLUSH succeed. After a
change use BDOS 37 to reset the drive (DE=2 for B:) and reopen files.

## What the BIOS checks

* On foreign-format login, read $AB98–$AB9D with M-R. The 1571 DOS
  310654-05 latch setter has bytes 85 1C 8D B4 01 60. Only this match
  enables M-W of zero to $001C, followed by M-R confirmation. A failed
  identification command blocks probes and writes until another login.
  A different signature keeps the ordinary foreign-format path. The
  1581 has a different RAM layout. The signature is a compatibility
  check for the tested firmware, not a complete ROM identity check.
* The 1571 change flag stays set after a disk change in MFM mode.
  The ZPM3 directory hook probes it for the selected unit. Zero keeps
  data buffers and still refreshes the directory. A communication
  failure returns an error without dropping pending writes. A change
  scans the selected drive's data buffers for dirty entries, invalidates
  data and directory through ZPM3 $11BA and $11BF, then clears and
  rechecks the flag. Dirty data or an interrupted CLOSE gives an error.
* A second check before physical writes covers BDOS 48 FLUSH. BIOS
  status 1 propagates the failure to ZPM3. The next OPEN rechecks the
  medium. A refused BIOS WRITE can appear in the counters even with
  zero WD writes.
* On DOS 310654-05 a successful comparison at $8F10 can leave carry
  set from CPY with X=0. After return via $8861, BCC at $8E91 falls
  through to LDX #7. The BIOS handles status nibble 7 only for a
  recognized single-sector bank-0 MFM write. It issues an independent
  read, compares every byte with DMA while draining the whole burst,
  and checks read status and the latch again. This uses no scratch
  sector in GENCPM memory. A mismatch fails the write. The separate
  [VICE CRC fix](vice-1571-mfm.md) preserves the drive ROM status.

Removing a disk can still lose unwritten changes. These checks cover
directory operations and writes. They cannot detect every cached read
through an already open FCB, removal during a transfer or between a probe
and the command, or another program clearing the latch. Changing format,
shared A:/E: drive prompts and physical hardware need separate testing.
The protected work drive here is a 1571 with 310654-05 or its TrackCache
derivative. Do not assume protection on 1571CR.

## Evidence

[All runs, emulated cycles, hashes and build flags](benchmarks/zpm3-mfm-guard.json).
PAL C128, 80 columns, 256 KiB, 58 KiB TPA, 20 data and two directory
buffers. VICE 3.10 157e7449f5 with the local RAMBoard tree and the
[private MFM patch](../tests/vice-1571-mfm.patch). True drive 8 boots GCR
with stock 1571CR firmware. Drive 9 uses 1571 stock or TrackCache.
An earlier prototype with TrackCache on both drives intermittently failed
loading SUBMIT.COM on A:. This remains unresolved. The separate boot
model isolates the work drive. The guest waits roughly 3.36 million cycles
for both simulated door transitions outside the timed phases.

The 12 combinations of three formats, two work ROMs and two U35s each passed
six cases with identical directories and distinct payloads on the two disks.

* **swap** fills all 20 data entries. BIOS reads were 21, 1, 21 for
  first read after login, repeat and reopen after exchange. The guest
  also checks the payload after BDOS 37.
* **open, close, flush** each have a confirmed dirty buffer after BDOS 21.
  All 36 calls returned HL=$01FF in return-error mode. Neither image
  changed. The WD trace had reads and zero $A8 commands. The guest
  recovered the replacement bytes.
* **control, verify** change the first byte with XOR $5A and keep the
  disk inserted. CLOSE returned $0000. Each control issued two WD writes.
  A new emulator verified all 8 KiB and the entire expected image.
  Verify phases are 64 OPEN/CLOSE pairs, eight directory scans and an
  8 KiB multi-record read. For other cases phase two includes any
  dirtying operation and phase three includes the requested operation
  and reopen.
* Four extra **mismatch** cases used IBM stock and Maxi TrackCache with
  both U35s. After the second successful drive comparison at $8F10,
  the monitor changed a byte at drive $03FF at $8DBF during readback.
  The medium was correct and all four calls returned $01FF. Exclude
  these timings because of monitor intervention.

| Stock 1571, original U35 | KiB | First | Repeat | Replacement |
|---|---:|---:|---:|---:|
| IBM-8 DS | 10 | 5,276,714 | 1,415,610 | 5,288,509 |
| KayPro IV | 10 | 4,685,705 | 1,218,735 | 4,696,919 |
| Maxi 1571 | 20 | 9,215,473 | 1,744,795 | 9,310,514 |

With the companion U35, repeat reads on stock 1571 took 1,415,393,
1,218,560 and 1,745,217 cycles respectively. The cache remains useful.
The extra probes and independent verification cost time. For example,
64 OPEN/CLOSE pairs on stock IBM with original U35 took 25,224,961 cycles.
The boot model and WD implementation changed since the earlier study,
so these measurements do not establish an incremental speedup.

Both U35s also passed make test, benchmark and test-formats (Commodore
and GP 32 KiB PIP with fresh readback) on x128 3.8 r44935, native swap
checks on 1541, 1571, 1581 and GP, dirty CLOSE on 1571 and 1581, and
the PCW guest on the pico-1581 setup. Both standard and expanded linked
images passed 110 CXDISK relative branch checks each. The MFM matrix
uses expanded only. ACIA and TPA60 combinations are untested.

## Reproduction

Build the [three emulator binaries](vice-1571-mfm.md) and both disk
profiles first. Set RAMEXP and TEST_ROM to absolute paths. Repeat with
each U35, DRIVE_ROM=stock or track and MFM_FORMAT=ibm, kaypro or maxi.
Use a fresh output directory each time.

```bash
export X128=$PWD/tests/drive_rom.py DRIVE_MODEL=1571
export VICE_DATA=$RAMEXP/1581-RAMBOard-FirstBank/vice/vice/data
export DRIVE_ROM=stock MFM_FORMAT=ibm
export VICE_X128=$PWD/build/mfm/$MFM_FORMAT/x128
if [ "$MFM_FORMAT" = ibm ]; then export VICE_X128=$PWD/build/mfm/x128; fi
k=10
if [ "$MFM_FORMAT" = maxi ]; then k=20; fi
out=$(mktemp -d)
python3 -B tests/zpm3_mfm.py expanded-mfm "$k" swap "$out/swap"
for op in control open close flush; do
    python3 -B tests/zpm3_mfm.py expanded-mfm 8 "$op" "$out/$op"
done
python3 -B tests/zpm3_mfm.py expanded-mfm 8 verify "$out/control/verify"
python3 -B tests/zpm3_mfm.py expanded-mfm 8 mismatch "$out/mismatch"
```

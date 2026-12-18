# 1571 MFM and ZPM3 buffers

**Exchange hazard on IBM-8 DS.** With identical directories, reopening an 8 or 10 KiB file returned every byte from the previous disk. With a pending write, 512 bytes from that disk reached the replacement. Both local ZPM3 builds reproduced this in the private emulator. Finish writes and check CLOSE and FLUSH on the original disk before removing it. After changing a clean disk, reset B: with BDOS 37 (DE=2) before opening files. Never rely on a reset to rescue an outstanding write.

## Scope

[64 MFM runs, GCR controls, ROM and boot hashes](benchmarks/zpm3-mfm.json) at 65e772a. PAL C128, 256 KiB, 80 columns, two true 1571 drives, GCR boot on unit 8 and IBM-8 DS on unit 9. Each comparison keeps the same U35 and drive firmware. Base uses OPT_ZPM3=n. Expanded uses the default stream build. Both use local ZPM3 and the other BIOS optimizations. This measures the increment from OPT_ZPM3.

Stock VICE in this tree cannot attach this format to a 1571. The [private x128 builder](../tests/vice_1571_mfm.sh) links three replacement objects against the already built RAMBoard VICE 3.10 tree. It connects the WD emulation to VIA head movement and side selection, models a spinning motor, and uses the first 320 KiB of a padded D81 as 40 cylinders × 2 heads × 8 sectors × 512 bytes. Reserve this binary for this fixture. The 1571 firmware handles the commands. The BIOS format menu selects IBM-8 DS and remembers that selection. Door signalling, write status and rotational timing need hardware confirmation. Other MFM geometries remain untested.

## Read results

Emulated cycles with original U35 and factory 310654-05. Cold starts after login. Each pass opens, reads sequential 128-byte records and closes. The host overwrites the destination between passes and checks all bytes. Each file starts on cylinder 39, head 0, sector 5, crosses to head 1 and continues on cylinder 38.

| KiB | Cold base | Cold stream | Repeat base | Repeat stream | BIOS reads cold / repeat | Repeat saving across ROM pairs |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | 4,215,458 | 4,214,116 | 1,410,004 | 1,367,177 | 17 / 1 | 3.03–3.09% |
| 10 | 5,080,832 | 5,079,243 | 1,476,433 | 1,415,682 | 21 / 1 | 4.08–4.12% |
| 12 | 5,989,196 | 5,987,904 | 6,701,074 | 6,700,738 | 25 / 25 | within ±0.01% |

The existing pool has twenty entries sized for up to 1 KiB each. Each holds one 512-byte MFM sector here. A 20-sector file fits, while a sequential 24-sector reread evicts the remaining hits before reaching them. One directory read remains on each OPEN. The extra trip back to the directory can make a repeat slower than a read just after login. Neither build reduces the I/O count relative to the other. The much larger cold-to-repeat difference already exists in base.

Each fresh verification boot also timed 64 OPEN/CLOSE pairs, eight wildcard searches to exhaustion and one 64-record MULTIO read including OPEN/CLOSE. Stream took 12,614,329 / 1,581,488 / 4,191,819 cycles against 12,614,037 / 1,582,632 / 4,191,467. Both issued 64 / 8 / 17 BIOS reads. The WD trace shows 16 individual data reads. TrackCache changed cold and repeated file times by less than 0.05% at fixed U35 and build. No reason emerged to increase directory space or enable native 1581 grouping here.

## Exchange diagnostics

In CXDISK, media$entry routes this foreign format to media$dir. write$154X jumps to mfm$wr before the native media probe. Reloading directory entries leaves cached data available. Drive RAM $1C was 1 before and after the exchange in this fixture. The separate 12 KiB native GCR regression on ordinary x128 showed 0 then 1 and correct data with both U35s.

* Clean exchange returned old bytes in all 16 small-file cases. All eight 12 KiB exchanges returned fresh data because they reread every sector. BDOS 37 followed by OPEN returned the right bytes in all 24 cases.
* The dirty guest rewrites one 128-byte record from the first file. A B: buffer must be pending before exchange. The guest calls OPEN, CLOSE or FLUSH, then opens, reads and closes again. OPEN returned 0000, CLOSE returned 01FF. In both sequences the final CLOSE returned 01FF and the replacement's first data sector matched the original at byte offset 321536. All other bytes were intact. A fresh emulator read the mixed 8 KiB file after each CLOSE sequence. FLUSH returned 02FF and left the replacement unchanged in this sequence.
* CLOSE also returned 01FF without exchange. A drive error alone cannot demonstrate change detection. The write status problem remains unresolved. The diagnostic deliberately checks for the observed failure path and mixed bytes. Successful reproduction records data corruption. These runs cannot establish successful normal writes or safe swaps on hardware.

JSON arrays give cold, repeat and post-exchange values. Dirty repeat includes preparation of the pending record. Control keeps the first disk mounted. Verify arrays instead give pairs, searches and MULTIO. Counts refer to BIOS vector calls. Exclude stale reads and failed writes from performance claims.

## Reproduce

From the repository root with the sibling projects built, use fresh output directories. The two builds reuse output names, so save base before rebuilding.

```bash
export RAMEXP=/path/to/15x1-ramexp-github
export VICE_DATA="$RAMEXP/1581-RAMBOard-FirstBank/vice/vice/data"
export X128="$PWD/tests/drive_rom.py" DRIVE_MODEL=1571 VICE_X128="$PWD/build/mfm/x128"
bash tests/vice_1571_mfm.sh
make OPT_ZPM3=n build/expanded.d71
mkdir -p build/mfm/base
cp build/expanded.d71 build/mfm/base.d71
cp build/expanded/CPM+.SYS build/mfm/base/
make OPT_ZPM3=y build/expanded.d71
rom=/path/to/c128-z80-rom-optimized
for TEST_ROM in "$rom"/assets/roms/kernal.318020-05.bin "$rom"/build/public/*05-Z80*.bin; do
  for DRIVE_ROM in stock track; do
    export TEST_ROM DRIVE_ROM
    for p in mfm/base expanded; do
      d="build/mfm/${TEST_ROM##*/}-$DRIVE_ROM-${p##*/}"
      for k in 8 10 12; do
        python3 -B tests/zpm3_mfm.py "$p" "$k" swap "$d/$k"
      done
      for m in close open control flush; do
        python3 -B tests/zpm3_mfm.py "$p" 8 "$m" "$d/$m"
      done
      python3 -B tests/zpm3_mfm.py "$p" 8 verify "$d/close/verify"
    done
  done
done
```

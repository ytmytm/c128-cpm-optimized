# Release checks

Run `make test-release` locally. GitHub Actions only builds the images. The suite uses Linux, Python 3, the [build dependencies](building.md), VICE x128 with C128 and true-drive ROMs, and both U35 binaries from [c128-z80-rom-optimized](https://github.com/ytmytm/c128-z80-rom-optimized). Set `ROM_PROJECT` if that checkout is elsewhere. Build the public optimized ROM there first.

```sh
make test-release RELEASE_JOBS=4
make test-release RELEASE_GROUP=map
make test-release RELEASE_GROUP=bbs RELEASE_JOBS=1
```

The runner uses the stock `assets/roms/kernal.318020-05.bin` and the companion `build/public/C128-U35-318020-05-Z80-optimized-16K.bin`. It checks that their SHA-256 hashes differ. Keep Python assertions enabled. Use a single invocation per output directory. Lower the worker count on busy hosts, especially for serial tests.

Open `build/release-tests/all/results.md` or the corresponding group directory. The JSON report records the commands, emulator version, Git revision, ROM and image hashes, exit codes, log hashes and host time per case. Check `complete` and the exit codes. A complete report can contain failures. Host times include startup and host scheduling and should never be used for [CP/M speed comparisons](bios-optimization-integration.md).

## Coverage

Each count includes both ROMs. One case can start VICE several times.

| RELEASE_GROUP | Cases | Checks |
|---|---:|---|
| `boot` | 576 | All 72 image variants × IEC 8–11 × two ROMs. D64 uses 1541, D71 uses 1571 and D81 uses 1581. Each executes a transient from PROFILE.SUB. ZCCP checks Z3ENV and the installed terminal record. D64 also copies DISKINFO with PIP and compares the bytes. |
| `map` | 8 | Four connected 1571 drives. Boot `128k-reu.d71` from each unit. Copy distinct files B → C → D → B and inspect each physical image. |
| `geometry` | 28 | REU 128 KiB through 16 MiB, GeoRAM 512 KiB through 4 MiB, REU DMA crossing 512 KiB boundaries and the original PIP full-volume regression on N:. |
| `ram` | 6 | Fill the data area, exhaust directory slots separately, delete, reuse space and check deterministic random file operations on REU, GeoRAM and N:. |
| `absent` | 2 | Characterize the unsupported 128 KiB machine with a `256k` image. Stop at the first N: read and verify the linked instruction bytes. |
| `apps` | 8 | 128 KiB and 256 KiB D81 images, ordinary CCP and ZCCP. Edit, compile, run and save Turbo Pascal source. Calculate in MBASIC. Edit and save in WordStar and VDE. Inspect saved files outside CP/M. |
| `menus` | 32 | Both shells on 128 KiB D81 images. Check TINST, TLIST, TRANS128, RDCBM, SUPERZAP, UNARC, UNARJ and UNZOO for a specific menu, directory or usage message. |
| `tools` | 6 | GREP, SORT, WC, CRCK, PMA and uuencoding round trips, stored ZIP extraction under both CCPs and DIFF under ZCCP. |
| `preload` | 4 | RAMN128 on `256k-reu-d700` with both CCPs, including RAM-resident PIP, SETDEF, ZCCP SETPTH10 and fallback search paths. |
| `bbs` and `zbbs` | 12 | QTERM on 128 KiB classic CCP and 256 KiB ZCCP D81 at DE00, D700 and DF00. Set 19200 8N1, check the ACIA control register, dial, log in, receive XMODEM data, exit and verify the complete file. |
| `irq` | 6 | SwiftLink receive hook, register preservation and ring-buffer banking at all three addresses. |
| **Total** | **688** | **344 paired scenarios** |

## What a pass means

- The runner compares every packaged image in `build/release/` with its corresponding working image. Boot probes use disposable copies with a temporary PROFILE.SUB and DONE.COM. D81 is checked against a fresh pack before staging. The desktop and serial tests start byte-identical copies with the shipped startup script, then type through the BIOS keyboard queue. The toolkit tests stage synthetic files on a temporary disk. No release image is written in place.
- The unit-8 data disk retains its CBM signature for CP/M format detection. A single RTS replaces its boot entry on the scratch copy so BASIC can execute BOOT U9, U10 or U11.
- **Use a `128k` image on a 128 KiB C128.** A `256k` image assumes physical banks 2 and 3. The negative probe detects that assumption before the first access. Passing this probe confirms the limitation. An REU cannot substitute for internal banks.
- The [BDOS guest](../tests/RAMFILES.ASM) writes and reads every available 128-byte record on 512 KiB REU and GeoRAM cartridges and on internal N:. It requires write status 02 at the data limit, then fills the directory with empty files and requires a failed create. It reuses a released slot for a nonempty file. A seeded workload performs 160 random operations per boot and checks the contents and EOF of surviving files. Cartridge tests use three cold boots of the same backing file. N: uses one boot. Other sizes have separate geometry and persistence checks.
- The [offline peer](../tests/bbs.py) handles a single synthetic Hayes call and GUEST login over a local VICE pipe. It sends two 128-byte XMODEM packets with CRC or checksum, retries on NAK and requires an ACK for EOT. The test compares the received file with bytes 00 through FF. It contacts no telephone service or public BBS. It does not test uploads, sustained throughput or a physical modem.
- Menu checks cover startup only. They leave disk editing, real cross-format transfers, printer output and legacy compression variants for separate testing. The [optimization suite](bios-optimization-integration.md) covers additional BIOS internals, alternative build flags and RAM preload combinations.

## Published v20261203 images

The QTERM update in `f8584be` passed all 12 offline BBS cases at 19200 8N1 with both ROMs, both shells and all three ACIA addresses. These checks cover register settings and file integrity. Sustained throughput on physical hardware remains unmeasured.

The earlier 72-image build with QTERM limited to 9600 baud passed all 688 local checks in VICE x128 3.8 SVN r44935, 344 per U35. This includes 576 boot checks. The local run began before the release commit. The input hashes matched all images built from `1063952` by [GitHub Actions](https://github.com/ytmytm/c128-cpm-optimized/actions/runs/49894887238). The ROM hashes are listed below.

## Historical checks of the initial 36 images

The local campaign on 2026-12-16 completed all 400 cases in groups with VICE x128 3.8 SVN r44935. The final group runs had zero failures, including the two checks for the unsupported bank configuration. The 36 input images matched the original release at `c9b2bcf` byte for byte. This run predates the 72-image family and dated startup banner. Of 12 XMODEM sessions, one required a block retransmission. All files matched. The PIP regression reached bank 3 page FF on both ROMs and recovered seven complete files without a reset.

| U35 | SHA-256 |
|---|---|
| Original | `64ed21ad31da2840aa90eab70c6ed4731f63268a1b3c5cf85273e28d6cfa6d4d` |
| Optimized | `bf0816574b09cd28b4131b6121e1042dc9695b33f7a5e7e8d1dd5413fd9e11a1` |

# Application inventory and compatibility tests

## Current system-disk contents

ACIA-enabled builds already ship the corrected QTERM and INITACIA on D71 and D81. Select the hardware address at build time, for example `make ACIA=y ACIA_ADDR=d700`. QTERM contains the bank-safe interrupt hook described in the [improvements register](improvements.md). Builds with `ACIA=n` omit these serial programs.

QTERM.COM is 16,256 bytes in CP/M records and occupies 16 KiB of allocation space. The following counts were verified on the D700 builds:

| Profile | D71 free | D71 directory entries used | D81 free | D81 directory entries used |
| --- | ---: | ---: | ---: | ---: |
| standard | 16 KiB | 36 / 128 | 470 KiB | 40 / 128 |
| expanded | 14 KiB | 36 / 128 | 468 KiB | 40 / 128 |

D81 currently carries the same 34 files as D71; different extent sizes account for its extra directory entries. `make test-media-contents ACIA=y ACIA_ADDR=d700` verifies every shared file byte for byte, checks QTERM's patched interrupt destination and reports remaining space. This checks packaging; the separate QTERM IRQ and serial loopback tests check execution. Free bytes alone do not guarantee room for more files: all user areas share the 128-entry directory.

A richer D81 toolkit is tracked in [TODO](../TODO.md). There is enough space for substantial additions. Tools from reference releases must not overwrite our patched serial programs or disk utilities.

## Local archival applications

These disks remain local, read-only sources under `attic/c128cpm/`. Versions below come from embedded program banners; entries marked unknown still need identification. Inventory is not a compatibility result.

| Disk | Application | Companion files and next test | Status |
| --- | --- | --- | --- |
| `turbo.d64` | Borland Turbo Pascal 3.00A | TURBO.COM, compiler/message overlays, TINST and Pascal samples; compile/run synthetic source and check file I/O | Inventoried |
| `dbase.d64` | dBASE, version not yet established | DBASE.COM, DBASEMSG.COM and overlays; create fresh synthetic DBF/index data | Inventoried |
| `ws.d64` | MicroPro WordStar 3.00 | WS.COM, WSMSGS.OVR, WSOVLY1.OVR and MAILMRGE.OVR; verify terminal setup and edit/save/reopen | Inventoried |
| `te.d64` | TE_C128, version not yet established | TE_C128.COM; included README describes the source repository rather than the editor | Inventoried |

Main executable SHA-256 values, calculated from CP/M file records:

```text
TURBO.COM   5a85eff39073af091f3b9391f5f644f33648591040c6523192dc0c6249c32dca
DBASE.COM   57df399930dd01a9b5e3207c15c9c155cf714ccdfaf10e49c59a11317d04b381
WS.COM      14b27188e5b7394fc46870736ec817dc2b7b9f0d4ebaf4ed658d517bf6dcc436
```

Some archives also contain personal data. Tests should copy the executables and required overlays into temporary working disks and generate their own documents/databases. No commercial application or private data is added to published system images by this work.

## XmikeX reference archive

The owner supplied `attic/zpm3.16mREU.zip` from [XmikeX's ZPM3 BootDisk V6.2b release](https://csdb.dk/release/?id=171699). The archive contains `zpm3.16mREU.d81`, a README, REU-size patch instructions and a screenshot. The name describes a system configured for a 16 MiB REU; the supplied disk image itself is an ordinary 819,200-byte D81, rather than a raw REU memory dump.

Its utility areas include MBASIC, VDE, SSED, QTERM/QTERMSL, SUPERZAP, TEDMON, ZDT12+, ZFILER, DIFF, SORT, GREP/ZGREP, WC, archive programs and disk utilities. Turbo Pascal, dBASE and WordStar are absent. The original directory is full. Preserve this reference and make changes only to temporary test copies.

The original D81 has SHA-256:

```text
e2655a19c3acbbed7855edaf9d439b8c1686c231d10a45e8608c40564bf50235
```

Its MBASIC is Microsoft BASIC-80 5.21, identified by its running banner. The extracted 24,320-byte MBASIC.COM has SHA-256:

```text
4deccfc2cfd2af553cd15ff6ef21d11b97a23b50999d35d4d9cbb4db270fe91f
```

Allocation blocks address the logical filesystem. Remove the reserved 5 KiB boot track before converting block numbers into offsets; MBASIC crosses that track and a raw-offset extraction silently corrupts the program.

## First application regression

`make test-app-basic` extracts the pinned MBASIC from the original D81 or ZIP and runs it against our selected BIOS in VICE with the original ROM. It uses a temporary D71, removes HELP.HLP to make room and generates a BASIC program which computes 100 squares, writes them to RESULT.TXT, closes and rereads the file, checks every value and returns to CP/M. The host independently verifies all 100 saved values and completion through the command processor. Source images remain unchanged.

```sh
make test-app-basic D81=attic/zpm3.16mREU.zip
make test-app-basic D81=attic/zpm3.16mREU.zip BANK23=y
make test-app-basic D81=attic/zpm3.16mREU.zip TPA60=y
make test-app-basic D81=attic/zpm3.16mREU.zip BANK23=y TPA60=y
```

All four combinations passed with the original D81 payload. The ZIP input path was also checked against the owner's archive. This is a functional arithmetic/file-I/O regression; it does not yet test the other applications, alternative RAM-disk destinations or application performance. Those workloads remain in [TODO](../TODO.md).

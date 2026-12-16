# Application inventory and testing

Application evaluation uses execution time as its primary criterion. Correctness checks guard each measurement. [Timed workloads, systems and results](application-performance.md) compare stock Commodore CP/M 3.0, an independent ZPM distribution and our BIOS with identical application files and hardware.

```sh
make benchmark-apps ROM_PAIR=y
```

This runs BASIC-80 file I/O, Turbo Pascal compilation/execution, WordStar editing/saving and TYPE. It records cold and repeated command times in emulated cycles and PAL-time equivalents. The default ROM pair covers every selected workload and OS; ROM_PAIR=n retains only the original. The [integration results](bios-optimization-integration.md) compare selected flags on/off and preserve the independent ROM factor. The remaining matrix and future applications are in [TODO](../TODO.md).

## Shipped D81 toolkit

D81 adds Turbo Pascal 3.00A with its compiler, installer and companion files, WordStar 3.00 with overlays, Microsoft BASIC-80 5.21, seventeen curated XmikeX utility files and README.TXT. The guide describes the tools and basic commands. Turbo Pascal and WordStar have checked ADM-31 terminal installations; the original archived executables remain unchanged as build inputs. [File list, sources and installation deltas](../assets/d81/ORIGINS.md)

ACIA-enabled D64, D71 and D81 builds also ship corrected QTERM and INITACIA for the selected address. For example, use `make image ACIA=y ACIA_ADDR=d700`. QTERM contains the bank-safe interrupt hook described in the [improvements register](improvements.md). Builds with `ACIA=n` omit these serial programs.

QTERM.COM contains 16,256 bytes in CP/M records and occupies 16 KiB. The following D700 images include the toolkit and RAM preload scripts. Directory counts include all user areas.

| Profile | D71 free | D71 directory entries used | D81 free | D81 directory entries used |
| --- | ---: | ---: | ---: | ---: |
| `128k-reu-d700` | 16 KiB | 36 / 128 | 52 KiB | 84 / 128 |
| `256k-reu-d700` | 14 KiB | 36 / 128 | 50 KiB | 84 / 128 |
| `128k-reu-d700-zccp` | 22 KiB | 38 / 128 | 50 KiB | 88 / 128 |
| `256k-reu-d700-zccp` | 20 KiB | 38 / 128 | 48 KiB | 88 / 128 |
| `128k-georam-d700` | 14 KiB | 37 / 128 | 50 KiB | 85 / 128 |
| `256k-georam-d700` | 12 KiB | 37 / 128 | 48 KiB | 85 / 128 |
| `128k-georam-d700-zccp` | 20 KiB | 39 / 128 | 48 KiB | 89 / 128 |
| `256k-georam-d700-zccp` | 18 KiB | 39 / 128 | 46 KiB | 89 / 128 |

`make test-media-contents ACIA=y ACIA_ADDR=d700` verifies every shared D71 file byte for byte, QTERM's patched interrupt destination and every D81 addition against its checked input and installation delta. The [release suite](release-testing.md) checks boot from IEC units 8–11 with both ROMs.

`make test-toolkit` checks filtering/sorting, word counts, checksum-file creation, stored ZIP extraction and PMA/uu round trips with synthetic data. It passed standard and expanded hardware with both default CCP and ZCCP. The [curation register](../assets/d81/ORIGINS.md#curated-xmikex-utilities) distinguishes tested paths from remaining interactive/format coverage.

With `ZCCP=y`, D81 additionally includes DIFF 3.0. It uses the existing ZCPR 3.3-compatible command environment and occupies 4 KiB plus one directory entry. `make test-diff ZCCP=y` verifies identical-file reporting and the exact offsets and byte values of differences. The ordinary-CCP images omit DIFF.

## Archival applications

Source disks under `attic/c128cpm/` remain read-only. Personal Pascal sources, databases and WordStar documents are excluded from published images and test data.

| Disk | Application | Current use |
| --- | --- | --- |
| `turbo.d64` | Borland Turbo Pascal 3.00A | D81 compiler/toolkit; timed compile/run with synthetic file I/O |
| `ws.d64` | MicroPro WordStar 3.00 | D81 editor/overlays; timed edit/save of a synthetic document |
| `dbase.d64` | dBASE, version not yet established | Inventoried; synthetic database/index performance workload pending |
| `te.d64` | TE_C128, version not yet established | Inventoried; identification and workload pending |

Main executable SHA-256 values before terminal installation:

```text
TURBO.COM   5a85eff39073af091f3b9391f5f644f33648591040c6523192dc0c6249c32dca
DBASE.COM   57df399930dd01a9b5e3207c15c9c155cf714ccdfaf10e49c59a11317d04b381
WS.COM      14b27188e5b7394fc46870736ec817dc2b7b9f0d4ebaf4ed658d517bf6dcc436
```

## XmikeX reference archive

The owner supplied `attic/zpm3.16mREU.zip` from [XmikeX's ZPM3 BootDisk V6.2b](https://csdb.dk/release/?id=171699). It contains a D81, README, REU-size patch instructions and screenshot. Its name describes a system configured for a 16 MiB REU; the image itself is an ordinary 819,200-byte D81.

Its utility areas contain MBASIC, VDE, SSED, QTERM/QTERMSL, SUPERZAP, TEDMON, ZDT12+, ZFILER, DIFF, SORT, GREP/ZGREP, WC, archive programs and disk utilities. Turbo Pascal, dBASE and WordStar are absent. The original directory is full. The curated toolkit now imports MBASIC plus VDE, SUPERZAP, text/checksum tools, archive utilities, uuencoding and the RDCBM/TRANS128 transfer programs. It does not replace our corrected QTERM or disk utilities. The original disk remains the source for omitted programs; no second project distribution is needed.

Original D81 SHA-256:

```text
e2655a19c3acbbed7855edaf9d439b8c1686c231d10a45e8608c40564bf50235
```

MBASIC is Microsoft BASIC-80 5.21, identified by its running banner. The extracted 24,320-byte MBASIC.COM has SHA-256:

```text
4deccfc2cfd2af553cd15ff6ef21d11b97a23b50999d35d4d9cbb4db270fe91f
```

Remove the reserved 5 KiB boot track before converting D81 allocation blocks into offsets. MBASIC crosses that track and a raw-offset extraction silently corrupts it.

## Supporting functional regression

`make test-app-basic D81=attic/zpm3.16mREU.zip` remains a correctness check, separate from the performance comparison. It runs the pinned BASIC on a temporary D71, writes/rereads 100 squares, verifies the saved bytes on the host and checks return to CP/M. Both hardware profiles passed with 58 and 60 KiB TPA and the original ROM. Add `BANK23=y` and/or `TPA60=y` to reproduce those configurations. The command accepts the original D81 as well as its ZIP.

# ZPM3 patches for the C128

The build applies local changes to Simeon Cran’s ZPM3 in a temporary CP/M drive. The original [resident](../bios/RESBDOS3.SPR) and [banked](../bios/BNKBDOS3.SPR) binaries remain in `bios/`. The default `OPT_ZPM3=y` selects `mfmdir`. See [shipped changes](../docs/improvements.md#changes-shipped-in-v20261218) and [measured savings](../docs/performance.md#what-changed-in-zpm3).

## Before GENCPM

[patch_spr in patches.py](patches.py) checks the SHA-256 of both input files. MAC assembles [ZPATCH.ASM](ZPATCH.ASM) using [Z80.LIB](../bios/Z80.LIB). The assembly uses MAC’s 8080 mnemonics and Z80 macros. Each fragment has its own `ORG` and an end check. The leading zero anchors the binary at offset zero for objcopy. The installer copies only the selected ranges.

SPR offsets below include the 256-byte header. All offsets are hexadecimal.

| File | Offset | Original instructions or bytes | Replacement |
| --- | --- | --- | --- |
| RESBDOS3.SPR | `01E9` | `06 05 BE 28 29 23 10 FA` | Check five control characters with CPIR. A match still reaches resident offset `0117`. |
| RESBDOS3.SPR | `045A` | `EB E1 23 E3 2B 7D B4 E3 E5 EB 20 E2` | Keep HL on the hash slot and update both counters. Retry at resident offset `0348`. |
| BNKBDOS3.SPR | `2BD1` | `MOV D,M / INX H / MOV E,M` | Read the low byte into E first and the high byte into D. |
| BNKBDOS3.SPR | `1A7C` | `CALL 19A3 / JC 1042` | **Experiment `read` only.** Test the physical sector mask. Clear bit 6 at `3230` to remove the obsolete JC relocation. |
| BNKBDOS3.SPR | `1ACF` | `CPI 2` | **Experiment `both` only.** Use `CPI 129` to force buffered MULTIO in both directions. |

## After GENCPM

GENCPM writes `CPM+.SYS` in descending 128-byte records. `patch_system` reverses the records, reads the relocated BNKBDOS3 base and checks the linked instruction signatures before writing. These offsets are relative to the **banked BDOS base**. The build restores the original record order before disk installation.

| Offset | Operation |
| --- | --- |
| `116C` | Replace the nine-byte sorted function lookup with the `search` loop in [ZPATCH.ASM](ZPATCH.ASM). |
| `1E9C` | Redirect the conditional call to the media check in [CXDISK.ASM](../bios/CXDISK.ASM). Resolve the BIOS vectors back into this build’s BDOS, including the read-only handler at `113E`. |
| `2A20` | Assemble [ZWALK.ASM](ZWALK.ASM) with the actual base in `SYMBOLS.LIB`. The buffer search occupies 105 bytes of a 111-byte slot. Zero-fill the remainder and keep the original relinking code. |

## Inspect and verify

Run from the repository root with Python assertions enabled. Keep the two builds separate in time because they share output names.

```sh
make build/standard.d71 OPT_ZPM3=n
cp build/standard/CPM+.SYS build/without-zpm3-patches.sys
make build/standard.d71 OPT_ZPM3=y
cat build/standard/optimizations.json
ls build/standard/listings/ZPATCH.* build/standard/listings/ZWALK.*
```

For the source reorganization, all 72 default images and `SHA256SUMS` matched the [published v20261218 files](https://github.com/ytmytm/c128-cpm-optimized/releases/tag/v20261218) byte for byte. The standard-profile `CPM+.SYS` also matched the previous builder at `0b35231` with the switch off and with each of the 19 explicit experiment modes. Separate negative tests rejected altered SPR inputs, a truncated patch and an undefined ZWALK operand.

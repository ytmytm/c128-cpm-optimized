# ZPM3 read faults on native 1581

The default build on the optimization branch now selects the [stream variant](zpm3-io.md) with `OPT_ZPM3=y`. It includes the earlier linked media guards, hash, console and lookup changes. It retains the full CLOSE check. Explicit research suffixes still select their historical variants. Build with `OPT_ZPM3=n` for the old unsuffixed baseline and monitor-only polling experiments. This also restores the earlier 1571 stale-data limitation.

## Test design

[BADCRC.ASM](../tests/BADCRC.ASM) opens B:MEDIA.BIN with BDOS 45 return-error mode and requests 96 records in one sequential read. Its 12 KiB begin 4 KiB into a native D81. With grouped transfers the command sizes are 1, 5, 5 and 1 KiB. [The host test](../tests/zpm3_crc.py) poisons the entire DMA area before each attempt. It checks the exact good prefix and untouched tail, $01FF in HL, cancellation of the grouped transfer at @CNT ($FD1C), the next result $0000 and all 12,288 retry bytes.

| Case | Fault | Bytes delivered before error | Retry |
|---|---|---:|---|
| 6 | Bad data CRC on sector 5 of the second head visited | 1024 | Fresh disk, BDOS 37, reopen |
| 16 | Bad data CRC on sector 5 of the third head visited | 6144 | Fresh disk, BDOS 37, reopen |
| s6 | Error status on sector 5 of the first full group | 3072 | Same FCB |
| s7 | Error status on sector 6 of that group | 3584 | Same FCB |
| s11 | Error status on sector 10 of that group | 5632 | Same FCB |

The numeric cases flip one bit of the data CRC as the VICE FDD constructs the raw MFM track. Only a sector whose second half starts with the test marker is affected. Controller and ROM handle the error normally. The 1581 reads an entire head into its own buffer and detects the bad CRC before sending that group's first sector.

The other three cases inject status 5 at drive 9 $BB34 immediately after TPREAD and before the ROM formats and sends status via $BF66. This exercises an actual partial transfer over IEC, including a failure halfway through a BIOS sector. The guest rewinds CR, restores DMA and the multisector count and retries without CLOSE, reset or disk exchange. The successful grouped retry must send exactly four commands and receive 24 sectors. It cannot succeed by skipping a stale group. This test assumes 318045-02 and the directory variant with the same burst handler.

The matrix passed all five cases on expanded-keep and expanded-stream, original and companion U35, factory 1581 and RAMBoard directory (40 runs). Both variants returned the same error and identical partial data. Only the grouped path consumes @CNT. The ordinary expanded build reproduced the stream image. A physical drive, retries by arbitrary direct BIOS clients and foreign media are outside this test. Discard partial data after errors.

## Reproduction

Use the configured and already built sibling VICE 3.10 source tree, GCC and its existing objects. The [test makefile](../tests/vice_crc.mk) recompiles a private copy of fdd.c, then links it ahead of the drive archive. Only use that executable for these disposable fixtures. RAMEXP and ROM_PROJECT are absolute paths to 15x1-ramexp-github and the companion U35 project.

```bash
make all build/expanded-keep.d71
src="$RAMEXP/1581-RAMBOard-FirstBank/vice/vice/src"
out="$PWD/build/defect"
mkdir -p "$out"
opts=(-o Makefile -f "$PWD/tests/vice_crc.mk" OUT="$out")
make -C "$src/drive/iec" "${opts[@]}" crc-object
make -C "$src" "${opts[@]}" crc-link
export RAMEXP DRIVE_MODEL=1581 X128="$PWD/tests/drive_rom.py"
export VICE_X128="$out/x128" VICE_DATA="$src/../data"
for TEST_ROM in "$ROM_PROJECT/assets/roms/kernal.318020-05.bin" \
    "$ROM_PROJECT/build/public/C128-U35-318020-05-Z80-optimized-16K.bin"; do
    for DRIVE_ROM in stock directory; do
        export TEST_ROM DRIVE_ROM
        for profile in expanded-keep expanded; do
            for case_id in 6 16 s6 s7 s11; do
                python3 -B tests/zpm3_crc.py "$profile" "$case_id" "$out"
            done
        done
    done
done
```

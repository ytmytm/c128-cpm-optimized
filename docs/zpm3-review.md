# Second ZPM3 review on the C128

**Keep the two lookup changes together for further testing. Leave clean CLOSE experimental.** The most promising way to speed up this application mix is still to avoid physical transfers. Retain the expanded RAM disk and the [2 + 20 KiB buffer allocation](zpm3-directory.md).

The comparison starts at local commit `19b5078`, [the linked -media experiment](zpm3-linked.md). It already includes the BCB head, hash, console and disk exchange changes. All gains below are incremental. No official Commodore system was timed here. The default disk and archived SPR files stay unchanged.

## Where the time goes

[Measurements, build options and hashes](benchmarks/zpm3-review.json). VICE 3.8 r44935, PAL 256 KiB C128, 80 columns, two true 1581 drives, ACIA D700, no REU or GeoRAM. The session runs Turbo Pascal, BASIC-80, WordStar, QTERM and PIP twice. Original U35, 199,825,842 cycles in total. The intervals are inclusive and overlap. For example, BIOS writes include the write check. Do not sum the rows.

| Interval | Calls or windows | Share |
|---|---:|---:|
| Returning resident BDOS calls | 1,625 | 84.37% |
| Banked calls | 766 | 83.59% |
| BIOS READ | 406 | 50.59% |
| BIOS WRITE | 134 | 21.76% |
| Buffer selection | 866 | 0.35% |
| Directory media probes | 102 | 1.16% |
| Pre-write probes | 134 | 1.29% |

The monitor pairs entry and exit timestamps separately in each pass. Function 0 transfers to WBOOT without returning. The buffer window includes the conditional CALL at $28E5 even when skipped. Traced and untraced -media and -lookup sessions had identical cycle totals on each U35. The READ and WRITE windows include driver and drive time. The difference between the resident and banked totals also includes local functions, so it only bounds what a faster dispatch could save.

## Code review

Offsets are relative to the resident (RES) or banked (BNK) module in the [linked system](zpm3-linked.md). The review used disassembly of both modules, 1,536 and 11,776 bytes, including embedded data. Conclusions about live state come from references and observed execution. Untested paths remain possible.

* **Console.** RES $0027–0057 saves IX, IY and SP and dispatches low functions locally. DMA and user selection also have local paths. RES $00D6–0117 already tests five controls with CPIR for character output. The string and console paths at $008D and $0146 depend on state across calls. Going directly to the BIOS for long strings would need to preserve pause, abort, printer echo, tabs and column accounting at BNK $05C5–0740. The editor and history at $0741–0D26 use apparent padding near $2CD8–2DFC. Keep this workspace intact. Changing VDC rendering belongs in the companion ROM.
* **Bank crossing and FCB copies.** RES $0180–025F uses the flag table at $03EA. Functions 20 and 21 (flags $82) copy 36 bytes to common scratch at $0430 and return 33, including CR while leaving random fields alone. Search First and Next ($22) also return 128 bytes at DMA. BNK $1E41–1EA2 temporarily rewrites drive, user and attribute information and restores state around $27B1. An application can change a file control block at the same address between calls. Reusing the last copy by pointer could select the wrong file. The profile leaves little room for a rewrite here.
* **Directory and login.** RES $0327–03EF rejects hash misses. BNK $1476–156D handles wildcard, user and extent matching and $2B44–2C52 handles hash construction and checking. A hash hit still requires verification. A shortcut across Search Next must preserve the ongoing search. Login at $1387 and the surrounding $1301 code rebuild allocation and directory check state. Caching that state across a disk exchange would revive the [stale-data problem](zpm3-drive-rom.md). No change to login, translation or directory capacity.
* **File I/O.** Follow the multi-record wrapper at BNK $0546 into read $194D, direct versus buffered transfer $19A3, write $1A97 and random positioning $1C18. The allocation index at $0F70 combines CR shifted by BSH with masked extent bits. Track mapping around $0ED7 must also respect physical sectors and SECTRAN. A longer contiguous run can amortize calls, provided it stops at allocation discontinuities, extent changes and EOF. Writes also need random zero-fill and dirty-buffer ordering. [Earlier buffer tests](zpm3-buffers.md) argue against forcing all transfers through the cache. First measure repeated overlay loads per file or use M:/N: for active files.
* **Flush and extended calls.** BNK $245F–24AF can commit another file's pending record. Neither a clean FCB nor a successful prior OPEN guarantees a safe write. Keep the BIOS guard. SCB access at $24B2 and direct BIOS calls at $24D5 expose interfaces to programs. No measured bottleneck warrants changing their semantics.

## Three experiments

1. **-ordered** uses the sorted function lists at BNK $2837, $2844 and $284A. The nine-byte loop at $116C returns on equality or the first larger entry. SUB 1 on zero ends the scan with Z clear. The common missing functions 20 and 21 take five comparisons in the first table instead of thirteen. The build checks all three lists. The callers around $1160 and $117C–118C need Z and the function in B. Other flags, A and the miss pointer may differ. Function zero would match the original sentinel and takes a different path in the new loop. It goes directly to WBOOT before this code.
2. **-walk** replaces the multi-buffer search at BNK $2A20–2A8E with [105 bytes of Z80](../tests/ZWALK.ASM). BC holds drive and aligned low record byte. DE loads the remaining tag only after both match. On a miss the last unused slot wins, then the last eligible consumed slot, then the tail. A consumed slot requires the same drive, directory mode, nonzero PSM and BCB+5 equal to PSM. One predecessor suffices because the first free slot suppresses further consumed candidates via $2C64, initialized again at $2A0D. The single-buffer shortcut, relinking, subsector handling and writeback remain intact. This is the more complex patch to maintain.
3. **-clean** adds a conditional BIOS shortcut to **-lookup** (ordered plus walk). CLOSE at BNK $220F reaches the media path before $17A9 can return early on S2 bit 7 (FCB+14 via $10BF, set at $18CB and cleared at $1A90). Skip M-R only with that bit set and no dirty data BCB on this drive. The rest of CLOSE, the next OPEN and write guards still execute. A disk exchange before unmodified CLOSE now returns success where -lookup returns $01FF in return-error mode. The next OPEN sees the new disk. This visible difference and the extra scan weigh against adoption. The extra 28 banked bytes move the D700 base from $9400 to $9300 while preserving 58 KiB TPA.

## Measurements

1571, expanded profile, original U35, BENCH.COM in cycles. The JSON arrays follow these five workload columns. The -media row comes from the previous matched run.

| Variant | Console | First 20 KiB | Repeat 20 KiB | 64 OPEN/CLOSE | 8 scans |
|---|---:|---:|---:|---:|---:|
| media | 1844042 | 8730013 | 1337679 | 3885647 | 17421893 |
| ordered | 1844435 | 8728895 | 1311706 | 3888573 | 17445435 |
| walk | 1844055 | 8729923 | 1304738 | 3881495 | 17458962 |
| lookup | 1844422 | 8728733 | 1279034 | 3883732 | 17285691 |
| clean | 1844448 | 8711199 | 1261641 | 2758635 | 17460787 |

The two changes save 1.94% and 2.46% separately on the repeat, 4.38% together (4.36% with companion U35). First read is effectively unchanged. Clean CLOSE saves 29.00% on 64 pairs relative to -media. Its incremental benefit over -lookup nearly disappears in the full session. Only 13 of 102 directory probes disappear, and all 134 write checks remain.

| 1581 session | First cycles | Repeat cycles | Total seconds at 985248 Hz | Saved within U35 |
|---|---:|---:|---:|---:|
| Original media | 95600411 | 104225431 | 202.82 | — |
| Original lookup | 95403006 | 104009187 | 202.40 | 0.21% |
| Original clean | 95345135 | 104033748 | 202.36 | 0.22% |
| Companion media | 95244140 | 103990197 | 202.22 | — |
| Companion lookup | 94869733 | 103615157 | 201.46 | 0.38% |
| Companion clean | 94912916 | 103480427 | 201.36 | 0.42% |

On original U35 the selection window drops from 693,463 to 586,622 cycles (15.4% locally). Individual -lookup workloads save 0.40% on single-record sequential access, 1.46% on scattered records, 0.95% on multi-record access and 0.35% on overwrite including verification. The 96 KiB sequential check has zero relinks and scatter has 672 per pass. The counters now stop at CACHE.COM's verified DONE so they exclude a subsequent CCP directory relink. Elapsed time still includes return to CCP. These are matched emulator runs. Disk rotation can outweigh small CPU savings, especially below one percent.

## Correctness and firmware follow-up

* Both U35s passed make test and make benchmark for -lookup and -clean, including distinct M: and N: data and both halves of N: with REU off. The isolated -ordered and -walk timings use the expanded 1571 guest. Default, -media and -lookup D71 rebuilds reproduced all nine saved hashes. Checked the 14 relative branches of the new walk in nine linked builds, the ordered loop back to $116C and the 16 Z80 and four 8502 media branches in each -clean layout.
* [Differential test](../tests/zpm3_lookup.py) runs the linked -media and -lookup routines on standard, expanded and expanded D700. Per layout, compare Z and B for 255 functions in three tables and the selected pointer, links and BCB contents for 12,000 generated chains. The same seed exercises lengths 1, 2, 3, 4, 8 and 20, four drives and masks 0, 1, 3 and 7. These 36,000 comparisons cover three placements of the same cases. They do not prove equivalence of unused flags or scratch bytes.
* Of 74 passing swaps, 18 used -lookup on 1571/1581 and 36 used -clean on 1541/1571/1581. Each compares four 12 KiB reads across identical directories, including after reset. The dirty tests verify an actual pending B: buffer before exchange, error $01FF and an unchanged replacement image. In the new “other” case MEDIA.BIN is dirty while OTHER.BIN is closed. This is why a check of S2 alone would be unsafe. Removing a disk can still lose an unsaved change. There is no guarantee for a swap in the middle of a transfer, physical hardware or 1571 MFM.
* The remaining 20 swaps retested the [previously failing 1581 firmware](zpm3-drive-rom.md) at 05a37cc with -media. Both cylinder and combined passed native payload, dirty OPEN/CLOSE/FLUSH and GP payload on both U35s. Four separate read-only JOYCE PCW720 runs via pico-1581 also returned the correct 12,160 bytes. This does not test PCW exchange or writing.

The firmware comparison uses a separate VICE 3.10 build and constant -media. All variants issued 196 then 210 BIOS reads. The count alone cannot distinguish cache refill costs from other drive-side delays. The previous data corruption no longer reproduces, but for this workload the factory drive ROM is faster.

| 1581 ROM | Original U35 seconds | Companion U35 seconds |
|---|---:|---:|
| Factory | 197.58 | 196.62 |
| Cylinder | 239.42 (+21.17%) | 238.36 (+21.23%) |
| Combined | 239.48 (+21.21%) | 238.50 (+21.30%) |

## Reproduce the main comparison

Set ROM_PROJECT as in the [linked tests](zpm3-linked.md). The optional differential test uses Python package z80 1.2.0. In the JSON, paths are pairs of count and inclusive cycles for each pass. Swap keys identify the test directory, drive or firmware, U35 index (0 original, 1 companion) and operation. Values are BIOS read counts.

```sh
for v in media lookup clean; do
    make all suffix=-$v build/expanded-$v-d700.d71 build/expanded-$v-d700.d81
    for rom in "$ROM_PROJECT/assets/roms/kernal.318020-05.bin" \
               "$ROM_PROJECT/build/public/C128-U35-318020-05-Z80-optimized-16K.bin"; do
        export TEST_ROM="$rom" X128="$PWD/tools/vice_with_rom.py"
        make test benchmark suffix=-$v KIB=20
        python3 -B tests/zpm3_swap.py 1571 "$v" build/check --open-swap
        python3 -B tests/zpm3_swap.py 1571 "$v" build/check --dirty other
    done
    unset TEST_ROM X128
    python3 -B tests/app_performance.py --rom-project "$ROM_PROJECT" --systems ours \
        --optimized-rom --image build/expanded-$v-d700.d81 --workloads session \
        --profile-zpm --output build/profile-$v
done
python3 -B tests/zpm3_lookup.py
```

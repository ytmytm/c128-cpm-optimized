# BIOS optimization branch: technical merge review

**Integration update:** the owner subsequently approved default-y production switches for the selected recommendations. Read the [current integration report and paired-ROM measurements](bios-optimization-integration.md). The review below records the earlier decision point at 73fef1a; its research-only build-status statements describe that historical snapshot, not the current defaults.

This review covers `research/z80-bios-optimizations` through **73fef1a**, compared with **master at ef04972**. It separates code that ships, optional build code and measured research patches. The documentation commit containing this review adds no runtime optimization and changes no default.

Read [the code comparisons](bios-optimization-changes.md) for before/after assembly, syntax highlighting, nominal instruction costs, design constraints and measured paths. The layout follows the companion ROM project's [technical changes](https://github.com/ytmytm/c128-z80-rom-optimized/blob/main/docs/changes.md). [Archived measurement excerpts and input hashes](benchmarks/bios-research-review-2026-12-03.json) retain the local evidence outside ignored build output.

## What the reviewed branch enabled

**The promising new performance prototypes are not enabled automatically.** `make`, `make image` and `make family` build the existing fast BIOS plus the shipped correctness fixes. They do not apply CONST, AUXIST, LDI, GCR, native N: or native GeoRAM research patches. Merging this branch alone will not deliver their reported incremental gains.

| Mechanism | Current behavior | Control / implementation |
| --- | --- | --- |
| Existing FastCPM console, same-bank LDIR and DI MMU-window MOVE | Already on master; retained | Fixed production source, not a new switch on this branch |
| QTERM bank-safe IRQ code and ring | Included with ACIA | `ACIA=y`, selected address; fixed correctness change within that build |
| REU 512 KiB DMA boundary guard | Always included with REU | Fixed in `bios/CXRAMDSK.ASM`; no opt-out |
| Recognition of a previously reserved MOVE volume | Always included with REU | Preserves files/geometry even with `REU_MOVE=n` |
| REU-assisted interbank MOVE | Available, **off by default** | `REU_MOVE=y`; `-reumove` image suffix; fresh REU ≥512 KiB and owned 64 KiB tail required |
| Common-state CONST | Research patch only | `const-empty.patch`; no production `CONST=y` switch |
| Single-ACIA AUXIST | Research patch only | `acia-status.patch`; `ACIA=y` alone does not apply it |
| Bank-1 LDI / fixed-sector LDI | Research patches only | `bank1-ldi.patch` / `sector-ldi.patch` |
| Native/hybrid N: | Research patches only | `BANK23=y` still selects the established PHA/PLA driver |
| Native/hybrid GeoRAM | Research patches only | `GEORAM=y` still selects the established staged driver |
| GCR endpoints, ADM-31 literal base, shorter printer dispatch | Research patches only | Separate patch files; no production enable flags |
| GeoRAM twenty-buffer policy | Research patch only | Ordinary GeoRAM builds still deduct one data buffer |
| Keyboard-only IRQ | Research patch only | No production software-UART-disable switch |
| Boot packing, RAM-directory reuse, slow IEC staging | Not shipped | Boot-only work deprioritized; directory/slow staging have specific review problems below |

`ZCCP`, `BANK23`, `GEORAM`, `ACIA` and `TPA60` select system/hardware layouts; they are not a general optimization-selection framework. `REU_MOVE` is the only new performance switch implemented by this branch. `EXPERIMENTS=...` and `PATH_MODE=...` select research tests, not release-image contents. Research runners temporarily modify sources, test, then restore and rebuild them.

At this revision, `make family` built eight fixed variants (standard/expanded × no ACIA/D700 × FastCPM CCP/ZCCP) in D64/D71/D81, with 58K TPA, REU support and REU MOVE off. Its 24 boot tests passed in the preceding implementation change. ZCCP tests verified the installed C128 terminal record and CPU-speed field. See the [current 72-image family](building.md#release-filenames) for today’s configurations.

## Measured candidate decisions

Counts below are **emulated system cycles**, not nominal CPU T-states. Unless specified: PAL VICE x128 3.8 SVN r44935, original ROM, 80-column VDC, true-drive 1571, 58K TPA. Each row is a matched historical baseline/prototype experiment. Baselines differ across workload types; do not subtract or add their totals across rows. Percentage reductions are `(before−after)/before`; throughput factors are `before/after`.

| Candidate / workload | Before | After | Interpretation / current decision |
| --- | ---: | ---: | --- |
| CONST, 4,096 empty public polls | 1,060,116 | 487,444 | 54.0% fewer; strong candidate |
| CONST, 1,024 standard BDOS console characters | 2,011,342 | 1,858,303 | 7.61% fewer; KEYFIG/CONF compatibility exercised |
| Bank-1 LDI, reopened 20 KiB A: read | 1,687,533 | 1,675,445 | 0.72% fewer; small repeatable benefit, common-code budget matters |
| OUTI, 1581 Commodore-format 32 KiB PIP write | 35,912,993 | 35,996,697 | Local 9 T/byte saving does not establish a whole-command gain |
| GeoRAM direct bank-0, 64 BIOS write/read pairs | 935,193 | 539,259 | 42.3% fewer; bank-1 fallback is slightly slower |
| GeoRAM hybrid, sequential 20 KiB first read | 2,146,786 | 1,904,394 | 11.29% fewer; complete path beats all-Z80 |
| GeoRAM hybrid, distinct-page grouped 20 KiB first read | 1,272,051 | 1,101,592 | 13.40% fewer; stronger sector-order guest |
| N: hybrid, sequential 20 KiB first read | 1,916,508 | 1,875,584 | 2.14% fewer; new forward physical format |
| N: hybrid, distinct-page grouped 20 KiB first read | 1,316,937 | 1,098,205 | 16.61% fewer; bank-1 path matters |
| All-Z80 N:, bank-0 BIOS pairs | 533,819 | 1,030,252 | Slower; retain as rejected comparison |
| ACIA-only AUXIST, 4,096 empty public polls | 2,215,956 | 892,948 | 59.70% fewer; does not accelerate QTERM's private receiver |
| REU MOVE, 512 bytes bank 1→0 | 11,873 | 2,928 | 4.06× kernel throughput; optional |
| REU MOVE, whole PIP 20 KiB round trip | 47,453,007 | 47,452,649 | Essentially no command gain; grouped disk DMA already handles payload |
| REU MOVE, two sequential 20 KiB M: reads | 3,466,121 | 3,017,098 | 12.95% fewer; useful for record-at-a-time consumers |
| GCR, 340-request setup sweep | 574,810 | 414,230 | 27.94% fewer setup cycles; no demonstrated file-read benefit |
| ADM-31 default entry, console | 2,011,342 | 2,007,119 | 0.21% fewer; six extra banked code bytes |
| Shorter printer dispatch | Same workload totals | Same | Thirteen fewer code bytes; no printer-throughput claim |
| GeoRAM 19→20 buffers, reopened 20 KiB A: read | 8,276,708 | 1,691,130 | 4.89× at this cache-size threshold; not faster media |
| UART bypass, console | 2,011,342 | 1,968,888 | 2.11% fewer but disables software serial; incomplete configuration |

The principal candidates for a subsequent integration decision are **CONST, guarded AUXIST and hybrid GeoRAM**, with hybrid N: useful to the smaller 256 KiB user group. Bank-1 LDI and ADM-31 offer smaller gains. Shorter printer dispatch meets the owner's code-size criterion. GCR has a real setup saving but currently lacks a meaningful complete-I/O result. REU MOVE stays optional because its 64 KiB ownership cost is substantial at 512 KiB and many command paths barely use it.

This ranking does not change the checked-in defaults. In particular, a useful measurement is not evidence that its patch has already been promoted.

## Combined validation and limits

The combined runner applied **CONST + AUXIST + hybrid N: + hybrid GeoRAM + REU MOVE**, passed a broad functional matrix, then restored production sources. Coverage included both hardware profiles, no-REU operation, all ACIA addresses, actual GeoRAM+D700, KEYFIG current/system tables, interrupt and CPU return checks, MULTIO, N: capacity and eight REU geometries with legacy/reserved ownership. This work discovered the QTERM defect; its fix is now shipped independently.

| Standard workload, original ROM | Baseline | Combined prototypes |
| --- | ---: | ---: |
| 1,024 console characters | 2,011,342 | 1,858,763 |
| Following first floppy read | 10,122,545 | 10,275,111 |
| Console + first read | 12,133,887 | 12,133,874 |
| Reopened read | 1,687,533 | 1,687,570 |

The earlier console completion changes rotational phase. The nearly identical console+first-read sum explains why the isolated cold-read segment looks slower; it does not demonstrate slower media throughput. The repeated read agrees within 37 cycles. Individual gains must not be added together.

The combined ACIA 60K layout generated CODE SIZE 05FB, leaving only five resident bytes below the 0600 limit. It omits the native common N:/GeoRAM engines: N: retains its forward-order 8502 backend; GeoRAM retains direct bank-0 plus staged bank-1. Do not copy these results onto an arbitrary larger combination. The generated TPA and runtime boundary probe both need to pass.

This is historical prototype validation, **not a fresh all-option certification of today's final branch**. The combined run predates the later REU boundary guard and toolkit/packaging changes. Its recorded inputs and patches are archived; the runner's shared revision log is overwritten between runs and is not a per-result source manifest. Results from the corrected distinct-page grouped guest take precedence over earlier identical-page measurements.

Current production checks additionally passed both profiles, 60K TPA, REU geometries and boundary tests, RAM-cache copy/search/persistence and the 24-image boot family. They do not turn unbuilt prototypes into production-tested features. No performance tests were rerun to prepare these documents.

### Findings requiring action before promotion

- **Directory reuse:** the retained REU patch ends with `JNZ dirfirst`, resetting `@trk` to 1 instead of traversing the remaining directory. Its historical success reports do not prove the intended initialization. It is not safe to promote unchanged. The production loop is correct and unchanged by this experiment. [Exact code and limitation](bios-optimization-changes.md#15-directory-initialization-reuse-the-e5-page)
- **Slow IEC staging:** the retained $3000-buffer variant hangs on the D64 write guest. The initial alternate placement saved only 123 cycles in a 100-million-cycle command and conflicted with expanded memory ownership. Reject it.
- **UART bypass:** stop advertising software serial if a production option removes its IRQ handling. The patch alone leaves an incomplete device contract.
- **Small common-code patches:** recheck actual linked branch reach and common allocation for every promoted combination. MAC/RMAC can silently wrap a Z80 relative displacement; the corrected bank-1 patch includes absolute exits for this reason.
- **Physical validation:** do not generalize emulator results to the owner's SRAM/256 KiB C128, ACIA timing or sustained serial throughput. The documented physical startup fix remains mandatory. No new physical-machine performance result is claimed here.

## Official Commodore comparison

The [application performance report](application-performance.md) has the separate stock Commodore CP/M 3.0 / reference ZPM / our shipped BIOS / optional-ROM matrix, with seconds, exact cycles and image hashes. Those measurements use the already fast production BIOS **without the research patches above**. They establish the distributed system's performance, not incremental gains from merging CONST or hybrid drivers.

The original-ROM first/repeated workload results are BASIC-80 **22.91/25.41 → 20.02/20.42 s**, Pascal **21.05/23.51 → 17.70/18.02 s**, WordStar **41.00/46.06 → 33.20/36.68 s**, TYPE **42.39/44.98 → 26.42/26.45 s** (official stock→ours). The optional-ROM TYPE pair is separate; its gains are not included in BIOS headline speedups. The release toolkit later grew, so the application harness deliberately freezes the historical measured files/README. These are identified historical fixtures, not a claim that every current image hashes to the old benchmark disk.

## What merging this branch actually changes

The merge contains considerably more than optimization patches:

| Area | Included change | Effect on default performance code |
| --- | --- | --- |
| Production correctness | Bank-safe QTERM hook, fixed common slot, REU boundary splitting, reserved-volume recognition | Fixed safety behavior; documented extra work, not new speedup claims |
| Optional accelerator | REU MOVE source patch staged by the builder | No acceleration code with the default flag off |
| Research | Audits, eighteen ASM/build patches, guests, traces, independent/combined runners and recorded measurements | No prototype applied automatically |
| D81 software | Pascal, WordStar, MBASIC, curated utilities, conditional DIFF/SETPTH10 and documented terminal installations | More tools; not BIOS instruction optimization |
| RAM preload | Three generated SUB files, allocation budgets, RAM-first SETDEF and ZCCP path | Manually invoked cache population; no automatic format |
| Image family | Eight variants in three formats, `make family` and `make test-family` | No extra optimization selection |
| Build/test reliability | Address-prefixed RMAC error detection, linked boundary-branch assertion, wider regression tools | Prevents invalid experimental builds/results |
| ROM separation | ROM code, patches and ROM-specific tests moved to c128-z80-rom-optimized | Disk images use the independent original-ROM baseline |

[The improvements register](improvements.md) identifies upstream origins; [the branch code comparison](bios-optimization-changes.md) identifies actual production versus candidate code. The optional ROM is maintained separately, so a deletion of its former files in the branch diff is relocation, not abandoned functionality.

A merge in its current state accepts the shipped fixes, optional REU feature, images/tooling and research record. If the intended merge should also make selected performance gains available in ordinary images, those candidates need an explicit integration change first. Permanent enabling for compatible paths and explicit build switches are both viable; neither has yet been implemented for the research-only rows. No merge or default-selection change was performed for this writeup.

## Reproduction and evidence

```sh
# Production outputs and functional checks, no research source mutation:
make -j2 family
make test-family
make test ACIA=y ACIA_ADDR=d700
make test-multio ACIA=y ACIA_ADDR=d700
make test-reu ACIA=y ACIA_ADDR=d700

# Optional production accelerator:
make image REU_MOVE=y
make test REU_MOVE=y
make test-reu REU_MOVE=y

# Research: run separately, without another builder/source editor:
make research-series EXPERIMENTS="baseline const ldi gcr printer"
make research-series EXPERIMENTS="baseline-acia acia"
make research-series EXPERIMENTS="baseline-geo geo-hybrid"
make research-combined
```

For this documentation review, all eighteen retained patches passed read-only `git apply --check` against the reviewed branch. That checks patch context only; it does not override the documented functional defects or replace a new linked-image regression after promotion. The rendered tables, ASM highlighting, local links/anchors, nominal arithmetic and archived log/patch hashes were checked.

Research runners apply patches to `bios/` temporarily and restore the original bytes in `finally`, then rebuild the touched images. Preserve logs before another run overwrites them. Historical passing combinations are not a promise that every retained patch applies unchanged after later source growth; check application and linked code before any new measurements. The directory/slow experiments above should not be treated as acceptance tests.

The committed [result archive](benchmarks/bios-research-review-2026-12-03.json) stores result lines, SHA-256 of their full local logs, combined-run input hashes and the reviewed patch hashes. It is an evidence excerpt, not a complete emulator trace or reconstructed per-run manifest. Original complete logs remain in ignored `build/research-series/`. The detailed historical reports are [instruction audit](z80-bios-research.md), [whole-path/combined research](bios-path-research.md), [REU boundary/cache verification](ram-cache.md) and [official application measurements](application-performance.md).

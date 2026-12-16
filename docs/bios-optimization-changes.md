# BIOS optimization: code before and after

This is the instruction-level companion to [the merge review](bios-optimization-review.md). It follows the presentation of the ROM project's technical changes: side-by-side code, `asm` syntax highlighting, nominal instruction costs, rationale and separately measured complete paths. The review baseline is `master` at `ef04972`; reviewed branch tip is `73fef1a`. The snippets are literal excerpts of the production sources or retained research patches, except the explicitly decoded original QTERM hook. Follow each patch link for the complete implementation, declarations and unchanged fallback code.

**The selected recommendations now build by default through individual OPT_* switches.** See the [production integration and paired-ROM results](bios-optimization-integration.md). REU MOVE remains separately opt-in; unselected experiments stay research-only. Every section states its current status. The pre-existing FastCPM console and software/MMU MOVE optimizations were already on master; they are not new branch gains. In candidate sections, “before” means the immediate experimental baseline represented by that patch, which may be an earlier branch revision; it is not a claim that every measurement compares pristine master with the final branch.

## Timing conventions

Comments are nominal **Z80 T-states**, using the repository's Intel/Z80 macro dialect (`MOV` = `LD`, `LXI` = `LD rr,nn`, `INP`/`OUTP` = `IN`/`OUT (C)`, `JPE` = `JP PE`). A conditional return costs 11 T taken and 5 otherwise; JP cc always costs 10; JR cc costs 12/7. `17 + callee` excludes the called body. LDIR costs `21N−5` for a nonzero N. REPT directives must be expanded to count executed instructions. Comments already present in source are retained; unannotated directives, 8502 macros and ROM-call macros do not imply zero cost. [Zilog Z80 CPU User Manual](https://bitsavers.trailing-edge.com/components/zilog/z80/UM008004-1204_Z80_Family_CPU_User_Manual_2004.pdf)

These counts exclude C128 bus stretching, CPU handoff, device waits and interrupts. An 8502 cycle is a different unit. Tables labelled **measured** contain VICE system cycles, not T-states. They use the original ROM, PAL x128 3.8 r44935, 80 columns, true-drive 1571 and 58K TPA unless stated otherwise. The result archive and historical reports are linked in the review. No benchmark was rerun for this writeup.

## 1. CONST: answer empty keyboard polls without bank/stack switching

**Status: production OPT_CONST, default y where applicable.** [Complete patch](../tests/experiments/z80-bios/const-empty.patch). The existing keyboard-only shortcut still enters the banked keyboard handler. The candidate relocates `key$buf` and `msgptr` into three reserved common bytes, retains their old slots to avoid shifting later state, initializes them and checks the **whole** keyboard-only vector. Raw queued keys and macro work still enter the full handler. Reading the old banked addresses directly from bank 1 would be incorrect.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
mvi     a,80h  ; 7 T
        cmp     h  ; 4 T
        jrnz    ist$scan        ; keyboard only ? detour for time saving
        lxi     h,?kbstat  ; 10 T
        shld    call$no+1  ; 16 T
```

</td><td>

```asm
mvi     a,80h  ; 7 T
        cmp     h  ; 4 T
        jrnz    ist$scan        ; keyboard only ? detour for time saving
        mov     a,l  ; 4 T
        ora     a  ; 4 T
        jrnz    const$full  ; 12 taken / 7 not taken T
        lda     key$buf  ; 13 T
        ora     a  ; 4 T
        jrnz    const$ready  ; 12 taken / 7 not taken T
        lhld    msgptr  ; 16 T
        mov     a,h  ; 4 T
        ora     l  ; 4 T
        jrnz    const$full  ; 12 taken / 7 not taken T
        lhld    key$get$ptr  ; 16 T
        mov     a,m  ; 7 T
        inr     a  ; 4 T
        rz                      ; common state proves no pending keyboard input
        jr      const$full  ; 12 T
const$ready:
        ori     0ffh  ; 7 T
        ret  ; 10 T
const$full:
        lxi     h,?kbstat  ; 10 T
        shld    call$no+1  ; 16 T
```

</td></tr></tbody>
</table>

The added empty-poll path from `MOV A,L` through taken `RZ` costs **108 T**, assuming no cached character, no macro and an empty raw queue. A cached character costs **61 T** from the same entry through RET. These are local path totals, not the total public CONST cost; the old wrapper/handler has variable work and is measured below.

| Measured workload | Before | Candidate | Fewer cycles |
| --- | ---: | ---: | ---: |
| 4,096 empty public CONST calls | 1,060,116 | 487,444 | 54.0% |
| 1,024 BDOS console characters, standard | 2,011,342 | 1,858,303 | 7.61% |
| Same console workload, expanded | 2,012,073 | 1,858,568 | 7.63% |

KEYFIG's original current-definition routines and random-record system-file routines passed import/edit/readback/restore; the host compared the whole restored CPM+.SYS. CONF settings and both profiles passed. Interactive KEYFIG menus and physical hardware remain outside that coverage. The original slot addresses 2471/2489 are banked, despite appearing in CXEQU beside common declarations. [Compatibility details](bios-path-research.md#const-with-the-bundled-configuration-utilities)


## 2. Bank-1 staged MOVE: unroll the copy in the missing half

**Status: production OPT_MOVE_LDI, default y where applicable.** [Complete patch](../tests/experiments/z80-bios/bank1-ldi.patch). The bank-0 half already has an LDI burst. The candidate gives the common-memory bank-1 half the same 16-byte burst, with LDIR for counts not divisible by 16. The retained patch also converts nearby MOVE exit branches to absolute jumps: an earlier version silently overflowed their relative displacement.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
call    ?bank                   ; both addresses use the same bank
        mov     a,b  ; 4 T
        ora     c  ; 4 T
        jrz     exit$move  ; 12 taken / 7 not taken T
        ldir  ; 21N - 5 for N > 0 T
        jr      exit$move  ; 12 T

inter$bank$move$1:
        sta     bank$0  ; 13 T
        call    cross$move  ; 17 + callee T
        jr      exit$move  ; 12 T

        ; The banked caller uses this common helper for the bank-1 half
        ; of a staged transfer. Return to bank 0 before fetching its next opcode.
stage$copy:
        sta     bank$1  ; 13 T
        ldir  ; 21N - 5 for N > 0 T
        sta     bank$0  ; 13 T
        ret  ; 10 T
```

</td><td>

```asm
call    ?bank                   ; both addresses use the same bank
        mov     a,b  ; 4 T
        ora     c  ; 4 T
        jz      exit$move  ; 10 T
        ldir  ; 21N - 5 for N > 0 T
        jmp     exit$move  ; 10 T

inter$bank$move$1:
        sta     bank$0  ; 13 T
        call    cross$move  ; 17 + callee T
        jmp     exit$move  ; 10 T

        ; The banked caller uses this common helper for the bank-1 half
        ; of a staged transfer. Return to bank 0 before fetching its next opcode.
stage$copy:
        sta     bank$1  ; 13 T
        mov     a,c  ; 4 T
        ani     0fh  ; 7 T
        jnz     stage$copy$plain  ; 10 T
stage$copy$burst:
        rept    16
        ldi  ; 16 T
        endm
        jpe     stage$copy$burst  ; 10 T
        jmp     stage$copy$done  ; 10 T
stage$copy$plain:
        ldir  ; 21N - 5 for N > 0 T
stage$copy$done:
        sta     bank$0  ; 13 T
        ret  ; 10 T
```

</td></tr></tbody>
</table>

For 128 bytes, the original copy loop costs **2,683 T**. Eight groups of `16 × LDI + JP PE` cost **2,128 T**. The burst gains 555 T in the loop, then spends 21 T in the alignment check and 10 T in its extra exit jump: **524 T saved in this helper path**. The absolute MOVE exits add separate caller-path costs; this is not a complete MOVE total. The retained patch grows common code by 47 bytes.

| Measured workload, standard | Before | Candidate |
| --- | ---: | ---: |
| 64 unaligned 128-byte transfers, EI | 217,230 | 212,124 |
| Reopened 20 KiB A: read | 1,687,533 | 1,675,445 |
| 512-byte unaligned write, DI | 6,927 | 6,928 |

Expanded repeated reads fall from 1,687,372 to 1,675,222 cycles. The complete file gain is about **0.72%**, despite the larger local copy saving. Same-bank, zero-count, all bank pairs and EI/DI tests matter: file benchmarks passed even with the original overflowing exits. [Measurements and layout](z80-bios-research.md#1-complete-the-staged-move-optimization)


## 3. Burst-write byte output: OUTI with the correct port bias

**Status: research only.** [Complete patch](../tests/experiments/z80-bios/outi.patch). OUTI decrements B before output. Starting at DD0C therefore writes DC0C, not DD0C, and leaves BC ready for the following INR C. Using DC0C initially would hit DB0C. The high address byte is decoded on C128.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
mov     a,c                     ;
        sta     cur$clk                 ; make this the current clk value
        lxi     b,0dc0ch                ; D1SDR
        mov     a,m  ; 7 T
        outp    a                       ; send character to drive
        inx     h                       ; advance pointer
        dcx     d                       ; dec the char count

        inr     c                       ; D1ICR
```

</td><td>

```asm
mov     a,c                     ;
        sta     cur$clk                 ; make this the current clk value
        lxi     b,0dd0ch                ; OUTI decrements B before addressing D1SDR
        outi                            ; send byte to DC0C and advance HL
        dcx     d                       ; dec the char count

        inr     c                       ; D1ICR
```

</td></tr></tbody>
</table>

The shown sequence costs **35 → 26 T**, saving 9 T and one code byte per transmitted byte. DE remains the request counter. Subsequent CIA reads overwrite A and flags, so their OUTI changes are harmless here. Keep the debounce, clock and completion waits.

Matched 1581 writes did not show a consistent end-to-end gain: Commodore-format 32 KiB PIP write **35,912,993 → 35,996,697** cycles; GP-format **37,647,577 → 37,601,475**. Fresh-boot readback passed. CPU savings mostly meet the same device wait. These are 1581 formatter workloads, not the 1571 read benchmark. [Full table](z80-bios-research.md#burst-write-workload)


## 4. Fixed 256-byte sector staging: sixteen LDI per loop

**Status: research only.** [Complete patch](../tests/experiments/z80-bios/sector-ldi.patch). The fixed-size `?dkmov` copy can replace repeated LDIR decoding with a short burst. This is a different copy site from staged public MOVE.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
dsk$read:
        lda     @dbnk           ; get the disk bank
        call    ?bank  ; 17 + callee T
        ldir                    ; do the data move
        sta     bank$0          ; current bank will ALWAYS be 0
        ret  ; 10 T
```

</td><td>

```asm
dsk$read:
        lda     @dbnk           ; get the disk bank
        call    ?bank  ; 17 + callee T
dk$burst:
        rept    16
        ldi  ; 16 T
        endm
        jpe     dk$burst  ; 10 T
        sta     bank$0          ; current bank will ALWAYS be 0
        ret  ; 10 T
```

</td></tr></tbody>
</table>

The copy loop costs **5,371 → 4,256 T** for 256 bytes: 1,115 T saved. It grows common code by 33 bytes. Ordinary standard/expanded file benchmark counts matched the baseline, because those workloads mostly bypass this copy. Keep the local instruction result separate from whole-I/O performance; the memory cost is real even when the path is rare.


## 5. GeoRAM bank-0 DMA: remove the FE00 staging copy

**Status: production OPT_GEORAM (as part of the hybrid), default y where applicable.** [Complete patch](../tests/experiments/z80-bios/geo-direct.patch). Safe bank-0 buffers are already visible to the 8502. Pass that address through the command block and patch the 8502 indexed operand once per page. Bank 1 and unsafe ranges retain staging. The direct-range helper is deliberately conservative; the full patch supplies its checks.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
if      georam
georead:
        @jsr    geopage
geordlp:
        @lda    0de00h,x
        @sta    @buffer,x
        @inx
        @bne    geordlp
        @rts
geowrite:
        @jsr    geopage
geowrlp:
        @lda    @buffer,x
        @sta    0de00h,x
        @inx
```

</td><td>

```asm
if      georam
georead:
        @lda    vic$count
        @sta    geordst+1
        @lda    vic$data
        @sta    geordst+2
        @jsr    geopage
geordlp:
        @lda    0de00h,x
geordst:
        @sta    @buffer,x
        @inx
        @bne    geordlp
        @rts
geowrite:
        @lda    vic$count
        @sta    geowrsrc+1
        @lda    vic$data
        @sta    geowrsrc+2
        @jsr    geopage
geowrlp:
geowrsrc:
        @lda    @buffer,x
        @sta    0de00h,x
        @inx
```

</td></tr></tbody>
</table>

The shown 8502 code adds **16 setup cycles** per direction (`LDA abs`, `STA abs`, twice) and retains the indexed transfer loop. It removes an entire 256-byte `?dkmov` copy plus its mapping/dispatch work upstream; nominal Z80 and 8502 counts must not be added as if they were one clock.

| Measured workload | Before | Direct bank-0 candidate |
| --- | ---: | ---: |
| 64 public BIOS write/read pairs, bank-0 DMA | 935,193 | 539,259 |
| Same, bank-1 fallback | 934,731 | 939,700 |
| First 20 KiB GeoRAM BDOS read | 2,146,786 | 1,902,415 |
| Reopened read | 2,145,874 | 1,903,853 |

The complete bank-0 pair workload saves 42.3%; the bank-1 eligibility check costs 0.53%. Persistence and data checks cover four capacities. The raw kernel comparison had excluded staging and could not predict these full-path results.


## 6. GeoRAM hybrid: native bank-1 port loop plus MULTIO

**Status: production OPT_GEORAM, default y where applicable.** [Complete patch](../tests/experiments/z80-bios/geo-hybrid-multio.patch). The hybrid retains direct 8502 bank-0 transfers and supplies a native bank-1 path. It consumes an announced MULTIO group once and uses a negative remaining count to make subsequent BIOS callbacks no-ops, following the REU contract. The following excerpt shows the native port loops; the patch also contains address eligibility, page/bank selection, stack and map restoration, and staging fallbacks.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
keyend:
bigkey: db      'C128CPM-GEOEXT',1

write:  lhld    @dma  ; 16 T
        mvi     a,1  ; 7 T
        call    ?dkmov+3  ; 17 + callee T
        mvi     a,19  ; 7 T
        call    transfer  ; 17 + callee T
        xra     a  ; 4 T
        ret  ; 10 T
read:   mvi     a,18  ; 7 T
        call    transfer  ; 17 + callee T
        lhld    @dma  ; 16 T
        xra     a  ; 4 T
        call    ?dkmov+3  ; 17 + callee T
        xra     a  ; 4 T
        ret  ; 10 T
transfer:
        lhld    @trk  ; 16 T
```

</td><td>

```asm
; OUTI decrements B before the port write, so bias DF to DE.
        lxi     b,0df00h  ; 10 T
geo$write:
        rept    4
        outi  ; 16 T
        inr     b  ; 4 T
        inr     c  ; 4 T
        endm
        jrnz    geo$write  ; 12 taken / 7 not taken T
        jr      geo$next  ; 12 T
geo$read:
        lxi     b,0de00h  ; 10 T
geo$input:
        rept    4
        ini  ; 16 T
        inr     b  ; 4 T
        inr     c  ; 4 T
        endm
        jrnz    geo$input  ; 12 taken / 7 not taken T
```

</td></tr></tbody>
</table>

A subsequent RAM-preload improvement exposed a low-TPA hole that the original 4800h DMA guest missed. Under the native engine's I/O-visible map, 1000–13FF accesses color RAM. Both GeoRAM patch variants now use `CPI 14h` instead of `CPI 2` for the lower bound, routing low buffers through I/O-hidden staging. The instruction still costs 7 T and has the same size; ordinary-buffer timings below retain their original scope. The new guest verifies 0F80, 1080, 1380 and 1480 write/wipe/readback outside its timed loop, and the preload regression actually loads PIP from M:.

Each native page expands to 64 groups of four `OUTI/INI + INR B + INR C`, followed by JR NZ: **6,907 T per 256-byte port loop**, excluding selection/setup. B is restored after every block instruction; C steps across the cartridge page. An uncorrected OTIR/INIR would change the decoded high port address. Interrupts remain enabled in the loop; it does not remap stack page 1.

| Measured workload | Existing staging | All-Z80 + MULTIO | Hybrid |
| --- | ---: | ---: | ---: |
| 64 sector write/read pairs, bank 0 | 935,193 | 672,882 | 548,092 |
| Same, bank 1 | 934,731 | 673,394 | 673,530 |
| Sequential 20 KiB first read | 2,146,786 | 1,959,249 | 1,904,394 |
| Sequential reopened read | 2,145,874 | 1,965,095 | 1,912,247 |

With the stronger distinct-page grouped guest, first/reopened reads are **1,272,051 / 1,279,793 → 1,101,592 / 1,107,613** cycles. These replace the old identical-page fixture; do not compare results across those guest versions. The existing 16 KiB grouped-write guest measures 711,743 → 555,140 cycles for the native engine. The on-cartridge format is unchanged. With TPA60, omit the native common-code engine, retaining direct bank-0 and staged bank-1 access. Combined tests cover actual GeoRAM plus D700, both profiles, interrupts, MULTIO and persistent mounts.


## 7. N: hybrid bank backend and forward physical byte order

**Status: production OPT_BANK23, default y where applicable.** [Complete patch](../tests/experiments/z80-bios/n-hybrid.patch). All-Z80 copying loses on bank-0 buffers because the page-one window needs bank 1 selected, introducing staging. The hybrid keeps an 8502 bank-0 route and uses native LDIR for eligible bank-1 buffers. The full patch includes DMA-range checks, read dispatch and map/stack restoration. Both engines use forward physical sectors and a new FWD signature.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
;
        dseg

RM23$write:
        mvi     d,VIC$RM23$wr  ; 7 T
        lda     @dbnk           ; get disk bank
        ana     a  ; 4 T
```

</td><td>

```asm
RM23$native:
        sta     native$direction  ; 13 T
; Match the existing disk backend: wait for UART, then return with EI.
        call    ?di$int  ; 17 + callee T
        sspd    native$sp+1  ; 20 T
        lxi     sp,bobo$stack  ; 10 T
        lda     force$map  ; 13 T
        push    psw  ; 11 T
        sta     io$0  ; 13 T
        lxi     b,page$1$l  ; 10 T
        inp     e  ; 12 T
        inr     c  ; 4 T
        inp     d  ; 12 T
        push    d  ; 11 T
        lda     @trk+1  ; 13 T
        ori     2  ; 7 T
        outp    a  ; 12 T
        dcr     c  ; 4 T
        lda     @trk  ; 13 T
        outp    a  ; 12 T
        sta     bank$1  ; 13 T
native$copy:
        lxi     d,100h  ; 10 T
        lda     native$direction  ; 13 T
        ora     a  ; 4 T
        jrnz    native$write  ; 12 taken / 7 not taken T
        xchg
native$write:
        lxi     b,256  ; 10 T
        ldir  ; 21N - 5 for N > 0 T
        sta     io$0  ; 13 T
        pop     d  ; 10 T
        lxi     b,page$1$h  ; 10 T
        outp    d  ; 12 T
        dcr     c  ; 4 T
        outp    e  ; 12 T
        pop     psw  ; 10 T
        sta     force$map  ; 13 T
        xra     a  ; 4 T
native$sp:
        lxi     sp,0  ; 10 T
        ei  ; 4 T
        ret  ; 10 T
native$direction:       db      0
        endif
```

</td></tr></tbody>
</table>

The native 256-byte LDIR loop costs **5,371 T**, plus UART wait, mapping and dispatch. That loop alone cannot predict whether avoiding a CPU handoff wins. In the 8502 backend the new four-byte unroll changes read-loop work from **17 → 12.75 CPU cycles/byte** and write-loop work from **13 → 11.25 CPU cycles/byte**, averaged over the 256-byte page, excluding setup and page-cross penalties. The per-page branch saves one final-cycle in both representations and cancels in the comparison. The write loop reverses traversal so PHA/PLA storage is forward to the Z80 reader. See the FAST8502 hunk in the full patch.

| Measured workload | Existing | All Z80 | Hybrid |
| --- | ---: | ---: | ---: |
| 64 sector write/read pairs, bank 0 | 533,819 | 1,030,252 | 488,757 |
| Same, bank 1 | 941,166 | 630,824 | 631,728 |
| Sequential 20 KiB first read | 1,916,508 | 2,187,364 | 1,875,584 |
| Sequential reopened read | 1,918,158 | 2,193,709 | 1,880,034 |

The hybrid is about 2% better for the ordinary sequential BDOS workload; all Z80 is worse. Distinct-page grouped reads give **1,316,937 / 1,325,746 → 1,098,205 / 1,104,617** first/reopened cycles. The old reverse-order volume is reinitialized under the new ` BANKS23 FWD` signature. That is a compatibility change, not just an instruction substitution. Full N: tests verify physical bank-3 page FF; DMA through FF00 must still be rejected. TPA60 omits the native common helper and retains forward-order 8502 transfers.


## 8. ACIA-only AUXIST: bypass the generic device scan

**Status: production OPT_AUXIST, default y where applicable.** [Complete patch](../tests/experiments/z80-bios/acia-status.patch). When the complete input vector is exactly 0400h, enter the existing bank/stack wrapper with the 6551 status handler. Mixed and redirected vectors retain the generic path. The shortcut does not accelerate QTERM's private IRQ receiver.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
;               has an available character.
        charbody auxist,bauxist
        lhld    @aivec          ; get aux input bit vector
        mvi     a,2h  ; 7 T
        cmp     h  ; 4 T
        jrnz    ist$scan        ; RS232 only ? detour for time saving
```

</td><td>

```asm
;               has an available character.
        charbody auxist,bauxist
        lhld    @aivec          ; get aux input bit vector
        if      acia
        mov     a,h  ; 4 T
        cpi     4  ; 7 T
        jrnz    auxist$other  ; 12 taken / 7 not taken T
        mov     a,l  ; 4 T
        ora     a  ; 4 T
        jrnz    ist$scan  ; 12 taken / 7 not taken T
        lxi     h,?ins65  ; 10 T
        shld    call$no+1  ; 16 T
        jmp     shrt$no  ; 10 T
auxist$other:
        endif
        mvi     a,2h  ; 7 T
        cmp     h  ; 4 T
        jrnz    ist$scan        ; RS232 only ? detour for time saving
```

</td></tr></tbody>
</table>

The added recognized-vector dispatch costs **69 T** from `MOV A,H` through JP `shrt$no`, excluding the shared wrapper and handler. The old generic scan has data-dependent work and a separate measured total: **4,096 empty AUXIST calls fall from 2,215,956 to 892,948 system cycles**, about 59.7% fewer. DI and bank restoration passed; QTERM/BDOS loopbacks passed at DE00, DF00 and D700. The QTERM loopback is a functional check, not a serial-throughput benchmark. AUXIN/AUXOUT shortcuts and sustained QTERM transfers have not been established by this patch.


## 9. REU-assisted interbank MOVE: two DMA legs with owned scratch

**Status: optional production build, REU_MOVE=n by default.** [Complete patch](../tests/experiments/z80-bios/reu-move.patch). `tools/build.py` applies this patch only to a temporary source copy for a `-reumove` image. A fresh REU of at least 512 KiB reserves its final 64 KiB exclusively for scratch. Historical full-capacity volumes retain their geometry and disable acceleration. At mount time the EI branch is selected once, avoiding an ownership test on every baseline MOVE.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
cross$move:
        ldai  ; 9 T
        jpe     staged$move  ; 10 T
```

</td><td>

```asm
reu$setup:
        lxi     h,staged$move  ; 10 T
        ora     a  ; 4 T
        jrz     reu$branch  ; 12 taken / 7 not taken T
        lxi     h,reu$path  ; 10 T
reu$branch:
        shld    cross$move+3  ; 16 T
        ret  ; 10 T
```

</td></tr></tbody>
</table>

The payload changes from a software copy through the shared buffer to these two REU command legs. The existing software dispatcher supplies at most 256-byte chunks to `stage$count`; the eligible DMA route uses the saved full request count. Range checks and result-register updates remain in the full patch.

<table>
<thead><tr><th>Software staging payload</th><th>Eligible REU payload</th></tr></thead>
<tbody><tr><td>

```asm
stage$count:
        push    d  ; 11 T
        push    b  ; 11 T
        lxi     d,@buffer  ; 10 T
        lda     source$bnk  ; 13 T
        call    stage$half  ; 17 + callee T
        pop     b  ; 10 T
        pop     d  ; 10 T
        push    h  ; 11 T
        lxi     h,@buffer  ; 10 T
        lda     dest$bnk  ; 13 T
        call    stage$half  ; 17 + callee T
        pop     h  ; 10 T
        ret  ; 10 T
```

</td><td>

```asm
shld    reu$source  ; 16 T
        sded    reu$dest  ; 20 T
        sbcd    reu$count  ; 20 T
        lda     source$bnk  ; 13 T
        rlc  ; 4 T
        rlc  ; 4 T
        rlc  ; 4 T
        adi     11  ; 7 T
        call    reu$transfer  ; 17 + callee T
        lhld    reu$dest  ; 16 T
        lda     dest$bnk  ; 13 T
        rlc  ; 4 T
        rlc  ; 4 T
        rlc  ; 4 T
        adi     10  ; 7 T
        call    reu$transfer  ; 17 + callee T
```

</td></tr></tbody>
</table>

The dispatch selection costs **52 T when disabled / 57 T when enabled**, once at setup (including RET). LD A,I + JP PE at the MOVE entry stays **19 T**; only its target changes. This is not a claimed fixed DMA completion time. The full patch checks EI, bank pair, length ≥128 and both ranges within 1400–CFFF, writes CPU→REU, then reads REU→CPU using the existing 8502-at-1-MHz path. It returns advanced HL/DE and BC=0. DI and ineligible buffers keep software MOVE.

| Measured workload | Software | Reserved REU |
| --- | ---: | ---: |
| 512 bytes, bank 1→0 | 11,873 | 2,928 |
| 512 bytes, bank 0→1 | 12,159 | 2,927 |
| 64 unaligned 128-byte EI transfers | 217,230 | 127,417 |
| 512-byte unaligned write under DI | 6,927 | 6,927 |
| PIP 20 KiB A:→M:→A: whole command | 47,453,007 | 47,452,649 |
| Two sequential 20 KiB M: reads | 3,466,121 | 3,017,098 |

PIP made only nine public MOVE calls, eight eligible, totalling 1,024 scratch bytes. Its payload used grouped direct REU disk DMA: the 4× kernel result produces essentially no whole-command gain. Two sequential reads made 320 eligible 128-byte calls, moving 40,960 scratch bytes and saving about 13%. Reopened A: sequential read falls from 2,267,857 to 2,053,548 cycles; cold A: read is drive-limited. Keeping the switch off saves 12.5% of a 512 KiB REU. Scratch is not also a persistent cache. Geometry/legacy/reserved-volume, MULTIO and interrupt checks passed. [Frequency and policy](bios-path-research.md#reu-move-frequency-and-default-policy)


## 10. Native GCR endpoint translation

**Status: research only.** [Complete patch](../tests/experiments/z80-bios/gcr-endpoints.patch). Translate the first and fourth 256-byte sectors of a native 1 KiB request. When their physical tracks match, derive skewed intermediate sector numbers; otherwise use the original four-call path. The following excerpt shows the additional endpoint setup and branch. The complete patch retains the original list consumer and 1541 fallback.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
lhld    @trk                    ; 1 K sector pointer
        dad     h  ; 11 T
        dad     h                       ; make 256 byte pointer
;
;       build a list of tracks and sectors
;
```

</td><td>

```asm
; Translate endpoints once, derive the intermediate skewed sectors
        ; only when the physical track is unchanged.
        shld    @trk  ; 16 T
        RCALL   FR$trk$sect
        lhld    vic$trk  ; 16 T
        shld    sect$buffer  ; 16 T
        lhld    @trk  ; 16 T
        lxi     d,3  ; 10 T
        dad     d  ; 11 T
        shld    @trk  ; 16 T
        RCALL   FR$trk$sect
        lda     sect$buffer  ; 13 T
        mov     b,a  ; 4 T
        lda     vic$trk  ; 13 T
        cmp     b  ; 4 T
        jrnz    gcr$split  ; 12 taken / 7 not taken T
```

</td></tr></tbody>
</table>

An ordinary one-track request uses **two ROM translations instead of four**; a split request uses **six instead of four** in this prototype. Of 340 D71 groups, 286 are single-track and 54 split: `286×2 + 54×6 = 896` calls versus 1,360, saving 464. D64 has half those group counts. RCALL includes a ROM/banking implementation whose fixed nominal total is not established here; use the setup measurement.

All 1,360 emitted track/sector pairs match the original ROM. A 340-call setup sweep, including its calling loop, measures **574,810 → 414,230 cycles**, 27.9% fewer. Code grows by 90 banked bytes. First A: file read is **10,122,545 → 10,122,682**; repeated read **1,687,533 → 1,687,557**: no useful whole-file gain demonstrated. Boot on all formats/units and N: full-volume checks passed. The shared translation applies to native 1541/D64 as well as 1571/D71, but drive protocol and rotation can hide setup savings.


## 11. ADM-31 default entry: avoid an indirect parameter-base load

**Status: production OPT_ADM31, default y where applicable.** [Complete patch](../tests/experiments/z80-bios/adm31-base.patch). Keep the public entry for custom `parm$base` callers and initialize the default terminal with a private literal-base entry. Escape-state processing remains shared.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
lines   equ     24

        public  ?out80,ADM31

;  Changes to this module were to remove all 40 column code.  Original
;  Copyright is still maintained by Commodore
```

</td><td>

```asm
lines   equ     24

        public  ?out80,ADM31,ADM31$fast

;  Changes to this module were to remove all 40 column code.  Original
;  Copyright is still maintained by Commodore
```

</td></tr></tbody>
</table>

Default-entry base acquisition costs **16 → 10 T**, saving six T before character processing. The public general entry now costs 16+10 T before the shared state code, so it pays ten extra T. The patch adds six banked bytes. Measured standard console output is **2,011,342 → 2,007,119**, expanded **2,012,073 → 2,007,852**: about 0.21% fewer cycles. Functional tests passed, but mixed escape sequences and custom handlers need dedicated coverage before promotion.


## 12. Printer dispatch: remove calls to an empty conversion routine

**Status: production OPT_PRINTER, default y where applicable.** [Complete patch](../tests/experiments/z80-bios/printer-short.patch). The two IEC printer entry points call through `do$convt` to a RET-only `print`. Remove the dispatch and retain byte output and printer status behavior. Only code size justifies this candidate; printer mechanics dominate elapsed time.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
;
        dseg
?pt$o$2:
        lxi     h,print  ; 10 T
        call    do$convt                ; C must be unchanged A=desired code
        lxi     h,prt$buf$2  ; 10 T
        mov     a,c                     ; char to print
        mvi     b,5                     ; device number of printer
```

</td><td>

```asm
;
        dseg
?pt$o$2:
        lxi     h,prt$buf$2  ; 10 T
        mov     a,c                     ; char to print
        mvi     b,5                     ; device number of printer
```

</td></tr></tbody>
</table>

Each removed sequence costs **10 + 17 + 4 + 10 = 41 T per character** (`LXI`, CALL, PCHL, RET). Removing both call sites and the shared PCHL saves **13 assembled banked bytes**; the RET remains shared with printer input. Standard/expanded benchmark counts match baseline and ready/absent/output checks pass. No print-throughput improvement is claimed.


## 13. GeoRAM cache policy: twenty rather than nineteen floppy buffers

**Status: research only.** [Complete patch](../tests/experiments/z80-bios/geo-cache20.patch). This changes GENCPM input generation, not a CPU instruction loop. It removes GeoRAM's extra one-buffer deduction while preserving the TPA60 deduction. No nominal instruction saving applies.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```python
if src.name == 'GENCPM.DAT' and not geo and port != 'df00':
            data = data.replace(b'HASHDRVM = Y', b'HASHDRVM = N')
        if src.name == 'GENCPM.DAT' and (tpa60 or geo):
            buffers = 20 - 2 * tpa60 - geo
            data = data.replace(b'NDTARECA = 14', f'NDTARECA = {buffers:02X}'.encode())
        if src.name == 'GENCPM.DAT' and port == 'df00':
            # M: has no DPH in this configuration. N: owns its buffers.
```

</td><td>

```python
if src.name == 'GENCPM.DAT' and not geo and port != 'df00':
            data = data.replace(b'HASHDRVM = Y', b'HASHDRVM = N')
        if src.name == 'GENCPM.DAT' and (tpa60 or geo):
            buffers = 20 - 2 * tpa60
            data = data.replace(b'NDTARECA = 14', f'NDTARECA = {buffers:02X}'.encode())
        if src.name == 'GENCPM.DAT' and port == 'df00':
            # M: has no DPH in this configuration. N: owns its buffers.
```

</td></tr></tbody>
</table>

| Measured A: read, 20 KiB | Nineteen buffers | Twenty buffers |
| --- | ---: | ---: |
| Standard first read | 8,171,784 | 8,171,871 |
| Standard reopened | 8,276,708 | 1,691,130 |
| Expanded first read | 8,172,068 | 8,172,123 |
| Expanded reopened | 8,276,855 | 1,691,170 |

The repeated-file result is a **cache-capacity threshold**, about 4.89×, not faster physical I/O. Non-GeoRAM builds already have twenty. Both profiles generated and passed tests at 58K; do not assume the same fit for the larger native drivers, ACIA or TPA60. Recheck LINK/GENCPM allocations for each combination.


## 14. Keyboard-only IRQ: bypass software serial work

**Status: research only; incomplete user-facing configuration.** [Complete patch](../tests/experiments/z80-bios/uart-off.patch). The corrected prototype jumps around the software UART while retaining keyboard IRQ work and the dormant state labels. It does not implement a compatible idle shortcut: it disables software serial processing. A production option must also stop advertising the removed device.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
lxi     b,CIA$1+int$ctrl        ;10
        inp     a                       ;12  clear CIA$1 interrupts
;
        lxi     b,CIA2+data$a           ;10
        inp     a                       ;12
out$rs232$cia   equ     $+1
```

</td><td>

```asm
lxi     b,CIA$1+int$ctrl        ;10
        inp     a                       ;12  clear CIA$1 interrupts
;
        jmp     keyboard$only   ; experimental: bypass software UART work
        lxi     b,CIA2+data$a           ;10
        inp     a                       ;12
out$rs232$cia   equ     $+1
```

</td></tr></tbody>
</table>

The bypass adds **17 T** (`JP` + `MVI H,1`) before the existing keyboard discriminator, avoiding variable UART state work; it grows common code by five bytes. Standard arithmetic loop: **786,452 DI / 843,390 EI → 786,452 DI / 826,103 EI**. Standard console **2,011,342 → 1,968,888**, expanded **2,012,073 → 1,968,992**. D700 QTERM/AUX and interrupt checks pass. Those results do not validate unsolicited software-serial input. The first broken variant with undefined operands was discarded and motivated the shipped RMAC error filter.


## 15. Directory initialization: reuse the E5 page

**Status: do not promote; retained prototype has a control-flow defect.** [Complete patch](../tests/experiments/z80-bios/ram-directory.patch). The intended change fills a single E5 staging page after writing the directory label and reuses it. The N: hunk follows that design. The REU hunk below does not: its final `JNZ dirfirst` re-enters the first-page path and resets `@trk` to 1 on every iteration. This review found the contradiction between the retained patch and its historical description. The production loop is unaffected.

<table>
<thead><tr><th>Before</th><th>Candidate</th></tr></thead>
<tbody><tr><td>

```asm
rrc  ; 4 T
        rrc  ; 4 T
        ani     31  ; 7 T
        jnz     dirpages  ; 10 T
        mvi     a,32                    ; 256 entries
dirpages: push  psw  ; 11 T
        call    RM$write  ; 17 + callee T
        call    init$buffer  ; 17 + callee T
        lhld    @trk  ; 16 T
        inx     h  ; 6 T
        shld    @trk  ; 16 T
        pop     psw  ; 10 T
        dcr     a  ; 4 T
        jnz     dirpages  ; 10 T
        ret  ; 10 T

; On entry @dma=@buffer, @dbnk=0. Only byte zero of sector zero is
```

</td><td>

```asm
rrc  ; 4 T
        rrc  ; 4 T
        ani     31  ; 7 T
        jnz     dirfirst  ; 10 T
        mvi     a,32                    ; 256 entries
dirfirst: push  psw  ; 11 T
        call    RM$write                ; labeled first page
        call    init$buffer             ; reuse E5 page for the remaining directory
        pop     psw  ; 10 T
        dcr     a  ; 4 T
        rz  ; 11 taken / 5 not taken T
        lxi     h,1  ; 10 T
        shld    @trk  ; 16 T
dirpages: push  psw  ; 11 T
        call    RM$write  ; 17 + callee T
        lhld    @trk  ; 16 T
        inx     h  ; 6 T
        shld    @trk  ; 16 T
        pop     psw  ; 10 T
        dcr     a  ; 4 T
        jnz     dirfirst  ; 10 T
        ret  ; 10 T

; On entry @dma=@buffer, @dbnk=0. Only byte zero of sector zero is
```

</td></tr></tbody>
</table>

The actual 256-byte fill uses `LXI H,@buffer; MVI M,E5; LXI D,@buffer+1; LXI B,255; LDIR; RET`: **5,400 T**, or 5,417 T including its CALL. The N: hunk intends to eliminate seven repeated calls (37,919 T before changed loop overhead), but the retained REU candidate does not remove all repeated fills or advance the track as intended. Therefore a claimed before/after initialization saving is not valid for this exact patch. Historical reset-to-DONE timings were **34,336,696 → 34,336,700** standard and **35,124,814 → 35,124,738** expanded, with reported geometry/full-volume passes. These are whole boots and do not prove every directory page was initialized correctly. Correct the backedge and add a physical-directory assertion before remeasuring. The user had already deprioritized boot-only work.


## 16. Other retained or unimplemented ideas

**Status: not enabled.** | Idea | Code / cost comparison | Evidence and decision |
| --- | --- | --- |
| All-Z80 N: | [n-native.patch](../tests/experiments/z80-bios/n-native.patch); same 5,371 T LDIR kernel, extra bank-0 staging | 533,819 → 1,030,252 cycles for bank-0 pairs; 1,916,508 → 2,187,364 for sequential first read. Prefer hybrid. |
| All-Z80 GeoRAM | [geo-native-multio.patch](../tests/experiments/z80-bios/geo-native-multio.patch); port loop as §6, including B correction | 935,193 → 672,882 bank-0 pairs, but hybrid 548,092 is better. |
| D71 boot packing | [boot-placement.py](../tests/experiments/z80-bios/boot-placement.py); moves files, no instruction replacement | Reset-to-DONE 34,336,696 → 31,919,825 standard; 35,124,814 → 32,727,868 expanded. Boot-only and phase/layout-dependent; deprioritized. |
| Slow IEC/1541 staging | [slow-stage.patch](../tests/experiments/z80-bios/slow-stage.patch); extra copy replaces per-byte mapping | Initial scratch placement saved only 123 of 100,199,191 cycles. Retained $3000 variant hangs. Rejected; no valid improved timing for retained patch. |
| CCP 16-byte LDI chunks | Proposed: LDIR 331 T → 16×LDI 256 T, saving 75 T/chunk, 15,000 T for 3,200 bytes before overhead | No implementation or measured full warm-reload gain. |
| Remove STC in CIA scan | 4 → 0 T at that instruction; CPI already sets carry | No patch or measured gain; changes self-modified offsets and software-UART phase. |
| Larger physical RAM records | No code or timing result | Physical record and allocation block are different concepts. Defer until batching is evaluated. |

The full failed slow-IEC patch and comparison-only backends stay linked rather than reproduced as recommended implementations. They are not hidden production switches. [Rejected substitutions and constraints](z80-bios-research.md#substitutions-to-avoid)




## 17. Shipped QTERM IRQ fix: common code and explicitly banked ring

**Status: always included in ACIA builds.** [New hook](../bios/QTERMIRQ.ASM), [builder assertions and installation](../tools/build.py), [guest regression](../tests/QTERMIRQ.ASM). This is a correctness fix discovered during combined runtime testing, not a receive-speed optimization.

The original 40-byte hook below is decoded from `assets/programs/QTERM.COM` file offsets 01EB–0212 (runtime 02EB–0312); `port65` names the subsequently relocated DE00/DF00/D700 immediate. Its `here` and final jump operands are filled at initialization. It accesses the ring in whichever bank was interrupted. The new 53-byte hook runs in the fixed common slot FDBA–FDF9, selects I/O-visible bank 1 for the ring, and restores the interrupted MMU map before chaining. The builder asserts both address and size; it does not rely on the transient being loaded high enough.

<table>
<thead><tr><th>Original hook, decoded</th><th>Shipped replacement</th></tr></thead>
<tbody><tr><td>

```asm
di  ; 4 T
push h  ; 11 T
push b  ; 11 T
push psw  ; 11 T
lxi b,port65+1  ; 10 T
inp a  ; 12 T
ani 8  ; 7 T
jrz done  ; 12 taken / 7 not taken T
here: lxi h,0  ; 10 T
mov a,m  ; 7 T
inx h  ; 6 T
mov c,m  ; 7 T
inr c  ; 4 T
cmp c  ; 4 T
jrz done  ; 12 taken / 7 not taken T
mov m,c  ; 7 T
inx h  ; 6 T
mvi b,0  ; 7 T
dad b  ; 11 T
lxi b,port65  ; 10 T
inp a  ; 12 T
mov m,a  ; 7 T
done: pop psw  ; 10 T
pop b  ; 10 T
pop h  ; 10 T
jmp 0  ; 10 T
```

</td><td>

```asm
di  ; 4 T
        push h  ; 11 T
        push b  ; 11 T
        push psw  ; 11 T
        push d  ; 11 T
        lda 0ff00h  ; 13 T
        mov d,a  ; 4 T
        sta 0ff04h              ; I/O visible, bank 1
        lxi b,port65+1  ; 10 T
        inp a  ; 12 T
        ani 8  ; 7 T
        jrz done  ; 12 taken / 7 not taken T
here:   lxi h,0                 ; patched by QTERM initialization
        mov a,m  ; 7 T
        inx h  ; 6 T
        mov c,m  ; 7 T
        inr c  ; 4 T
        cmp c  ; 4 T
        jrz done  ; 12 taken / 7 not taken T
        mov m,c  ; 7 T
        inx h  ; 6 T
        mvi b,0  ; 7 T
        dad b  ; 11 T
        lxi b,port65  ; 10 T
        inp a  ; 12 T
        mov m,a  ; 7 T
done:   mov a,d  ; 4 T
        sta 0ff00h  ; 13 T
        pop d  ; 10 T
        pop psw  ; 10 T
        pop b  ; 10 T
        pop h  ; 10 T
        jmp 0                   ; patched with the preceding IRQ vector
```

</td></tr></tbody>
</table>

On a received-byte path with space in the ring, the original hook costs **218 T**, the new one **286 T**: **68 T added** for DE preservation and mapping. Empty/full paths also add the same mapping overhead. The fixed-slot address prevents instruction-fetch corruption under bank 0; banking only the queue would not be enough. This fixes SUBMIT layouts where the ring is DFDC or the hook itself falls below E000.

The guest calls the shipped hook from both banks with I/O visible/hidden and a deliberately banked ring, checks bytes, registers, DI and mapping. The old hook fails that banked-ring regression. Functional QTERM exchanges and a separate BDOS AUX byte pass at all three ports and both hardware profiles, including TPA60/GeoRAM combinations. The acknowledged nine-byte loopback is not a continuous-stream throughput result. Unpaced echo did not complete with either original or fixed QTERM on the same reference disk; it remains an open test-harness/serial finding.

## 18. Shipped REU fix: stop a MULTIO DMA at its 512 KiB boundary

**Status: unconditional in the production REU driver.** [Source](../bios/CXRAMDSK.ASM), [physical-memory regression](../tests/reu_boundary.py), [guest](../tests/REUBOUND.ASM). This safety check was exposed by RAMBIG under ZCCP on a 1 MiB REU. It is not a speedup.

Expanded REUs latch the upper five bank bits; DMA increments only the lower 19. One large transfer across 7FFFF→80000 wraps within the old 512 KiB window and can overwrite its directory. Both reads and writes can wrap symmetrically, hiding the error in a round-trip-only test. [VICE hardware model and Ultimate/Chameleon note](https://github.com/VICE-Team/svn-mirror/blob/main/vice/src/c64/cart/reu.c)

<table>
<thead><tr><th>Before, master</th><th>Shipped boundary guard</th></tr></thead>
<tbody><tr><td>

```asm
RMlength:
        mov     e,a  ; 4 T
        lhld    @dma  ; 16 T
```

</td><td>

```asm
RMlength:
        mov     e,a  ; 4 T
        ; REU DMA increments only the low 19 address bits, even on larger
        ; cartridges. End this group at the next 512 KiB boundary; later
        ; BIOS calls transfer the remaining pages with their own addresses.
        dcr     a  ; 4 T
        jrz     RMcountready  ; 12 taken / 7 not taken T
        lhld    @trk  ; 16 T
        mov     a,h  ; 4 T
        ani     7  ; 7 T
        cpi     7  ; 7 T
        jrnz    RMcountready  ; 12 taken / 7 not taken T
        mov     a,l  ; 4 T
        add     e  ; 4 T
        jrnc    RMcountready  ; 12 taken / 7 not taken T
        ora     a  ; 4 T
        jrz     RMcountready    ; ending exactly at the boundary is safe
        mov     a,l  ; 4 T
        cma  ; 4 T
        inr     a  ; 4 T
        mov     e,a  ; 4 T
RMcountready:
        lhld    @dma  ; 16 T
```

</td></tr></tbody>
</table>

The group is clipped to the number of 256-byte pages before the boundary. `@cnt=1−E` then accounts only for those pages; subsequent BIOS sector callbacks transfer the rest at their explicit addresses. No disk-format change is required. The extra guard costs **16 T** for one page, **57 T** for a group outside the final 64 KiB of a 512 KiB window, **72 T** near that window's end without crossing, **83 T** when ending exactly at the boundary, and **94 T** when clipping a crossing group. These are added nominal costs before the unchanged DMA code, not DMA times.

The new guest writes and reads 16 KiB across both 512 KiB and 1 MiB on a 2 MiB REU, then inspects physical bytes and the directory. It reproduces corruption before the fix and passes on standard/expanded. The linked-image assertion verifies all four short-branch destinations in the new guard. All eight REU sizes, legacy/reserved mounts and the full large-cache copy pass. Post-fix 512 KiB direct-BIOS 16 KiB writes measure singles/MULTIO **390,999 / 352,672** cycles standard and **390,947 / 352,415** expanded. Those measurements have no matched pre-fix workload pair and are not an incremental speedup claim. [Post-fix benchmarks](ram-cache.md#verification)

## 19. Shipped reserved-volume recognition when REU MOVE is off

**Status: unconditional in the REU driver; acceleration remains opt-in.** [Source](../bios/CXRAMDSK.ASM). A ` C128MOVE  ` label must still be recognized after returning to an ordinary image. Otherwise disabling a performance feature could reinitialize the directory or expose its reserved tail as file space.

<table>
<thead><tr><th>Before, master</th><th>Shipped recognition</th></tr></thead>
<tbody><tr><td>

```asm
checkext:
        lxi     h,@buffer  ; 10 T
        lxi     d,extlabel  ; 10 T
        call    matchlabel  ; 17 + callee T
        jrnz    no$match  ; 12 taken / 7 not taken T
```

</td><td>

```asm
checkext:
        lxi     h,@buffer  ; 10 T
        lxi     d,move$signature  ; 10 T
        call    matchlabel  ; 17 + callee T
        jrnz    checkold  ; 12 taken / 7 not taken T
        mvi     a,1  ; 7 T
        sta     move$layout  ; 13 T
        jr      checkindex  ; 12 T
checkold:
        lxi     h,@buffer  ; 10 T
        lxi     d,extlabel  ; 10 T
        call    matchlabel  ; 17 + callee T
        jrnz    no$match  ; 12 taken / 7 not taken T
```

</td></tr></tbody>
</table>

`setsize` also subtracts `512 / 2^BSH` allocation blocks from the full-capacity DSM when `move$layout` is set; 512 is the 64 KiB reservation in 128-byte units. For 512 KiB with BSH=4, that removes 32 two-KiB blocks (DSM 255→223). With MOVE disabled this consumes no scratch DMA and preserves the existing reserved format. Fresh disabled builds still initialize a full-capacity volume. Label matching and the BSH-dependent shift are mount-time variable work; no before/after elapsed-time saving is claimed. Both flag values pass legacy/full-capacity and reserved-label readback with patterned tail memory.

## 20. Shipped host build check and non-BIOS branch changes

The RMAC diagnostic filter now rejects address-prefixed errors such as `U01A5 320000`, which had survived the earlier plain-error filter. This is host validation, with no C128 instruction-cycle cost. The original bad UART prototype results were discarded. New `make family` and RAM-cache scripts, D81 applications, terminal installations and benchmark fixtures are packaging/test changes; they do not activate any research patch. The ROM source/test deletion is a move to the independently maintained companion repository, not a disk-BIOS speedup. [Complete branch scope and merge checklist](bios-optimization-review.md#what-merging-this-branch-actually-changes)

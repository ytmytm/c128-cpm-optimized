# CP/M CPU handoff and physical startup investigation

On Maciej's 256 KiB SRAM C128, the project's standard and expanded disks reset to C128 BASIC or hang just after the BIOS banner. The setup has internal banks 2/3, a SwiftLink-compatible ACIA permanently at $D700, an Ultimate running firmware 3.11 as boot device 10, SD2IEC at 8 and no device 9. Both REU-enabled and REU-disabled attempts fail. Both stock and patched C128 ROMs show the failure. Maciej supplied a working BIOS R6 D71 privately for comparison. Its full disk image is byte-identical to the historical attic/c128cpm/cpm+128-biosr6.d71, with SHA-256 d7ff40c0b5e02f207dc1b613b80c44c9abfc2e052e217f47ecffce640ddaf44d.

The working R6 image and the generated standard/expanded images contain byte-identical CCP.COM files. Their CPM+.SYS load maps differ. R6 has common BIOS at $F000 and banked BIOS at $CA00, with resident/banked BDOS at $EA00/$9C00. Standard has BIOS at $EF00/$C400 and BDOS at $E900/$9600. Expanded has BIOS at $EF00/$C300 and BDOS at $E900/$9500. All report a 58K TPA. This comparison identifies different BIOS builds and allocations, without establishing the cause of the hardware failure. The reference disk remains in the Git-ignored private-roms directory.


The most relevant differences from that R6 baseline are the FastCPM CPU handoff and console changes, subsequent changes preserving interrupt state during port reads, RAM IRQ/NMI vectors, RAM-disk initialization and boot-device selection. The new BIOS initializes the 8502 and installs its interrupt vectors after printing the banner, before returning to the drive-initialization loop. That loop precedes the first CCP file read. Consequently a stop without further disk activity can occur before loading CCP.COM. The physical $D700 ACIA is present even in a build made with ACIA=n, which selects no ACIA driver. Its presence alone does not establish that it caused the failure.

The inter-bank XMOVE comparison disabled exactly five bytes at the fast-path entry and preserved all addresses. It did not change CCP backup/reload, which uses a separate 4 KiB/8 KiB common-memory switch. Both mechanisms therefore need to be distinguished during further fault isolation. At this stage the hardware startup cause was unresolved; the later 1 MHz return fix and hardware confirmation are recorded below.


Maciej clarified that the working R6 image boots from SD2IEC on IEC 8, while the failing integrated images were booted from the Ultimate on IEC 10. The R6 loader requires unit 8. These runs differ in both BIOS version and boot device. A same-device comparison with the integrated standard D71 on SD2IEC unit 8 is still required before attributing the failure to the common BIOS startup code or the Ultimate/unit-10 path.


Maciej also confirmed the physical C128 uses SRAM with random power-on contents and that the integrated standard D64 and D71 fail from SD2IEC at unit 8 too. The boot device is therefore insufficient to explain the failure. A standard D71 boot with VICE per-byte random initial RAM and an emulated ACIA at $D700 completed PROFILE.SUB. This does not reproduce the physical SRAM failure.

Temporary startup-trace images were built in build/boot-trace and later removed during build cleanup. They retain the normal XMOVE and insert console markers after the banner (A), before/after 8502 initialization (B/C), after general initialization (D), before/after each disk initialization (E/F), before loading CCP (G), and after loading/backing up CCP (H). The standard trace D71 completed startup with randomized RAM and ACIA at $D700 in VICE. Its exact source patch accompanies the generated images. Normal source and images were restored after building it. The diagnostic inserts output and changes code placement, so its physical result must be distinguished from the uninstrumented build.


On the physical machine the startup trace stops at B and never reaches C. This brackets the first call to ?fun65 with command 0. No disk driver has been initialized and no CCP read has started at that point. The bracket includes the software RS-232 busy wait, MMU low-page changes, the 8502 command dispatcher, initialization of its interrupt vectors, enabling the KERNAL, KERNAL CLALL, and switching back to the Z80. It does not yet identify which of those operations failed.

A second temporary image was built in build/cpu-trace, later removed during cleanup. It added Z80 checkpoints B1 through B5 and direct VDC markers a through e from the 8502. It preserves the stack-free processor-port exit and omits HELP.HLP to leave space for the larger system file. Its D71 completed startup with per-byte random initial RAM and an emulated ACIA at $D700 in VICE. The subsequent successful hardware comparison is recorded below.


Maciej reports modified CPU-port $00/$01 defaults on the same 256 KiB SRAM machine. Binary inspection of both private ROM files later established that they are identical. In both C128 regions, the LDA immediate before STA $00 at logical addresses $E13C and $E24F loads $07, replacing the stock $2F. The neighboring initialization writes $E3 to $01 in both the stock and private ROM. The hardware role of the changed DDR bits remains outside this binary comparison. In the first 8502 initialization, both the working R6 source and the current source enable KERNAL by writing zero to MMU $FF00. Neither en$kernal routine sets the CPU DDR or data port. The current driver's command 13 reads $00/$01, while command 14 writes explicitly supplied values. A dependency on the modified port state is therefore plausible, but the shared en$kernal code and successful R6 boot do not identify it as the cause. The CPU trace brackets entry into the 8502, enabling KERNAL and CLALL without forcing stock CPU-port values.


### Private ROM and The Servant regression setup

The Servant 4.85 is pinned to ytmytm/c128-theservant-sd2iec commit b2dabdba8923b5b92277089dd20a71ed806589ca. Its 32 KiB function ROM has SHA-256 3b503af367d81f28494c68432e7eb40a533998e2b8c326f04bbecac0847495ac. The test target downloads this public binary and verifies its digest. The owner's 64 KiB ROM stays in private-roms and is split only in temporary test storage. Each 32 KiB half supplies C64 BASIC, C64 KERNAL and the 16 KiB C128 editor/Z80/KERNAL image. [Servant source](https://github.com/ytmytm/c128-theservant-sd2iec/tree/b2dabdba8923b5b92277089dd20a71ed806589ca)

Run make test-servant, with PRIVATE_ROM64 and SERVANT_ROM overrides available. The test covers standard and expanded D71 images on IEC 8 and 10 for each private ROM half, with four RAM banks, per-byte randomized power-on RAM and an ACIA at $D700. It executes both the original menu boot handler and Return followed by BASIC BOOT or BOOT U10. The monitor supplies a raw key index after Servant's keyboard scanner and feeds the BASIC command through the C128 keyboard buffer at its first CHRIN. This exercises the original handlers and CPU/MMU transitions while bypassing physical keyboard scanning. Each run must execute DONE.COM from PROFILE.SUB.

All 16 private-ROM/Servant D71 startup combinations passed in VICE x128 3.8 r44935 on 2026-12-01, with the REU disabled. This reproduces the modified DDR and function-ROM startup paths but does not reproduce the physical failure between checkpoints B and C.


### Return from the first 8502 initialization

The physical CPU trace reaches B1, B2 and B3, and the 8502 writes the lowercase marker e. The software RS-232 wait therefore completed, and the 8502 returned from KERNAL CLALL. B4 has not appeared. This brackets the failure to the return from the initialization handler, the BIOS exit sequence, the CPU switch, or execution of the first Z80 trace after the switch. Because B4 itself invokes console output, its absence alone does not prove that the Z80 never resumes.

The R6 baseline does not force the 8502 to 2 MHz on each command entry. FastCPM added this behavior. A temporary comparison image was built in build/exit-1mhz and added LDX #0 / STX $D030 immediately before the final JMP $FFD6 back to Z80. It retains the normal entry speed selection, MMU setup, interrupt handling and XMOVE. Both its D64 and D71 booted in VICE with the private ROM, Servant's menu boot, randomized RAM, four RAM banks, a 16 MiB REU and ACIA at $D700. The subsequent hardware result and production integration are recorded below. The temporary comparison files were removed after integration.

### Alternative emulator startup checks

The startup harness now supports Kernal64 1.9.0 (October 15 2026) and Z64K v3. Run make test-startup-kernal64 KERNAL64_LIB=/path/to/kernal64/lib or make test-startup-z64k Z64K_JAR=/path/to/Z64K.jar. The Python entry point tests/alt_startup.py also accepts --profile expanded, --bank 1 and --media d71. Default media is D81. Each run extracts the C128 ROM from the local private image, installs Servant 4.85 and selects four RAM banks. The guest must write a four-byte completion signature from a transient executed by PROFILE.SUB.

The harness modifies a temporary copy of Servant's key decoder to select option 0 without modifiers and executes its original boot handler. Kernal64 receives the function ROM through its MMU API before cold initialization. Its command-line NORMAL loader reports a Scala MatchError, and installing it through an extra hard reset can disturb the early VDC initialization. Z64K receives the two function-ROM arrays through its ROM API, since its command-line handling did not load the supplied VICE -intfrom path. Four banks are selected explicitly with setRamMask(3). A run with its default RAM mask cannot validate the expanded image.

Kernal64 completed the standard and expanded D71/D81 runs. Z64K completed standard and expanded D81 runs and the expanded D71 run after explicit four-bank configuration. These checks use the modified C128 DDR initialization and Servant's original boot handler. The alternative-emulator harness currently uses the native emulator RAM initialization, with REU and ACIA disabled. The randomized-RAM, REU and D700 checks above were performed in VICE. The observed physical failure has not been reproduced by these checks.


### Hardware-confirmed CPU return fix

Maciej confirmed that the uninstrumented standard D64 and D71 from the 1 MHz exit experiment both boot on the previously failing physical machine. These images retain the accelerated inter-bank XMOVE. The production BIOS now includes the same LDX #0 / STX $D030 immediately before JMP $FFD6. Its standard CPM+.SYS is byte-identical to the successful comparison image. The expanded profile includes the same shared 8502 exit change. This establishes a working return-speed requirement for the reported machine, without identifying the underlying electrical or CPU-clock timing mechanism.

The 8502 still selects 2 MHz on ordinary command entry and 1 MHz for REU commands. All exits, including the stack-free processor-port read used by CAPS LOCK, select 1 MHz before returning to Z80. The regression guest deliberately sets $D030=1, exercises the DI port-read path, and checks bit zero after return. It also sets 2 MHz inside an ordinary 8502 user function, exercises RAM BRK/NMI vectors and checks the exit speed. The added assertion fails against the old BIOS and passes for both rebuilt profiles.


The production fix passed make test for standard, expanded and expanded without REU, make test-interrupts on both hardware profiles, make test-multio, the nine default D64/D71/D81 boots on units 8/9/10, and the QTERM/BDOS AUX loopback suite with ACIA at $D700. The 20 KiB before/after benchmark differences were below 0.01% for console output and both reads. [Measured workload](performance.md#cpu-return-at-1-mhz)


After the production rebuild, Maciej confirmed that the current expanded-d700 boot images also work on the physical 256 KiB SRAM C128 with modified CPU-port defaults, The Servant and the permanent SwiftLink-compatible ACIA at $D700. This confirms the production images following the earlier successful standard D64/D71 comparison. The accelerated XMOVE is enabled. The temporary diagnostic images were removed from build after the fix was integrated.

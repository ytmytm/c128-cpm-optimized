# Working on the C128 BIOS

- Treat the nested historical checkout `attic/c128cpm/` as read-only. Build from the top-level Makefile. The standalone build uses the archival disk in `assets/`.
- Keep BIOS text sources in LF. The build stages uppercase CP/M names, CRLF and a CP/M EOF byte for the original assemblers. Preserve the bytes of COM, SPR and D71 files.
- After changing a drive vector, DPB, MMU mapping or GENCPM allocation, run both hardware profiles. A successful GENCPM or an A: prompt alone cannot detect aliased banks. The expanded test copies different files through M: and N: and checks the returned bytes.
- For performance changes, run `make benchmark`. Record the emulator revision, drive model, screen mode, workload and emulated cycles. Compare cold and repeated operations separately. The sibling 1581 tests use addresses from the May 1987 binary. Lookup symbols again before reusing a breakpoint in a rebuilt BIOS.
- After changing MFM login or sector translation, run `make test-formats D81=...`. The test boots a fresh emulator to read each work disk after writing it. A valid empty directory alone can hide an incorrect side or sector mapping.
- For ACIA changes run `make test ACIA=y ACIA_ADDR=...` at each affected address. QTERM uses a relocated receive hook while BDOS AUX uses the polled BIOS driver. The guest test sends a distinct byte down each path.
- For boot-loader changes run `make test-boot`. A successful loader banner precedes the BIOS handoff to A:. The test executes a transient from the selected unit.
- For persistent RAM disks verify that first boot updates only the signature and directory, then cold-boot a recognized cartridge and verify a multi-bank file through a separate disk. Run `make test-georam`.
- For REU geometry changes run `make test-reu`. VICE models an unmapped region on the 256 KiB 1764, and a file in low RAM alone cannot validate a multi-megabyte DPB. For CPU handoff changes run `make test-interrupts` and `make test-multio`.
- When adding or changing a shipped fix or improvement, update [the improvements register](docs/improvements.md) in the same change. Record the upstream author, release, report or project finding, the local implementation and its verification. Identify experiments and reference disks separately.
- For VDC ROM or memory-layout changes, run `make test-z64k-vdc Z64K_JAR=/path/to/Z64K.jar`. Use Z64K for display correctness and timings. Compare rendered VDC pixels for scanout changes and guest VRAM readback for block operations. Record emulator and VDC memory size with the result.

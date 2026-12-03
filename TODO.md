# Pending work

## System disks

- [x] Ship the corrected QTERM and INITACIA on ACIA-enabled D71 and D81 images; verify that every D71 file survives D81 packaging byte for byte.
- [ ] Enrich D81 with a useful toolkit, using a separate D81 additions list while retaining the shared D71 core. Current D700 builds have 468–470 KiB free and 88 free directory entries. Budget both bytes and directory extents: user areas share the same 128-entry directory.
- [ ] Select and verify editor, debugger/disassembler, archive, search and checksum tools. The XmikeX disk provides candidates including VDE, SSED, SUPERZAP, TEDMON, ZDT12+, GREP, DIFF and archive utilities. Check dependencies, terminal setup and redistribution terms before including them. Some Z-System utilities may need an environment supplied by ZCCP.
- [ ] Consider an optional development toolkit with MAC/RMAC/LINK and system-generation tools. Preserve our corrected QTERM, INITACIA, FORMAT81 and DISKINFO when importing tools from reference disks. Check all ACIA address variants and directory capacity after additions.

## Application compatibility

See [the inventory and current results](docs/application-testing.md).

- [x] Run BASIC-80 5.21 with synthetic arithmetic and file write/readback on standard/expanded profiles, with 58 and 60 KiB TPA, using the original ROM.
- [ ] Turbo Pascal 3.00A: compile and execute a synthetic program, verify file I/O and exercise compiler/message overlays and error reporting.
- [ ] dBASE: create a synthetic database and index; append, update, order and reread records. Establish the exact application version.
- [ ] WordStar 3.00: check terminal configuration, edit/save/reopen a synthetic document and exercise cursor movement, status lines, scrolling and overlays with a larger document.
- [ ] Identify and exercise TE_C128; also evaluate VDE and SSED from the XmikeX reference.
- [ ] Extend the application matrix to the two hardware profiles and both TPA layouts, with REU off/on and M:/N: workloads where relevant. Check persistence and bytes after returning to CP/M, not just an application banner.
- [ ] Add representative application performance workloads. Separate cold and repeated operations and record emulator revision, drive, display mode and emulated cycles. Release headline speedups need the identified unmodified Commodore CP/M 3.0 baseline with original ROM.

Keep archival disks unchanged. Run applications from temporary copies and generate fresh test data; do not copy personal databases or documents into fixtures or published images. Application testing does not by itself establish permission to redistribute the binaries.

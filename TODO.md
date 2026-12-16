# Pending work

## System disks

- [ ] Detect missing internal banks before expanded initializes N:. The [128 KiB probe](tests/bank23_absent.py) currently stops at the unconditional directory read. Update it to check safe handling when a guard is implemented.

- [x] Ship the corrected QTERM and INITACIA on ACIA-enabled D71 and D81 images; verify that every D71 file survives D81 packaging byte for byte.
- [x] Add an explicit D81 toolkit list: Turbo Pascal, WordStar, MBASIC and a tool guide. D700 builds retain 60–62 KiB and 47 free directory entries. User areas share the same 128-entry directory.
- [x] Curate seventeen additional XmikeX utility files for text, checksums, archives, uuencoding and Commodore/MS-DOS transfer. Preserve project BIOS/loader/serial/disk fixes. Omitted tools stay available on the original XmikeX disk; do not make a second project tools disk.
- [x] Verify text processing, checksum output, stored ZIP extraction and PMA/uu round trips with both hardware profiles and both command processors.
- [ ] Extend [release checks](docs/release-testing.md) beyond VDE edit/save and SUPERZAP directory listing to sector editing, additional archive methods and actual RDCBM/TRANS128 media transfers.
- [x] Include DIFF 3.0 conditionally on ZCCP-enabled D81 images; verify identical files and differing offsets on standard/expanded hardware. The existing ZCCP supplies ZCPR 3.3 compatibility.
- [ ] Consider an optional development toolkit with MAC/RMAC/LINK and system-generation tools. Preserve our corrected QTERM, INITACIA, FORMAT81 and DISKINFO when importing tools from reference disks. Check all ACIA address variants and directory capacity after additions.

## Application compatibility

See [the inventory and current results](docs/application-testing.md).

- [x] Run BASIC-80 5.21 with synthetic arithmetic and file write/readback on standard/expanded profiles, with 58 and 60 KiB TPA, using the original ROM.
- [x] Time Turbo Pascal 3.00A compiling and running a synthetic program with file I/O on stock CP/M, reference ZPM and our BIOS.
- [ ] Extend the Pascal workloads to compiler error messages and larger overlay-heavy programs.
- [ ] dBASE: create a synthetic database and index; append, update, order and reread records. Establish the exact application version.
- [x] Configure WordStar 3.00 for ADM-31 and time loading, editing and saving a 100-line synthetic document on all three systems.
- [ ] Add WordStar cursor/scrolling macros and larger documents.
- [ ] Identify and exercise TE_C128; extend VDE coverage and evaluate SSED from the XmikeX reference.
- [ ] Extend the application matrix to the two hardware profiles and both TPA layouts, with REU off/on and M:/N: workloads where relevant. Check persistence and bytes after returning to CP/M, not just an application banner.
- [x] Add timed BASIC-80 file I/O, Pascal compile/run, WordStar edit/save and TYPE console workloads against the identified Commodore and ZPM references.
- [ ] Extend representative application performance workloads. Separate cold and repeated operations and record emulator revision, drive, display mode and emulated cycles. Release headline speedups need the identified unmodified Commodore CP/M 3.0 baseline with original ROM.

Keep archival disks unchanged. Run applications from temporary copies and generate fresh test data; do not copy personal databases or documents into fixtures or published images. Application testing does not by itself establish permission to redistribute the binaries.

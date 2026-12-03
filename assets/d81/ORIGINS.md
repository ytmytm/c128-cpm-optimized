# D81 application inputs

The project owner requested these programs on the D81 system disk. The build reads the explicit file list in `manifest.json`; this directory is not imported wholesale. COM/OVR/MSG/DTA input bytes are preserved and checked against the manifest. Personal Pascal sources, databases and WordStar documents are excluded.

- **Turbo Pascal 3.00A**, Borland, 1985: compiler, overlays, messages, TINST and TLIST extracted from the owner's `attic/c128cpm/turbo.d64`.
- **WordStar 3.00**, MicroPro, 1981: WS.COM, WSMSGS.OVR, WSOVLY1.OVR and MAILMRGE.OVR extracted from `attic/c128cpm/ws.d64`.
- **Microsoft BASIC-80 5.21**, Microsoft, 1977–1981: MBASIC.COM from XmikeX's [ZPM3 BootDisk V6.2b](https://csdb.dk/release/?id=171699), supplied locally as `attic/zpm3.16mREU.zip`. Original D81 SHA-256: `e2655a19c3acbbed7855edaf9d439b8c1686c231d10a45e8608c40564bf50235`.
- **README.TXT**: original project guide. Stored as ASCII/LF, packaged with CRLF and a CP/M EOF marker.

The builder applies two checked installation deltas in memory. The original executable inputs remain intact:

- `turbo-terminal.json` records the output of the archived TINST.COM: screen installation 15, Lear-Siegler ADM-31, unchanged terminal definition, 2 MHz delay setting. The archived compiler was configured for ANSI.
- `wordstar-terminal.json` records the C128 ADM-31 terminal installation, replacing the archived Spectrum +3 VT52 settings. It selects ESC = cursor addressing, ESC T erase-to-end-of-line, ESC R/E delete/insert line, ESC )/( highlighting and ESC * initialization/exit clear. Extra terminal delays are zero because the BIOS completes VDC operations synchronously. The fields are documented in MicroPro's [WordStar 3.0 Installation Manual, May 1981, Appendix E](https://altairclone.com/downloads/manuals/WordStar%203%20Installation.pdf); the matching control codes are in `bios/CXEM.ASM`.

The performance harness also makes temporary input adapters for Turbo Pascal and WordStar. These adapters are never shipped: they supply deterministic keys while retaining normal output, overlays, compilation, editing and disk I/O. Their hashes are recorded separately in benchmark results.

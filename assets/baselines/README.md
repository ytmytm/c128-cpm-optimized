# Performance reference systems

`manifest.json` identifies the original downloaded disk images, their source URLs and SHA-256 values. The test verifies these bytes and boots disposable copies. It does not rebuild or replace their BIOS, BDOS or command processor.

- `stock-1581.d81`: official Commodore CP/M 3.0, 28 May 1987, image 622-5002336 from the Zimmers archive.
- `zpm.d81`: the independent `Commodore_ZPM_System` distribution from the Zimmers CP/M system archive. This is the reference ZPM system used in the comparison; it is distinct from XmikeX's 16 MiB REU boot configuration.

The same application D81 on unit 9 is used for each operating system. The native reference boot disks remain on unit 8. This retains the original systems while matching application bytes, disk layout and drive hardware.

`application-readme-2026-12-03.txt` preserves the guide used for the published application benchmark. The harness converts it to CP/M CRLF/EOF and validates the original application's file set against the recorded result hashes. Later release-toolkit additions are excluded from that benchmark's application disk.

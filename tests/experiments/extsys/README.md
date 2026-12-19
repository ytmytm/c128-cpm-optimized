# The C128 EXTSYS serial disk

The [28 April 1986 CXEXT module](https://github.com/ytmytm/c128cpm/blob/ea765e4fe82b642e70150e95e604432875f88224/cpm/cxext.asm) describes a way to bring up CP/M before local I/O was ready. The archived May 1987 tree still has the conditional code. `EXTSYS` defaults to false. The Winchester R6 version dated 6 May 1989 leaves H: empty, as does [our BIOS](../../../bios/CXEXT.ASM). Changing the surviving constant in CXEQU.LIB alone cannot restore the driver.

The C128 initiates each operation. A host can supply a disk image and a terminal over one 6551 link. CP/M on the C128 owns the filesystem. The protocol carries no filenames, drive IDs or locking operations. Use a single writer per image.

## Wire format inferred from the client

The original code programs command 0Bh and control 1Fh for 19200 8N1 with a standard 6551 clock. A double-clock SwiftLink needs a different divisor. Command letters are ASCII. All other fields are raw bytes. Only the 128 data bytes enter the additive checksum, modulo 256.

| Request | Host reply |
| --- | --- |
| `I` | One keyboard byte, zero if none |
| `O` + character | Echo that character |
| `R` + track + sector | 128 bytes followed by their checksum |
| `W` + track + sector + 128 bytes + checksum | One status byte, zero for success |
| CR during resynchronization | A period, then echo the BEL sent with `O` |

The DPB describes IBM 3740 single density. Tracks 0–76 each contain 26 sectors numbered 1–26. A flat physical-order image is 256,256 bytes. The byte offset is `128 * (26 * track + sector - 1)`. The client supplies a skew table starting 1, 7, 13, 19, 25, 5. Applying it again on the host would address the wrong sectors. CP/M reserves two tracks and uses 243 whole 1 KiB blocks, including two for 64 directory entries.

The client tries a transfer up to ten times on checksum or status failure. Its character waits and resynchronization have no timeout. A disconnected server could stall CP/M indefinitely.

## Local experiment

Run from the project root with the historical checkout at `attic/c128cpm`.

```sh
make build/RunCPM
python3 -B tests/experiments/extsys/probe.py
```

[probe.py](probe.py) stages the archived sources in a temporary directory. RMAC assembles the disabled module. Enabling EXTSYS exposes `E00F0` on a DCX instruction whose comment begins with a colon. Fixing the comment permits assembly but both status routines still load the port address into HL, destroying the DMA pointer. Loading BC directly with `LBCD usart$adr` preserves HL.

[PROBE.ASM](PROBE.ASM) runs the extracted disk and polling routines under RunCPM with scripted port reads, captured writes and ordinary RAM in place of MMU registers. The guest writes track 2 sector 7 and reads it back into a separate buffer. The read response is predetermined so a failed write cannot mask a read error.

| Temporary source | RMAC | Outgoing W and R frames (135 bytes) | Read DMA (128 bytes) |
| --- | --- | --- | --- |
| EXTSYS enabled | E00F0 | — | — |
| Comment fixed | Pass | Mismatch | Mismatch |
| Comment and both status routines fixed | Pass | Match | Match |

This tests the Z80 transfer loops with a ready port. It does not test a CP/M login, a real serial link, timing, MMU switching, retries or the optional console. No release disk uses this probe.

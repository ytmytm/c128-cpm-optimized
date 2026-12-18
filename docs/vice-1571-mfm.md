# Private VICE 1571 MFM fixture

[Patch](../tests/vice-1571-mfm.patch) for the VICE 3.10 tree at
`157e7449f59c871687838986c3979f5abccd2b68`. Use disposable media. The
extension of a test container does not identify its geometry. A real 1581
D81 attached to a patched 1571 would be interpreted using the wrong layout.

## Building

From the top of a clean VICE checkout containing `vice/src/drive`, use
`git apply --check /path/to/vice-1571-mfm.patch` and then
`git apply /path/to/vice-1571-mfm.patch`. Add one of the following defines
to CPPFLAGS for the build and rebuild the drive objects. The patch leaves
1571 D81 support off without the define. Optionally add
`-DVICE_1571_MFM_TRACE` for WD command traces on stderr.

| CPPFLAGS | Layout | Bytes used | Head 0 / head 1 IDs |
|---|---|---:|---|
| `-DVICE_1571_MFM=1` | IBM-8 DS | 327680 | 1–8 / 1–8 |
| `-DVICE_1571_MFM=2` | KayPro IV | 409600 | 0–9 / 10–19 |
| `-DVICE_1571_MFM=3` | Maxi 1571 | 409600 | 0–4 / 0–4 |

The optional fourth build (`bash tests/vice_1571_mfm.sh mixed`, or
`-DVICE_1571_MFM=4`) selects the layout at attach time for exchange
tests. Names containing `-maxi.d81` or `-kaypro.d81` select those layouts.
Other names select IBM-8 DS. It logs the chosen layout for each attach.
Use only disposable files and paths without those tokens in parent
directory names. This is a test convention, not format detection.

All three layouts use 40 cylinders. Store sectors in cylinder, head, ascending
sector order. Pad the container to 819200 bytes. Maxi uses 1024-byte sectors,
the other two use 512. The 1571 and 1581 continue to use separate geometries.

For the local experiments the [builder](../tests/vice_1571_mfm.sh) applies
the same patch to private copies of three C files and links against an
already built RAMBoard VICE tree. It preserves the sibling source and x128.
Its pre-existing drive RAM and WD1772 changes are separate from this patch.

```bash
export RAMEXP=/path/to/15x1-ramexp-github
for fmt in ibm kaypro maxi; do
    bash tests/vice_1571_mfm.sh "$fmt"
done
```

The binaries are `build/mfm/x128`, `build/mfm/kaypro/x128` and
`build/mfm/maxi/x128`. See [guest tests](zpm3-mfm.md) for image creation.

## What is modelled

The fixture admits a D81 on a 1571, follows VIA head and stepper position
for WD transfers and assumes the motor is spinning. Address marks, their
CRC and writeback all use the same sector IDs, including the buffered head
on a side change. Normal drive ROM code handles the Burst protocol.

DOS 310654-05 starts a read command $88 for verification before the WD
model has finished the low CRC byte of WRITE SECTOR. The observed WD
state was type 2, step 11, count 2. At this point the payload and CRC high
byte had reached the track. Changing only the first byte of a KayPro sector
gave CRC $3EE3, while the track contained $3E2E with the old low byte.
The independent read returned $A9. The patch completes that pending CRC byte
before switching commands. It leaves missing payload, FORCE INTERRUPT, read
CRC checks, drive status and the physical change latch alone. This is a
timing approximation for this test fixture. It does not validate WD timing,
door sensors or write protection on hardware. Reboot for each case. Snapshot
restore was not tested.

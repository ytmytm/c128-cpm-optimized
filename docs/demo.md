# C128 CP/M VDC demo

![C128 CP/M boot, REU, Pascal, WordStar and SwiftLink](images/c128-cpm-demo.gif)

Eight actual VICE VDC captures, three seconds each, looping:

1. D81 startup with a 512 KiB REU.
2. `DIR` showing the application toolkit.
3. `SUBMIT RAM512` loading tools into M: and setting the search path.
4. `DISKINFO M:` reporting the REU disk.
5. A short source file in the Turbo Pascal editor.
6. The same program compiled and executed.
7. WordStar displaying and editing a sample document.
8. QTERM sending `ATDT5550128` through the D700 ACIA.

The modem is an offline Hayes simulator: it records actual ACIA transmit bytes and replies locally. No external connection or telephone call is made. The Pascal source and WordStar document are synthetic demo files added to a disposable disk copy. Application binaries and BIOS keyboard routines are unmodified; the capture script feeds matrix/modifier entries into the normal BIOS keyboard queue.

## Reproduce

Install VICE x128 with C128/drive ROMs and Python Pillow (`python3-pil` on Debian/Ubuntu), then run:

```sh
make demo-gif
```

This builds the standard D700 disk if necessary and writes the public GIF to `docs/images/c128-cpm-demo.gif`. Individual PNGs, text dumps, emulator log, serial transcript and capture metadata remain in `build/demo-gif/`. The source disk is never modified. The images use the VDC's own palette and pixels, with nearest-neighbor vertical scaling for the 80-column display's pixel aspect. No emulator windows, VIC-II captures or added text overlays are included.

The capture uses VICE's original C128 ROM by default; `TEST_ROM=/path/to/U35.bin` on the Make command selects an explicit ROM. The published GIF was recorded with original U35 318020-05. To select a ROM and keep a separate result:

```sh
python3 -B tools/demo_gif.py build/standard-d700.d81 \
    --rom /path/to/U35.bin --output build/demo-gif-other-rom \
    --gif build/demo-gif-other-rom.gif
```

This slideshow demonstrates the system; its three-second holds are not benchmark timings. [Performance measurements](bios-optimization-integration.md) are recorded separately. GitHub Actions remains build-only and does not record the demo.

## Capture verification

Recorded with VICE x128 3.8 SVN r44935, PAL C128, 16 KiB VDC, a true-drive 1581 on unit 8, 512 KiB REU and SwiftLink-compatible ACIA at D700. The complete sequence also passed with the companion optimized ROM; that separate GIF remains in the local build directory.

| ROM | SHA-256 |
| --- | --- |
| Original U35 318020-05 (published GIF) | `64ed21ad31da2840aa90eab70c6ed4731f63268a1b3c5cf85273e28d6cfa6d4d` |
| Companion optimized U35 | `bf0816574b09cd28b4131b6121e1042dc9695b33f7a5e7e8d1dd5413fd9e11a1` |

Both captures show the Pascal result `5 squared = 25`, the edited WordStar text, and the modem's complete `NO CARRIER` reply. Both serial transcripts contain `AT\rATDT5550128\r`. The GIF contains eight frames of exactly 3,000 ms each; its decoded frames match the source VDC PNGs. The capture tool enables monitor display refresh so warp-mode frame skipping does not leave an earlier screen in the screenshot.

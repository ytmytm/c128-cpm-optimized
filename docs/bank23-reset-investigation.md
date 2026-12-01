# Reset reported while filling N:

Status: **physical-machine report remains open; no BIOS fix established**.

The owner reported one reset during `PIP N:=A:*.*[R]` from a D71, probably the
expanded D700 build. REU was disabled, the machine has four internal RAM banks
and a SwiftLink at D700. The last copied filename was not recorded. This report
is separate from the previously fixed startup CPU-speed problem.

## Expected result

N: has 128 KiB total, with two 1 KiB blocks reserved for its directory. The
system D71 contains more files than its 126 KiB data capacity. PIP should copy
files until allocation fails, report `DISK WRITE NO DATA BLOCK`, and return to
CCP. A reset is not the expected disk-full behavior.

In the current unmodified-source expanded and expanded-D700 builds, VICE reaches
that error while copying CONF.COM, leaving PIP's incomplete CONF.$$$. Its queued
DONE.COM then executes, proving that CCP can load and run another command.
This does not establish which file was involved in the physical reset.

## MMU hypothesis

CPU addresses FF00–FF04 select MMU registers even with ROM hidden. A normal
linear store through that range would be dangerous. However, the N: driver
does not linearly address its physical RAM pages at those CPU addresses:

* `CXRAM23D.ASM` passes a page number and bank selector to the 8502 driver.
* `FAST8502.ASM` saves the page-one mapping and stack pointer, disables IRQs,
  maps page one to the selected bank-2/3 page, and transfers using PHA/PLA.
* The CPU stack accesses remain in 0100–01FF, including when the physical RAM
  page is FF. The driver restores the page mapping before restoring its stack.

The distinction between CPU address and translated RAM address matters here.
The [Commodore programmer's guide](https://www.pagetable.com/docs/Commodore%20128%20Programmer%27s%20Reference%20Guide.pdf)
describes the permanent MMU window and page-zero/page-one relocation. It is not
evidence that this particular physical machine's expansion behaves identically
to the emulators.

A VICE trace of FF00–FF04 during the D700 wildcard copy showed intentional BIOS
and KERNAL configuration stores, including the 8502 entry/exit mapping changes.
No bulk-copy instruction writing the MMU window was identified. The trace and
the successful emulator run do not exclude an expansion-specific hardware
effect or another reset cause.

The physical-RAM check verifies seven completed files occupying blocks 2–126.
PIP releases the final block, 127, when abandoning CONF.$$$, but its physical
contents still match the first 1,024 bytes of CONF.COM. Thus this workload
really writes bank 3 pages FC–FF, not merely a large file somewhere below the
MMU-sensitive boundary. The completed files also compare byte-for-byte after
copying them back through the N: driver to a separate emulated 1571.

## Emulator checks

The production BIOS sources were not changed for this investigation.
The tested expanded-D700 D71 has SHA-256
`694e87433489f8c6ee5e31ce35c62daac94ffa108cf92515731ec4e43cd4a5f4`.

| Emulator | Configuration | Wildcard command result |
| --- | --- | --- |
| VICE x128 3.8 SVN r44935 | Expanded D71, four banks, REU off | Disk-full error, subsequent transient executes |
| VICE x128 3.8 SVN r44935 | Expanded D700 D71, four banks, emulated D700 ACIA, REU off | Disk-full error, subsequent transient executes |
| Kernal64 1.9.0 | Expanded D700 D71, four banks, private ROM half 0, Servant 4.85 | Subsequent transient writes the four-byte completion signature |
| Z64K v3 | Expanded D700 D71, explicit four-bank RAM mask, private ROM half 0, Servant 4.85 | Subsequent transient writes the four-byte completion signature |

Kernal64 and Z64K use their normal RAM initialization and do not attach an ACIA
or REU in this harness. They exercise the D700 BIOS binary, private CPU-port
defaults and original Servant boot handler; they do not reproduce the attached
physical cartridge. Private ROM data remains outside Git.

## Reproduction

```sh
make test-bank23-full ACIA=y ACIA_ADDR=d700
make test-bank23-full
```

The VICE test uses disposable D71 copies and no REU. It fills N: with the exact
reported command, copies N:'s files back to a second emulated 1571, and saves
both physical RAM banks. It reconstructs the descending PHA sector layout,
checks the completed files' allocation and bytes both in physical RAM and after
PIP readback. It also checks the final block against the beginning of CONF.COM:
that block spans bank 3 pages FC–FF and may be released when PIP abandons its
unfinished file. The expected disk-full message and
execution of the final transient are required. No test formats the source image.

Alternative-emulator reproduction uses the existing private-ROM harness:

```sh
python3 -B tests/alt_startup.py kernal64 /path/to/kernal64/lib \
    --profile expanded-d700 --media d71 --fill-n
python3 -B tests/alt_startup.py z64k /path/to/Z64K.jar \
    --profile expanded-d700 --media d71 --fill-n
```

The next useful physical observation is whether the reset repeats, which exact
image was booted, and the last filename printed by PIP. If it repeats, bracket
individual file copies and the final N: allocation before changing MMU code.
Do not treat “disk full” as an explanation for a reset, or ship a speculative
MMU workaround on the basis of an emulator-only success.

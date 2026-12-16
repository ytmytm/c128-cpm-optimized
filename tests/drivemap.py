"""Verify the boot-unit swap by reading and writing all three other drives."""

import subprocess
import sys
import tempfile
from pathlib import Path

from bootmedia import boot, root

image = Path(sys.argv[1]).resolve()
unit = int(sys.argv[2])
ctools = root / 'build/ctools/ctools'
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    extra = ['-limitcycles', '900000000']
    mapping = [unit, *[8 if n == unit else n for n in range(9, 12)]]
    for n in mapping[1:]:
        data = work / f'drive{n}.d71'
        subprocess.run([ctools.parent / 'cformat', '-2', data], check=True)
        seed = work / 'UNIT.BIN'
        seed.write_bytes(bytes([n]) * 512)
        subprocess.run([ctools, data, 'p', seed], check=True)
        extra += [f'-drive{n}type', '1571', f'-drive{n}truedrive']
        # Keep the CBM signature required for GCR geometry but return to BASIC
        # from the data disk boot stub so BOOT Ux can select the system disk.
        if n == 8:
            with data.open('r+b') as f:
                assert f.read(10) == b'CBM' + bytes(6) + b'\x78'
                f.seek(9)
                f.write(b'\x60')
        extra += [f'-{n}', data]
    commands = [f'pip {dest}:from{src}.bin={src}:unit.bin[o]' for src, dest in zip('bcd', 'cdb')]
    boot(work, image, unit, 'd71', commands, extra)
    print((work / 'screen').read_bytes().decode('ascii', 'replace'))
    for src, dest in zip([1, 2, 3], [2, 3, 1]):
        name = f'from{"abcd"[src]}.bin'
        subprocess.run([ctools, work / f'drive{mapping[dest]}.d71', 'g', name], cwd=work, check=True)
        assert (work / name).read_bytes() == bytes([mapping[src]]) * 512, mapping
    print('A through D', mapping, 'verified via PIP')

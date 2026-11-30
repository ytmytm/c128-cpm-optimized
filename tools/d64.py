"""Build a single-sided C128 system disk using the selected D71 profile."""
import subprocess
import sys
import tempfile
from pathlib import Path

from d81 import sectors

ctools = Path(__file__).resolve().parents[1] / 'build/ctools'
programs = '''cpm+.sys ccp.com profile.sub submit.com setdef.com dir.com pip.com
format.com format81.com diskinfo.com device.com set.com show.com ed.com
type.com erase.com rename.com date.com c1571.com'''.split()


def build(source, target):
    source = source.resolve()
    source_data = source.read_bytes()
    directory = b''.join(sectors(source_data))[:4096]
    attributes = {}
    for i in range(0, len(directory), 32):
        if directory[i] == 0:
            raw = directory[i+1:i+12]
            attributes[bytes(c & 127 for c in raw)] = raw

    files = programs.copy()
    for filename in ('qterm.com', 'initacia.com', 'geoinit.com', 'startzpm.com',
                     'zinstal.zpm', 'loadseg.com', 'c128-xgr.z3t'):
        stem, ext = filename.upper().split('.')
        if (stem.ljust(8) + ext).encode() in attributes:
            files.append(filename)

    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        work = Path(tmp).resolve()
        disk = work / 'system.d64'
        subprocess.run([ctools / 'cformat', '-1', disk], check=True)
        for name in files:
            subprocess.run([ctools / 'ctools', source, 'g', name], cwd=work, check=True)
        subprocess.run([ctools / 'ctools', disk, 'p', *files], cwd=work, check=True)

        data = bytearray(disk.read_bytes())
        data[:255] = source_data[:255]  # keep the single-sided marker at 255
        # First eight logical sectors hold the 64 directory entries.
        for n in range(2, 10):
            sector = 256 * ((5 * n) % 21)
            for pos in range(sector, sector + 256, 32):
                if data[pos] == 0:
                    data[pos+1:pos+12] = attributes[bytes(data[pos+1:pos+12])]
        disk.write_bytes(data)
        subprocess.run([ctools / 'ctools', disk, 'c'], check=True)
        disk.replace(target)


if __name__ == '__main__':
    build(*map(Path, sys.argv[1:]))

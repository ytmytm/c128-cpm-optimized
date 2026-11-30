"""Exercise mounting, automatic initialization and cold-boot persistence."""
import subprocess
import sys
import tempfile
from pathlib import Path

from bootmedia import boot, root

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    geo = work / 'geo.bin'
    pattern = bytes(range(256)) * 2048
    wrong_version = b'C128CPM-GEO512\x02'
    original = wrong_version + pattern[len(wrong_version):]
    geo.write_bytes(original)
    extra = ['-georam', '-georamsize', '512', '-georamimage', geo, '-georamimagerw']
    image = Path(sys.argv[1]).resolve()

    floppy = work / 'scratch.d71'
    subprocess.run([root / 'build/ctools/cformat', '-2', floppy], check=True)

    def start(commands):
        boot(work, image, 8, 'd71', commands, [*extra, '-drive9type', '1571', '-drive9truedrive', '-9', floppy])

    start([])
    expected = bytearray(original)
    expected[:len(wrong_version)] = b'C128CPM-GEO512\x01'
    expected[2048:6144] = bytes([0xe5]) * 4096
    assert geo.read_bytes() == expected

    # A blank cartridge must be usable by PIP during its first boot.
    geo.write_bytes(bytes(len(original)))
    start(['pip m:check.bin=a:help.hlp[or]'])
    saved = geo.read_bytes()
    assert bytes(b & 0x7f for b in saved[2049:2060]) == b'CHECK   BIN'
    start(['pip b:proof.bin=m:check.bin[or]'])
    subprocess.run([root / 'build/ctools/ctools', floppy, 'g', 'proof.bin'], cwd=work, check=True)
    subprocess.run([root / 'build/ctools/ctools', image, 'g', 'help.hlp'], cwd=work, check=True)
    assert (work / 'proof.bin').read_bytes() == (work / 'help.hlp').read_bytes()
    assert geo.read_bytes() == saved
    print('Automatic format verified, M: usable on first boot, file survived a cold boot.')

"""Exercise mounting, automatic initialization and cold-boot persistence."""
import subprocess
import sys
import tempfile
from pathlib import Path

from bootmedia import boot, root

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    geo = work / 'geo.bin'
    kib = int(sys.argv[2]) if len(sys.argv) > 2 else 512
    scale = {512: 0, 1024: 1, 2048: 2, 4096: 3}[kib]
    pattern = bytes(range(256)) * (4 * kib)
    wrong_version = b'C128CPM-GEO512\x02'
    original = wrong_version + pattern[len(wrong_version):]
    geo.write_bytes(original)
    extra = ['-georam', '-georamsize', str(kib), '-georamimage', geo, '-georamimagerw']
    image = Path(sys.argv[1]).resolve()

    floppy = work / 'scratch.d71'
    subprocess.run([root / 'build/ctools/cformat', '-2', floppy], check=True)

    def start(commands):
        boot(work, image, 8, 'd71', commands, [*extra, '-drive9type', '1571', '-drive9truedrive', '-9', floppy])

    start([])
    expected = bytearray(original)
    key = b'C128CPM-GEOEXT\x01' + bytes([scale]) if scale else b'C128CPM-GEO512\x01'
    expected[:len(key)] = key
    directory = 8192 if scale else 4096
    expected[2048:2048+directory] = bytes([0xe5]) * directory
    assert geo.read_bytes() == expected

    # A blank cartridge must be usable by PIP during its first boot.
    if scale:
        # Occupy the first 512 KiB with complete extents so PIP must access
        # banks beyond the original cartridge geometry.
        block_size = 2048 << scale
        block = (directory + block_size - 1) // block_size
        for slot in range(524288 // (16 * block_size)):
            entry = bytearray(32)
            entry[1:12] = b'FILLER  BIN'
            ext = (slot + 1) * (2 << scale) - 1
            entry[12], entry[14], entry[15] = ext % 32, ext // 32, 128
            entry[16:] = bytes(range(block, block + 16))
            expected[2048 + slot*32:2080 + slot*32] = entry
            block += 16
        geo.write_bytes(expected)
    else:
        geo.write_bytes(bytes(len(original)))
    start(['pip m:check.bin=a:help.hlp[or]'])
    saved = geo.read_bytes()
    assert any(bytes(b & 127 for b in saved[p+1:p+12]) == b'CHECK   BIN'
               for p in range(2048, 2048+directory, 32))
    if scale:
        assert saved[524288:] != original[524288:]
    start(['pip b:proof.bin=m:check.bin[or]'])
    subprocess.run([root / 'build/ctools/ctools', floppy, 'g', 'proof.bin'], cwd=work, check=True)
    subprocess.run([root / 'build/ctools/ctools', image, 'g', 'help.hlp'], cwd=work, check=True)
    assert (work / 'proof.bin').read_bytes() == (work / 'help.hlp').read_bytes()
    assert geo.read_bytes() == saved
    if scale:
        legacy = bytearray(original)
        legacy[:15] = b'C128CPM-GEO512\x01'
        geo.write_bytes(legacy)
        start([])
        assert geo.read_bytes() == legacy
    print(kib, 'KiB: automatic format verified, M: usable on first boot, file survived a cold boot.')

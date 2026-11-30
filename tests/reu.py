"""Check REU geometry detection, first-boot file I/O, and a second mount."""
import subprocess
import sys
import tempfile
from pathlib import Path

from bootmedia import boot, root

kib = int(sys.argv[1])
scale = (kib // 128).bit_length() - 1
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    chip = work / 'reu.bin'
    chip.write_bytes(bytes(1024 * kib))
    extra = ['-reu', '-reusize', str(kib), '-reuimage', chip, '-reuimagerw']
    image = root / 'build/standard.d71'
    subprocess.run([root / 'build/ctools/ctools', image, 'g', 'diskinfo.com'], cwd=work, check=True)
    program = (work / 'diskinfo.com').read_bytes()
    boot(work, image, 8, 'd71', ['pip m:proof.com=a:diskinfo.com[o]'], extra)
    saved = chip.read_bytes()
    label = b' ERTWINE VON' if scale in (0, 2) else b' C128REU   ' + bytes([48 + scale])
    assert saved[:12] == label, (kib, saved[:12], label)
    assert saved[33:44] == b'PROOF   COM', (kib, saved[32:64])
    boot(work, image, 8, 'd71', ['pip a:proof.com=m:proof.com[o]'], extra)
    subprocess.run([root / 'build/ctools/ctools', work / 'boot.d71', 'g', 'proof.com'], cwd=work, check=True)
    assert (work / 'proof.com').read_bytes() == program
    assert chip.read_bytes() == saved
    # Fill all complete extents below the last one. The next small file
    # must use a block near the physical end of the expansion.
    block_size = min(16384, max(1024, kib * 4))
    blocks = len(saved) // block_size
    per_extent = 8 if blocks > 256 else 16
    block = max(1, (2048 if kib <= 256 else 4096 if kib == 512 else 8192) // block_size)
    full = bytearray(saved)
    directory_end = (64 if kib <= 256 else 128 if kib == 512 else 256) * 32
    full[32:directory_end] = bytes([0xe5]) * (directory_end - 32)
    for slot in range(1, (blocks - block - 1) // per_extent + 1):
        entry = bytearray(32)
        entry[1:12] = b'FILLER  BIN'
        ext = slot * (per_extent * block_size // 16384) - 1
        entry[12], entry[14], entry[15] = ext % 32, ext // 32, 128
        entry[16:] = b''.join(n.to_bytes(16 // per_extent, 'little')
                              for n in range(block, block + per_extent))
        full[slot*32:slot*32+32] = entry
        block += per_extent
    chip.write_bytes(full)
    boot(work, image, 8, 'd71', ['pip m:last.com=a:diskinfo.com[o]'], extra)
    assert chip.read_bytes()[block*block_size:block*block_size+len(program)] == program
    print(kib, 'KiB geometry and cross-boot file readback passed')

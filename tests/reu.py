"""Check REU geometry detection, first-boot file I/O, and a second mount."""
import subprocess
import os
import re
import sys
import tempfile
from pathlib import Path

from bootmedia import boot, root

kib = int(sys.argv[1])
scale = (kib // 128).bit_length() - 1
legacy = sys.argv[2:] == ['--legacy']
reserved_seed = sys.argv[2:] == ['--reserved']
assert not sys.argv[2:] or legacy or reserved_seed
assert not (legacy or reserved_seed) or kib == 512
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    chip = work / 'reu.bin'
    initial = bytearray(1024 * kib)
    if legacy or reserved_seed:
        initial[:12] = b' C128MOVE  2' if reserved_seed else b' ERTWINE VON'
        initial[32:4096] = bytes([0xe5]) * (4096-32)
        initial[-65536:] = bytes(range(256)) * 256
    chip.write_bytes(initial)
    extra = ['-reu', '-reusize', str(kib), '-reuimage', chip, '-reuimagerw']
    stem = 'standard'+os.getenv('PROFILE_SUFFIX', '')
    image = root/'build'/(stem+'.d71')
    system = (root/'build'/stem/'CPM+.SYS').read_bytes()
    memory = b''.join(reversed([system[i:i+128] for i in range(0, len(system), 128)]))
    vectors, = re.finditer(rb'(?:\xc3..){30,}', memory, re.S)
    cross, = re.finditer(rb'\xed\x57\xea(..)\x78\xb7\xc2', memory, re.S)
    default_path = cross.group(1)
    helper_present = bytes.fromhex('f5 32 03 ff 01 30 d0 af ed 79 01 02 df ed 69') in memory
    # Banked and resident images omit the gap between the banked top
    # and resident BDOS. The MOVE branch belongs to banked BIOS code.
    gap = (system[0]-system[1]-system[2])*256
    path_address = int.from_bytes(system[4:6], 'little') + cross.start()+3-vectors.start()-gap

    subprocess.run([root / 'build/ctools/ctools', image, 'g', 'diskinfo.com'], cwd=work, check=True)
    program = (work / 'diskinfo.com').read_bytes()
    drive = work / 'A/0'
    drive.mkdir(parents=True)
    for name in ('mac.com', 'EXIT.COM'):
        (drive/name.upper()).write_bytes((root/'tools/cpm'/name).read_bytes())
    for source in (root/'tests/REUGEOM.ASM', root/'bios/Z80.LIB'):
        (drive/source.name).write_bytes(source.read_bytes().replace(b'\n', b'\r\n')+b'\x1a')
    subprocess.run([root/'build/RunCPM'], cwd=work, input=b'mac reugeom $pz-s\nexit\n',
                   stdout=subprocess.DEVNULL, check=True, timeout=15)
    assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', (drive/'REUGEOM.PRN').read_bytes())
    obj = drive/'REUGEOM.HEX'
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, work/'geometry.bin'], check=True)
    monitor = ('break 1234\ng\ndelete\nbank ram01\nbload "geometry.bin" 0 5000\n'
               'bank cpu\nbreak 5f09\ncommand 1 "quit"\nbreak 5f08\ng 5000\n'
               'bsave "dpb" 0 8000 8010\nbank ram00\n'
               f'bsave "move-path" 0 {path_address-3:04x} {path_address+1:04x}\nquit\n')
    boot(work, image, 8, 'd71', ['pip m:proof.com=a:diskinfo.com[o]'], extra, monitor)
    assert 'Stop on  exec 5f08' in (work/'monitor').read_text()
    dpb = (work/'dpb').read_bytes()
    saved = chip.read_bytes()
    reserved = 65536 if saved[:11] == b' C128MOVE  ' else 0
    assert not reserved or kib >= 512
    move_path = (work/'move-path').read_bytes()
    assert move_path[:3] == bytes.fromhex('ed 57 ea'), move_path.hex()
    assert (move_path[3:] != default_path) == (bool(reserved) and helper_present), 'MOVE dispatch disagrees with scratch ownership'
    if reserved_seed:
        assert reserved == 65536
        if not helper_present:
            assert saved[-65536:] == initial[-65536:], 'Disabled MOVE touched reserved RAM'
        print('Recognized reserved volume preserved across the selected build profile.')
    if legacy:
        assert not reserved and saved[-65536:] == initial[-65536:]
        print('Recognized legacy volume retained its final 64 KiB across EI MOVE.')
    label = b' ERTWINE VON' if scale in (0, 2) else b' C128REU   ' + bytes([48 + scale])
    if reserved:
        label = b' C128MOVE  ' + bytes([48 + scale])
    assert saved[:12] == label, (kib, saved[:12], label)
    assert saved[33:44] == b'PROOF   COM', (kib, saved[32:64])
    boot(work, image, 8, 'd71', ['pip a:proof.com=m:proof.com[o]'], extra)
    subprocess.run([root / 'build/ctools/ctools', work / 'boot.d71', 'g', 'proof.com'], cwd=work, check=True)
    assert (work / 'proof.com').read_bytes() == program
    mounted = len(saved) - reserved
    assert chip.read_bytes()[:mounted] == saved[:mounted]
    # Fill all complete extents below the last one. The next small file
    # must use a block near the physical end of the expansion.
    block_size = min(16384, max(1024, kib * 4))
    blocks = mounted // block_size
    assert (1 + int.from_bytes(dpb[5:7], 'little')) == blocks, (kib, saved[:12], dpb.hex(), blocks)
    assert 128 << dpb[2] == block_size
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
    print(kib, 'KiB geometry and cross-boot file readback passed;', reserved, 'scratch bytes excluded from mounted DPB')

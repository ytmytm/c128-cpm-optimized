"""Drive real BDOS through allocation limits and reproducible file churn."""

import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from bootmedia import boot, root

image = Path(sys.argv[1]).resolve()
mode = sys.argv[2]
assert mode in ('geo', 'reu', 'n')
geo = mode == 'geo'
assert geo == ('geo' in image.stem.split('-'))
capacity, slots = {'geo': (506, 128), 'reu': (508, 127), 'n': (126, 63)}[mode]
drive = 14 if mode == 'n' else 13


def assemble(work):
    folder = work / 'A/0'
    folder.mkdir(parents=True)
    for name in ('mac.com', 'EXIT.COM'):
        shutil.copyfile(root / 'tools/cpm' / name, folder / name.upper())
    for src in (root / 'tests/RAMFILES.ASM', root / 'bios/Z80.LIB'):
        (folder / src.name).write_bytes(src.read_bytes().replace(b'\n', b'\r\n') + b'\x1a')
    subprocess.run(
        [root / 'build/RunCPM'], cwd=work, input=b'mac ramfiles $pz-s\nexit\n', check=True, timeout=20
    )
    listing = (folder / 'RAMFILES.PRN').read_bytes()
    assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', listing)
    obj = folder / 'RAMFILES.HEX'
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, work / 'guest'], check=True)


def item(op, num, count=0, seed=0):
    return struct.pack('<cHBB11s', op.encode(), count, seed, drive, f'FILE{num:04}BIN'.encode())


def limits():
    # An additional write must return 02 even though there are free dirents.
    yield item('F', 1, capacity * 8, 71)
    yield item('R', 1, capacity * 8, 71)
    yield item('D', 1)
    # No data blocks are needed to exhaust the directory.
    for i in range(slots):
        yield item('W', i)
    yield item('X', slots)
    yield item('D', 0)
    yield item('W', slots, 8, 33)
    yield item('R', slots, 8, 33)
    for i in range(1, slots + 1):
        yield item('D', i)


def churn(files, rng):
    for i, params in files.items():
        yield item('R', i, *params)
    for _ in range(160):
        i = rng.randrange(12)
        if i in files:
            if rng.randrange(2):
                yield item('R', i, *files[i])
            else:
                yield item('D', i)
                del files[i]
        else:
            files[i] = rng.randint(1, 72), rng.randrange(256)
            yield item('W', i, *files[i])
    for i, params in files.items():
        yield item('R', i, *params)


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    assemble(work)
    chip = work / 'ram.bin'
    chip.write_bytes(bytes(524288))
    extra = ['+reu']
    if mode != 'n':
        cart = 'georam' if geo else 'reu'
        extra = ['-' + cart, '-' + cart + 'size', '512', '-' + cart + 'image', chip, '-' + cart + 'imagerw']
    extra += ['-limitcycles', '1100000000']
    monitor = (
        'break 1234 if HL == $1234\ng\ndelete\nbank ram01\nbload "guest" 0 5000\n'
        'bload "plan" 0 6000\nbank cpu\nbreak 5f08\nbreak 5f09\ng 5000\nr\n'
        'bank ram01\nbsave "state" 0 5000 51ff\nquit\n'
    )
    files = {}
    rng = random.Random(128)
    for cycle in range(1 if mode == 'n' else 3):
        plan = list(limits()) if not cycle else []
        plan.extend(churn(files, rng))
        (work / 'plan').write_bytes(b''.join(plan) + b'\0')
        for name in ('monitor', 'state'):
            (work / name).unlink(missing_ok=True)
        boot(work, image, 8, 'd71', [], extra, monitor, timeout=420)
        trace = (work / 'monitor').read_text()
        assert 'Stop on  exec 5f08' in trace, (trace[-650:], (work / 'state').read_bytes()[220:340])
        print(mode, 'pass', cycle, len(plan), 'operations', flush=True)

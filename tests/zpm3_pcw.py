"""Measure ZPM3 on the JOYCE PCW720 fixture using pico-1581's linked VICE."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from bootmedia import pack, root
from media_contents import contents
from zpm3_poll import assemble, poll_commands

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('pico', type=Path)
parser.add_argument('image', type=Path)
parser.add_argument('profile', choices=['expanded', 'expanded-dir1', 'expanded-dir3', 'expanded-dir4', 'expanded-media', 'expanded-mfm'])
parser.add_argument('--dense', action='store_true')
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--poll', action='store_true')
mode.add_argument('--poll-search', action='store_true')
args = parser.parse_args()
poll = args.poll or args.poll_search
pico = args.pico.resolve() / 'build'
vice = Path((pico / 'link-work-path').read_text().strip())
rom = Path(os.environ['TEST_ROM']).resolve()
tmp = tempfile.TemporaryDirectory(dir=root / 'build', prefix='pcw-')
work = Path(tmp.name)
raw = bytearray(args.image.read_bytes())
assert hashlib.sha256(raw).hexdigest() == 'ed6efd97836eddb1d97113e346915ac8c0179e80122e04aa42efa42c06b3d60f'
# One reserved head, followed by 256 directory entries. UTILS.TXT is in slot 17.
entry = raw[4608 + 17 * 32 : 4608 + 18 * 32]
assert entry[:12] == b'\0UTILS   TXT' and entry[15] == 95
blocks = [int.from_bytes(entry[i : i + 2], 'little') for i in range(16, 32, 2)]
expected = b''.join(raw[4608 + b * 2048 : 4608 + (b + 1) * 2048] for b in blocks if b)[: 95 * 128]
if args.dense:
    for i in range(26, 60):
        start = 4608 + i * 32
        assert raw[start] == 0xE5
        raw[start : start + 32] = f'\0X{i:07}TMP'.encode() + bytes(20)
(work / 'disk.img').write_bytes(raw)
guest = work / 'A/0'
guest.mkdir(parents=True)
(guest / 'WORKLOAD.LIB').write_bytes(b'records equ 95\r\nprinter equ 0\r\n\x1a')
assemble(work, 'BENCH')
bench = (work / 'BENCH.COM').read_bytes()
for old, new in [(b'\x01TIMING  BIN', b'\x02UTILS   TXT'), (b'\x01???????????', b'\x02???????????')]:
    assert bench.count(old) == 1
    bench = bench.replace(old, new)
disk = work / 'boot.d71'
shutil.copyfile(root / 'build' / (args.profile + '.d71'), disk)
sub = b'BENCH\r\nPIP A:PROOF.TXT=B:UTILS.TXT[O]\r\nDONE\r\n\x1a'
subprocess.run([root / 'build/ctools/ctools', disk, 'e', 'profile.sub'], check=True, capture_output=True)
boot = work / 'boot.d81'
boot.write_bytes(
    pack(
        disk.read_bytes(),
        (root / 'assets/1581-system-track.bin').read_bytes(),
        [
            ('BENCH.COM', bench),
            ('PROFILE.SUB', sub),
            ('DONE.COM', bytes.fromhex('21 73 5f 36 c9 cd 73 5f c3 00 00')),
        ],
    )
)
system = (root / 'build' / args.profile / 'CPM+.SYS').read_bytes()
(match,) = re.finditer(
    rb'\xcd..\x04\x28\xfa\x05\x78\xfe\x01\x20\x16\x79\xe6\x04\x28\x02\x3e\x80\x32..\xcd(..)',
    system,
    re.DOTALL,
)
pc = int.from_bytes(match[1], 'little') - 0x73
read = int.from_bytes(system[4:6], 'little') + 39
# Selector and linked drive setup follow pico-1581 tests/burst_link/pcw_disk.py.
# Count Search Next calls to check that each pass reaches every user-0 file.
next_call = bytes.fromhex('0e 12 cd 05 00')
assert bench.count(next_call) == 1
next_pc = 0x102 + bench.index(next_call)
monitor = ['break 5f02', 'g', 'delete']
if poll:
    monitor += poll_commands(work, system, args.profile, '1581', search=args.poll_search)
monitor += [
    f'break {pc:04x}',
    'g',
    'bank ram',
    '> fd63 56 00',
    '> fd61 65',
    'g',
    'delete',
    'bank vdc',
    'bsave "choice" 0 0000 07cf',
    'bank ram',
    '> fd65 01 00',
    '> fd61 67',
    'bank cpu',
]
for marker in range(3, 7):
    if marker == 6:
        monitor += [f'trace exec {next_pc:04x}']
    monitor += [
        f'trace exec {read:04x}',
        'stopwatch reset',
        f'break 5f0{marker}',
        'g',
        'stopwatch',
        'delete',
    ]
monitor += [
    'bank ram00',
    'bsave "reply" 0 21ff 21ff',
    'bank cpu',
    'break 5f73 if HL == $5f73',
    'g',
    'detach 8',
    'quit',
]
(work / 'test.mon').write_text('\n'.join(monitor) + '\n')
env = dict(
    os.environ,
    LD_PRELOAD=os.getenv('PCW_PEER', str(pico / 'rom_peer.so')),
    PICO1581_PIO=str(pico / 'drive_pio/burst.pio.h'),
    PICO1581_ROM=os.getenv('PCW_ROM', str(vice / 'data/DRIVES/dos1581-318045-02.bin')),
    PICO1581_SD_ROOT=str(work),
    PICO1581_UNIT='9',
    PICO1581_SD_IMAGE='disk.img',
    PICO1581_SD_PROFILE='PCW720',
    PICO1581_SD_WRITE='0',
)
with (work / 'vice.log').open('wb') as log:
    cmd = [vice / 'src/x128', '-default', '-console', '-warp', '+sound', '-80col', '-c128fullbanks',
           '-directory', vice / 'data', '-kernal', rom, '-drive8type', '1581', '-drive8truedrive',
           '+trapdevice8', '-8', boot, '-drive9type', '0', '+trapdevice9', '-initbreak', 'reset',
           '-moncommands', 'test.mon', '-monlog', '-monlogname', 'test.log', '-limitcycles', '360000000']
    subprocess.run(cmd, cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=420)
trace = (work / 'test.log').read_text().lower()
assert b'PCW 720K' in (work / 'choice').read_bytes()
assert re.findall(r'\.c:5f(..) +c9 +ret', trace) == ['02', '03', '04', '05', '06', '73']
assert trace.count(f'.c:{next_pc:04x} ') == 8 * (52 if args.dense else 18)
proof = contents(boot)[0][0, b'PROOF   TXT']
if proof != expected:
    bad = [i for i in range(0, len(expected), 512) if proof[i:i+512] != expected[i:i+512]]
    raise ValueError(f'PIP returned {len(proof)} bytes, incorrect 512-byte chunks at {bad}')
cycles = list(map(int, re.findall(r'stopwatch: +(\d+)', trace)))
assert len(cycles) == 4
reads = [s.count(f'.c:{read:04x} ') for s in trace.split('stopwatch:')[:4]]
reply = (work / 'reply').read_bytes()[0] if poll else None
if poll:
    assert reply == 0 and reads[2] == 0
print(
    json.dumps(
        {
            'profile': args.profile,
            'poll': poll,
            'search': args.poll_search,
            'reply': reply,
            'cycles': cycles,
            'reads': reads,
            'image': hashlib.sha256(raw).hexdigest(),
            'rom': hashlib.sha256(rom.read_bytes()).hexdigest(),
        }
    )
)

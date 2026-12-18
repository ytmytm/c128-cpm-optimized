"""Probe repeated OPEN and a same-format disk swap on disposable drive 9."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from bootmedia import root
from d81 import pack
from zpm3_poll import assemble, poll_commands
from zpm3_profile import directory_table, media_commands

linked_modes = ('media', 'lookup', 'burst', 'keep', 'stream', 'mfm', 'mfmdir', 'clean')
dirty_calls = {'close': 16, 'open': 15, 'flush': 48, 'other': 16, 'delete': 19, 'make': 22, 'search': 17}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('drive', choices=['1541', '1571', '1581', 'gp'])
parser.add_argument('mode', choices=['normal', 'fixed', 'poll', *linked_modes])
parser.add_argument('work', type=Path)
parser.add_argument('--read-only', action='store_true')
parser.add_argument('--payload', action='store_true', help='compare 12 KiB files with identical directories')
parser.add_argument('--dirty', choices=dirty_calls, help='exchange with an uncommitted record before the specified call')
parser.add_argument('--stale', action='store_true', help='open Y on replacement and try writing via old X')
parser.add_argument('--open-swap', action='store_true', help='exchange before closing an unmodified file')
args = parser.parse_args()
if args.stale:
    args.open_swap = True
if args.open_swap:
    if args.dirty or args.mode not in linked_modes or args.drive == 'gp':
        parser.error('open-swap requires a linked native-format build without --dirty')
    args.payload = True
linked = args.mode in linked_modes
if args.dirty:
    if not linked or args.read_only or args.drive == 'gp':
        parser.error('dirty requires media mode and writable native-format disks')
    args.payload = True
if args.payload and args.mode == 'fixed':
    parser.error('fixed media intentionally skip swap detection')
drive = '1581' if args.drive == 'gp' else args.drive
args.work.mkdir(exist_ok=True, parents=True)
scratch = tempfile.TemporaryDirectory(dir=args.work)
work = Path(scratch.name).resolve()
tools = root / 'build/ctools'


def run(*cmd, **kwargs):
    subprocess.run(cmd, check=True, cwd=work, timeout=180, **kwargs)


dirty = dirty_calls.get(args.dirty, 0)
assemble(work, 'SWAP', f'guarded equ 0\nmark equ 5f30h\nendpage equ 50h\npayload equ {int(args.payload)}\ndirty equ {dirty}\n'
         f'opened equ {int(args.open_swap)}\nother equ {2 if args.stale else int(args.dirty == "other")}\n')
profile = 'expanded-' + args.mode if linked else 'expanded'
shutil.copyfile(root / 'build' / (profile + '.d71'), work / 'boot.d71')
(work / 'PROFILE.SUB').write_bytes(b'SWAP\r\n\x1a')
for f in ('profile.sub', 'ed.com'):
    run(tools / 'ctools', 'boot.d71', 'e', f, capture_output=True)
run(tools / 'ctools', 'boot.d71', 'p', 'PROFILE.SUB', 'SWAP.COM', capture_output=True)


def payload(tag):
    return bytes((i ^ (i >> 8) ^ tag) & 255 for i in range(12288))


def medium(name, size):
    single = args.drive == '1541'
    path = work / (name + ('.d64' if single else '.d71'))
    run(tools / 'cformat', '-1' if single else '-2', path, capture_output=True)
    (work / 'MEDIA.BIN').write_bytes(payload(size) if args.payload else bytes([size]) * size * 128)
    run(tools / 'ctools', path, 'p', 'MEDIA.BIN', capture_output=True)
    if args.stale or args.dirty == 'other':
        (work / 'OTHER.BIN').write_bytes(bytes(128))
        run(tools / 'ctools', path, 'p', 'OTHER.BIN', capture_output=True)
    if drive == '1581':
        raw = pack(path.read_bytes(), (root / 'assets/1581-system-track.bin').read_bytes(), [])
        if args.drive == 'gp':
            # GP uses all 80 tracks. Drop the reserved Commodore half-track.
            raw = raw[:0x61800] + raw[0x62C00:] + bytes([0xE5]) * 5120
        path = path.with_suffix('.d81')
        path.write_bytes(raw)
    else:
        raw = bytearray(path.read_bytes())
        raw[:256] = (root / 'build' / ('expanded' + path.suffix)).read_bytes()[:256]
        path.write_bytes(raw)
    return path.name


first, second = medium('first', 1), medium('second', 3)
original_second = (work / second).read_bytes()
system = (root / 'build' / profile / 'CPM+.SYS').read_bytes()
table = directory_table(system)
read = int.from_bytes(system[4:6], 'little') + 39
flag = 0x25 if drive == '1581' else 0x1C
monitor = []
selectors = (0x5F30,) if args.mode == 'fixed' else (0x5F30, 0x5F35)
for marker in (0x5F30, 0x5F31, 0x5F32, 0x5F33, 0x5F35, 0x5F34):
    monitor += [f'break {marker:04x} if HL == ${marker:04x}', 'g', 'delete']
    if marker == 0x5F30:
        if args.mode == 'poll':
            monitor += poll_commands(work, system, 'expanded', drive)
        if args.mode == 'fixed':
            monitor += media_commands(table)
    elif marker == 0x5F31:
        if args.payload:
            monitor += ['stopwatch', 'bank ram01', 'bsave "cold" 0 2000 4fff', 'fill 2000 4fff a5', 'bank cpu']
        monitor += [f'trace exec {read:04x}', 'stopwatch reset']
    elif marker == 0x5F32:
        monitor += ['bank ram00', 'bsave "poll1" 0 21ff 21ff', 'bank cpu']
        if args.payload:
            monitor += ['bank ram01', 'bsave "warm" 0 2000 4fff', 'fill 2000 4fff a5', 'bank cpu']
        if args.dirty:
            monitor += ['bank ram00', 'bsave "dirty" 0 0000 ffff', 'bank cpu']
        monitor += ['stopwatch', 'bsave "before" 0 9:0000 9:03ff', 'detach 9', f'attach "{second}" 9']
    elif marker == 0x5F33:
        monitor += ['bsave "after" 0 9:0000 9:03ff', f'trace exec {read:04x}']
    elif marker == 0x5F35:
        monitor += ['bank ram00', 'bsave "poll2" 0 21ff 21ff', 'bank cpu']
        if args.payload:
            monitor += ['bank ram01', 'bsave "swapped" 0 2000 4fff', 'fill 2000 4fff a5', 'bank cpu']
    if args.drive == 'gp' and marker in selectors:
        (match,) = re.finditer(
            rb'\xcd..\x04\x28\xfa\x05\x78\xfe\x01\x20\x16\x79\xe6\x04\x28\x02\x3e\x80\x32..\xcd(..)',
            system,
            re.DOTALL,
        )
        pc = int.from_bytes(match[1], 'little') - 0x73
        # The second login already points at GP. Reset the empty key queue.
        monitor += [f'break {pc:04x}', 'g', 'bank ram']
        if marker == 0x5F30:
            monitor += ['> fd5f 63 fd 65 fd 56 00', 'g']  # right from Epson
        monitor += [
            'delete',
            'bank vdc',
            f'bsave "choice{marker}.bin" 0 0000 07cf',
            'bank ram',
            '> fd5f 63 fd 65 fd 01 04',
            'bank cpu',
        ]  # Ctrl+Return
    if args.payload and marker == 0x5F30:
        monitor += ['break 5f36 if HL == $5f36', 'g', 'delete', f'trace exec {read:04x}', 'stopwatch reset']
if args.payload:
    monitor += ['bank ram01', 'bsave "reset" 0 2000 4fff']
monitor += ['bank ram01', 'bsave "result" 0 6000 600d', 'quit']
(work / 'test.mon').write_text('\n'.join(monitor) + '\n')
with (work / 'vice.log').open('w') as log:
    run(os.getenv('X128', 'x128'), '-default', '-console', '-warp', '+sound', '-80col',
        '-c128fullbanks', '+reu', '+georam', '-drive8type', '1571', '-drive8truedrive', '-8', 'boot.d71',
        '-drive9type', drive, '-drive9truedrive', '-attach9ro' if args.read_only else '-attach9rw',
        '-9', first, '-initbreak', 'reset', '-moncommands', 'test.mon', '-monlog', '-monlogname',
        'monitor', '-limitcycles', '240000000', stdout=log, stderr=log)
if args.drive == 'gp':
    for marker in selectors:
        assert b'1581 GP' in (work / f'choice{marker}.bin').read_bytes()
trace = (work / 'monitor').read_text().lower()
assert re.findall(r'\.c:5f3([0-5]) +c9 +ret', trace) == list('012354')
result = list((work / 'result').read_bytes())
if args.stale:
    actual = (work/second).read_bytes()
    print(json.dumps(dict(status=result[4:], changed=sum(x != y for x,y in zip(actual, original_second)))))
    assert result[4] != 255 and result[6:10] == [255, 2, 0, 0]
    assert result[10] & 2 and not result[12] & 2
    assert actual == original_second and (work/'swapped').read_bytes() == (work/'reset').read_bytes() == payload(3)
    raise SystemExit
result = result[:6]
if args.open_swap:
    assert result[4:] == ([0, 0] if args.mode == 'clean' else [255, 1]), result
if args.dirty:
    memory = (work / 'dirty').read_bytes()
    def pointer(addr):
        return int.from_bytes(memory[addr:addr+2], 'little')
    bcb = pointer(pointer(table - 0x2837 + 0x27f6))
    for _ in range(20):
        if bcb and memory[bcb:bcb+5:4] == b'\x01\xff':
            break
        bcb = pointer(bcb + 13)
    else:
        raise AssertionError('no pending write on B:')
    assert result[4:] == [255, 1], result
    assert (work / second).read_bytes() == original_second
result = result[:4]
assert result == ([96] * 4 if args.payload else [1, 1, 1 if args.mode == 'fixed' else 3, 3]), result
*cold, cycles = re.findall(r'stopwatch: +(\d+)', trace)
reads = [p.count(f'.c:{read:04x} ') for p in trace.split('stopwatch:')]
if not args.payload:
    expected = args.mode == 'normal' or (linked and args.drive == 'gp')
    assert reads[0] == int(expected) and bool(reads[1]) == (args.mode != 'fixed'), reads
stats = {
    'drive': args.drive,
    'dirty': args.dirty,
    'open_swap': args.open_swap,
    'read_only': args.read_only,
    'mode': args.mode,
    'records': result,
    'repeat_cycles': int(cycles),
    'reads': reads,
    'flag': [(work / n).read_bytes()[flag] for n in ('before', 'after')],
    'images': [hashlib.sha256((work / n).read_bytes()).hexdigest() for n in (first, second)],
}
assert stats['flag'] == [0, 1], stats
if args.mode == 'poll':
    stats['reply'] = [(work / n).read_bytes()[0] for n in ('poll1', 'poll2')]
    assert stats['reply'] == [0, 1], stats
if args.payload:
    assert re.search(r'\.c:5f36 +c9 +ret', trace)
    assert len(cold) == 1
    stats['cold_cycles'] = int(cold[0])
    errors = {}
    for step, tag in [('cold', 1), ('warm', 1), ('swapped', 3), ('reset', 3)]:
        actual = (work / step).read_bytes()
        expected = payload(tag)
        assert len(actual) == len(expected)
        if actual != expected:
            errors[step] = [i for i in range(0, len(actual), 512) if actual[i:i+512] != expected[i:i+512]]
    if errors:
        stats['mismatches'] = errors
        stats['returned_old_file'] = (work / 'swapped').read_bytes() == payload(1)
        print(json.dumps(stats))
        raise ValueError('File contents differ, see mismatching 512-byte offsets above')
print(json.dumps(stats))

"""1571 MFM tests with the private VICE MFM fixture."""
from itertools import groupby
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from bootmedia import root
from mfm_apps import menu, pack_mfm
from zpm3_poll import assemble
from zpm3_profile import linked_bdos

profile, size, mode, folder = sys.argv[1:]
work = Path(folder).resolve()
work.mkdir(exist_ok=False, parents=True)
kib = int(size)
fmt = os.getenv('MFM_FORMAT', 'ibm')
# BIOS directory offset in physical disk order, after the reserved tracks.
sector, directory = {'ibm': (512, 8192), 'kaypro': (512, 5120), 'maxi': (1024, 0)}[fmt]
offset = 39*8192+2048 if fmt == 'ibm' else directory + 77*2048
assert kib in ((8, 10, 12, 20, 22) if fmt == 'maxi' else (8, 10, 12)) and (mode == 'swap' or kib == 8)
stale = mode == 'stale'
from_gcr = mode == 'from-gcr'
to_fmt = mode[3:] if mode.startswith('to-') else None
if to_fmt:
    assert to_fmt in ('ibm', 'kaypro', 'maxi') and to_fmt != fmt
boundary = from_gcr or to_fmt is not None or mode in ('empty', 'gcr')
dirty = 48 if boundary else {'stale': 0, 'verify': 0, 'control': 16, 'mismatch': 16,
         'swap': 0, 'close': 16, 'open': 15, 'flush': 48}[mode]
disk = root/'build'/profile
system = (disk/'CPM+.SYS').read_bytes()
read = int.from_bytes(system[4:6], 'little') + 39
guest = 'MFMRW' if mode == 'verify' else 'SWAP'
# Keep the return checkpoints and status bytes above the file DMA range.
mark = 0x7f30 if kib > 12 else 0x5f30
guarded = json.loads((disk/'optimizations.json').read_text()).get('zpm3_experiment') in ('mfm', 'mfmdir')
same = mode in ('control', 'mismatch')
assert guarded or not (boundary or stale or mode == 'mismatch')
symbols = (f'guarded equ {int(guarded)}\nmark equ {mark:04x}h\nendpage equ {32+4*kib}\npayload equ 1\n'
           f'dirty equ {dirty}\nopened equ {int(stale)}\nother equ {2*stale}\n')
assemble(work, guest, symbols)
shutil.copyfile(disk.with_suffix('.d71'), work/'boot.d71')
(work/'PROFILE.SUB').write_bytes((guest + '\r\n\x1a').encode())
for cmd in [('e', 'profile.sub'), ('e', 'ed.com'), ('p', 'PROFILE.SUB', guest + '.COM')]:
    subprocess.run([root/'build/ctools/ctools', 'boot.d71', *cmd], cwd=work, check=True, capture_output=True)


def payload(tag):
    return bytes((j ^ (j >> 8) ^ tag) & 255 for j in range(kib*1024))


def medium(tag):
    # Physical order, with the unused D81 tail padded.
    image = bytearray([229])*819200
    blocks = bytes(range(77, 77+kib//2)).ljust(16, b'\0')
    extent, records = divmod(8*kib-1, 128)
    image[directory:directory+32] = b'\0MEDIA   BIN' + bytes([extent, 0, 0, records+1]) + blocks
    if stale:
        image[directory+32:directory+64] = b'\0OTHER   BIN' + bytes([0, 0, 0, 1, 76]) + bytes(15)
    data = payload(tag)
    if fmt == 'ibm':
        for i in range(2*kib):
            track, slot = divmod(8+77*4+i, 8)
            side = int(track >= 40)
            pos = (79-track if side else track)*8192 + side*4096 + slot*512
            image[pos:pos+512] = data[i*512:(i+1)*512]
    else:
        image[offset:offset+len(data)] = data
    (work/f'{tag}.d81').write_bytes(image)
    return image


first = medium(1)
second = medium(3)
mixed = second.copy()
mixed[offset:offset+sector] = first[offset:offset+sector]
updated = bytearray(payload(1))
updated[0] ^= 0x5a
written = first.copy()
written[offset] ^= 0x5a
if mode == 'verify' and guarded:
    image = (work.parent/'1.d81').read_bytes()
    assert image == written
    (work/'1.d81').write_bytes(image)
elif mode == 'verify':
    # The caller provides a copy of the replacement from the CLOSE diagnostic.
    image = (work.parent/'3.d81').read_bytes()
    assert image == mixed
    (work/'1.d81').write_bytes(image)
initial = '1.d81'
if from_gcr:
    initial = 'first.d71'
    tools = root/'build/ctools'
    subprocess.run([tools/'cformat', '-2', initial], cwd=work, check=True, capture_output=True)
    (work/'MEDIA.BIN').write_bytes(payload(1))
    subprocess.run([tools/'ctools', initial, 'p', 'MEDIA.BIN'], cwd=work, check=True, capture_output=True)
    first = disk.with_suffix('.d71').read_bytes()[:256] + (work/initial).read_bytes()[256:]
    (work/initial).write_bytes(first)
elif to_fmt:
    initial = f'first-{fmt}.d81'
    (work/initial).write_bytes(first)
choice = [] if from_gcr else menu(fmt, system)
start = [f'trace exec {read:04x}', f'trace exec {read+3:04x}', 'stopwatch reset']
diagnose = not guarded and mode in ('open', 'close', 'control')
mon = []
end = 0x2000+kib*1024-1
markers = '06123' if diagnose or boundary else '0612354'
if mode == 'verify':
    mon += choice
    markers = '0123'
page = '5f4' if mode == 'verify' else f'{mark >> 4:x}'
for marker in markers:
    addr = page + marker
    mon += [f'break {addr} if HL == ${addr}', 'g', 'delete']
    if mode == 'verify':
        if marker != '0':
            mon += ['stopwatch']
        if marker != '3':
            mon += start
        continue
    if marker == '0':
        mon += choice
    if marker in '125':
        name = {'1': 'cold', '2': 'warm', '5': 'swap'}[marker]
        mon += ['stopwatch', 'bank ram01', f'bsave "{name}" 0 2000 {end:x}', f'fill 2000 {end:x} a5', 'bank cpu']
    if marker == '2':
        mon += ['bank ram00', 'bsave "buffers" 0 0000 ffff', 'bank cpu', 'bsave "before" 0 9:0000 9:03ff']
        if not same:
            mon.append('detach 9')
            if mode != 'empty':
                target, replacement = '3.d81', second
                if mode == 'gcr':
                    target, replacement = 'other.d71', disk.with_suffix('.d71').read_bytes()
                elif to_fmt:
                    target = f'other-{to_fmt}.d81'
                    replacement = pack_mfm(to_fmt, [('MEDIA.BIN', payload(3))])
                (work/target).write_bytes(replacement)
                mon.append(f'attach "{target}" 9')
    if marker == '3':
        mon += ['bsave "after" 0 9:0000 9:03ff']
        if mode == 'mismatch':
            # 310654-05 finishes directory and data verification at $8F10.
            # Alter only the response to the subsequent independent read.
            mon += ['break 9:8f10', 'g', 'g', 'delete', 'break 9:8dbf', 'g', 'delete',
                    'bsave "reply" 0 9:0300 9:03ff', '> 9:03ff 00', 'device c:']
    if marker in '613':
        mon += start
    if boundary and marker == '3':
        # Stop just after BDOS 48, before attempting to open a missing file.
        listing = (work/'A/0/SWAP.PRN').read_text()
        pc = re.search(r' ([0-9A-F]{4}) 22....\s+SHLD\s+RESULT\+4', listing)[1]
        mon += [f'break {pc}', 'g', 'step', 'stopwatch']
if diagnose:
    listing = (work/'A/0/SWAP.PRN').read_text()
    fail = re.search(r' ([0-9A-F]{4}) 76 +FAIL:', listing)[1].lower()
    close = re.search(r' ([0-9A-F]{4}) CA....\s+JZ\s+FAIL', listing.split('CLOSE:')[1])[1].lower()
    mon += [f'trace exec {close}', f'break {fail}', 'break 5f35 if HL == $5f35', 'g', 'r', 'stopwatch']
mon += ['bank ram01', f'bsave "reset" 0 2000 {end:x}', f'bsave "status" 0 {mark+0xd0:x} {mark+0xdd:x}', 'detach 9', 'quit']
(work/'test.mon').write_text('\n'.join(mon)+'\n')
with (work/'vice.log').open('w') as log:
    subprocess.run([os.environ['X128'], '-default', '-directory', os.environ['VICE_DATA'], '-console', '-warp',
                    '+sound', '-80col', '-c128fullbanks', '+reu', '+georam', '-drive8type', '1573' if guarded else '1571',
                    '-drive8truedrive', '-8', 'boot.d71', '-drive9type', '1571', '-drive9truedrive',
                    '-9', initial, '-initbreak', 'reset', '-moncommands', 'test.mon', '-monlog', '-monlogname',
                    'monitor', '-limitcycles', '210000000'], cwd=work, stdout=log, stderr=log, timeout=180, check=True)
trace = (work/'monitor').read_text().lower()
assert re.findall(rf'\.c:{page}([0-6]) +c9 +ret', trace) == list(markers)
if choice:
    assert (b'KayPro IV' if fmt == 'kaypro' else b'IBM-8 DS') in (work/'choice48').read_bytes()
parts = trace.split('stopwatch:')[:-1]
assert len(parts) == 3
result = dict(cycles=list(map(int, re.findall(r'stopwatch: +(\d+)', trace))),
              reads=[x.count(f'.c:{read:04x} ') for x in parts],
              writes=[x.count(f'.c:{read+3:04x} ') for x in parts])
if guarded:
    wd = (work/'vice.log').read_text(errors='replace')
    assert from_gcr or 'CMD 88 ' in wd, 'missing WD read trace'
    result['wd_a8'] = wd.count('CMD a8 ')
    assert result['wd_a8'] == (2 if mode in ('control', 'mismatch') else 0), result
if boundary:
    assert (work/'status').read_bytes()[4:6] == b'\xff\x01'
    assert (work/'cold').read_bytes() == payload(1)
    assert (work/initial).read_bytes() == first
    if mode != 'empty':
        assert (work/target).read_bytes() == replacement
    if to_fmt:
        ids = {'ibm': '1', 'kaypro': '2', 'maxi': '3'}
        # VICE can attach a drive image twice while initializing the unit.
        layouts = re.findall('1571 MFM layout ([123])', wd)
        assert [x for x, _ in groupby(layouts)] == [ids[fmt], ids[to_fmt]], layouts
    assert (work/'after').read_bytes()[28] == 1
    print(json.dumps(dict(bdos_hl='01ff', changed=0, flag=(work/'after').read_bytes()[28])))
    sys.exit()
if stale:
    status = (work/'status').read_bytes()
    assert (work/'cold').read_bytes() == (work/'warm').read_bytes() == payload(1)
    actual = (work/'3.d81').read_bytes()
    print(json.dumps(dict(status=status[4:].hex(), changed=sum(x != y for x,y in zip(actual, second)))))
    assert status[4] != 255 and status[6:10] == b'\xff\x02\0\0'
    assert status[10] & 2 and not status[12] & 2
    assert actual == second and (work/'swap').read_bytes() == (work/'reset').read_bytes() == payload(3)
    sys.exit()
if mode == 'verify' and guarded:
    assert (work/'reset').read_bytes() == updated
    assert (work/'1.d81').read_bytes() == written
    result.update(persisted=True)
elif mode == 'verify':
    assert (work/'reset').read_bytes() == payload(1)[:sector] + payload(3)[sector:]
    assert (work/'1.d81').read_bytes() == mixed
    result.update(old_bytes=sector)
else:
    for name in ('cold', 'warm'):
        assert (work/name).read_bytes() == (updated if guarded and dirty and name == 'warm' else payload(1))
    if dirty:
        memory = (work/'buffers').read_bytes()

        def ptr(addr):
            return int.from_bytes(memory[addr:addr+2], 'little')

        bcb = ptr(ptr(linked_bdos(system)[0] + 0x27f6))
        for _ in range(20):
            if bcb and memory[bcb:bcb+5:4] == b'\x01\xff':
                break
            bcb = ptr(bcb+13)
        else:
            raise AssertionError('no pending write on B:')
        result['bdos_hl'] = (work/'status').read_bytes()[4:6][::-1].hex()
    result['flag'] = [(work/f).read_bytes()[28] for f in ('before', 'after')]
    if guarded:
        if mode == 'mismatch':
            assert (work/'reply').read_bytes() == updated[:256]
            assert updated[255] != 0
        assert result['flag'] == [0, int(not same)], result
        assert (work/'1.d81').read_bytes() == (written if same else first), result
        assert (work/'3.d81').read_bytes() == second
        for name in ('swap', 'reset'):
            assert (work/name).read_bytes() == (updated if same else payload(3)), name
        if dirty:
            assert result['bdos_hl'] == ('0000' if mode == 'control' else '01ff'), result
        result.update(fresh=True, replaced_bytes=0)
    elif diagnose:
        assert re.search(rf'\.c:{close} .*?\.c:{fail} +76 +halt', trace, re.S)
        result['final_close_hl'] = re.search(rf'\.;{fail} (?:\w+ ){{3}}(\w+)', trace)[1]
        assert (work/'reset').read_bytes() == payload(1)
        assert (work/'3.d81').read_bytes() == (second if mode == 'control' else mixed)
        result['replaced_bytes'] = 0 if mode == 'control' else sector
    else:
        assert (work/'reset').read_bytes() == payload(3)
        assert (work/'3.d81').read_bytes() == second
        data = (work/'swap').read_bytes()
        assert data in (payload(1), payload(3))
        result['fresh'] = data == payload(3)
print(json.dumps(result))

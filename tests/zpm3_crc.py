"""Use the private CRC-injecting VICE with a disposable native D81."""
import os
import re
import tempfile
from pathlib import Path
import shutil
import subprocess
import sys

from bootmedia import pack, root
from zpm3_poll import assemble
from zpm3_profile import read_points

profile, sector, folder = sys.argv[1:]
assert sector in ('6', '16', 's6', 's7', 's11')
Path(folder).mkdir(parents=True, exist_ok=True)
scratch = tempfile.TemporaryDirectory(dir=folder)
work = Path(scratch.name).resolve()
tools = root / 'build/ctools'


def run(*cmd):
    subprocess.run(cmd, cwd=work, check=True, capture_output=True)


assemble(work, 'BADCRC', f"same equ {int(sector.startswith('s'))}\n")
shutil.copyfile(root/'build'/(profile+'.d71'), work/'boot.d71')
(work/'PROFILE.SUB').write_bytes(b'BADCRC\r\n\x1a')
run(tools/'ctools', 'boot.d71', 'e', 'profile.sub')
run(tools/'ctools', 'boot.d71', 'e', 'ed.com')
run(tools/'ctools', 'boot.d71', 'p', 'PROFILE.SUB', 'BADCRC.COM')
data = bytes((i ^ (i >> 8)) & 255 for i in range(12288))
run(tools/'cformat', '-2', 'empty.d71')
for name in ('bad', 'good'):
    payload = bytearray(data)
    if name == 'bad' and sector.isdigit():
        pos = int(sector)*512+256
        payload[pos:pos+16] = b'ZPM3-BAD-CRC-512'
    image = pack((work/'empty.d71').read_bytes(), (root/'assets/1581-system-track.bin').read_bytes(),
                 [('MEDIA.BIN', bytes(payload))])
    assert image[4096:16384] == payload
    (work/(name+'.d81')).write_bytes(image)

system = (root/'build'/profile/'CPM+.SYS').read_bytes()
points = read_points(system)
mon = ['break 6006 if HL == $6006', 'g', 'delete', 'bank ram01', 'fill 2000 4fff a5', 'bank cpu']
for i in range(2):
    if not i and sector.startswith('s'):
        mon += ['break 9:bb34', f'ignore 1 ${int(sector[1:]):02x}', 'g', 'r a=05', 'r', 'device c:', 'delete']
    pc = 0x6000+i
    mon += [f'trace exec {addr:04x}' for addr in points.values()]
    mon += [f'break {pc:04x} if HL == ${pc:04x}', 'g', 'delete', 'bank ram01',
            f'bsave "dma{i}" 0 2000 4fff', f'bsave "status{i}" 0 6002 6005', 'bank ram00',
            f'bsave "cnt{i}" 0 fd1c fd1c', 'bank cpu']
    if i == 0:
        mon += ['bank ram01', 'fill 2000 4fff a5', 'bank cpu']
        if sector.isdigit():
            mon += ['detach 9', 'attach "good.d81" 9']
mon += ['quit']
(work/'test.mon').write_text('\n'.join(mon)+'\n')
with (work/'vice.log').open('w') as log:
    subprocess.run([os.environ['X128'], '-default', '-directory', os.environ['VICE_DATA'], '-console', '-warp', '+sound', '-80col',
                    '-c128fullbanks', '+reu', '+georam', '-drive8type', '1571', '-drive8truedrive',
                    '-8', 'boot.d71', '-drive9type', '1581', '-drive9truedrive', '-9', 'bad.d81',
                    '-initbreak', 'reset', '-moncommands', 'test.mon', '-monlog', '-monlogname',
                    'monitor', '-limitcycles', '250000000'], cwd=work, stdout=log, stderr=log, check=True, timeout=160)
trace = (work/'monitor').read_text().lower()
assert 'error --' not in trace
for pc in ('6000', '6001'):
    assert re.search(fr'\.c:{pc} +c9 +ret', trace)
assert (work/'status0').read_bytes()[:2] == b'\xff\x01'
assert (work/'status1').read_bytes() == b'\xff\x01\0\0'
if sector.isdigit():
    assert 'Injected CRC error' in (work/'vice.log').read_text()
    # The ROM fills a whole side before sending its first sector.
    prefix = 1024 if sector == '6' else 6144
else:
    assert '.;bb34 05 ' in trace
    prefix = int(sector[1:])*512
assert (work/'dma0').read_bytes() == data[:prefix] + bytes([0xa5])*(len(data)-prefix)
assert (work/'dma1').read_bytes() == data
if not profile.endswith('-keep'):
    for i in range(2):
        assert (work/f'cnt{i}').read_bytes() == bytes(1)
    if sector.startswith('s'):
        retry = trace.split('.c:6000 ')[1]
        assert retry.count(f".c:{points['read_commands']:04x} ") == 4
        assert retry.count(f".c:{points['sectors_512']:04x} ") == 24
print(profile, sector, prefix, 'bytes before error, $01FF, 12 KiB retry verified')

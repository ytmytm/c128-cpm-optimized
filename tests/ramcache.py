"""Run cache SUBMIT files, verify RAM bytes, priority/fallback and persistence."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from bootmedia import boot, root
from d81 import pack
from media_contents import contents

image = Path(sys.argv[1]).resolve()
mode = sys.argv[2]
assert mode in ('n128','reu512','reu1m','geo512','geo1m')
geo = mode.startswith('geo')
kib = 128 if mode == 'n128' else 512 if mode.endswith('512') else 1024
script = 'RAMN128' if mode == 'n128' else 'RAM512' if kib == 512 else 'RAMBIG'
drive = 'N' if mode == 'n128' else 'M'
if drive == 'M':
    assert 'df00' not in image.stem.split('-'), 'ACIA at DF00 disables M:'
    assert geo == ('geo' in image.stem.split('-')), 'Select GEORAM=y for GeoRAM tests and n for REU tests'
work = Path(os.getenv('RELEASE_TMP', root / 'build'))/('ramcache-'+mode+'-'+image.stem)
work.mkdir(exist_ok=True)
staged = work/image.name
shutil.copyfile(image,staged)
ctools = root/'build/ctools/ctools'

def program(message):
    # Print the current drive (0=A, 1=B), then an unambiguous path marker.
    code = bytearray.fromhex('0e 19 cd 05 00 c6 30 5f 0e 02 cd 05 00 11 00 00 0e 09 cd 05 00 c3 00 00')
    code[14:16] = (256+len(code)).to_bytes(2,'little')
    return bytes(code)+b' '+message+b'\r\n$'

for name,data in [('SEED.BIN',program(b'RAMCACHE PATH OK')),
                  ('FALLSEED.BIN',program(b'FLOPPY FALLBACK OK')),
                  ('WORKSEED.BIN',program(b'WORKING DRIVE SEARCH OK')),
                  ('RAMPROBE.COM',program(b'FLOPPY PRIORITY WRONG'))]:
    (work/name).write_bytes(data)
subprocess.run([ctools,staged,'p',*[work/n for n in ('SEED.BIN','FALLSEED.BIN','WORKSEED.BIN','RAMPROBE.COM')]],check=True,capture_output=True)
staged.with_suffix('.d81').write_bytes(pack(staged.read_bytes(),(root/'assets/1581-system-track.bin').read_bytes()))
scratch = work/'scratch.d71'
scratch.unlink(missing_ok=True)
subprocess.run([root/'build/ctools/cformat','-2',scratch],check=True,capture_output=True)
extra = ['-drive9type','1571','-drive9truedrive','-9',scratch,'-limitcycles','1200000000']
chip = work/'ram.bin'
if mode == 'n128':
    assert image.stem.startswith('expanded')
    extra += ['+reu']
else:
    chip.write_bytes(bytes(kib*1024))
    extra += (['-georam','-georamsize',str(kib),'-georamimage',chip,'-georamimagerw'] if geo else
              ['-reu','-reusize',str(kib),'-reuimage',chip,'-reuimagerw'])
monitor = ('break 1234 if HL == $1234\ng\nr\nbank vdc\n'
           'bsave "screen" 0 0000 07cf\nbank ram02\n'
           'bsave "bank2" 0 0000 ffff\nbank ram03\n'
           'bsave "bank3" 0 0000 ffff\nquit\n') if mode == 'n128' else (
           'break 1234 if HL == $1234\ng\nr\nbank vdc\nbsave "screen" 0 0000 07cf\nquit\n')
commands = ['A:PIP B:RAMPROBE.COM=A:RAMPROBE.COM[ORW]',
            'A:PIP B:WORKONLY.COM=A:WORKSEED.BIN[ORW]', 'B:',f'A:SUBMIT A:{script}',
            f'{drive}:PIP {drive}:RAMPROBE.COM=A:SEED.BIN[ORW]',
            f'{drive}:PIP A:FALLBACK.COM=A:FALLSEED.BIN[ORW]', 'A:SETDEF',
            'RAMPROBE','WORKONLY','FALLBACK']
if geo:
    for name in ('screen','monitor'):
        (work/name).unlink(missing_ok=True)
    # Seed a non-cache file, then exercise the script again after a cold boot.
    boot(work,staged,8,'d81',['pip m:keep.bin=a:seed.bin[orw]', 'pip m:pip.com=a:pip.com[orw]', 'set m:pip.com[ro]'],extra,monitor)
    signature = chip.read_bytes()[:16]
for name in ('screen','monitor'):
    (work/name).unlink(missing_ok=True)
boot(work,staged,8,'d81',commands,extra,monitor)
source,_,_ = contents(work/'boot.d81')
def source_file(name):
    stem,ext=name.split('.')
    return source[(0,(stem.ljust(8)+ext.ljust(3)).encode())]
if mode == 'n128':
    raw = (work/'bank2').read_bytes()+(work/'bank3').read_bytes()
    if raw[:12] not in (b' BANKS23 FWD',b' BANKS23 Z80'):
        raw=b''.join(raw[p:p+256][::-1] for p in range(0,len(raw),256))
else:
    raw = chip.read_bytes()[2048:] if geo else chip.read_bytes()
block = 1024 if kib == 128 else 2048 if kib == 512 else 4096
exm = block//1024-1
directory = 2048 if kib == 128 else 4096 if kib == 512 else 8192
files = {}
for p in range(0,directory,32):
    e=raw[p:p+32]
    if e[0] != 0:
        continue
    extent=(e[12]&31)+(e[14]<<5)
    records=(extent&exm)*128+e[15]
    payload=b''.join(raw[b*block:(b+1)*block] for b in e[16:] if b)[:records*128]
    key=bytes(c&127 for c in e[1:12])
    files.setdefault(key,[]).append((extent&~exm,payload))
files={key:b''.join(data for _,data in sorted(parts)) for key,parts in files.items()}
plan=re.findall(rb'([AMN]):PIP ([MN]):=A:([^\r\n]+)\[ORW\]',source_file(script+'.SUB'))
assert plan[0] == (b'A',drive.encode(),b'PIP.COM'), 'Bootstrap PIP must be first and loaded from A:'
assert all(exe == target == drive.encode() for exe,target,_ in plan[1:]), 'Subsequent PIP loads must use RAM'
assert source_file(script+'.SUB').rstrip(b'\x1a').splitlines()[-1] == f'{drive}:SETDEF {drive}:,*,A:'.encode()
for _,_,name in plan:
    name=name.decode();stem,ext=name.split('.')
    actual=files[(stem.ljust(8)+ext.ljust(3)).encode()]
    expected=source_file('SEED.BIN' if name == 'RAMPROBE.COM' else name)
    assert actual==expected,(mode,name)
assert files[b'RAMPROBECOM']==source_file('SEED.BIN')
screen=bytes(c&127 for c in(work/'screen').read_bytes())
assert re.search(rb'1st Drive + - '+drive.encode()+rb':', screen)
assert re.search(rb'2nd Drive + - Default', screen)
assert re.search(rb'3rd Drive + - A:', screen)
assert b'1 RAMCACHE PATH OK' in screen, 'RAM copy did not win program lookup, or working drive changed'
assert b'1 WORKING DRIVE SEARCH OK' in screen, 'Working-drive command fallback failed'
assert b'1 FLOPPY FALLBACK OK' in screen, 'A: fallback failed, or working drive changed'
assert b'FLOPPY PRIORITY WRONG' not in screen
if geo:
    assert chip.read_bytes()[:16] == signature
    assert files[b'KEEP    BIN']==source_file('SEED.BIN'), 'Persistent GeoRAM data was lost'
print(image.stem,mode,script,len(plan),'files verified; RAM PIP loads, RAM-first lookup, B:/A: fallback and working drive verified.')

"""Check CP/M CPU handoff using Kernal64 or Z64K and the local private ROM."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile
import sys

from bootmedia import root
sys.path.insert(0, str(root / 'tools'))
from d81 import pack

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('emulator', choices=('kernal64', 'z64k'))
parser.add_argument('runtime', type=Path, help='Kernal64 lib directory or Z64K JAR')
parser.add_argument('--rom', type=Path, default=root / 'private-roms/C128-kernal-mine-64k.BIN')
parser.add_argument('--servant', type=Path, default=root / 'build/servant.bin')
parser.add_argument('--profile', choices=('standard', 'expanded', 'expanded-d700'), default='standard')
parser.add_argument('--fill-n', action='store_true', help='run PIP N:=A:*.*[R] before the completion marker')
parser.add_argument('--media', choices=('d71', 'd81'), default='d81')
parser.add_argument('--bank', type=int, choices=(0, 1), default=0)
args = parser.parse_args()
if args.fill_n and not args.profile.startswith('expanded'):
    parser.error('--fill-n requires an expanded profile')
rom = args.rom.read_bytes()
if len(rom) != 65536:
    parser.error('expected a local 64 KiB ROM')
servant = bytearray(args.servant.read_bytes())
if sha256(servant).hexdigest() != '3b503af367d81f28494c68432e7eb40a533998e2b8c326f04bbecac0847495ac':
    parser.error('expected the pinned Servant 4.85 binary')
# Supply key zero with no modifiers at the original menu decoder.
# This changes only keyboard input, leaving the normal boot handler in place.
for old, new in (('a5d3290f', 'a900eaea'), ('a5d4a8ad3e03', 'a023eaad3e03')):
    pattern = bytes.fromhex(old)
    if servant.count(pattern) != 1:
        parser.error('unexpected Servant key decoder')
    pos = servant.index(pattern)
    servant[pos:pos + len(pattern)] = bytes.fromhex(new)

with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    half = rom[args.bank * 32768:(args.bank + 1) * 32768]
    for name, begin, end in (('basic64', 0, 8192), ('kernal64', 8192, 16384),
                              ('kernal', 16384, 32768)):
        (work / f'{name}.bin').write_bytes(half[begin:end])
    (work / 'servant.bin').write_bytes(servant)
    disk = work / 'boot.d71'
    disk.write_bytes((root / 'build' / f'{args.profile}.d71').read_bytes())
    # DI, write "CPM!" in bank-1 TPA, HALT. The host checks all four bytes.
    (work / 'DONE.COM').write_bytes(bytes.fromhex('f321605f364323365023364d2336217618fd'))
    commands = ['pip n:=a:*.*[r]'] if args.fill_n else []
    (work / 'PROFILE.SUB').write_bytes(('\r\n'.join(commands + ['done']) + '\r\n\x1a').encode())
    tool = root / 'build/ctools/ctools'
    for name in ('profile.sub', 'ed.com'):
        subprocess.run([tool, disk, 'e', name], check=True, capture_output=True)
    subprocess.run([tool, disk, 'p', work / 'PROFILE.SUB', work / 'DONE.COM'],
                   check=True, capture_output=True)
    drive = '1571'
    if args.media == 'd81':
        media = pack(disk.read_bytes(), (root / 'assets/1581-system-track.bin').read_bytes())
        disk = work / 'boot.d81'
        disk.write_bytes(media)
        drive = '1581'
    home = work / 'home'
    home.mkdir()
    java = ['java', f'-Duser.home={home}']
    source = root / 'tests/alt_boot'
    runtime = args.runtime.resolve()
    if args.emulator == 'kernal64':
        command = java + [f'-Djava.library.path={runtime}', f'-Dtest.servant={work / "servant.bin"}',
                          '-cp', str(runtime / '*'), source / 'K64Boot.java',
                          '--ignore-config-file', 'true', '--headless', 'true', '--warp', 'true',
                          '--vdc-80-startup', 'true', '--256k', 'true',
                          '--kernel128', work / 'kernal.bin', '--basic', work / 'basic64.bin',
                          '--kernel', work / 'kernal64.bin', '--drive8-type', drive,
                          '--drive8-file', disk]
    else:
        command = java + ['-cp', runtime, source / 'Z64Boot.java',
                          work / 'kernal.bin', work / 'servant.bin', disk, drive]
    subprocess.run(command, cwd=work, check=True, timeout=120)
print(f'{args.emulator}: {args.profile}, private ROM half {args.bank}, Servant menu boot passed'
      + ('; N: fill returned to CCP' if args.fill_n else ''))

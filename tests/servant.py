"""Boot through The Servant using a local private 64 KiB dual-bank ROM."""
import argparse
from hashlib import sha256
from pathlib import Path
import tempfile

from bootmedia import boot, root

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('rom', type=Path)
parser.add_argument('servant', type=Path)
parser.add_argument('--bank', type=int, choices=(0, 1), default=0)
args = parser.parse_args()
rom = args.rom.read_bytes()
servant = args.servant.resolve()
if len(rom) != 65536:
    parser.error('expected a local 64 KiB dual-bank ROM')
if sha256(servant.read_bytes()).hexdigest() != '3b503af367d81f28494c68432e7eb40a533998e2b8c326f04bbecac0847495ac':
    parser.error('the monitor checkpoints require the documented Servant 4.85 binary')

with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    # Each half contains C64 BASIC, C64 KERNAL, then C128 editor/Z80/KERNAL.
    half = rom[args.bank * 32768:(args.bank + 1) * 32768]
    for name, start, end in (('basic64', 0, 8192), ('kernal64', 8192, 16384),
                             ('kernal', 16384, 32768)):
        (work / f'{name}.bin').write_bytes(half[start:end])
    for profile in ('standard', 'expanded'):
        for unit in (8, 10):
            for method in ('menu', 'basic'):
                run = work / f'{profile}-{unit}-{method}'
                run.mkdir()
                # $82C3 follows Servant's keyboard scanner. $D4 is its raw key
                # index, not ASCII. Return is 1, zero is $23, and the C= flag
                # in $D3 is 2. Inject after scanning and use the original handler.
                key = 0x23 if method == 'menu' else 1
                modifier = 2 if method == 'menu' and unit == 10 else 0
                monitor = f'''break 82c3
g
r
delete
> d4 {key:02x}
> d3 {modifier:02x}
'''
                if method == 'basic':
                    command = ('BOOT' if unit == 8 else f'BOOT U{unit}') + '\r'
                    encoded = ' '.join(f'{c:02x}' for c in command.encode())
                    monitor += f'''break ffcf
g
delete
> 034a {encoded}
> d0 {len(command):02x}
'''
                monitor += '''break 1234
g
r
bank vdc
bsave "screen" 0 0000 07cf
quit
'''
                extra = ['-kernal', work / 'kernal.bin',
                         '-basic64', work / 'basic64.bin', '-kernal64', work / 'kernal64.bin',
                         '-intfrom', servant, '-intfunc', '1', '-c128fullbanks',
                         '-raminitstartrandom', '1', '-raminitrepeatrandom', '1',
                         '-acia1', '-acia1mode', '1', '-acia1base', '0xd700',
                         '-keybuf', '']
                boot(run, root / 'build' / f'{profile}.d71', unit, 'd71', [], extra, monitor)
                screen = (run / 'screen').read_bytes()
                if b'C128 Fast BIOS' not in screen:
                    raise ValueError(f'{profile}: expected BIOS banner missing')
                print(f'ROM half {args.bank}, {profile}, unit {unit}, {method}: PROFILE.SUB completed',
                      flush=True)

"""Boot a generated system with only the selected physical drive attached."""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
from d81 import pack


def fun65_address(profile):
    system = (root / 'build' / profile / 'CPM+.SYS').read_bytes()
    # The loader stores 128-byte records in descending address order. A signature or
    # the following CALL operand can straddle two records in the linked BIOS.
    records = [system[i:i+128] for i in range(0, len(system), 128)]
    memory = b''.join(reversed(records))
    # Every floppy dispatch ends by jumping past ?fun65's STA vic$cmd.
    # This is present in REU and GeoRAM builds, unlike the REU DMA call site.
    dispatch, = re.finditer(rb'\x32..\x3a..\xe6\x01\xc4..\xc3(..)', memory, re.S)
    return int.from_bytes(dispatch.group(1), 'little') - 3



def boot(work, image, unit, media, commands, extra=(), monitor=None, timeout=180):
    if media == 'd64':
        image = image.with_suffix('.d64')
    disk = work / ('boot' + image.suffix)
    track = (root / 'assets/1581-system-track.bin').read_bytes()
    if media == 'd81' and image.with_suffix('.d81').read_bytes() != pack(image.read_bytes(), track):
        raise ValueError('Released D81 differs from the source file set')
    shutil.copyfile(image, disk)
    program = work / 'DONE.COM'
    program.write_bytes(bytes.fromhex('21 34 12 36 76 e9'))
    profile = work / 'PROFILE.SUB'
    profile.write_bytes(('\r\n'.join([*commands, 'done']) + '\r\n\x1a').encode())
    tool = root / 'build/ctools/ctools'
    subprocess.run([tool, disk, 'e', 'profile.sub'], check=True)
    if media != 'd64':
        subprocess.run([tool, disk, 'e', 'ed.com'], check=True)  # space for the submit queue
    subprocess.run([tool, disk, 'p', profile, program], check=True)
    if media == 'd81':
        data = pack(disk.read_bytes(), track)
        disk = work / 'boot.d81'
        disk.write_bytes(data)
    (work / 'm').write_text(monitor or 'break 1234 if HL == $1234\ng\nr\nbank vdc\nbsave "screen" 0 0000 07cf\nquit\n')
    args = [os.getenv('X128', 'x128'), '-default', '-console', '-warp', '+sound', '-80col',
            f'-drive{unit}type', {'d64': '1541', 'd71': '1571', 'd81': '1581'}[media],
            f'-drive{unit}truedrive', f'-{unit}', disk, '-moncommands', 'm',
            '-initbreak', 'reset', '-monlog', '-monlogname', 'monitor',
            '-limitcycles', '400000000', *extra]
    if os.getenv('VICE_DATA'):
        args += ['-directory', os.environ['VICE_DATA']]
    if image.stem.startswith('expanded'):
        args.append('-c128fullbanks')
    if unit != 8 and '-keybuf' not in extra:
        args += ['-keybuf', f'boot u{unit}\n']
    with (work / 'vice.log').open('w') as log:
        subprocess.run(args, cwd=work, stdout=log, stderr=log, timeout=timeout, check=True)
    if '.C:1234  76' not in (work / 'monitor').read_text():
        raise RuntimeError('CCP failed to execute DONE.COM')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('image', type=Path)
    parser.add_argument('unit', type=int)
    parser.add_argument('media', choices=['d64', 'd71', 'd81'])
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        commands = ['pip a:proof.com=a:diskinfo.com[o]'] if args.media == 'd64' else []
        zccp = args.image.stem.endswith('-zccp')
        monitor = None
        if zccp:
            monitor = 'break 1234 if HL == $1234\ng\nr\nbank cpu\nbsave "zenv" 0 d000 fbff\nquit\n'
        extra = ['-georam', '-georamsize', '512'] if 'geo' in args.image.stem.split('-') else []
        boot(work, args.image, args.unit, args.media, commands, extra, monitor, timeout=300)
        if zccp:
            memory = (work / 'zenv').read_bytes()
            env = memory.index(b'Z3ENV') - 3
            assert memory[env+0x2b] == 2, 'Z3ENV speed field'
            tcap = (root / 'assets/zccp/C128-XGR.Z3T').read_bytes()
            assert memory[env+128:env+128+len(tcap)] == tcap, 'Z3ENV terminal capabilities'
        if args.media == 'd64':
            subprocess.run([root / 'build/ctools/ctools', 'boot.d64', 'g', 'proof.com'], cwd=work, check=True)
            subprocess.run([root / 'build/ctools/ctools', args.image.resolve(), 'g', 'diskinfo.com'], cwd=work, check=True)
            if (work / 'proof.com').read_bytes() != (work / 'diskinfo.com').read_bytes():
                raise ValueError('D64 file written by PIP failed readback')
    print(f'{args.media} unit {args.unit} booted and executed PROFILE.SUB')

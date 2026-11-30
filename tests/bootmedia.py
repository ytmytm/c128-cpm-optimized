"""Boot a generated system with only the selected physical drive attached."""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
from d81 import pack


def boot(work, image, unit, media, commands, extra=(), monitor=None):
    disk = work / 'boot.d71'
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
    subprocess.run([tool, disk, 'e', 'ed.com'], check=True)  # space for the submit queue
    subprocess.run([tool, disk, 'p', profile, program], check=True)
    if media == 'd81':
        data = pack(disk.read_bytes(), track)
        disk = work / 'boot.d81'
        disk.write_bytes(data)
    (work / 'm').write_text(monitor or 'break 1234\ng\nr\nbank vdc\nbsave "screen" 0 0000 07cf\nquit\n')
    args = [os.getenv('X128', 'x128'), '-default', '-console', '-warp', '+sound', '-80col',
            f'-drive{unit}type', '1581' if media == 'd81' else '1571',
            f'-drive{unit}truedrive', f'-{unit}', disk, '-moncommands', 'm',
            '-initbreak', 'reset', '-monlog', '-monlogname', 'monitor',
            '-limitcycles', '400000000', *extra]
    if os.getenv('VICE_DATA'):
        args += ['-directory', os.environ['VICE_DATA']]
    if image.stem.startswith('expanded'):
        args.append('-c128fullbanks')
    if unit != 8:
        args += ['-keybuf', f'boot u{unit}\n']
    with (work / 'vice.log').open('w') as log:
        subprocess.run(args, cwd=work, stdout=log, stderr=log, timeout=180, check=True)
    if '.C:1234  76' not in (work / 'monitor').read_text():
        raise RuntimeError('CCP failed to execute DONE.COM')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('image', type=Path)
    parser.add_argument('unit', type=int)
    parser.add_argument('media', choices=['d71', 'd81'])
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        boot(Path(tmp), args.image, args.unit, args.media, [])
    print(f'{args.media} unit {args.unit} booted and executed PROFILE.SUB')

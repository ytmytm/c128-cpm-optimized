"""Run unmodified BIOS code with a guest workload on disposable disks."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ctools = root / 'build/ctools/ctools'


def run(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def test(image, profile, work):
    disk = work / 'boot.d71'
    shutil.copyfile(image, disk)
    guest = work / 'A/0'
    guest.mkdir(parents=True)
    shutil.copyfile(root / 'tools/cpm/mac.com', guest / 'MAC.COM')
    shutil.copyfile(root / 'tools/cpm/EXIT.COM', guest / 'EXIT.COM')
    source = (root / 'tests/BENCH.ASM').read_bytes()
    (guest / 'BENCH.ASM').write_bytes(source.replace(b'\n', b'\r\n') + b'\x1a')
    run([root / 'build/RunCPM'], cwd=work, input=b'mac bench $pz-s\nexit\n',
        stdout=subprocess.DEVNULL, timeout=15)
    hexfile = guest / 'BENCH.HEX'
    hexfile.write_bytes(hexfile.read_bytes().split(b'\x1a')[0])
    run(['objcopy', '-I', 'ihex', '-O', 'binary', guest / 'BENCH.HEX', work / 'BENCH.COM'])
    (work / 'TIMING.BIN').write_bytes(bytes(range(256)) * 48)
    # Install HALT at $1234 and jump there after the final CCP command.
    (work / 'DONE.COM').write_bytes(bytes.fromhex('21 34 12 36 76 e9'))
    commands = ['bench']
    expanded = profile == 'expanded'
    if expanded:
        commands += ['pip n:check.bin=a:help.hlp[or]', 'pip m:check.bin=a:timing.bin[o]',
                     'pip b:large.bin=n:check.bin[or]', 'pip b:small.bin=m:check.bin[o]']
    d81 = os.getenv('TEST_D81') if profile == '1581' else None
    if d81:
        commands += ['pip b:c128test.bin=a:timing.bin[o]', 'pip a:proof.bin=b:c128test.bin[o]']
    commands.append('done')
    (work / 'PROFILE.SUB').write_bytes(('\r\n'.join(commands) + '\r\n\x1a').encode())
    if expanded:
        run([ctools, disk, 'g', 'help.hlp'], cwd=work, capture_output=True)
    run([ctools, disk, 'e', 'profile.sub'], capture_output=True)
    run([ctools, disk, 'e', 'initdir.com'], capture_output=True)
    run([ctools, disk, 'p', *[work / f for f in ('PROFILE.SUB', 'BENCH.COM', 'TIMING.BIN', 'DONE.COM')]],
        capture_output=True)
    args = [os.getenv('X128', 'x128'), '-default', '-console', '-warp', '+sound', '-80col',
            '-drive8type', '1571', '-drive8truedrive', '-8', disk]
    if os.getenv('VICE_DATA'):
        args += ['-directory', os.environ['VICE_DATA']]
    data = work / 'data.d71'
    if expanded:
        run([root / 'build/ctools/cformat', '-2', data], capture_output=True)
        args += ['-c128fullbanks', '-reu', '-reusize', '512', '-drive9type', '1571',
                 '-drive9truedrive', '-9', data]
    else:
        args += ['+c128fullbanks', '+reu']
    if d81:
        copy = work / 'data.d81'
        shutil.copyfile(d81, copy)
        args += ['-drive9type', '1581', '-drive9truedrive', '-9', copy]
    monitor = []
    for addr in range(0x5f01, 0x5f06):
        monitor += [f'break {addr:04x}',
                    'g', 'delete', 'stopwatch', 'stopwatch reset']
    monitor += ['break 1234', 'g', 'r', 'bank vdc', 'bsave "screen.bin" 0 0000 07cf', 'detach 8', 'quit']
    (work / 'test.mon').write_text('\n'.join(monitor) + '\n')
    args += ['-initbreak', 'reset', '-moncommands', 'test.mon', '-monlog', '-monlogname', 'test.log',
             '-limitcycles', '600000000']
    with (work / 'vice.log').open('wb') as log:
        run(args, cwd=work, stdout=log, stderr=subprocess.STDOUT, timeout=180)
    log = (work / 'test.log').read_text(errors='replace')
    if not re.search(r'\.C:1234 +76 +HALT', log, re.I):
        raise ValueError('Guest did not finish')
    times = re.findall(r'Stopwatch: *(\d+)', log, re.I)
    if len(times) != 5 or len(re.findall(r'\.C:5f0[1-5] +C9 +RET', log, re.I)) != 5:
        raise ValueError(f'Unexpected benchmark checkpoints: {log}')
    print(profile, 'console, first read, second read, 64 lookups (VICE cycles):', *times[1:])
    if d81:
        run([ctools, disk, 'g', 'proof.bin'], cwd=work, capture_output=True)
        if (work / 'proof.bin').read_bytes() != (work / 'TIMING.BIN').read_bytes():
            raise ValueError('1581 data mismatch')
        print('1581 wrote and read back 12 KiB.')
    if expanded:
        for output, expected in [('large.bin', work / 'help.hlp'), ('small.bin', work / 'TIMING.BIN')]:
            run([ctools, data, 'g', output], cwd=work, capture_output=True)
            if (work / output).read_bytes() != expected.read_bytes():
                raise ValueError(f'RAM disk data mismatch in {output}')
        print('N: and M: returned distinct files, including all 84,736 bytes across banks 2 and 3.')


if __name__ == '__main__':
    for name in sys.argv[1:] or ['standard', 'expanded']:
        image = root / 'build' / (name + '.d71')
        if name == '1581':
            if not os.getenv('TEST_D81'):
                sys.exit('Set D81 to a writable-format C128 CP/M system image')
            image = root / 'build/standard.d71'
        if Path(name).is_file():
            image = Path(name).resolve()
        with tempfile.TemporaryDirectory() as temp:
            try:
                test(image, name, Path(temp))
            except Exception:
                failed = Path(tempfile.mkdtemp(prefix='c128-test-'))
                shutil.copytree(temp, failed, dirs_exist_ok=True)
                print('Failed test artifacts:', failed, file=sys.stderr)
                raise

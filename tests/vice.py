"""Run unmodified BIOS code with a guest workload on disposable disks."""
import argparse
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


def test(image, profile, work, kib=12, benchmark=False):
    disk = work / 'boot.d71'
    shutil.copyfile(image, disk)
    guest = work / 'A/0'
    guest.mkdir(parents=True)
    shutil.copyfile(root / 'tools/cpm/mac.com', guest / 'MAC.COM')
    shutil.copyfile(root / 'tools/cpm/EXIT.COM', guest / 'EXIT.COM')
    (guest / 'WORKLOAD.LIB').write_bytes(f'records equ {8 * kib}\r\n\x1a'.encode())
    source = (root / 'tests/BENCH.ASM').read_bytes()
    (guest / 'BENCH.ASM').write_bytes(source.replace(b'\n', b'\r\n') + b'\x1a')
    run([root / 'build/RunCPM'], cwd=work, input=b'mac bench $pz-s\nexit\n',
        stdout=subprocess.DEVNULL, timeout=15)
    hexfile = guest / 'BENCH.HEX'
    hexfile.write_bytes(hexfile.read_bytes().split(b'\x1a')[0])
    run(['objcopy', '-I', 'ihex', '-O', 'binary', guest / 'BENCH.HEX', work / 'BENCH.COM'])
    (work / 'TIMING.BIN').write_bytes(bytes(range(256)) * (4 * kib))
    # Install HALT at $1234 and jump there after the final CCP command.
    (work / 'DONE.COM').write_bytes(bytes.fromhex('21 34 12 36 76 e9'))
    commands = ['bench']
    full_banks = profile in ('expanded', 'expanded-no-reu')
    reu = profile == 'expanded' and not benchmark
    test_ram_drives = full_banks and not benchmark
    if test_ram_drives:
        commands += ['pip n:check.bin=a:help.hlp[or]']
        if reu:
            commands += ['pip m:check.bin=a:timing.bin[o]', 'pip b:small.bin=m:check.bin[o]']
        commands += ['pip b:large.bin=n:check.bin[or]']
    d81 = os.getenv('TEST_D81') if profile == '1581' else None
    if d81:
        commands += ['pip b:c128test.bin=a:timing.bin[o]', 'pip a:proof.bin=b:c128test.bin[o]']
    commands.append('done')
    (work / 'PROFILE.SUB').write_bytes(('\r\n'.join(commands) + '\r\n\x1a').encode())
    if test_ram_drives:
        run([ctools, disk, 'g', 'help.hlp'], cwd=work, capture_output=True)
    run([ctools, disk, 'e', 'profile.sub'], capture_output=True)
    run([ctools, disk, 'e', 'initdir.com'], capture_output=True)
    run([ctools, disk, 'p', *[work / f for f in ('PROFILE.SUB', 'BENCH.COM', 'TIMING.BIN', 'DONE.COM')]],
        capture_output=True)
    if benchmark:
        # Populate several 1 KiB directory records without using data blocks.
        entries = [work / f'X{i:03}.TMP' for i in range(64)]
        for entry in entries:
            entry.touch()
        run([ctools, disk, 'p', *entries], capture_output=True)
    args = [os.getenv('X128', 'x128'), '-default', '-console', '-warp', '+sound', '-80col',
            '-drive8type', '1571', '-drive8truedrive', '-8', disk]
    if os.getenv('VICE_DATA'):
        args += ['-directory', os.environ['VICE_DATA']]
    data = work / 'data.d71'
    args += ['-c128fullbanks' if full_banks else '+c128fullbanks']
    args += ['-reu', '-reusize', '512'] if reu else ['+reu']
    if test_ram_drives:
        run([root / 'build/ctools/cformat', '-2', data], capture_output=True)
        args += ['-drive9type', '1571', '-drive9truedrive', '-9', data]
    if d81:
        copy = work / 'data.d81'
        shutil.copyfile(d81, copy)
        args += ['-drive9type', '1581', '-drive9truedrive', '-9', copy]
    monitor = []
    for addr in range(0x5f01, 0x5f07):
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
    if len(times) != 6 or len(re.findall(r'\.C:5f0[1-6] +C9 +RET', log, re.I)) != 6:
        raise ValueError(f'Unexpected benchmark checkpoints: {log}')
    print(profile, f'{kib} KiB: console, first read, second read, 64 lookups, 8 directory scans (VICE cycles):', *times[1:])
    if d81:
        run([ctools, disk, 'g', 'proof.bin'], cwd=work, capture_output=True)
        if (work / 'proof.bin').read_bytes() != (work / 'TIMING.BIN').read_bytes():
            raise ValueError('1581 data mismatch')
        print('1581 wrote and read back 12 KiB.')
    if test_ram_drives:
        copies = [('large.bin', work / 'help.hlp')]
        if reu:
            copies.append(('small.bin', work / 'TIMING.BIN'))
        for output, expected in copies:
            run([ctools, data, 'g', output], cwd=work, capture_output=True)
            if (work / output).read_bytes() != expected.read_bytes():
                raise ValueError(f'RAM disk data mismatch in {output}')
        print('Verified both banks of N:' + (' and a distinct file on M:.' if reu else ' with the REU disabled.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--benchmark-kib', type=int, choices=range(1, 32), metavar='1..31',
                        help='measure file reads without running the drive-copy regressions')
    parser.add_argument('profiles', nargs='*')
    options = parser.parse_args()
    for name in options.profiles or ['standard', 'expanded', 'expanded-no-reu']:
        image = root / 'build' / (name + '.d71')
        if name == 'expanded-no-reu':
            image = root / 'build/expanded.d71'
        if name == '1581':
            if not os.getenv('TEST_D81'):
                sys.exit('Set D81 to a writable-format C128 CP/M system image')
            image = root / 'build/standard.d71'
        if Path(name).is_file():
            image = Path(name).resolve()
        with tempfile.TemporaryDirectory() as temp:
            try:
                test(image, name, Path(temp), options.benchmark_kib or 12, options.benchmark_kib is not None)
            except Exception:
                failed = Path(tempfile.mkdtemp(prefix='c128-test-'))
                shutil.copytree(temp, failed, dirs_exist_ok=True)
                print('Failed test artifacts:', failed, file=sys.stderr)
                raise

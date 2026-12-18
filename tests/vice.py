"""Run unmodified BIOS code with a guest workload on disposable disks."""
import argparse
import hashlib
import json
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


def test(image, profile, work, kib=12, benchmark=False, directory=False):
    disk = work / 'boot.d71'
    shutil.copyfile(image, disk)
    guest = work / 'A/0'
    guest.mkdir(parents=True)
    shutil.copyfile(root / 'tools/cpm/mac.com', guest / 'MAC.COM')
    shutil.copyfile(root / 'tools/cpm/EXIT.COM', guest / 'EXIT.COM')
    printer = 0 if benchmark else {'standard': 1, 'expanded-no-reu': 2}.get(profile, 0)
    tpa_page = 0
    if 'tpa60' in image.stem.split('-'):
        tpa_page = 0xec if image.stem.endswith('-zccp') else 0xf0
    (guest / 'WORKLOAD.LIB').write_bytes(
        f'records equ {8 * kib}\r\nprinter equ {printer}\r\n\x1a'.encode())
    source = (root / 'tests/BENCH.ASM').read_bytes()
    (guest / 'BENCH.ASM').write_bytes(source.replace(b'\n', b'\r\n') + b'\x1a')
    run([root / 'build/RunCPM'], cwd=work, input=b'mac bench $pz-s\nexit\n',
        stdout=subprocess.DEVNULL, timeout=15)
    listing = (guest / 'BENCH.PRN').read_bytes()
    if re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', listing):
        raise ValueError('MAC reported errors in BENCH.PRN')
    hexfile = guest / 'BENCH.HEX'
    hexfile.write_bytes(hexfile.read_bytes().split(b'\x1a')[0])
    run(['objcopy', '-I', 'ihex', '-O', 'binary', guest / 'BENCH.HEX', work / 'BENCH.COM'])
    (work / 'TIMING.BIN').write_bytes(bytes(range(256)) * (4 * kib))
    # Install HALT at $1234 and jump there after the final CCP command.
    done = bytes.fromhex('21 34 12 36 76 e9')
    if tpa_page:
        # Inspect the last transient, after SUBMIT releases its workspace.
        # DE holds the BDOS vector. B and C hold the last TPA byte before and after inversion.
        done = (bytes.fromhex('2a 06 00 eb 21') + (tpa_page * 256 - 1).to_bytes(2, 'little')
                + bytes.fromhex('46 78 2f 77 4e 70') + done)
    (work / 'DONE.COM').write_bytes(done)
    commands = ['bench']
    full_banks = profile in ('expanded', 'expanded-no-reu')
    suffix = re.sub(r'^-(head|both|read|dir[134]|cpir|hash|combined|media|ordered|walk|lookup|burst|keep|stream|mfm|mfmdir|clean)(?=-|$)', '', os.getenv('PROFILE_SUFFIX', ''))
    addr = suffix.removeprefix('-tpa60').removeprefix('-reumove').removesuffix('-zccp').removesuffix('-geo').lstrip('-') if image.stem != 'cpmfast' else ''
    geo_active = not benchmark and image.stem.removesuffix('-zccp').endswith('-geo')
    reu = profile == 'expanded' and not benchmark and addr != 'df00' and not geo_active
    test_ram_drives = full_banks and not benchmark
    serial = bool(addr) and not benchmark
    if serial:
        # Output through BDOS AUXOUT, then check the byte returned by AUXIN.
        commands += ['initacia off', 'initacia', 'qterm echo.cht',
                     'device 6551[9600]', 'device auxout:=6551', 'device auxin:=6551', 'serial']
        # Failure leaves QTERM in terminal mode. Only a matching reply executes !Q.
        (work / 'ECHO.CHT').write_bytes(b''.join(
            f'-{chr(byte)}-{chr(byte)}-30-1-{i+2}-0-\r\n'.encode()
            for i, byte in enumerate(b'QTERM6551')) + b'!Q\r\n\x1a')
        (guest / 'SERIAL.ASM').write_bytes((root/'tests/SERIAL.ASM').read_bytes().replace(b'\n', b'\r\n')+b'\x1a')
        run([root/'build/RunCPM'], cwd=work, input=b'mac serial $pz-s\nexit\n',
            stdout=subprocess.DEVNULL, timeout=15)
        assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', (guest/'SERIAL.PRN').read_bytes())
        serial_hex = guest/'SERIAL.HEX'
        serial_hex.write_bytes(serial_hex.read_bytes().split(b'\x1a')[0])
        run(['objcopy', '-I', 'ihex', '-O', 'binary', serial_hex, work/'SERIAL.COM'])
    if test_ram_drives:
        commands += ['pip n:check.bin=a:help.hlp[or]']
        if reu or geo_active:
            commands += ['pip m:check.bin=a:timing.bin[o]', 'pip b:small.bin=m:check.bin[o]']
        commands += ['pip b:large.bin=n:check.bin[or]']
    d81 = os.getenv('TEST_D81') if profile == '1581' else None
    csdb_zpm = d81 and hashlib.sha256(Path(d81).read_bytes()).hexdigest() == (
        'e2655a19c3acbbed7855edaf9d439b8c1686c231d10a45e8608c40564bf50235')
    if csdb_zpm:
        # This packed release needs directory slots and data blocks on
        # the scratch copy before PIP creates its temporary file.
        commands += ['pip a:fromzpm.com=b:format81.com[or]', 'erase b:qterm.com']
    if d81:
        commands += ['pip b:c128test.bin=a:timing.bin[o]', 'pip a:proof.bin=b:c128test.bin[o]']
    commands.append('done')
    (work / 'PROFILE.SUB').write_bytes(('\r\n'.join(commands) + '\r\n\x1a').encode())
    if test_ram_drives:
        run([ctools, disk, 'g', 'help.hlp'], cwd=work, capture_output=True)
    run([ctools, disk, 'e', 'profile.sub'], capture_output=True)
    for name in (('dir.com', 'gencom.com', 'ed.com', 'keyfig.com') if addr else ('initdir.com', 'ed.com')):
        run([ctools, disk, 'e', name], capture_output=True)
    files = ['PROFILE.SUB', 'BENCH.COM', 'TIMING.BIN', 'DONE.COM']
    if directory == 'late':
        files.remove('TIMING.BIN')
    run([ctools, disk, 'p', *[work / f for f in files]], capture_output=True)
    if serial:
        run([ctools, disk, 'p', work / 'SERIAL.COM', work / 'ECHO.CHT'], capture_output=True)
    if benchmark:
        # Populate several 1 KiB directory records without using data blocks.
        entries = [work / f'X{i:03}.TMP' for i in range(64)]
        for entry in entries:
            entry.touch()
        if directory == 'late':
            entries.append(work / 'TIMING.BIN')
        run([ctools, disk, 'p', *entries], capture_output=True)
    args = [os.getenv('X128', 'x128'), '-default', '-console', '-warp', '+sound', '-80col',
            '-drive8type', '1571', '-drive8truedrive', '-8', disk]
    if printer == 1:
        args += ['-iecdevice4', '-device4', '1', '-pr4drv', 'raw', '-pr4output', 'text',
                 '-pr4txtdev', '0', '-prtxtdev1', 'printer.out']
    if addr:
        args += ['-acia1', '-acia1mode', '1', '-acia1base', '0x' + addr,
                 '-myaciadev', '0', '-rsdev1', '|tee -a serial.bin']
    if os.getenv('VICE_DATA'):
        args += ['-directory', os.environ['VICE_DATA']]
    data = work / 'data.d71'
    args += ['-c128fullbanks' if full_banks else '+c128fullbanks']
    args += ['-reu', '-reusize', '512'] if reu else ['+reu']
    if geo_active:
        args += ['-georam', '-georamsize', '512']
    if test_ram_drives:
        run([root / 'build/ctools/cformat', '-2', data], capture_output=True)
        args += ['-drive9type', '1571', '-drive9truedrive', '-9', data]
    if d81:
        copy = work / 'data.d81'
        shutil.copyfile(d81, copy)
        args += ['-drive9type', '1581', '-drive9truedrive', '-9', copy]
    # The common IM2 vector must never run with only the top 4 KiB shared.
    # Keep this breakpoint across both the initial CCP save and warm reloads.
    check_irq = not benchmark
    monitor = ['break fdfd if @io:$d506 == $09', 'command 1 "quit"'] if check_irq else []
    if directory:
        from zpm3_profile import checkpoints, media_commands, profile_directory
        points, table = checkpoints(image, (work/'BENCH.COM').read_bytes())
    first = 2 if check_irq else 1
    for number, marker in enumerate(range(0x5f01, 0x5f07), first):
        if directory and marker >= 0x5f03:
            monitor += [f'trace exec {addr:04x}' for addr in points.values()]
        monitor += [f'break {marker:04x}',
                    'g', f'delete {number}' if check_irq else 'delete', 'stopwatch', 'stopwatch reset']
        if directory in ('poll', 'poll-search') and marker == 0x5f02:
            from zpm3_poll import poll_commands
            from media_contents import contents
            system = contents(image)[0][0, b'CPM+    SYS']
            monitor += poll_commands(work, system, image.stem, '1571', target=0,
                                     search=directory == 'poll-search')
        if directory == 'fixed' and marker in (0x5f04, 0x5f06):
            monitor += media_commands(table, restore=marker == 0x5f06)
    if serial:
        monitor += ['break 5f09', 'break 5f07', 'g', 'r',
                    'bsave "serial-byte" 0 5f08 5f08',
                    f'delete {first + 6}', f'delete {first + 7}']
    if reu:
        # Arm after the timed workload, before the PIP round trip through M:.
        monitor += ['watch store df01 if (@io:$d030 & $01) == $01',
                    f'command {first + 6 + 2 * int(serial)} "quit"']
    monitor += ['break 1234', 'g', 'r', 'bank vdc', 'bsave "screen.bin" 0 0000 07cf', 'detach 8', 'quit']
    (work / 'test.mon').write_text('\n'.join(monitor) + '\n')
    args += ['-initbreak', 'reset', '-moncommands', 'test.mon', '-monlog', '-monlogname', 'test.log',
             '-limitcycles', '600000000']
    with (work / 'vice.log').open('wb') as log:
        run(args, cwd=work, stdout=log, stderr=subprocess.STDOUT, timeout=180)
    log = (work / 'test.log').read_text(errors='replace')
    if re.search(r'Stop on +exec fdfd', log, re.I):
        raise ValueError('Z80 accepted an interrupt while the CCP copy exposed bank 1')
    if not re.search(r'\.C:1234 +76 +HALT', log, re.I):
        raise ValueError('Guest did not finish')
    if tpa_page:
        regs = re.search(r'(?im)^\.;1234 +[0-9a-f]{4} +([0-9a-f]{2})([0-9a-f]{2}) +([0-9a-f]{4})', log)
        if not regs:
            raise ValueError('Missing TPA probe registers')
        original, readback, vector = (int(value, 16) for value in regs.groups())
        if original ^ readback != 0xff or vector != tpa_page * 256 + 6:
            raise ValueError(f'TPA probe returned BC={original:02x}{readback:02x} DE={vector:04x}')
    times = re.findall(r'Stopwatch: *(\d+)', log, re.I)
    if len(times) != 6 or len(re.findall(r'\.C:5f0[1-6] +C9 +RET', log, re.I)) != 6:
        raise ValueError(f'Unexpected benchmark checkpoints: {log}')
    print(profile, f'{kib} KiB: console, first read, second read, 64 lookups, 8 directory scans (VICE cycles):', *times[1:])
    if directory:
        stats = profile_directory(log, times, points)
        if directory == 'fixed':
            assert stats['lookups']['invalidate'] == stats['scans']['invalidate'] == 0
        if directory in ('poll', 'poll-search'):
            assert stats['lookups']['read'] == stats['lookups']['invalidate'] == 0, stats
        print(json.dumps(stats), flush=True)
    if printer == 1 and (work / 'printer.out').read_bytes() != b'K':
        raise ValueError('IEC printer output mismatch')
    if serial:
        if not re.search(r'\.C:5f07 +C9 +RET', log, re.I):
            raise ValueError('ACIA loopback returned byte '+(work/'serial-byte').read_bytes().hex())
        assert (work/'serial-byte').read_bytes() == b'Z', ('Unexpected BDOS AUX byte', (work/'serial-byte').read_bytes().hex())
        if (work / 'serial.bin').read_bytes() != b'QTERM6551Z':
            raise ValueError('Expected QTERM and BDOS bytes on the SwiftLink wire')
        print('Verified QTERM chat and BDOS auxiliary I/O through the SwiftLink loopback.')
    if d81:
        run([ctools, disk, 'g', 'proof.bin'], cwd=work, capture_output=True)
        if (work / 'proof.bin').read_bytes() != (work / 'TIMING.BIN').read_bytes():
            raise ValueError('1581 data mismatch')
        if csdb_zpm:
            run([ctools, disk, 'g', 'fromzpm.com'], cwd=work, capture_output=True)
            if (work / 'fromzpm.com').read_bytes() != (root / 'assets/programs/FORMAT81.COM').read_bytes():
                raise ValueError('Archived FORMAT81 differs after reading the CSDb D81')
        print('1581 wrote and read back 12 KiB.')
    if test_ram_drives:
        copies = [('large.bin', work / 'help.hlp')]
        if reu or geo_active:
            copies.append(('small.bin', work / 'TIMING.BIN'))
        for output, expected in copies:
            run([ctools, data, 'g', output], cwd=work, capture_output=True)
            if (work / output).read_bytes() != expected.read_bytes():
                raise ValueError(f'RAM disk data mismatch in {output}')
        print('Verified both banks of N:' + (' and a distinct file on M:.' if reu or geo_active else ' with the REU disabled.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--benchmark-kib', type=int, choices=range(1, 32), metavar='1..31',
                        help='measure file reads without running the drive-copy regressions')
    parser.add_argument('--directory', choices=['normal', 'fixed', 'late', 'poll', 'poll-search'],
                        help='trace ZPM3 with normal layout, unchanged media, late file or drive polling')
    parser.add_argument('profiles', nargs='*')
    options = parser.parse_args()
    if options.directory and not options.benchmark_kib:
        parser.error('--directory requires --benchmark-kib')
    for name in options.profiles or ['standard', 'expanded', 'expanded-no-reu']:
        suffix = os.getenv('PROFILE_SUFFIX', '')
        image = root / 'build' / (name + suffix + '.d71')
        if name == 'expanded-no-reu':
            image = root / 'build' / ('expanded' + suffix + '.d71')
        if name == '1581':
            if not os.getenv('TEST_D81'):
                sys.exit('Set D81 to a writable-format C128 CP/M system image')
            image = root / 'build' / ('standard' + suffix + '.d71')
        if Path(name).is_file():
            image = Path(name).resolve()
        with tempfile.TemporaryDirectory() as temp:
            try:
                test(image, name, Path(temp), options.benchmark_kib or 12, options.benchmark_kib is not None, options.directory)
            except Exception:
                failed = Path(tempfile.mkdtemp(prefix='c128-test-'))
                shutil.copytree(temp, failed, dirs_exist_ok=True)
                print('Failed test artifacts:', failed, file=sys.stderr)
                raise

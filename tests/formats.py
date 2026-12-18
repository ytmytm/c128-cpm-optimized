"""Format two disposable 1581 disks, remount, and verify a timed PIP round trip."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from vice import root, ctools


def run_disk(work, monitor):
    (work / 'test.log').unlink(missing_ok=True)
    (work / 'test.mon').write_text('\n'.join(monitor + ['detach 9', 'detach 8', 'quit']) + '\n')
    args = [os.getenv('X128', 'x128'), '-default', '-console', '-warp', '+sound', '-80col',
            '-drive8type', '1571', '-drive8truedrive', '-8', 'boot.d71',
            '-drive9type', '1581', '-drive9truedrive', '-9', 'data.d81',
            '-initbreak', 'reset', '-moncommands', 'test.mon', '-monlog', '-monlogname', 'test.log',
            '-limitcycles', '500000000']
    if os.getenv('VICE_DATA'):
        args += ['-directory', os.environ['VICE_DATA']]
    with (work / 'vice.log').open('wb') as output:
        subprocess.run(args, cwd=work, check=True, stdout=output, stderr=output, timeout=150)
    log = (work / 'test.log').read_text()
    if not re.search(r'\.C:5f73 +C9 +RET', log, re.I):
        raise ValueError('CP/M did not finish the command sequence')
    return re.findall(r'Stopwatch: *(\d+)', log)


def checkpoint(number):
    return [f'break 5f{number:02x}', 'g', 'delete', 'stopwatch', 'stopwatch reset']


def trial(work, reference, gp):
    profile = 'standard' + os.getenv('PROFILE_SUFFIX', '')
    disk = work / 'boot.d71'
    data = work / 'data.d81'
    shutil.copyfile(reference, data)

    def ct(*args):
        subprocess.run([ctools, disk, *args], cwd=work, capture_output=True, check=True)

    def stage(commands):
        shutil.copyfile(root / 'build' / (profile + '.d71'), disk)
        ct('e', 'help.hlp')
        ct('e', 'profile.sub')
        (work / 'PROFILE.SUB').write_bytes(('\r\n'.join(commands) + '\r\n\x1a').encode())
        ct('p', 'PROFILE.SUB', 'BEG.COM', 'MID.COM', 'DONE.COM')

    for number, name in ((0x71, 'BEG'), (0x72, 'MID'), (0x73, 'DONE')):
        # Each command provides a unique Z80 breakpoint in otherwise unused TPA.
        (work / (name + '.COM')).write_bytes(bytes([0x21, number, 0x5f, 0x36, 0xc9,
                                                    0xcd, number, 0x5f, 0xc3, 0, 0]))
    formatter = 'format81.com' if gp else 'format.com'
    stage(['beg', 'format81 b:', 'done'] if gp else ['b:', 'a:beg', 'a:format', 'a:done'])
    ct('g', formatter)
    program = bytearray((work / formatter).read_bytes())
    # Supply keystrokes only in the scratch copy of each interactive formatter.
    if gp:
        for pos, key in ((0x178, ord('$')), (0x1d7, ord('N'))):
            assert program[pos:pos+3] == bytes.fromhex('cd 05 00')
            program[pos:pos+3] = bytes([0x3e, key, 0])
    else:
        assert program[0x653:0x65d] == bytes.fromhex('3e 02 cd 3f 07 04 28 f8 05 c9')
        program[0x653:0x65d] = bytes.fromhex('21 00 20 46 23 22 54 07 c9 00')
        program.extend(bytes(0x1f00 - len(program)))
        program.extend((1, 11, 39))  # RETURN, $, N in the C128 key matrix
    (work / formatter).write_bytes(program)
    ct('e', formatter)
    ct('p', formatter)
    _, format_cycles = run_disk(work, checkpoint(0x71) + checkpoint(0x73))
    media = data.read_bytes()
    if media == reference.read_bytes() or (gp and media != bytes([0xe5]) * 819200):
        raise ValueError('Unexpected freshly formatted media')
    if not gp and media[0x61800:0x6180d] != b'\x28\x03D\0CP/M PLUS':
        raise ValueError('Commodore FORMAT did not install the 1581 header on track 40')
    stage(['b:', 'a:beg', 'a:pip b:sample.bin=a:source.bin[o]', 'a:done'])
    source = bytes((i ^ (i >> 7)) & 255 for i in range(32 * 1024))
    (work / 'SOURCE.BIN').write_bytes(source)
    ct('p', 'SOURCE.BIN')
    monitor = []
    if gp:
        # Locate the selector using its call to dsk$window$remove, 0x73
        # bytes after the keyboard polling loop in this R6 BIOS.
        system = (root / 'build' / profile / 'CPM+.SYS').read_bytes()
        match, = re.finditer(rb'\xcd..\x04\x28\xfa\x05\x78\xfe\x01\x20\x16\x79\xe6\x04\x28\x02\x3e\x80\x32..\xcd(..)', system, re.S)
        pc = int.from_bytes(match[1], 'little') - 0x73
        # Right moves from Epson QX10 to GP. Ctrl+Return locks the choice.
        monitor += [f'break {pc:04x}', 'g', 'bank ram', '> fd63 56 00', '> fd61 65',
                    'g', 'delete', 'bank vdc', 'bsave "choice.bin" 0 0000 07cf',
                    'bank ram', '> fd65 01 04', '> fd61 67', 'bank cpu']
    monitor += checkpoint(0x71)
    _, write = run_disk(work, monitor + checkpoint(0x73))
    # A fresh instance resets both the CP/M buffers and the 1581's track cache.
    stage(['b:', 'a:beg', 'a:pip a:proof.bin=b:sample.bin[o]', 'a:mid', 'a:diskinfo', 'a:done'])
    # Stop the PIP timer before DISKINFO, then check the report on the mounted drive.
    read_monitor = monitor + checkpoint(0x72) + checkpoint(0x73)
    _, read, _ = run_disk(work, read_monitor + ['bank vdc', 'bsave "info.bin" 0 0000 077f'])
    screen = (work / 'info.bin').read_bytes()
    tracks = 80 if gp else 159
    if (not re.search(rb'Drive assignment +B:', screen)
            or not re.search(rb'No\. of data tracks +' + str(tracks).encode() + rb' ', screen)
            or b'Permanent media?' not in screen):
        raise ValueError(f'Incomplete or incorrect DISKINFO report for {tracks} tracks')
    if gp and b'1581 GP' not in (work / 'choice.bin').read_bytes():
        raise ValueError('The selected BIOS geometry was not 1581 GP')
    ct('g', 'proof.bin')
    if (work / 'proof.bin').read_bytes() != source:
        raise ValueError('32 KiB file differs after disk transfer')
    print('GP' if gp else 'Commodore', 'format / 32 KiB PIP write / read cycles:',
          format_cycles, write, read, flush=True)


if __name__ == '__main__':
    reference = Path(sys.argv[1]).resolve()
    for gp in (False, True):
        with tempfile.TemporaryDirectory() as temp:
            try:
                trial(Path(temp), reference, gp)
            except Exception:
                failed = Path(tempfile.mkdtemp(prefix='c128-format-'))
                shutil.copytree(temp, failed, dirs_exist_ok=True)
                print('Failed test artifacts:', failed, file=sys.stderr)
                raise

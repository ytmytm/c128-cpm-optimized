"""Measure identical BIOS write sequences and verify physical REU contents."""
import re
import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

from bootmedia import boot, root

parser = argparse.ArgumentParser()
parser.add_argument('image', nargs='?', type=Path)
parser.add_argument('--georam', action='store_true')
options = parser.parse_args()

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    drive = work / 'A/0'
    drive.mkdir(parents=True)
    for name in ('mac.com', 'EXIT.COM'):
        shutil.copyfile(root / 'tools/cpm' / name, drive / name.upper())
    for path in (root / 'tests/MULTIO.ASM', root / 'bios/Z80.LIB'):
        (drive / path.name).write_bytes(path.read_bytes().replace(b'\n', b'\r\n') + b'\x1a')
    subprocess.run([root / 'build/RunCPM'], cwd=work, input=b'mac multio $pz-s\nexit\n',
                   stdout=subprocess.DEVNULL, check=True, timeout=15)
    assert not re.search(rb'(?m)^[A-Z?] +\t', (drive / 'MULTIO.PRN').read_bytes())
    obj = drive / 'MULTIO.HEX'
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, work / 'MULTIO.COM'], check=True)
    original = options.image or root / ('build/standard-geo.d71' if options.georam else 'build/standard.d71')
    image = work / original.name
    shutil.copyfile(original, image)
    # Expanded images need space for the guest before boot() removes ED.COM.
    subprocess.run([root / 'build/ctools/ctools', image, 'e', 'help.hlp'], check=True)
    subprocess.run([root / 'build/ctools/ctools', image, 'p', work / 'MULTIO.COM'], check=True)
    chip = work / 'reu.bin'
    chip.write_bytes(bytes(524288))
    monitor = 'break 9004\ncommand 1 "quit"\n'
    for start in (0x9007, 0x9005, 0x9009, 0x9013, 0x9015, 0x9017, 0x9019, 0x900b, 0x900d, 0x900f, 0x9011):
        monitor += f'break {start:04x}\ng\nstopwatch reset\nbreak {start+1:04x}\ng\nstopwatch\n'
    monitor += ('break 9001\ng\nstopwatch reset\nbreak 9002\ng\nstopwatch\nstopwatch reset\n'
                'break 9003\ng\nstopwatch\ndelete\nbreak 1234\ng\nr\nquit\n')
    extra = (['-georam', '-georamsize', '512', '-georamimage', chip, '-georamimagerw']
             if options.georam else ['-reu', '-reusize', '512', '-reuimage', chip, '-reuimagerw'])
    boot(work, image, 8, 'd71', ['multio'], extra, monitor)
    data = chip.read_bytes()
    expected = bytes(((i >> 8) ^ i) & 255 for i in range(0x4000, 0x8000))
    assert data[320*256:384*256] == expected
    assert data[576*256:640*256] == expected
    assert data[512*256:576*256] == expected[:256] + bytes(63*256)
    if data[:11] == b' C128MOVE  ':
        scratch = bytes(((i >> 8) ^ i) & 255 for i in range(0x3400, 0x3600))
        assert data[-65536:-65536+512] == scratch, 'MOVE did not use its reserved REU bank'
        print('Reserved 64 KiB REU bank verified independently of M: data.')
    times = re.findall(r'Stopwatch: *(\d+)', (work / 'monitor').read_text())
    assert len(times) == 13
    print('512-byte XMOVE/MOVE (1 to 0 / 0 to 0 / 0 to 1):', *times[:3], 'cycles')
    print('512-byte unaligned BIOS MOVE under DI (write / read):', *times[3:5], 'cycles')
    print('128-byte unaligned BIOS MOVE under DI (read):', times[5], 'cycles')
    print('64 unaligned 128-byte BIOS transfers under EI (read):', times[6], 'cycles')
    print('512-byte MMU window (write / read), 256-byte bursts:', *times[7:9], 'cycles')
    print('512-byte MMU window (write / read), 16-byte bursts:', *times[9:11], 'cycles')
    print('16 KiB writes via BDOS 50, 64 singles / one MULTIO run:', *times[11:], 'cycles')

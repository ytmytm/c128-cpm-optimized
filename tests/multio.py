"""Measure identical BIOS write sequences and verify physical REU contents."""
import re
import shutil
import sys
import subprocess
import tempfile
from pathlib import Path

from bootmedia import boot, root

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
    image = work / 'standard.d71'
    shutil.copyfile(Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'build/standard.d71', image)
    subprocess.run([root / 'build/ctools/ctools', image, 'p', work / 'MULTIO.COM'], check=True)
    chip = work / 'reu.bin'
    chip.write_bytes(bytes(524288))
    monitor = ('break 9004\ncommand 1 "quit"\n'
               'break 9005\ng\nstopwatch reset\nbreak 9006\ng\nstopwatch\n'
               'break 9001\ng\nstopwatch reset\nbreak 9002\ng\nstopwatch\nstopwatch reset\n'
               'break 9003\ng\nstopwatch\nbreak 1234\ng\nr\nquit\n')
    boot(work, image, 8, 'd71', ['multio'], ['-reu', '-reusize', '512', '-reuimage', chip,
         '-reuimagerw'], monitor)
    data = chip.read_bytes()
    expected = bytes(((i >> 8) ^ i) & 255 for i in range(0x4000, 0x8000))
    assert data[320*256:384*256] == expected
    assert data[576*256:640*256] == expected
    assert data[512*256:576*256] == expected[:256] + bytes(63*256)
    times = re.findall(r'Stopwatch: *(\d+)', (work / 'monitor').read_text())
    assert len(times) == 3
    print('Same-bank 512-byte XMOVE/MOVE:', times[0], 'cycles')
    print('16 KiB writes via BDOS 50, 64 singles / one MULTIO run:', *times[1:], 'cycles')

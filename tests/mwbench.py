"""Run Wehrens' standalone console and disk benchmarks on disposable media."""
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from bootmedia import boot, root

source = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    image = work / 'standard.d71'
    shutil.copyfile(root / 'build/standard.d71', image)
    subprocess.run([root / 'build/ctools/ctools', image, 'e', 'help.hlp'], check=True)
    for name, digest in (
        ('BMARK.COM', '6cde1ce6ff08d718230c8f455e6238f3d2729548c85bf309cfc2f89ad27be90a'),
        ('IOMARK.COM', '29f177c19bcf2789ea6dea8f0791360be7db5ec44a53379c4d6186b9d2448502'),
    ):
        program = source / name
        if hashlib.sha256(program.read_bytes()).hexdigest() != digest:
            sys.exit(f'Unexpected {name} revision for stopwatch addresses')
        subprocess.run([root / 'build/ctools/ctools', image, 'p', program], check=True)
    chip = work / 'reu.bin'
    chip.write_bytes(bytes(2 << 20))
    monitor = '''break 013b if @cpu:$0110 == $6e && C == $01
g
delete
break 0534
g 013e
delete
bank vdc
bsave "display" 0 0000 07cf
bank cpu
stopwatch reset
break 1234
g
stopwatch
r
bank vdc
bsave "screen" 0 0000 07cf
quit
'''
    boot(work, image, 8, 'd71', ['bmark', 'm:', 'a:iomark', 'a:'],
         ['-reu', '-reusize', '2048', '-reuimage', chip, '-reuimagerw'], monitor)
    output = (work / 'display').read_bytes().decode('ascii', errors='replace')
    for row in range(0, len(output), 80):
        line = output[row:row+80].strip()
        if '=0' in line:
            print(line)
    directory = chip.read_bytes()[:8192]
    entries = [
        directory[p:p+32] for p in range(0, len(directory), 32)
        if directory[p:p+12] == b'\0IOTEST  ZER']
    assert entries
    block_count = sum(sum(b != 0 for b in e[16:]) for e in entries)
    assert block_count * 8192 == 800 * 1024
    trace = (work / 'monitor').read_text()
    cycles, = re.findall(r'Stopwatch: *(\d+)', trace)
    print('BMARK completed. IOMARK wrote 800 KiB on a 2 MiB REU. Command sequence:', cycles, 'cycles.')

"""Count public BIOS entries and CPU handoffs around two real PIP commands."""
from collections import Counter
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tests'))
from bootmedia import boot, fun65_address

image = root / 'build/expanded.d71'
system = (root / 'build/expanded/CPM+.SYS').read_bytes()
entry = int.from_bytes(system[4:6], 'little')
indices = {'CONST': 2, 'CONOUT': 4, 'SELDSK': 9, 'READ': 13, 'WRITE': 14,
           'MULTIO': 23, 'MOVE': 25, 'XMOVE': 29}
points = {name: entry + 3*i for name, i in indices.items()}
fun65 = fun65_address('expanded')
# Disk I/O enters at ?fun65+3; sample after the common LD A,(vic$cmd).
# The following instruction is CPI 13, thirteen bytes from the main entry.
points.update({'8502 wrapper entry': fun65, '8502 command': fun65 + 13,
               'CPU handoff': 0xffe6, 'IRQ': 0xfdfd})
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    disk = work / image.name
    shutil.copyfile(image, disk)
    tool = root / 'build/ctools/ctools'
    subprocess.run([tool, disk, 'e', 'ed.com'], check=True, capture_output=True)
    marker = work / 'BEG.COM'
    marker.write_bytes(bytes.fromhex('21 01 5f 36 c9 cd 01 5f c3 00 00'))
    subprocess.run([tool, disk, 'p', marker], check=True, capture_output=True)
    monitor = 'break 5f01\ng\ndelete\n'
    for number, (name, pc) in enumerate(points.items(), 1):
        monitor += f'trace exec {pc:04x}\n'
        if name in ('8502 command', 'MULTIO', 'MOVE', 'XMOVE'):
            monitor += f'command {number} \"r\"\n'
    monitor += ('break 1234\ng\nr\nbank vdc\n'
                'bsave "screen" 0 0000 07cf\nquit\n')
    boot(work, disk, 8, 'd71',
         ['beg', 'pip n:help.bin=a:help.hlp[r]', 'pip m:copy.bin=n:help.bin[r]'],
         ['-reu', '-reusize', '512'], monitor)
    text = (work / 'monitor').read_text()
    count = Counter(int(pc, 16) for pc in re.findall(r'^\.C:([0-9a-f]{4}) ', text, re.M))
    assert b'ERROR' not in (work / 'screen').read_bytes()
    print('Expanded, 512 KiB REU; PIP A:HELP.HLP -> N:HELP.BIN -> M:COPY.BIN')
    print('Counts exclude initial boot, include command loading, output and warm reloads.')
    for name, pc in points.items():
        print(f'{name}: {count[pc]}')
    regs = re.findall(r'^\.;([0-9a-f]{4}) +([0-9a-f]{4}) +([0-9a-f]{4}) ', text, re.M)
    for name in ('8502 command', 'MULTIO', 'MOVE', 'XMOVE'):
        histogram = Counter((int(af, 16) >> 8 if name == '8502 command' else
                             int(bc, 16) & 255 if name == 'MULTIO' else int(bc, 16))
                            for pc, af, bc in regs if int(pc, 16) == points[name])
        print(name, 'A/BC histogram:', dict(sorted(histogram.items())))
    assert count[points['8502 command']] == count[points['CPU handoff']], 'Missed CPU handoff path'
    print('Entry counts measure frequency, not inclusive or exclusive CPU time.')

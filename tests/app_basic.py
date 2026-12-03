"""Run archived BASIC-80 against the real C128 BIOS using synthetic file data."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from bootmedia import boot, root

image, reference = (Path(arg).resolve() for arg in sys.argv[1:])
if reference.suffix.lower() == '.zip':
    with ZipFile(reference) as archive:
        raw = archive.read('zpm3.16mREU.d81')
else:
    raw = reference.read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'e2655a19c3acbbed7855edaf9d439b8c1686c231d10a45e8608c40564bf50235', 'Use the original XmikeX zpm3.16mREU.d81'
# The BASIC executable crosses the reserved 5 KiB boot track. Allocation
# block numbers address the logical filesystem, not raw D81 file offsets.
logical = raw[:0x61800] + raw[0x62c00:]
parts = []
for pos in range(0, 4096, 32):
    entry = logical[pos:pos+32]
    if entry[0] != 0 or bytes(c & 127 for c in entry[1:12]) != b'MBASIC  COM':
        continue
    extent = (entry[12] & 31) + (entry[14] << 5)
    blocks = [int.from_bytes(entry[i:i+2], 'little') for i in range(16, 32, 2)]
    data = b''.join(logical[n*2048:(n+1)*2048] for n in blocks if n)
    parts.append((extent, data[:entry[15]*128]))
program = b''.join(data for _, data in sorted(parts))
assert hashlib.sha256(program).hexdigest() == '4deccfc2cfd2af553cd15ff6ef21d11b97a23b50999d35d4d9cbb4db270fe91f'
source = '''10 OPEN "O",1,"RESULT.TXT"
20 FOR I=1 TO 100
30 PRINT #1,I*I
40 NEXT I
50 CLOSE 1
60 OPEN "I",1,"RESULT.TXT"
70 FOR I=1 TO 100
80 INPUT #1,N
90 IF N<>I*I THEN 160
100 NEXT I
110 CLOSE 1
120 PRINT "BASIC TEST DONE"
130 SYSTEM
160 PRINT "BASIC READBACK FAILED"
170 SYSTEM
'''
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    disk = work/image.name
    shutil.copyfile(image, disk)
    tool = root/'build/ctools/ctools'
    subprocess.run([tool, disk, 'e', 'help.hlp'], check=True, capture_output=True)
    (work/'MBASIC.COM').write_bytes(program)
    (work/'SMOKE.BAS').write_bytes(source.replace('\n', '\r\n').encode()+b'\x1a')
    subprocess.run([tool, disk, 'p', work/'MBASIC.COM', work/'SMOKE.BAS'], check=True, capture_output=True)
    # BASIC legitimately executes DEC SP at 1234. Qualify DONE's breakpoint
    # by its LD HL,1234 signature; boot() also checks the actual HALT opcode.
    monitor = ('break 1234 if HL == $1234\ng\nr\nbank vdc\n'
               'bsave "screen" 0 0000 07cf\nquit\n')
    boot(work, disk, 8, 'd71', ['mbasic smoke.bas'], monitor=monitor)
    screen = bytes(c & 127 for c in (work/'screen').read_bytes())
    assert b'BASIC TEST DONE' in screen and b'READBACK FAILED' not in screen
    subprocess.run([tool, work/'boot.d71', 'g', 'result.txt'], cwd=work, check=True, capture_output=True)
    values = [int(n) for n in (work/'result.txt').read_bytes().split(b'\x1a')[0].split()]
    assert values == [i*i for i in range(1, 101)]
print(image.stem, 'BASIC-80 5.21: computed, saved and reread 100 squares; host verified data and return to CCP.')

"""Time a verified read/write command on a true 1541 using a scratch D64."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tests'))
from bootmedia import boot

image = Path(sys.argv[1]).resolve()
tool = root / 'build/ctools/ctools'
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    disk = work / image.name
    shutil.copyfile(image, disk)
    marker = work / 'BEG.COM'
    marker.write_bytes(bytes.fromhex('21 01 5f 36 c9 cd 01 5f c3 00 00'))
    subprocess.run([tool, disk, 'p', marker], check=True, capture_output=True)
    monitor = ('break 5f01\ng\ndelete\nstopwatch reset\nbreak 1234\ng\n'
               'stopwatch\nr\nquit\n')
    boot(work, disk, 8, 'd64', ['beg', 'pip a:proof.com=a:diskinfo.com[o]'], monitor=monitor)
    subprocess.run([tool, work/'boot.d64', 'g', 'proof.com'], cwd=work, check=True, capture_output=True)
    subprocess.run([tool, image, 'g', 'diskinfo.com'], cwd=work, check=True, capture_output=True)
    assert (work/'proof.com').read_bytes() == (work/'diskinfo.com').read_bytes()
    cycles, = re.findall(r'Stopwatch: *(\d+)', (work/'monitor').read_text())
    print(image.stem, '1541 PIP DISKINFO.COM to PROOF.COM and return to DONE:',
          cycles, 'cycles; copied bytes verified')

"""Measure reset through PROFILE.SUB completion with disposable REU memory."""
from pathlib import Path
import re
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tests'))
from bootmedia import boot

image = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    boot(work, image, 8, 'd71', [], ['-reu', '-reusize', '512'],
         'stopwatch reset\nbreak 1234\ng\nstopwatch\nr\nquit\n')
    cycles, = re.findall(r'Stopwatch: *(\d+)', (work / 'monitor').read_text())
    print(image.stem, 'reset to PROFILE.SUB/DONE with fresh 512 KiB REU:', cycles,
          'cycles; includes loader, disk rotation and CCP')

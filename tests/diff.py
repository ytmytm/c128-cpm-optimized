"""Verify ZCPR-3.3 DIFF compares real files with our CP/M Plus ZCCP build."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from bootmedia import boot, root
from d81 import pack

image = Path(sys.argv[1]).resolve()
assert image.stem.endswith('-zccp'), 'DIFF requires ZCCP=y'
work = Path(os.getenv('RELEASE_TMP', root / 'build'))/('diff-'+image.stem)
work.mkdir(exist_ok=True)
staged = work/image.name
shutil.copyfile(image, staged)
for name, data in [('LEFT.TXT',b'ALPHA\r\n'),('SAME.TXT',b'ALPHA\r\n'),('OTHER.TXT',b'OMEGA\r\n')]:
    (work/name).write_bytes(data+b'\x1a')
subprocess.run([root/'build/ctools/ctools',staged,'p',*[work/n for n in ('LEFT.TXT','SAME.TXT','OTHER.TXT')]],check=True,capture_output=True)
staged.with_suffix('.d81').write_bytes(pack(staged.read_bytes(),(root/'assets/1581-system-track.bin').read_bytes()))
monitor = ('break 1234 if HL == $1234\ng\nr\nbank vdc\n'
           'bsave "screen" 0 0000 07cf\nquit\n')
boot(work,staged,8,'d81',['diff left.txt same.txt /iv','diff left.txt other.txt /iv'],monitor=monitor)
screen=bytes(c&127 for c in(work/'screen').read_bytes())
lines = [screen[p:p+80].rstrip() for p in range(0,len(screen),80)]
assert b'Need ZCPR' not in screen
assert screen.count(b'DIFF, Version 3.0') == 2
assert b'Files are identical' in screen
rows = [line.split() for line in lines if re.match(rb'^000[0-9] ',line)]
assert rows == [
    b'0000 0 41 65 A 4F 79 O'.split(),
    b'0001 1 4C 76 L 4D 77 M'.split(),
    b'0002 2 50 80 P 45 69 E'.split(),
    b'0003 3 48 72 H 47 71 G'.split(),
], rows
print(image.stem,'DIFF 3.0: identical files and four differing byte offsets verified; returned to CCP.')

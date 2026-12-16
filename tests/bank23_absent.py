"""Stop a 128K machine before the first N: access."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

image = Path(sys.argv[1]).resolve()
system = (image.with_suffix('') / 'CPM+.SYS').read_bytes()
linked = b''.join(reversed([system[i : i + 128] for i in range(0, len(system), 128)]))
# In RM23$init the label pointer relocates the initial directory read.
(probe,) = re.finditer(rb'(\xcd..\x21..\x11(..))\x01\x0c\x00\x1a\x13\xed\xa1', linked, re.DOTALL)
label = linked.index(b' BANKS23 ', probe.end())
pc = int.from_bytes(probe[2], 'little') - label + probe.start()
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    shutil.copyfile(image, work / 'boot.d81')
    (work / 'm').write_text(
        f'break {pc:04x}\ng\nr\nbank ram00\nbsave "site" 0 {pc:04x} {pc + 8:04x}\nquit\n'
    )
    data = ['-directory', os.environ['VICE_DATA']] if os.getenv('VICE_DATA') else []
    subprocess.run(
        [
            os.getenv('X128', 'x128'),
            '-default',
            *data,
            '-console',
            '-warp',
            '+sound',
            '-80col',
            '+c128fullbanks',
            '-drive8type',
            '1581',
            '-drive8truedrive',
            '-8',
            'boot.d81',
            '-moncommands',
            'm',
            '-initbreak',
            'reset',
            '-limitcycles',
            '110000000',
        ],
        cwd=work,
        timeout=140,
        check=True,
    )
    assert (work / 'site').read_bytes() == probe[1]
    print(f'Unsupported hardware: expanded attempts to initialize N: at ${pc:04x} on 128K')

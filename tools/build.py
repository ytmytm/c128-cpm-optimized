"""Assemble the BIOS with MAC/RMAC and install it on the FastCPM D71."""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
profile = sys.argv[1]
if profile not in ('standard', 'expanded'):
    sys.exit('Unknown hardware profile')
output = root / 'build' / profile
output.mkdir(exist_ok=True)
log = output / 'build.log'

# RMAC does many small file operations. Use local temporary storage even
# when the checkout lives on a network volume.
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    drive = work / 'A/0'
    drive.mkdir(parents=True)
    for src in (root / 'tools/cpm').iterdir():
        shutil.copyfile(src, drive / src.name.upper())
    for src in (root / 'bios').iterdir():
        data = src.read_bytes()
        if src.suffix != '.SPR':
            if src.name == 'CZ.SUB' and profile == 'standard':
                data = data.replace(b'rmac cxram23d $$pz-s\n', b'').replace(b',cxram23d,', b',')
            data = data.replace(b'\n', b'\r\n') + b'\x1a'
        (drive / src.name).write_bytes(data)
    (drive / 'PROFILE.LIB').write_text('bank23 equ %d\r\n\x1a' % (profile == 'expanded'))
    with log.open('wb') as out:
        try:
            subprocess.run([root / 'build/RunCPM'], cwd=work, input=b'submit cz\nexit\n',
                           stdout=out, stderr=subprocess.STDOUT, timeout=90, check=True)
        except subprocess.TimeoutExpired:
            sys.exit(f'CP/M build timed out. See {log}')
    trace = log.read_bytes()
    if (re.search(rb'(?im)^[A-Z?] +\t|UNDEFINED SYMBOL|^ERROR:', trace)
            or b'SYSTEM GENERATION DONE' not in trace or b'Closing CPM+.SYS file' not in trace):
        sys.exit(f'CP/M build failed. See {log}')
    system = drive / 'CPM+.SYS'
    image = output / 'system.d71'
    shutil.copyfile(root / 'assets/cpmfast.d71', image)
    ctools = root / 'build/ctools/ctools'
    for name in ('cpm+.sys', 'screen40.com'):
        subprocess.run([ctools, image, 'e', name], check=True)
    subprocess.run([ctools, image, 'p', system], check=True)
    subprocess.run([ctools, image, 'c'], check=True)
    subprocess.run([ctools, image, 'g', 'cpm+.sys'], cwd=work, check=True)
    if (work / 'cpm+.sys').read_bytes() != system.read_bytes():
        sys.exit('CPM+.SYS changed during disk packaging')
    shutil.copyfile(system, output / system.name)
    image.replace(output.with_suffix('.d71'))

"""Recreate the original overflowing LDI exits in an isolated build."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp:
    work=Path(temp)
    shutil.copytree(root/'bios',work/'bios')
    shutil.copytree(root/'zpm3',work/'zpm3')
    (work/'tools').mkdir()
    for name in ('build.py','optimizations.py'):
        shutil.copyfile(root/'tools'/name,work/'tools'/name)
    (work/'tools/cpm').symlink_to(root/'tools/cpm',target_is_directory=True)
    (work/'build').mkdir()
    (work/'build/RunCPM').symlink_to(root/'build/RunCPM')
    patchdir=work/'tests/experiments/z80-bios'
    shutil.copytree(root/'tests/experiments/z80-bios',patchdir)
    patch=patchdir/'bank1-ldi.patch'
    text=patch.read_text().replace('+\tjz\texit$move','+\tjrz\texit$move').replace('+\tjmp\texit$move','+\tjr\texit$move')
    patch.write_text(text)
    env={**os.environ,**{flag:'n' for flag in ('OPT_CONST','OPT_AUXIST','OPT_GEORAM','OPT_BANK23','OPT_ADM31','OPT_PRINTER')},'OPT_MOVE_LDI':'y'}
    result=subprocess.run(['python3','-B',work/'tools/build.py','standard'],cwd=work,env=env,capture_output=True,text=True)
    assert result.returncode, 'Unsafe original LDI exits were accepted'
    assert 'relative branch' in result.stderr and 'exceeds range' in result.stderr,result.stderr
    print(result.stderr.strip())
    print('Known overflowing LDI prototype rejected before installing a disk image; production sources untouched.')

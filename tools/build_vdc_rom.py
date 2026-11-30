"""Build the optional 80-column overlay for the international 318020-05 U35."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
kernal = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(kernal).hexdigest() != '64ed21ad31da2840aa90eab70c6ed4731f63268a1b3c5cf85273e28d6cfa6d4d':
    raise SystemExit('Expected the original 16 KiB international 318020-05 U35 ROM')
target = Path(sys.argv[2])
target.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
    work = Path(tmp)
    source = work / 'display.asm'
    source.write_text('include "z80-rom.asm"\ninclude "vdc.asm"\ninclude "insert.asm"\ninclude "block.asm"\n')
    subprocess.run([os.getenv('PASMO', 'pasmo'), '-I', root / 'docs',
                    '-I', root / 'tests/experiments/rom', '--bin', source, work / 'window'], check=True)
    window = (work / 'window').read_bytes()
    if len(window) != 4096:
        raise SystemExit('Expected a 4 KiB Z80 window')
    image = work / 'kernal.bin'
    image.write_bytes(kernal[:4096] + window + kernal[8192:])
    image.replace(target)
print(target)

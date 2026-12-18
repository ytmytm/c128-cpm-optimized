"""Generate module-relative ZPM3 listings without SPR headers or relocation maps."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
output = root/'build/zpm3'
output.mkdir(exist_ok=True)
blocks = {
    'RESBDOS3': """
variables: start 0x12 end 0x21 type bytedata
dispatch: start 0x58 end 0x70 type pointers
controls: start 0xd0 end 0xd5 type bytedata
flags: start 0x3f6 end 0x568 type bytedata
state: start 0x583 end 0x5fb type bytedata
""",
    'BNKBDOS3': """
dispatch: start 0xb2 end 0x150 type pointers
messages: start 0x150 end 0x1fa type bytedata
state: start 0x27d8 end 0x2837 type bytedata
media_functions: start 0x2837 end 0x2844 type bytedata
workspace: start 0x2844 end 0x287a type bytedata
buffer_flags: start 0x2c63 end 0x2c65 type bytedata
scratch: start 0x2cbd end 0x2cc7 type bytedata
history: start 0x2cd8 end 0x2e00 type bytedata
""",
}
for name, layout in blocks.items():
    spr = (root/'bios'/(name+'.SPR')).read_bytes()
    size = int.from_bytes(spr[1:3], 'little')
    assert spr[0x100:0x106] == b'SIMEON' and 0x100+size+(size+7)//8 <= len(spr)
    (output/(name+'.bin')).write_bytes(spr[0x100:0x100+size])
    (output/(name+'.blocks')).write_text('author: start 0 end 6 type bytedata\n'+layout)
    subprocess.run(['z80dasm', '-g', '0', '-a', '-t', '-b', name+'.blocks',
                    '-o', name+'.asm', name+'.bin'], cwd=output, check=True)

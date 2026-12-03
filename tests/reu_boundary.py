"""Verify native REU MULTIO against the hardware's 19-bit DMA counter."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from bootmedia import boot, root

image = Path(sys.argv[1]).resolve()
# MAC's JR macros do not reject an overflowing displacement. Verify the
# linked boundary guard and all four local destinations after growing it.
system = (image.with_suffix('')/'CPM+.SYS').read_bytes()
linked = b''.join(reversed([system[p:p+128] for p in range(0,len(system),128)]))
assert re.search(rb'\x5f\x3d\x28\x15\x2a..\x7c\xe6\x07\xfe\x07'
                 rb'\x20\x0b\x7d\x83\x30\x07\xb7\x28\x04\x7d\x2f\x3c\x5f\x2a', linked, re.S), 'Linked REU boundary branches changed'
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    drive = work/'A/0'
    drive.mkdir(parents=True)
    for name in ('mac.com', 'EXIT.COM'):
        shutil.copyfile(root/'tools/cpm'/name, drive/name.upper())
    for path in (root/'tests/REUBOUND.ASM', root/'bios/Z80.LIB'):
        (drive/path.name).write_bytes(path.read_bytes().replace(b'\n', b'\r\n')+b'\x1a')
    subprocess.run([root/'build/RunCPM'], cwd=work, input=b'mac reubound $pz-s\nexit\n',
                   stdout=subprocess.DEVNULL, check=True, timeout=15)
    assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', (drive/'REUBOUND.PRN').read_bytes())
    obj = drive/'REUBOUND.HEX'
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, work/'REUBOUND.COM'], check=True)
    staged = work/image.name
    shutil.copyfile(image, staged)
    subprocess.run([root/'build/ctools/ctools', staged, 'e', 'help.hlp'], check=True, capture_output=True)
    subprocess.run([root/'build/ctools/ctools', staged, 'p', work/'REUBOUND.COM'], check=True, capture_output=True)
    chip = work/'reu.bin'
    chip.write_bytes(bytes(2048*1024))
    extra = ['-reu', '-reusize', '2048', '-reuimage', chip, '-reuimagerw']
    monitor = 'break 9004\ncommand 1 "quit"\nbreak 1234 if HL == $1234\ng\nr\nquit\n'
    boot(work, staged, 8, 'd71', ['reubound'], extra, monitor)
    assert 'Stop on  exec 9004' not in (work/'monitor').read_text(), 'REU boundary guest failed'
    data = chip.read_bytes()
    pattern = bytes(((i >> 8)^i)&255 for i in range(0x4000, 0x8000))
    for boundary in (0x80000, 0x100000):
        start = boundary-2048
        assert data[start:start+16384] == pattern, hex(boundary)
        # A wrapping DMA would overwrite the beginning of this 512 KiB window.
        base = boundary-0x80000
        if base:
            assert data[base:base+14336] == pattern[2048:]
        else:
            assert data[32:4096] == bytes([0xe5])*(4096-32), 'REU directory overwritten'
    print(image.stem, '16 KiB MULTIO write/read across 512 KiB and 1 MiB verified; directory intact.')

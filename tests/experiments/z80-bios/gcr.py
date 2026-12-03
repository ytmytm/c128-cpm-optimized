"""Verify every native GCR block using the emitted BIOS and original ROM."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tests'))
from bootmedia import boot

image = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    boot(work, image, 8, 'd71', [], monitor=(
        'break 1234\ng\nbank ram00\nbsave "ram.bin" 0 0000 ffff\nquit\n'))
    ram = (work / 'ram.bin').read_bytes()
    assert len(ram) == 65536
    match, = re.finditer(rb'\xfe.\xc2..\x3e\x04\x32..\x21..\x22..\x2a..\x29\x29', ram, re.S)
    setup = match.start()
    buffer = int.from_bytes(ram[setup+11:setup+13], 'little')
    pointer = ram[setup+14:setup+16]
    pattern = re.escape(b'\x21'+buffer.to_bytes(2,'little')+b'\x22'+pointer) + rb'\x3a..\x47\x3a..\xa0'
    lists = list(re.finditer(pattern, ram, re.S))
    assert len(lists) == 1, lists
    listing = lists[0].start()
    drive = work / 'A/0'
    drive.mkdir(parents=True)
    for name in ('mac.com', 'EXIT.COM'):
        (drive / name.upper()).write_bytes((root/'tools/cpm'/name).read_bytes())
    for name in ('Z80.LIB', 'CXEQU.LIB'):
        (drive/name).write_bytes(((root/'build'/image.stem/name) if name == 'CXEQU.LIB' else (root/'bios'/name)).read_bytes().replace(b'\n',b'\r\n')+b'\x1a')
    source = Path(__file__).with_name('gcr-paths.asm').read_bytes()
    (drive/'GCRPATH.ASM').write_bytes(source.replace(b'\n',b'\r\n')+b'\x1a')
    (drive/'METHOD.LIB').write_bytes((
        f'setupadr equ 0{setup:x}h\r\nlistadr equ 0{listing:x}h\r\n'
        f'bufferadr equ 0{buffer:x}h\r\n\x1a').encode())
    subprocess.run([root/'build/RunCPM'],cwd=work,input=b'mac gcrpath $pz-s\nexit\n',
                   stdout=subprocess.DEVNULL,check=True,timeout=15)
    assert not re.search(rb'(?m)^[A-Z?] +\t',(drive/'GCRPATH.PRN').read_bytes())
    obj=drive/'GCRPATH.HEX'
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    subprocess.run(['objcopy','-I','ihex','-O','binary',obj,work/'guest.bin'],check=True)
    monitor=('break 1234\ng\ndelete\nbank ram00\nbload "guest.bin" 0 5000\n'
             'bank ram01\nbload "guest.bin" 0 5000\n'
             'bank cpu\nbreak 5f04\ncommand 1 "quit"\nbreak 5f01\ng 5000\n'
             'stopwatch reset\nbreak 5f02\ng\nstopwatch\nstopwatch reset\nbreak 5f03\ng\nstopwatch\nbank ram00\nbsave "verdict" 0 5f06 5f06\nquit\n')
    boot(work,image,8,'d71',[],monitor=monitor)
    trace=(work/'monitor').read_text()
    assert 'Stop on  exec 5f03' in trace, trace[-2000:]
    assert (work/'verdict').read_bytes() == b'\x5a', 'GCR comparison did not finish'
    values = re.findall(r'Stopwatch: *(\d+)', trace)
    verification, cycles = values
    print(image.stem,'340 GCR blocks, all 1360 track/sector pairs match original ROM;',
          verification, 'verification cycles;', cycles, 'setup-only cycles')

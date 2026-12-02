"""Exercise the shipped QTERM hook with a banked ring and either interrupted bank."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from bootmedia import boot, root

image = Path(sys.argv[1]).resolve()
ports = {'de00', 'df00', 'd700'}.intersection(image.stem.split('-'))
if not ports:
    raise SystemExit('QTERM IRQ test requires ACIA=y')
port, = ports
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    subprocess.run([root/'build/ctools/ctools', image, 'g', 'qterm.com'], cwd=work, check=True)
    program = (work/'qterm.com').read_bytes()
    assert program[0x1bb:0x1bf] == bytes.fromhex('21 ba fd 00')
    count = int.from_bytes(program[0x1c5:0x1c7], 'little')
    hook = bytearray(program[0x300:0x300+count])
    assert program[0x1c2:0x1c4] == b'\x00\x04' and hook[-3:] == b'\xc3\x00\x00'
    operand = int.from_bytes(program[0x1ac:0x1ae], 'little')-0x400
    assert hook[operand-1:operand+2] == b'\x21\x00\x00'
    hook[operand:operand+2] = bytes.fromhex('00 df')
    hook[-2:] = bytes.fromhex('80 fe')
    (work/'hook.bin').write_bytes(hook)
    drive = work/'A/0'
    drive.mkdir(parents=True)
    for name in ('mac.com', 'EXIT.COM'):
        (drive/name.upper()).write_bytes((root/'tools/cpm'/name).read_bytes())
    for source in (root/'tests/QTERMIRQ.ASM', root/'bios/Z80.LIB'):
        (drive/source.name).write_bytes(source.read_bytes().replace(b'\n', b'\r\n')+b'\x1a')
    (drive/'PORT.LIB').write_bytes(f'port65 equ 0{port}h\r\n\x1a'.encode())
    subprocess.run([root/'build/RunCPM'], cwd=work, input=b'mac qtermirq $pz-s\nexit\n',
                   stdout=subprocess.DEVNULL, check=True, timeout=15)
    assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', (drive/'QTERMIRQ.PRN').read_bytes())
    obj = drive/'QTERMIRQ.HEX'
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, work/'guest.bin'], check=True)
    monitor = ('break 1234\ng\ndelete\nbank ram00\nbload "guest.bin" 0 5000\n'
               'bank ram01\nbload "guest.bin" 0 5000\nbank cpu\nbload "hook.bin" 0 fe00\n'
               '> fe80 c9\nbreak 5f09\ncommand 1 "quit"\nbreak 5f08\ng 5000\nquit\n')
    extra = ['-acia1', '-acia1mode', '1', '-acia1base', '0x'+port,
             '-myaciadev', '0', '-rsdev1', '|cat']
    boot(work, image, 8, 'd71', ['initacia'], extra, monitor)
    trace = (work/'monitor').read_text()
    assert 'Stop on  exec 5f08' in trace, trace[-1200:]
print('QTERM IRQ received into bank 1 from both banks with I/O visible/hidden; mapping, registers and DI preserved.')

"""Exercise KEYFIG's current-table import/export after running CONF."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root/'tests'))
from bootmedia import boot

image = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    tool = root/'build/ctools/ctools'
    subprocess.run([tool, image, 'g', 'keyfig.com'], cwd=work, capture_output=True, check=True)
    subprocess.run([tool, image, 'g', 'cpm+.sys'], cwd=work, capture_output=True, check=True)
    original_system = (work/'cpm+.sys').read_bytes()
    (work/'cpm+.sys').unlink()
    program = work/'keyfig.com'
    data = program.read_bytes()
    assert hashlib.sha256(data).hexdigest() == (
        'faf9570986a3b859d04661b528ca3c7caef8069484215d3784849ae478a1633d')
    assert data[0x1359:0x135c] == bytes.fromhex('cd4914')
    assert data[0x1379:0x137c] == bytes.fromhex('cd4914')
    drive = work/'A/0'
    drive.mkdir(parents=True)
    for name in ('mac.com', 'EXIT.COM'):
        (drive/name.upper()).write_bytes((root/'tools/cpm'/name).read_bytes())
    for source in (Path(__file__).with_name('keyfig.asm'), root/'bios/Z80.LIB'):
        (drive/source.name.upper()).write_bytes(source.read_bytes().replace(b'\n',b'\r\n')+b'\x1a')
    subprocess.run([root/'build/RunCPM'], cwd=work, input=b'mac keyfig $pz-s\nexit\n',
                   stdout=subprocess.DEVNULL, check=True, timeout=15)
    listing = (drive/'KEYFIG.PRN').read_bytes()
    assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', listing)
    obj = drive/'KEYFIG.HEX'
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    subprocess.run(['objcopy','-I','ihex','-O','binary',obj,work/'guest.bin'], check=True)
    monitor = ('break 1234\ng\ndelete\nbank ram01\nbload "keyfig.com" 0 0100\n'
               'bload "guest.bin" 0 5000\nbank ram00\nbload "guest.bin" 0 5000\n'
               'bank cpu\nbreak 5f04\ncommand 1 "quit"\nbreak 5f03\ng 5000\n'
               'bank ram01\nbsave "verdict" 0 5f06 5f06\nquit\n')
    boot(work,image,8,'d71',['conf feel=1','conf repeat=3','conf baud=75'],monitor=monitor)
    assert 'Stop on  exec 5f03' in (work/'monitor').read_text()
    assert (work/'verdict').read_bytes() == b'\x5a'
    subprocess.run([tool, work/'boot.d71', 'g', 'cpm+.sys'], cwd=work, capture_output=True, check=True)
    assert (work/'cpm+.sys').read_bytes() == original_system
    print(image.stem, 'CONF commands completed; KEYFIG imported, edited, installed and restored current and on-disk keyboard tables; complete CPM+.SYS restored byte-for-byte.')
    print('KEYFIG SHA256',hashlib.sha256(data).hexdigest())

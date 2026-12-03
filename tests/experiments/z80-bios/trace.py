"""Count public BIOS entries and CPU handoffs around two real PIP commands."""
from collections import Counter
from pathlib import Path
import re
import hashlib
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tests'))
from bootmedia import boot, fun65_address

image = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root/'build/expanded.d71'
workload = sys.argv[2] if len(sys.argv)>2 else 'ramcopy'
assert workload in ('file','ramcopy','seq','seq-a')
if workload == 'ramcopy' and not image.stem.startswith('expanded'):
    raise SystemExit('ramcopy requires BANK23=y')
system = (root/'build'/image.stem/'CPM+.SYS').read_bytes()
entry = int.from_bytes(system[4:6], 'little')
indices = {'CONST': 2, 'CONOUT': 4, 'SELDSK': 9, 'READ': 13, 'WRITE': 14,
           'MULTIO': 23, 'MOVE': 25, 'XMOVE': 29}
points = {name: entry + 3*i for name, i in indices.items()}
fun65 = fun65_address(image.stem)
# Disk I/O enters at ?fun65+3; sample after the common LD A,(vic$cmd).
# The following instruction is CPI 13, thirteen bytes from the main entry.
points.update({'8502 wrapper entry': fun65, '8502 command': fun65 + 13,
               'CPU handoff': 0xffe6, 'IRQ': 0xfdfd})
records = [system[i:i+128] for i in range(0,len(system),128)]
memory = b''.join(reversed(records))
vectors, = re.finditer(rb'(?:\xc3..){30,}', memory, re.S)
dma = list(re.finditer(bytes.fromhex('f5 32 03 ff 01 30 d0 af ed 79 01 02 df ed 69'), memory))
if dma:
    match, = dma
    gap = (system[0]-system[1]-system[2])*256
    points['REU MOVE DMA'] = entry + match.start()-vectors.start()-gap

with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    disk = work / image.name
    shutil.copyfile(image, disk)
    tool = root / 'build/ctools/ctools'
    subprocess.run([tool, disk, 'e', 'ed.com'], check=True, capture_output=True)
    if workload in ('file','seq','seq-a'):
        subprocess.run([tool,disk,'e','help.hlp'],check=True,capture_output=True)
        payload = bytes(range(256))*80
        (work/'TIMING.BIN').write_bytes(payload)
        subprocess.run([tool,disk,'p',work/'TIMING.BIN'],check=True,capture_output=True)
    marker = work / 'BEG.COM'
    marker.write_bytes(bytes.fromhex('21 01 5f 36 c9 cd 01 5f c3 00 00'))
    subprocess.run([tool, disk, 'p', marker], check=True, capture_output=True)
    if workload in ('seq','seq-a'):
        drive=work/'A/0';drive.mkdir(parents=True)
        for name in ('mac.com','EXIT.COM'):
            shutil.copyfile(root/'tools/cpm'/name,drive/name.upper())
        for file in (Path(__file__).with_name('geo-app.asm'),root/'bios/Z80.LIB'):
            name='SEQREAD.ASM' if file.suffix=='.asm' else file.name
            (drive/name).write_bytes(file.read_bytes().replace(b'\n',b'\r\n')+b'\x1a')
        (drive/'METHOD.LIB').write_bytes(f'appdrive equ {1 if workload=="seq-a" else 13}\r\n\x1a'.encode())
        subprocess.run([root/'build/RunCPM'],cwd=work,input=b'mac seqread $pz-s\nexit\n',
                       check=True,stdout=subprocess.DEVNULL,timeout=15)
        assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])',(drive/'SEQREAD.PRN').read_bytes())
        obj=drive/'SEQREAD.HEX';obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
        subprocess.run(['objcopy','-I','ihex','-O','binary',obj,work/'guest.bin'],check=True)
        monitor=('break 1234\ng\ndelete\nbank ram01\nbload "guest.bin" 0 5000\n'
                 'bank cpu\nbreak 5f01\ng 5000\ndelete\nstopwatch reset\n')
    else:
        monitor='break 5f01\ng\ndelete\nstopwatch reset\n'
    for number, (name, pc) in enumerate(points.items(), 1):
        monitor += f'trace exec {pc:04x}\n'
        if name in ('8502 command', 'MULTIO', 'MOVE', 'XMOVE', 'REU MOVE DMA'):
            monitor += f'command {number} \"r\"\n'
    if workload in ('seq','seq-a'):
        monitor+='break 5f02\ng\nstopwatch\nstopwatch reset\n'
    stop=0x5f05 if workload in ('seq','seq-a') else 0x1234
    monitor += (f'break {stop:04x}\ng\nstopwatch\nr\nbank vdc\n'
                'bsave "screen" 0 0000 07cf\nquit\n')
    commands = (['beg','pip m:proof.bin=a:timing.bin[o]','pip a:back.bin=m:proof.bin[o]']
                if workload=='file' else
                ['beg','pip n:help.bin=a:help.hlp[r]','pip m:copy.bin=n:help.bin[r]'])
    if workload=='seq':commands=['pip m:timing.bin=a:timing.bin[o]']
    if workload=='seq-a':commands=[]
    boot(work,disk,8,'d71',commands,['-reu','-reusize','512'],monitor)
    if workload=='file':
        subprocess.run([tool,work/'boot.d71','g','back.bin'],cwd=work,check=True,capture_output=True)
        assert (work/'back.bin').read_bytes()==payload
    text = (work / 'monitor').read_text()
    count = Counter(int(pc, 16) for pc in re.findall(r'^\.C:([0-9a-f]{4}) ', text, re.M))
    assert b'ERROR' not in (work / 'screen').read_bytes()
    if workload in ('seq','seq-a'):assert 'Stop on  exec 5f05' in text,text[-1500:]
    print(image.stem,'512 KiB REU;',workload,'workload')
    print('CPM+.SYS SHA256:',hashlib.sha256(system).hexdigest())
    print('Counts exclude boot and setup; file/ramcopy include command loading and warm reloads.')
    for name, pc in points.items():
        print(f'{name}: {count[pc]}')
    regs = re.findall(r'^\.;([0-9a-f]{4}) +([0-9a-f]{4}) +([0-9a-f]{4}) ', text, re.M)
    for name in ('8502 command', 'MULTIO', 'MOVE', 'XMOVE'):
        histogram = Counter((int(af, 16) >> 8 if name == '8502 command' else
                             int(bc, 16) & 255 if name == 'MULTIO' else int(bc, 16))
                            for pc, af, bc in regs if int(pc, 16) == points[name])
        print(name, 'A/BC histogram:', dict(sorted(histogram.items())))
    assert count[points['8502 command']] == count[points['CPU handoff']], 'Missed CPU handoff path'
    if 'REU MOVE DMA' in points:
        writes = [(int(af,16)>>8,int(bc,16)) for pc,af,bc in regs
                  if int(pc,16)==points['REU MOVE DMA'] and (int(af,16)>>8)&1]
        print('REU-assisted MOVE calls:',len(writes),'; copied bytes:',sum(bc for af,bc in writes))
        assert count[points['REU MOVE DMA']]==2*len(writes)
    times=[int(n) for n in re.findall(r'Stopwatch: *(\d+)',text)]
    print('Timed phases (first/repeated for sequential reads):',times)
    print('Whole workload cycles:',sum(times))
    print('Entry counts measure frequency, not inclusive or exclusive CPU time.')

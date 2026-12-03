"""Measure complete BIOS paths using disposable guest memory and media."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tests'))
from bootmedia import boot

image = Path(sys.argv[1]).resolve()
mode = sys.argv[2] if len(sys.argv) > 2 else 'const'
assert mode in ('const', '0', '1', 'app', 'idle', 'acia', 'n0', 'n1', 'napp', 'multiapp', 'nmultiapp')
acia = mode == 'acia'
if acia and not {'de00', 'df00', 'd700'}.intersection(image.stem.split('-')):
    raise SystemExit('ACIA path mode requires an ACIA=y build')
internal = mode.startswith('n')
if internal and not image.stem.startswith('expanded'):
    raise SystemExit('N: tests require BANK23=y')
geo = mode in ('0', '1', 'app', 'multiapp')
app = mode in ('app', 'napp', 'multiapp', 'nmultiapp')
idle = mode == 'idle'
dmabank = int(mode[-1]) if mode in ('0', '1', 'n0', 'n1') else 0
if geo and 'geo' not in image.stem.split('-'):
    raise SystemExit('GeoRAM path modes require a GEORAM=y build')
names = {'multiapp': 'burst-app.asm', 'nmultiapp': 'burst-app.asm', 'n0': 'geo-paths.asm', 'n1': 'geo-paths.asm', 'napp': 'geo-app.asm', 'acia': 'acia-paths.asm', 'const': 'const-paths.asm', 'idle': 'idle.asm',
         'app': 'geo-app.asm', '0': 'geo-paths.asm', '1': 'geo-paths.asm'}
source = Path(__file__).with_name(names[mode])
system = (root / 'build' / image.stem / 'CPM+.SYS').read_bytes()
entry = int.from_bytes(system[4:6], 'little')
records = [system[i:i+128] for i in range(0, len(system), 128)]
memory = b''.join(reversed(records))
vectors, = re.finditer(rb'(?:\xc3..){30,}', memory, re.S)
const = entry + 6
handler = int.from_bytes(vectors.group()[7:9], 'little')
const_offset = vectors.start() + handler - entry
assert memory[const_offset] == 0x2a
civec = int.from_bytes(memory[const_offset+1:const_offset+3], 'little')
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    drive = work / 'A/0'
    drive.mkdir(parents=True)
    for name in ('mac.com', 'EXIT.COM'):
        (drive / name.upper()).write_bytes((root / 'tools/cpm' / name).read_bytes())
    for file in (source, root / 'bios/Z80.LIB', root / 'build'/image.stem/'CXEQU.LIB'):
        name = 'BIOPATH.ASM' if file == source else file.name.upper()
        (drive / name).write_bytes(file.read_bytes().replace(b'\n', b'\r\n') + b'\x1a')
    (drive / 'METHOD.LIB').write_bytes((
        f'constadr equ 0{const:x}h\r\ncivec equ 0{civec:x}h\r\n'
        f'nativelayout equ {int(internal and (b" BANKS23 FWD" in memory or b" BANKS23 Z80" in memory))}\r\n'
        f'diskidx equ {13 if internal else 12}\r\nappdrive equ {14 if internal else 13}\r\n'
        f'dmabank equ {dmabank}\r\nauxistadr equ 0{entry+18*3:x}h\r\n\x1a').encode())
    subprocess.run([root / 'build/RunCPM'], cwd=work, input=b'mac biopath $pz-s\nexit\n',
                   stdout=subprocess.DEVNULL, check=True, timeout=15)
    listing = (drive / 'BIOPATH.PRN').read_bytes()
    assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', listing), listing
    obj = drive / 'BIOPATH.HEX'
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, work / 'guest.bin'], check=True)
    monitor = '''break 1234
g
delete
bank ram00
bsave "initial.bin" 0 ee00 ffff
bload "guest.bin" 0 5000
bank ram01
bload "guest.bin" 0 5000
bank cpu
'''
    extra = []
    commands = []
    if app:
        staged = work / image.name
        shutil.copyfile(image, staged)
        subprocess.run([root / 'build/ctools/ctools', staged, 'e', 'help.hlp'], check=True, capture_output=True)
        data = work / 'TIMING.BIN'
        data.write_bytes(bytes(((i >> 8) ^ i) & 255 for i in range(20480))
                         if mode in ('multiapp', 'nmultiapp') else bytes(range(256)) * 80)
        subprocess.run([root / 'build/ctools/ctools', staged, 'p', data], check=True, capture_output=True)
        image = staged
        commands = [f'pip {"n" if internal else "m"}:timing.bin=a:timing.bin[o]']
    if acia:
        commands = ['initacia', 'device auxin:=6551']
        address = next(part for part in image.stem.split('-') if part in ('de00', 'df00', 'd700'))
        extra = ['-acia1', '-acia1mode', '1', '-acia1base', '0x'+address,
                 '-myaciadev', '0', '-rsdev1', '|cat']
    if geo:
        chip = work / 'chip.bin'
        chip.write_bytes(bytes(524288))
        extra = ['-georam', '-georamsize', '512', '-georamimage', chip, '-georamimagerw']
    if not idle:
        monitor += 'break 5f04\ncommand 1 "quit"\n'
    monitor += 'break 5f01\ng 5000\nstopwatch reset\nbreak 5f02\ng\nstopwatch\n'
    if app:
        monitor += 'stopwatch reset\nbreak 5f03\ng\nstopwatch\n'
    if idle:
        monitor += 'break 5f03\ng\nstopwatch reset\nbreak 5f04\ng\nstopwatch\n'
    passed = 0x5f05 if app or idle else 0x5f03
    monitor += f'break {passed:04x}\ng\nr\nquit\n'
    if internal and not app:
        monitor = monitor.removesuffix('quit\n') + 'bank ram02\nbsave "physical" 0 1800 18ff\nquit\n'
    boot(work, image, 8, 'd71', commands, extra, monitor)
    trace = (work / 'monitor').read_text()
    assert f'Stop on  exec {passed:04x}' in trace, trace[-1500:]
    cycles = re.findall(r'Stopwatch: *(\d+)', trace)[0]
    if idle:
        print(image.stem, 'identical 65536-iteration loop, DI / EI:',
              *re.findall(r'Stopwatch: *(\d+)', trace), 'cycles')
    elif app:
        print(image.stem, f'20 KiB BDOS {"N:" if internal else "GeoRAM"} first / repeated read:',
              *re.findall(r'Stopwatch: *(\d+)', trace), 'cycles; every byte verified;', mode)
    elif internal:
        physical = (work / 'physical').read_bytes()
        expected = bytes(i ^ 0xa5 for i in range(256))
        assert physical in (expected, expected[::-1])
        print(image.stem, f'64 public BIOS N: write/read pairs, DMA bank {dmabank}:',
              cycles, 'cycles; wipe/readback and physical bank 2 verified;',
              'forward' if physical == expected else 'reversed', 'byte order')
    elif geo:
        assert chip.read_bytes()[24*256:25*256] == bytes(i ^ 0xa5 for i in range(256))
        if dmabank:
            low = bytes((((i >> 8) ^ i) ^ 0x5a) & 255 for i in range(0x1480,0x1580))
            assert chip.read_bytes()[25*256:26*256] == low
        print(image.stem, f'64 public BIOS GeoRAM write/read pairs, DMA bank {dmabank}:',
              cycles, 'cycles; wipe/readback and physical cartridge bytes verified',
              '; low-TPA crossing/interior/boundary buffers verified' if dmabank else '')
    elif acia:
        print(image.stem, '4096 empty public AUXIST calls:', cycles,
              'cycles; DI and bank restoration verified')
    else:
        initial = (work / 'initial.bin').read_bytes()
        print('Initial input vector:', initial[civec-0xee00:civec-0xee00+2].hex(' '))
        print(image.stem, '4096 empty CONST calls:', cycles,
              'cycles; cached/macro/raw keys, vector, DI and mapping checks passed')

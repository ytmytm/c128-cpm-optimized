"""Time identical applications on Commodore CP/M, reference ZPM and our BIOS."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from bootmedia import root
from media_contents import contents
from d81 import pack, toolkit_files

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--image', type=Path, default=root/'build/standard.d81')
parser.add_argument('--workloads', nargs='+', choices=['basic', 'pascal', 'wordstar', 'type'],
                    default=['basic', 'pascal', 'wordstar', 'type'])
parser.add_argument('--systems', nargs='+', choices=['stock', 'zpm', 'ours'], default=['stock', 'zpm', 'ours'])
parser.add_argument('--rom-project', type=Path, default=root.parent/'c128-z80-rom-optimized')
parser.add_argument('--stock-rom', type=Path, help='original U35 318020-05 (defaults to companion fixture)')
parser.add_argument('--optimized-rom', action='store_true', help='also time every selected workload/system with the companion ROM')
parser.add_argument('--output', type=Path, default=root/'build/application-benchmark')
args = parser.parse_args()
output = args.output.resolve()
output.mkdir(parents=True, exist_ok=True)
ctools = root/'build/ctools/ctools'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_from(image, filename):
    files, _, _ = contents(image)
    stem, ext = filename.upper().split('.')
    return files[(0, (stem.ljust(8)+ext.ljust(3)).encode())]


def ct(disk, *arguments):
    subprocess.run([ctools, disk, *arguments], check=True, capture_output=True)


basic = '''10 OPEN "O",1,"BASRES.TXT"
20 FOR I=1 TO 100
30 PRINT #1,I*I
40 NEXT I
50 CLOSE 1
60 OPEN "I",1,"BASRES.TXT"
70 FOR I=1 TO 100
80 INPUT #1,N
90 IF N<>I*I THEN 160
100 NEXT I
110 CLOSE 1
112 OPEN "I",1,"BASPASS.TXT":INPUT #1,N:CLOSE 1
114 OPEN "O",1,"BASPASS.TXT":PRINT #1,N+1:CLOSE 1
120 PRINT "BASIC TEST DONE"
130 SYSTEM
160 PRINT "BASIC READBACK FAILED"
170 SYSTEM
'''
pascal = '''program Smoke;
var f:text; i,n:integer;
begin
  assign(f,'TPRES.TXT'); rewrite(f);
  for i:=1 to 100 do writeln(f,i*i);
  close(f); reset(f);
  for i:=1 to 100 do begin
    readln(f,n);
    if n<>i*i then begin writeln('PASCAL FAILED'); halt end
  end;
  close(f); assign(f,'TPPASS.TXT'); reset(f);
  readln(f,n); close(f); rewrite(f);
  writeln(f,n+1); close(f); writeln('PASCAL TEST DONE')
end.
'''
document = ''.join(f'ALPHA WORDSTAR PERFORMANCE LINE {i:03d}: edit, save and reread.\n' for i in range(100))


def text(data):
    return data.replace('\n', '\r\n').encode('ascii') + b'\x1a'


commands = {
    'basic': ['MBASIC SMOKE.BAS'],
    'pascal': ['TURBO'],
    'wordstar': ['WS DOC.TXT'],
    'type': ['TYPE README.TXT [NOPAGE]'],
}
manifest = json.loads((root/'assets/baselines/manifest.json').read_text())
fixtures = {}
for item in manifest:
    path = root/'assets/baselines'/item['file']
    assert digest(path.read_bytes()) == item['sha256']
    fixtures['stock' if path.name.startswith('stock') else 'zpm'] = path
fixtures['ours'] = args.image.resolve()
stock_rom = args.stock_rom or args.rom_project/'assets/roms/kernal.318020-05.bin'
optimized_rom = args.rom_project/'build/public/C128-U35-318020-05-Z80-optimized-16K.bin'
assert stock_rom.is_file(), 'Set STOCK_ROM or ROM_PROJECT to locate original U35 318020-05'
assert digest(stock_rom.read_bytes()) == '64ed21ad31da2840aa90eab70c6ed4731f63268a1b3c5cf85273e28d6cfa6d4d'


def measured_toolkit():
    # Preserve the published workload when the release toolkit/guide grows.
    recorded = json.loads((root/'docs/benchmarks/applications-2026-12-03.json').read_text())['application_hashes']
    files = dict(toolkit_files())
    files['README.TXT'] = text((root/'assets/baselines/application-readme-2026-12-03.txt').read_text())
    selected = [(name, files[name]) for name in recorded]
    for name, data in selected:
        assert digest(data) == recorded[name], ('Published benchmark input changed', name)
    return selected


def trial(system, workload, optimized=False):
    label = f'{system}-{workload}' + ('-optimized-rom' if optimized else '')
    work = output/label
    work.mkdir(exist_ok=True)
    for name in ('data.d71', 'monitor', 'screen'):
        (work/name).unlink(missing_ok=True)
    source = fixtures[system]
    bootdisk = work/'boot.d81'
    shutil.copyfile(source, bootdisk)
    stage = work/'data.d71'
    subprocess.run([root/'build/ctools/cformat', '-2', stage], check=True, capture_output=True)
    for name, marker in [('BEG', 0x5f01), ('MID', 0x5f02), ('DONE', 0x5f03)]:
        (work/(name+'.COM')).write_bytes(bytes.fromhex('21') + marker.to_bytes(2,'little')
            + bytes.fromhex('36 c9 cd') + marker.to_bytes(2,'little') + bytes.fromhex('c3 00 00'))
    sequence = ['B:', 'BEG', *commands[workload], 'MID', *commands[workload], 'DONE']
    payload = {'RUN.SUB': text('\n'.join(sequence)+'\n'), 'SMOKE.BAS': text(basic),
               'SMOKE.PAS': text(pascal), 'DOC.TXT': text(document),
               'BASRES.TXT': text(' -1 \n'*100),
               'TPRES.TXT': text('-1\n'*100),
               'BASPASS.TXT': text('0\n'), 'TPPASS.TXT': text('0\n')}
    for name in ('SUBMIT.COM', 'TYPE.COM'):
        payload[name] = file_from(args.image.resolve(), name)
    for name, data in payload.items():
        (work/name).write_bytes(data)
    names = [work/name for name in [*payload, 'BEG.COM', 'MID.COM', 'DONE.COM']]
    ct(stage, 'p', *names)
    tools = measured_toolkit()
    if workload == 'pascal':
        # Turbo uses BIOS input directly, bypassing GET. Automate only its
        # blocking character input; leave output, compiler and file I/O intact.
        original = dict(tools)['TURBO.COM']
        assert original[0x220:0x22a] == bytes.fromhex('11 06 00 cd 5f 03 6f 26 00 c9')
        # Reserved installation padding survives compilation; bytes after
        # the COM file are compiler workspace and cannot hold this script.
        address, keys_address = 0x12a, 0x106
        operand = address + 4
        stub = (bytes.fromhex('11 06 00 21') + keys_address.to_bytes(2,'little')
                + bytes.fromhex('7e 23 22') + operand.to_bytes(2,'little')
                + bytes.fromhex('6f 26 00 c9 00'))
        keys = b'NWSMOKE.PAS\rR Q'
        program = bytearray(original)
        assert program[address-256:address-256+len(stub)] == bytes(len(stub))
        program[address-256:address-256+len(stub)] = stub
        program[keys_address-256:keys_address-256+len(keys)] = keys
        program[0x220:0x223] = b'\xc3' + address.to_bytes(2,'little')
        tools = [(name, bytes(program) if name == 'TURBO.COM' else content) for name,content in tools]
    if workload == 'wordstar':
        # WordStar's documented user hooks supply the four scripted keys.
        # The editor, overlays, output and file operations are unchanged.
        program = bytearray(dict(tools)['WS.COM'])
        assert program[0x1ba:0x1c0] == bytes(2)+b'\xc9'+bytes(2)+b'\xc9'
        assert program[0x200:0x210] == bytes(16)
        program[0x1ba:0x1c0] = bytes.fromhex('c3 00 03 c3 10 03')
        program[0x200:0x209] = bytes.fromhex('2a 11 03 7e b7 c8 3e ff c9')
        program[0x210:0x219] = bytes.fromhex('21 30 03 7e 23 22 11 03 c9')
        program[0x230:0x235] = b'\x07A\x0bX\0'
        tools = [(name, bytes(program) if name == 'WS.COM' else content) for name,content in tools]
    data = pack(stage.read_bytes(), (root/'assets/1581-system-track.bin').read_bytes(), tools)
    (work/'data.d81').write_bytes(data)
    system_data = file_from(source, 'CPM+.SYS')
    entry = int.from_bytes(system_data[4:6], 'little')
    resident = b''.join(reversed([system_data[i:i+128] for i in range(0,len(system_data),128)]))
    vectors, = re.finditer(rb'(?:\xc3..){30,}', resident, re.S)
    conin = entry+9
    restore = ' '.join(f'{b:02x}' for b in vectors.group()[9:12])
    # Bootstrap through an initialized CCP. Only console input is temporarily
    # scripted; restore the original BIOS vector before starting any timer.
    monitor = [f'break {entry:04x}', 'g', 'delete', f'break {conin:04x}', 'g', 'delete',
               f'break {conin:04x}']
    for key in 'B:SUBMIT B:RUN\r':
        monitor += [f'> {conin:04x} 3e {ord(key):02x} c9', 'step 3']
        if key != '\r':
            monitor.append('g')
    monitor += ['delete', 'break 0100', 'g', f'> {conin:04x} {restore}', 'delete',
                'break 5f01 if HL == $5f01', 'g', 'delete', 'stopwatch reset',
                'break 5f02 if HL == $5f02', 'g', 'stopwatch', 'delete', 'stopwatch reset',
                'break 5f03 if HL == $5f03', 'g', 'stopwatch', 'r', 'bank vdc',
                'bsave "screen" 0 0000 07cf', 'detach 9', 'detach 8', 'quit']
    (work/'test.mon').write_text('\n'.join(monitor)+'\n')
    rom = optimized_rom if optimized else stock_rom
    cmd = [os.getenv('X128','x128'), '-default', '-model', 'c128', '-pal', '-VDC16KB', '-console', '-warp', '+sound', '-80col',
           '+reu', '+georam', '+c128fullbanks', '-kernal', rom.resolve(),
           '-drive8type', '1581', '-drive8truedrive', '-8', bootdisk,
           '-drive9type', '1581', '-drive9truedrive', '-9', work/'data.d81',
           '-initbreak', 'reset', '-moncommands', 'test.mon', '-monlog', '-monlogname', 'monitor',
           '-limitcycles', '900000000']
    if os.getenv('VICE_DATA'):
        cmd += ['-directory', os.environ['VICE_DATA']]
    with (work/'vice.log').open('w') as log:
        subprocess.run(cmd, cwd=work, stdout=log, stderr=log, check=True, timeout=180)
    trace = (work/'monitor').read_text()
    for marker in ('5f01', '5f02', '5f03'):
        assert re.search(r'\.C:'+marker+r' +C9 +RET', trace, re.I), f'{label}: checkpoint missing; see {work}'
    cycles = [int(n) for n in re.findall(r'Stopwatch:\s*(\d+)', trace)]
    assert len(cycles) == 2
    screen = bytes(c & 127 for c in (work/'screen').read_bytes())
    if workload in ('basic', 'pascal'):
        if workload == 'basic':
            assert b'BASIC TEST DONE' in screen and b'READBACK FAILED' not in screen
            assert int(file_from(work/'data.d81', 'BASPASS.TXT').split(b'\x1a')[0].strip()) == 2
        else:
            assert int(file_from(work/'data.d81', 'TPPASS.TXT').split(b'\x1a')[0].strip()) == 2
        result = file_from(work/'data.d81', 'BASRES.TXT' if workload == 'basic' else 'TPRES.TXT')
        values = [int(n) for n in result.split(b'\x1a')[0].split()]
        assert values == [i*i for i in range(1,101)]
    elif workload == 'wordstar':
        assert bytes(c & 127 for c in file_from(work/'data.d81', 'DOC.TXT').split(b'\x1a')[0]) == text(document).split(b'\x1a')[0]
        file_from(work/'data.d81', 'DOC.BAK')  # a real save, rather than immediate exit
    else:
        assert b'Keep backup copies of work disks' in screen
    result = dict(system=system, workload=workload, optimized_rom=optimized,
                  cold_cycles=cycles[0], repeated_cycles=cycles[1],
                  cold_seconds=cycles[0]/985248, repeated_seconds=cycles[1]/985248,
                  boot_image_sha256=digest(source.read_bytes()), application_disk_sha256=digest(data),
                  rom_sha256=digest(rom.read_bytes()),
                  application_hashes={name:digest(content) for name,content in tools})
    (work/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(label, 'cold / repeated cycles:', *cycles, flush=True)
    return result


results = []
for system in args.systems:
    for workload in args.workloads:
        results.append(trial(system, workload))
if args.optimized_rom:
    for system in args.systems:
        for workload in args.workloads:
            results.append(trial(system, workload, True))
version = subprocess.run([os.getenv('X128','x128'), '-version'], capture_output=True, text=True, check=True).stdout.strip()
report = dict(emulator=version, machine='PAL C128, 128 KiB, 80 columns, original 16 KiB VDC; REU/GeoRAM off',
              drives='1581 true-drive emulation on 8 (OS) and 9 (identical application disk)',
              application_hashes={name:digest(data) for name,data in measured_toolkit()}, results=results)
(output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(output/'results.json')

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
parser.add_argument('--workloads', nargs='+', choices=['controls', 'launch', 'switch', 'edit', 'session', 'qterm', 'pip', 'single', 'multi', 'multi128', 'scatter', 'overwrite', 'com', 'basic', 'pascal', 'wordstar', 'type'],
                    default=['basic', 'pascal', 'wordstar', 'type'])
parser.add_argument('--systems', nargs='+', choices=['stock', 'zpm', 'ours'], default=['stock', 'zpm', 'ours'])
parser.add_argument('--rom-project', type=Path, default=root.parent/'c128-z80-rom-optimized')
parser.add_argument('--stock-rom', type=Path, help='original U35 318020-05 (defaults to companion fixture)')
parser.add_argument('--optimized-rom', action='store_true', help='also time every selected workload/system with the companion ROM')
media = parser.add_mutually_exclusive_group()
media.add_argument('--poll-media', action='store_true', help='probe 1581 unit 9 before OPEN and CLOSE')
media.add_argument('--poll-search', action='store_true', help='also probe before Search First on B:')
media.add_argument('--fixed-media', action='store_true', help='simulate non-swappable media for the local ZPM3 benchmark')
media.add_argument('--profile-zpm', action='store_true', help='measure linked ZPM3 paths in a session')
parser.add_argument('--mfm', choices=['ibm', 'kaypro', 'maxi'], help='1571 MFM work disk on unit 9')
parser.add_argument('--output', type=Path, default=root/'build/application-benchmark')
args = parser.parse_args()
if args.mfm and (args.systems != ['ours'] or args.profile_zpm or args.poll_media or args.poll_search or args.fixed_media):
    parser.error('--mfm uses --systems ours and the linked BIOS media checks')
full_banks = args.image.stem.startswith('expanded')
output = args.output.resolve()
output.mkdir(parents=True, exist_ok=True)
ctools = root/'build/ctools/ctools'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_from(image, filename):
    if args.mfm and image.name == 'data.d81':
        from mfm_apps import read_mfm
        return read_mfm(args.mfm, image.read_bytes(), filename)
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
    'launch': ['TURBO'],
    'pip': ['PIP COPY1.BIN=SOURCE.BIN[ORW]'],
    'qterm': ['QTERM ECHO.CHT'],
    'single': ['PROBE DATA.BIN'],
    'scatter': ['PROBE DATA.BIN'],
    'multi': ['PROBE DATA.BIN'],
    'multi128': ['PROBE DATA.BIN'],
    'overwrite': ['PROBE DATA.BIN'],
    'com': ['PROBE'],
    'controls': ['PROBE'],
    'basic': ['MBASIC SMOKE.BAS'],
    'pascal': ['TURBO'],
    'wordstar': ['WS DOC.TXT'],
    'type': ['TYPE README.TXT [NOPAGE]'],
}
sessions = {'switch': ['pascal', 'basic'],
            'edit': ['pascal', 'basic', 'wordstar'],
            'session': ['pascal', 'basic', 'wordstar', 'qterm', 'pip']}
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
    for name in ('data.d71', 'monitor', 'screen', 'choice48', 'wire', 'result.json'):
        (work/name).unlink(missing_ok=True)
    source = fixtures[system]
    bootdisk = work/'boot.d81'
    shutil.copyfile(source, bootdisk)
    stage = work/'data.d71'
    subprocess.run([root/'build/ctools/cformat', '-2', stage], check=True, capture_output=True)
    for name, marker in [('BEG', 0x5f01), ('MID', 0x5f02), ('DONE', 0x5f03)]:
        (work/(name+'.COM')).write_bytes(bytes.fromhex('21') + marker.to_bytes(2,'little')
            + bytes.fromhex('36 c9 cd') + marker.to_bytes(2,'little') + bytes.fromhex('c3 00 00'))
    tasks = sessions.get(workload, [workload])
    run = [cmd for task in tasks for cmd in commands[task]]
    sequence = ['B:']
    if 'qterm' in tasks:
        assert args.image.stem.endswith('-d700') and system == 'ours'
        sequence.append('INITACIA')
    sequence += ['BEG', *run, 'MID', *(cmd.replace('COPY1.', 'COPY2.') for cmd in run), 'DONE']
    payload = {'RUN.SUB': text('\n'.join(sequence)+'\n'), 'SMOKE.BAS': text(basic),
               'SMOKE.PAS': text(pascal), 'DOC.TXT': text(document),
               'BASRES.TXT': text(' -1 \n'*100),
               'TPRES.TXT': text('-1\n'*100),
               'BASPASS.TXT': text('0\n'), 'TPPASS.TXT': text('0\n')}
    for name in ('SUBMIT.COM', 'TYPE.COM'):
        payload[name] = file_from(args.image.resolve(), name)
    if 'pip' in tasks:
        payload['PIP.COM'] = file_from(source, 'PIP.COM')
        payload['SOURCE.BIN'] = bytes((i ^ (i >> 8)) & 255 for i in range(32768))
    if 'qterm' in tasks:
        for name in ('INITACIA.COM', 'QTERM.COM'):
            payload[name] = file_from(source, name)
        payload['ECHO.CHT'] = b'-Q-Q-30-1-2-0-\r\n!Q\r\n\x1a'
    probe = workload in ('single', 'multi', 'multi128', 'scatter', 'overwrite', 'com')
    if workload == 'controls':
        assert system == 'ours'
        # Direct BDOS 2 calls bracketed by unique RETs in the guest.
        chars = bytes.fromhex('41 08 09 11 13 7f 42')
        payload['PROBE.COM'] = (bytes.fromhex('21 05 5f 36 c9 cd 05 5f') +
            b''.join(bytes([0x1e, c, 0x0e, 2, 0xcd, 5, 0]) for c in chars) +
            bytes.fromhex('21 06 5f 36 c9 cd 06 5f c3 00 00'))
    if workload == 'com':
        payload['PROBE.COM'] = bytes.fromhex('21 04 5f 36 c9 cd 04 5f c3 00 00').ljust(8192, b'X')
    elif probe:
        guest = work/'A/0'
        guest.mkdir(parents=True, exist_ok=True)
        for name in ('mac.com', 'EXIT.COM'):
            shutil.copyfile(root/'tools/cpm'/name, guest/name.upper())
        asm = 'OVERWRITE.ASM' if workload == 'overwrite' else 'CACHE.ASM'
        (guest/'CACHE.ASM').write_bytes((root/'tests'/asm).read_bytes().replace(b'\n', b'\r\n')+b'\x1a')
        batch = {'multi': 8, 'multi128': 128}.get(workload, 1)
        (guest/'WORKLOAD.LIB').write_bytes(text(
            f"batch equ {batch}\nscatter equ {int(workload == 'scatter')}\n"))
        subprocess.run([root/'build/RunCPM'], cwd=work, input=b'mac cache $pz-s\nexit\n', check=True, capture_output=True)
        assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', (guest/'CACHE.PRN').read_bytes())
        obj = guest/'CACHE.HEX'
        obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
        subprocess.run(['objcopy','-I','ihex','-O','binary',obj,work/'PROBE.COM'], check=True)
        payload['PROBE.COM'] = (work/'PROBE.COM').read_bytes()
        records = 128 if workload == 'overwrite' else 768
        payload['DATA.BIN'] = b''.join(i.to_bytes(2,'little')*64 for i in range(records))
    for name, data in payload.items():
        (work/name).write_bytes(data)
    names = [work/name for name in [*payload, 'BEG.COM', 'MID.COM', 'DONE.COM']]
    ct(stage, 'p', *names)
    tools = measured_toolkit()
    if 'pascal' in tasks or workload == 'launch':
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
        keys = b'NQ' if workload == 'launch' else b'NWSMOKE.PAS\rR Q'
        program = bytearray(original)
        assert program[address-256:address-256+len(stub)] == bytes(len(stub))
        program[address-256:address-256+len(stub)] = stub
        program[keys_address-256:keys_address-256+len(keys)] = keys
        program[0x220:0x223] = b'\xc3' + address.to_bytes(2,'little')
        tools = [(name, bytes(program) if name == 'TURBO.COM' else content) for name,content in tools]
    if 'wordstar' in tasks:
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
    if args.mfm:
        from mfm_apps import menu, pack_mfm
        tools = [(n, d) for n, d in tools if n.startswith(('TURBO', 'WS', 'MBASIC', 'README'))]
        data = pack_mfm(args.mfm, [(p.name, p.read_bytes()) for p in names] + tools)
    else:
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
    if args.profile_zpm:
        from zpm3_profile import read_points, session_costs, session_points
        assert system == 'ours' and workload == 'session'
        points = session_points(system_data)
        counts = read_points(system_data)
        for marker in ('5f02', '5f03'):
            pos = monitor.index(f'break {marker} if HL == ${marker}')
            # Function 0 transfers to WBOOT without a resident RET.
            monitor[pos:pos] = [f'trace exec {pc:04x}' + (' if C != $00' if pc == points['bdos'][0] else '')
                                for pair in points.values() for pc in pair] + [f'trace exec {pc:04x}' for pc in counts.values()]
    if args.fixed_media:
        from zpm3_profile import directory_table, media_commands
        assert system == 'ours'
        table = directory_table(system_data)
        pos = monitor.index('stopwatch reset')
        monitor[pos:pos] = media_commands(table)
        pos = monitor.index('bank vdc')
        monitor[pos:pos] = media_commands(table, restore=True)
    if args.poll_media or args.poll_search:
        from zpm3_poll import poll_commands
        assert system == 'ours'
        pos = monitor.index('stopwatch reset')
        monitor[pos:pos] = poll_commands(work, system_data, source.stem, '1581', search=args.poll_search)
    # Derive the banked BDOS origin from the linked head comparison.
    trace_head = workload in ('single', 'scatter') and system == 'ours'
    if trace_head:
        tail = bytes.fromhex('b7 e5 ed 52 d1 7c b5 eb c8 18 ad')
        assert resident.count(tail) == 1
        pos = resident.index(tail)
        page = resident[pos-1]
        loads = resident[pos-6:pos-3].hex(' ')
        assert loads in ('5e 23 56', '56 23 5e')
        assert resident[pos-9:pos] == bytes.fromhex(f'2a 6c {page:02x} {loads} 2a 68 {page:02x}')
        head_ret = (page - 0x28)*256 + 0x2adf
    if workload in sessions:
        for marker in ('5f02', '5f03'):
            pos = monitor.index(f'break {marker} if HL == ${marker}')
            monitor.insert(pos, f'trace exec {entry+39:04x}')
    if workload == 'launch':
        # The temporary Turbo keyboard adapter returns each key in HL.
        for marker in ('5f02', '5f03'):
            pos = monitor.index(f'break {marker} if HL == ${marker}')
            monitor.insert(pos, 'trace exec 0138 if HL == $0051')
    if workload == 'controls':
        res = int(re.search(rb'RESBDOS3 SPR +([0-9A-F]{4})', system_data[:256])[1], 16)
        for marker in ('5f02', '5f03'):
            pos = monitor.index(f'break {marker} if HL == ${marker}')
            monitor[pos:pos] = ['trace exec 5f05 if HL == $5f05', 'trace exec 5f06 if HL == $5f06',
                                f'trace exec {res+0x117:04x}', f'trace exec {res+0xf1:04x}']
    if probe:
        io_trace = [f'trace exec {entry+36:04x} if BC == $2000', f'trace exec {entry+39:04x}']
        if workload == 'overwrite':
            io_trace += ['trace exec 5f05', 'trace exec 5f06', f'trace exec {entry+69:04x} if C == $10',
                         f'trace exec {entry+42:04x}']
        if trace_head:
            io_trace += [f'trace exec {head_ret:04x}', f'trace exec {head_ret+1:04x}']
        for marker in ('5f02', '5f03'):
            pos = monitor.index(f'break {marker} if HL == ${marker}')
            monitor[pos:pos] = [*io_trace, 'trace exec 5f04 if HL == $5f04']
    if args.mfm:
        pos = monitor.index('break 0100')
        choice = menu(args.mfm, system_data)
        monitor[pos:pos] = choice
        if choice and 'wordstar' in tasks:
            # WordStar resets disks. Confirm the remembered geometry on
            # subsequent prompts without ending a timed interval.
            for pos in reversed([i for i, line in enumerate(monitor) if line == 'stopwatch reset']):
                monitor[pos+1:pos+1] = [choice[0].replace('break', 'trace exec'),
                                        'command 1 "> fd5f 63 fd 65 fd 01 04"']
    (work/'test.mon').write_text('\n'.join(monitor)+'\n')
    rom = optimized_rom if optimized else stock_rom
    cmd = [os.getenv('X128','x128'), '-default', '-model', 'c128', '-pal', '-VDC16KB', '-console', '-warp', '+sound', '-80col',
           '+reu', '+georam', '-c128fullbanks' if full_banks else '+c128fullbanks', '-kernal', rom.resolve(),
           '-drive8type', '1581', '-drive8truedrive', '-8', bootdisk,
           '-drive9type', '1571' if args.mfm else '1581', '-drive9truedrive', '-9', work/'data.d81',
           '-initbreak', 'reset', '-moncommands', 'test.mon', '-monlog', '-monlogname', 'monitor',
           '-limitcycles', '900000000']
    if 'qterm' in tasks:
        cmd += ['-acia1', '-acia1mode', '1', '-acia1base', '0xd700',
                '-myaciadev', '0', '-rsdev1', '|tee -a wire']
    if os.getenv('VICE_DATA'):
        cmd += ['-directory', os.environ['VICE_DATA']]
    with (work/'vice.log').open('w') as log:
        subprocess.run(cmd, cwd=work, stdout=log, stderr=log, check=True, timeout=480 if args.mfm else 180)
    if args.mfm and choice:
        assert (b'KayPro IV' if args.mfm == 'kaypro' else b'IBM-8 DS') in (work/'choice48').read_bytes()
    trace = (work/'monitor').read_text()
    for marker in ('5f01', '5f02', '5f03'):
        assert re.search(r'\.C:'+marker+r' +C9 +RET', trace, re.I), f'{label}: checkpoint missing; see {work}'
    cycles = [int(n) for n in re.findall(r'Stopwatch:\s*(\d+)', trace)]
    assert len(cycles) == 2
    screen = bytes(c & 127 for c in (work/'screen').read_bytes())
    if workload == 'launch':
        assert all(len(re.findall(r'\.C:0138 +C9 +RET', part, re.I)) == 1
                   for part in trace.split('Stopwatch:')[:2])
    if workload == 'controls':
        for part in trace.lower().split('stopwatch:')[:2]:
            segment, = re.findall(r'\.c:5f05 +c9 +ret(.*?)\.c:5f06 +c9 +ret', part, re.S)
            exits = re.findall(fr'\.c:({res+0x117:04x}|{res+0xf1:04x}) ', segment)
            assert exits == [f'{res+0xf1:04x}'] + [f'{res+0x117:04x}']*5 + [f'{res+0xf1:04x}'], exits
    if 'pip' in tasks:
        for dest in ('COPY1.BIN', 'COPY2.BIN'):
            assert file_from(work/'data.d81', dest) == payload['SOURCE.BIN']
    if 'qterm' in tasks:
        assert (work/'wire').read_bytes() == b'QQ'
    for task, prefix in [('basic','BAS'), ('pascal','TP')]:
        if task not in tasks:
            continue
        if workload == 'basic':
            assert b'BASIC TEST DONE' in screen and b'READBACK FAILED' not in screen
        assert int(file_from(work/'data.d81', prefix+'PASS.TXT').split(b'\x1a')[0].strip()) == 2
        result = file_from(work/'data.d81', prefix+'RES.TXT')
        values = [int(n) for n in result.split(b'\x1a')[0].split()]
        assert values == [i*i for i in range(1,101)]
    if 'wordstar' in tasks:
        assert bytes(c & 127 for c in file_from(work/'data.d81', 'DOC.TXT').split(b'\x1a')[0]) == text(document).split(b'\x1a')[0]
        file_from(work/'data.d81', 'DOC.BAK')  # a real save, rather than immediate exit
    elif probe:
        intervals = trace.split('Stopwatch:')[:2]
        assert all(len(re.findall(r'\.C:5f04 +C9 +RET', part, re.I)) == 1 for part in intervals)
        reads = [part.lower().count(f'.c:{entry+39:04x} ') for part in intervals]
    elif workload == 'type':
        assert b'Keep backup copies of work disks' in screen
    result = dict(system=system, workload=workload, optimized_rom=optimized,
                  cold_cycles=cycles[0], repeated_cycles=cycles[1],
                  cold_seconds=cycles[0]/985248, repeated_seconds=cycles[1]/985248,
                  boot_image_sha256=digest(source.read_bytes()), application_disk_sha256=digest(data),
                  rom_sha256=digest(rom.read_bytes()),
                  application_hashes={name:digest(content) for name,content in tools})
    if args.profile_zpm:
        passes = trace.split('Stopwatch:')[:2]
        result['paths'] = [session_costs(part, points) for part in passes]
        for field, pc in counts.items():
            result[field] = [part.lower().count(f'.c:{pc:04x} ') for part in passes]
        for i, costs in enumerate(result['paths']):
            assert 0 < result['read_commands'][i] <= costs['read'][0]
            assert result['sectors_512'][i] == 2 * costs['read'][0]
    if args.fixed_media:
        result['fixed_media'] = True
    if args.poll_media or args.poll_search:
        result['poll_media'] = True
        result['poll_search'] = args.poll_search
    if workload in sessions:
        result['bios_reads'] = [part.lower().count(f'.c:{entry+39:04x} ')
                                for part in trace.split('Stopwatch:')[:2]]
    if probe:
        result['bios_reads'] = reads
        if trace_head:
            # A directory relink during warm boot after CACHE.COM's DONE
            # belongs to the CCP, outside the verified record sequence.
            transfers = [re.split(r'\.C:5f04 +C9 +RET', part, flags=re.I)[0] for part in intervals]
            for field, address, opcode in [('hits', head_ret, 'C8'), ('relinks', head_ret+1, '18')]:
                result[field] = [len(re.findall(fr'\.C:{address:04x} +{opcode} ', part, re.I))
                                 for part in transfers]
            assert min(result['hits']) > 0
            if loads == '5e 23 56':
                if workload == 'single':
                    assert result['relinks'] == [0, 0]
                else:
                    assert all(0 < moves < hits for moves, hits in zip(result['relinks'], result['hits']))
        if workload == 'overwrite':
            assert file_from(work/'data.d81', 'DATA.BIN') == bytes((x+2)&255 for x in payload['DATA.BIN'])
            result['write_cycles'] = []
            result['write_multio_16'] = []
            result['bios_writes'] = []
            result['readback_reads'] = []
            for part in intervals:
                start, end = re.findall(r'\.C:5f0[56] +C9 +RET +(\d+)', part, re.I)
                result['write_cycles'].append(int(end)-int(start))
                writes, after = part.lower().split('.c:5f05')[1].split('.c:5f06')
                result['write_multio_16'].append(writes.count(f'.c:{entry+69:04x} '))
                result['bios_writes'].append(writes.count(f'.c:{entry+42:04x} '))
                result['readback_reads'].append(after.split('.c:5f04')[0].count(f'.c:{entry+39:04x} '))
            if system == 'ours' and full_banks:
                assert result['write_multio_16'] == ([0, 0] if '-both-' in source.stem else [1, 1])
        elif workload != 'com':
            result['setdma_2000'] = [part.lower().count(f'.c:{entry+36:04x} ') for part in intervals]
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
report = dict(emulator=version, machine=f'PAL C128, {256 if full_banks else 128} KiB, 80 columns, original 16 KiB VDC; REU/GeoRAM off',
              drives=f'1581 boot, 1571 {args.mfm} MFM work' if args.mfm else '1581 true-drive emulation on 8 (OS) and 9 (identical application disk)',
              application_hashes={name:digest(data) for name,data in measured_toolkit()}, results=results)
(output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
print(output/'results.json')

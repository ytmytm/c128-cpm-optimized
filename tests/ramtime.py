"""Time verified 256-byte write/read pairs using a running expanded BIOS."""
import re
import subprocess
import tempfile
from pathlib import Path

from bootmedia import boot, root

image = root / 'build/expanded.d71'
system = (root / 'build/expanded/CPM+.SYS').read_bytes()
pattern = bytes.fromhex('2e00630ced690ced617acd')
assert system.count(pattern) == 1
pos = system.index(pattern) + len(pattern)
fun65 = int.from_bytes(system[pos:pos+2], 'little')

for device, name in enumerate(('REU', 'banks 2/3', 'GeoRAM')):
    for native in (0, 1):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            drive = work / 'A/0'
            drive.mkdir(parents=True)
            for file in ('mac.com', 'EXIT.COM'):
                (drive / file.upper()).write_bytes((root / 'tools/cpm' / file).read_bytes())
            for path in (root / 'tests/RAMTIME.ASM', root / 'bios/Z80.LIB'):
                (drive / path.name).write_bytes(path.read_bytes().replace(b'\n', b'\r\n') + b'\x1a')
            (drive / 'METHOD.LIB').write_bytes(
                f'device equ {device}\r\nnative equ {native}\r\nfun65 equ 0{fun65:x}h\r\n'.encode())
            subprocess.run([root / 'build/RunCPM'], cwd=work, input=b'mac ramtime $pz-s\nexit\n',
                           check=True, timeout=15, stdout=subprocess.DEVNULL)
            assert not re.search(rb'(?m)^[A-Z?] +\t', (drive / 'RAMTIME.PRN').read_bytes())
            obj = drive / 'RAMTIME.HEX'
            obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
            subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, work / 'bench.bin'], check=True)
            subprocess.run(['acme', '-o', work / 'geo.bin', root / 'tests/geo8502.asm'], check=True)
            monitor = '''break 1234
g
delete
bank ram
bload "bench.bin" 0 5000
bload "geo.bin" 0 4800
bank cpu
bload "bench.bin" 0 5000
bank cpu
break 5f04
command 1 "quit"
break 5f01
g 5000
stopwatch reset
break 5f02
g
stopwatch
break 5f03
g
bank ram02
bsave "bank2.bin" 0 1800 18ff
quit
'''
            chip = work / 'chip.bin'
            chip.write_bytes(bytes(524288))
            extra = (['-georam', '-georamimage', chip, '-georamimagerw'] if device == 2
                     else ['-reu', '-reusize', '512', '-reuimage', chip, '-reuimagerw'])
            boot(work, image, 8, 'd71', [], extra, monitor)
            trace = (work / 'monitor').read_text()
            times = re.findall(r'Stopwatch: *(\d+)', trace)
            assert re.search(r'\.C:5f02 +C9 +RET', trace) and 'Stop on  exec 5f03' in trace, trace[-800:]
            expected = bytes(i ^ 0xa5 for i in range(256))
            if device == 1:
                actual = (work / 'bank2.bin').read_bytes()
                assert actual == (expected if native else expected[::-1]), 'Incorrect physical bank/page'
            else:
                assert chip.read_bytes()[24*256:25*256] == expected
            print(name, 'Z80' if native else '8502', times[-1], 'cycles / 64 pairs', flush=True)

"""Repack a disposable D71 with startup files first and verify file contents."""
from pathlib import Path
import subprocess
import re
import sys
import tempfile

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'tools'))
from d81 import sectors
sys.path.insert(0, str(root / 'tests'))
from bootmedia import boot

image = Path(sys.argv[1]).resolve()
tool = root / 'build/ctools/ctools'
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    directory = b''.join(sectors(image.read_bytes()))[:4096]
    attributes = {}
    for pos in range(0, len(directory), 32):
        entry = directory[pos:pos+32]
        if entry[0] == 0:
            raw = entry[1:12]
            key = bytes(value & 127 for value in raw)
            attributes[key] = raw
        elif entry[0] < 16:
            raise ValueError('This experiment expects user-zero files')
    ordered = []
    for name in ('CPM+    SYS', 'CCP     COM', 'PROFILE SUB', 'SUBMIT  COM'):
        ordered.append(name.encode())
    ordered += sorted(set(attributes) - set(ordered))
    names = [key[:8].decode().rstrip()+'.'+key[8:].decode().rstrip() for key in ordered]
    names = [name.lower() for name in names]
    for name in names:
        subprocess.run([tool, image, 'g', name], cwd=work, check=True, capture_output=True)
    packed = work / image.name
    subprocess.run([root/'build/ctools/cformat', '-2', packed], check=True, capture_output=True)
    subprocess.run([tool, packed, 'p', *names], cwd=work, check=True, capture_output=True)
    data = bytearray(packed.read_bytes())
    data[:255] = image.read_bytes()[:255]
    for n in range(2, 18):
        base = 256*((5*n) % 21)
        for offset in range(base, base+256, 32):
            if data[offset] == 0:
                key = bytes(value & 127 for value in data[offset+1:offset+12])
                data[offset+1:offset+12] = attributes[key]
    packed.write_bytes(data)
    rebuilt = b''.join(sectors(packed.read_bytes()))[:4096]
    for pos in range(0, len(rebuilt), 32):
        entry = rebuilt[pos:pos+32]
        if entry[0] == 0:
            key = bytes(value & 127 for value in entry[1:12])
            assert entry[1:12] == attributes[key], key
    verify = work / 'verify'
    verify.mkdir()
    for name in names:
        subprocess.run([tool, packed, 'g', name], cwd=verify, check=True, capture_output=True)
        assert (verify/name).read_bytes() == (work/name).read_bytes(), name
    print('Repacked', len(names), 'files; every byte and filename attribute verified')
    for label, disk in (('baseline', image), ('startup-first', packed)):
        for repeat in range(2):
            run = work / (label+str(repeat))
            run.mkdir()
            boot(run, disk, 8, 'd71', [], ['-reu', '-reusize', '512'],
                 'stopwatch reset\nbreak 1234\ng\nstopwatch\nr\nquit\n')
            cycles, = re.findall(r'Stopwatch: *(\d+)', (run/'monitor').read_text())
            print(image.stem, label, repeat+1, cycles, 'reset-to-DONE cycles')

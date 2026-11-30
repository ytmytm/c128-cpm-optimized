"""Compare the actual Z64K VDC output for planar and row-interleaved text."""
import argparse
import os
import re
import sys
from pathlib import Path
import shutil
import subprocess
import struct
import tempfile

from PIL import Image, ImageChops

src = Path(__file__).resolve().parent
root = src.parents[1]
sys.path.insert(0, str(root / 'tools'))
from d81 import pack

parser = argparse.ArgumentParser()
parser.add_argument('jar', type=Path)
parser.add_argument('--output', type=Path)
parser.add_argument('--vdc-kib', choices=(16, 64), type=int, default=16)
parser.add_argument('--short-fill', action='store_true', help='inject a short R30 write in a test-only ROM')
parser.add_argument('--rom', type=Path, default=root / 'build/kernal-318020-05-vdc.bin')
args = parser.parse_args()
jar = args.jar.resolve()
if not jar.is_file():
    parser.error('provide Z64K v3 using Z64K_JAR=/path/to/Z64K.jar')
chars = bytes(65 + (row * 7 + col) % 26 for row in range(25) for col in range(80))
attrs = bytes(0x80 | (1 + (row * 3 + col // 8) % 15) for row in range(25) for col in range(80))
planar = bytearray(4096)
planar[:2000] = chars
planar[2048:4048] = attrs
striped = bytearray(4096)
for row in range(25):
    for offset, plane in ((0, chars), (80, attrs)):
        pos = 160 * row + offset
        striped[pos:pos + 80] = plane[80 * row:80 * row+80]

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    (work / 'planar.bin').write_bytes(planar)
    (work / 'striped.bin').write_bytes(striped)
    subprocess.run([os.getenv('PASMO', 'pasmo'), '--bin', src / 'vdc.asm', 'VDCTEST.COM'], cwd=work, check=True)
    (work / 'PROFILE.SUB').write_bytes(b'vdctest\r\n\x1a')
    disk = work / 'boot.d71'
    shutil.copyfile(root / 'build/standard.d71', disk)
    tool = root / 'build/ctools/ctools'
    for name in ('profile.sub', 'ed.com', 'dir.com'):
        subprocess.run([tool, disk, 'e', name], cwd=work, check=True)
    subprocess.run([tool, disk, 'p', 'PROFILE.SUB', 'VDCTEST.COM'], cwd=work, check=True)
    media = work / 'boot.d81'
    media.write_bytes(pack(disk.read_bytes(), (root / 'assets/1581-system-track.bin').read_bytes()))
    rom = args.rom.resolve()
    if args.short_fill:
        # Overlay only the two probe locations, on the ROM actually requested.
        source = work / 'short.asm'
        source.write_text('include "z80-rom.asm"\ninclude "shortfill.asm"\n')
        subprocess.run([os.getenv('PASMO', 'pasmo'), '-I', root / 'docs', '-I', src, '--bin',
                        source, work / 'window', work / 'symbols'], check=True)
        labels = dict(re.findall(r'^(\w+)\s+EQU 0([0-9A-F]+)H', (work / 'symbols').read_text(), re.M))
        image = bytearray(rom.read_bytes())
        window = (work / 'window').read_bytes()
        begin = int(labels['shortfill'], 16)
        end = int(labels['shortfill_end'], 16)
        if image[0x1887:0x188b] != bytes.fromhex('ed790600'):
            raise ValueError('Unexpected U35 fill instruction')
        for a, b in ((0x887, 0x88b), (begin, end)):
            image[4096+a:4096+b] = window[a:b]
        rom = work / 'fault-probe.bin'
        rom.write_bytes(image)
    subprocess.run(['java', f'-Duser.home={tmp}', '-cp', jar, src / 'VdcProbe.java',
                    rom, media, str(args.vdc_kib)], cwd=work, check=True, timeout=240)
    delete_rows = {3: 10, 7: 7, 8: 19, 9: 20, 10: 22, 11: 23}
    for stage in range(1, 12):
        expected = bytearray(planar)
        for base, plane, blank in ((0, chars, 32), (2048, attrs, 0x8e)):
            data = bytearray(plane)
            line = bytes([blank])*80
            if stage == 1:
                data[800:880] = line
            if stage == 2:
                data[:1920] = line*24
            if stage in delete_rows:
                start = 80 * delete_rows[stage]
                data[start:1920] = plane[start+80:1920] + line
            if stage == 4:
                data[800:1920] = line + plane[800:1840]
            if stage == 5:
                data[:1920] = plane[80:1920] + line
            if stage == 6:
                data[807:880] = bytes([blank]) + plane[807:879]
            expected[base:base+2000] = data
        actual = (work / f'cells{stage}').read_bytes()
        if actual != expected:
            first = next(i for i in range(4096) if actual[i] != expected[i])
            raise ValueError(f'Command {stage}, VRAM ${first:04X}: {actual[first]:02X} != {expected[first]:02X}')
    pscroll = planar.copy()
    for base in (0, 2048):
        pscroll[base:base+1840] = planar[base+80:base+1920]
    iscroll = striped.copy()
    iscroll[:3680] = striped[160:3840]
    for stage, expected in ((15, pscroll), (16, iscroll)):
        if (work / f'cells{stage}').read_bytes() != expected:
            raise ValueError(f'Raw scroll failed for layout {stage}')
    for stage, name in ((1,'ESC T'), (2,'ESC Y'), (3,'ESC R'), (4,'ESC E'), (5,'LF'),
                        (6,'ESC Q'), (15,'planar copy'), (16,'interleaved copy')):
        samples = struct.unpack('<32H', (work / f'ticks{stage}').read_bytes())
        if min(samples) < 100 or max(samples) == 65535:
            raise ValueError(f'Invalid timer samples for {name}: {samples}')
        print(f'{name}: {sum(samples)/len(samples):.1f} mean CIA cycles')
    frames = [Image.open(work / f'screen{i}.png').convert('RGB') for i in (12,13,14)]
    if len(frames[0].getcolors(65536) or []) < 8:
        raise ValueError('Reference frame lacks the patterned color image')
    if ImageChops.difference(frames[0], frames[1]).getbbox():
        raise ValueError('Interleaved and planar VDC frames differ')
    if not ImageChops.difference(frames[1], frames[2]).getbbox():
        raise ValueError('Wrong-stride negative control produced identical pixels')
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
        for i, name in enumerate(('planar', 'interleaved', 'wrong-stride'), 12):
            shutil.copyfile(work / f'screen{i}.png', args.output / f'{name}.png')
    print('Six CP/M terminal operations and five additional delete-line boundaries passed. Planar and interleaved VDC pixels match; wrong stride differs.')

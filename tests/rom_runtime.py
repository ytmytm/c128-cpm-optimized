"""Compare in-place Z80 ROM experiments with the original U35 in x128."""
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from bootmedia import boot, root
from vice import test
from rom_insert import test_insert
from rom_block import test_block

sources = root / 'tests/experiments/rom'
assembler = os.getenv('PASMO', 'pasmo')
emulator = shutil.which(os.getenv('X128', 'x128'))
if not emulator:
    raise SystemExit('x128 is required')
kernal_path = Path(os.getenv('C128_KERNAL', '/usr/local/share/vice/C128/kernal-318020-05.bin'))
kernal = kernal_path.read_bytes()
disk = root / 'build/standard.d71'
os.environ.pop('PROFILE_SUFFIX', None)


def assemble(source, output, *args):
    subprocess.run([assembler, '-I', str(root / 'docs'), '-I', str(sources), '--bin',
                    source, output, *args], cwd=output.parent, check=True)


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    assemble(sources / 'gcr.asm', work / 'gcr.bin')
    assemble(sources / 'sectors.asm', work / 'guest', work / 'symbols')
    symbols = dict(re.findall(r'^(\w+)\s+EQU 0([0-9A-F]+)H', (work / 'symbols').read_text(), re.M))
    assemble(sources / 'screen.asm', work / 'SCREEN.COM')
    screen_disk = work / 'standard.d71'
    shutil.copyfile(disk, screen_disk)
    subprocess.run([root / 'build/ctools/ctools', screen_disk, 'p', work / 'SCREEN.COM'], check=True)
    assemble(sources / 'insert_guest.asm', work / 'INSERT.COM')
    insert_disk = work / 'insert.d71'
    shutil.copyfile(disk, insert_disk)
    subprocess.run([root / 'build/ctools/ctools', insert_disk, 'p', work / 'INSERT.COM'], check=True)
    assemble(sources / 'block_guest.asm', work / 'BLOCK.COM')
    block_disk = work / 'block.d71'
    shutil.copyfile(disk, block_disk)
    subprocess.run([root / 'build/ctools/ctools', block_disk, 'p', work / 'BLOCK.COM'], check=True)
    for variant, overlays in [('stock', ()), ('gcr', ('gcr',)), ('vdc', ('vdc',)),
                              ('insert', ('insert',)), ('preblock', ('vdc', 'insert')),
                              ('display', ('vdc', 'insert', 'block')),
                              ('both', ('gcr', 'vdc'))]:
        rom = work / 'window'
        source = work / 'variant.asm'
        source.write_text('include "z80-rom.asm"\n' +
                          ''.join(f'include "{name}.asm"\n' for name in overlays))
        assemble(source, rom)
        window = rom.read_bytes()
        stock = kernal[4096:8192]
        ranges = []
        if 'gcr' in overlays:
            ranges.append(range(0x3e3, 0x44f))
        if 'block' in overlays:
            ranges += [range(0x5c6, 0x648), range(0x702, 0x705), range(0x827, 0x83d),
                       range(0x88f, 0x8ae), range(0x8d8, 0x8fe)]
        if 'insert' in overlays:
            ranges.append(range(0x791, 0x7ca))
        if 'vdc' in overlays:
            ranges += [range(0x68f, 0x6ab), range(0x945, 0x953), range(0x95a, 0x961)]
        if len(kernal) != 16384 or len(window) != 4096 or any(
            a != b and not any(i in area for area in ranges)
            for i, (a, b) in enumerate(zip(stock, window))
        ):
            raise ValueError(f'{variant}: unexpected change outside the selected ROM routines')
        patched = work / 'kernal.bin'
        expected = kernal[:4096] + window + kernal[8192:]
        if variant == 'display':
            subprocess.run([sys.executable, root / 'tools/build_vdc_rom.py', kernal_path, patched], check=True)
            if patched.read_bytes() != expected:
                raise ValueError('Packaged display ROM differs from the tested overlays')
        else:
            patched.write_bytes(expected)
        wrapper = work / 'x128'
        wrapper.write_text(f'#!/bin/sh\nexec {shlex.quote(emulator)} "$@" -kernal {shlex.quote(str(patched))}\n')
        wrapper.chmod(0o755)
        os.environ['X128'] = str(wrapper)
        run = work / variant
        run.mkdir()
        print(variant, flush=True)
        if variant in ('stock', 'insert', 'display'):
            test_insert(run / 'insert-columns', insert_disk, 'insert' in overlays)
        if variant in ('preblock', 'display'):
            test_block(run / 'block-commands', block_disk)
        if variant == 'display':
            test_block(run / 'short-fill', block_disk, repair_pc=0x0890)
            previous = work / 'preblock/block-commands/before0'
            if (run / 'block-commands/before0').read_bytes()[0x2000:] != previous.read_bytes()[0x2000:]:
                raise ValueError('VDC font initialization differs between display ROMs')
        if variant in ('insert', 'preblock', 'display'):
            continue
        test(disk, 'standard', run)
        if variant in ('stock', 'gcr'):
            geo = run / 'sectors'
            geo.mkdir()
            shutil.copyfile(work / 'guest', geo / 'guest')
            boot(geo, disk, 8, 'd71', [], monitor=f'''break 1234
g
delete
bank ram
bload "guest" 0 4800
bank cpu
bload "guest" 0 4800
break {symbols['failed']}
command 1 "quit"
break {symbols['timed']}
g 4800
delete 2
break {symbols['passed']}
stopwatch reset
g
stopwatch
quit
''')
            trace = (geo / 'monitor').read_text()
            if f".C:{symbols['passed']}  76".lower() not in trace.lower():
                raise ValueError(f'GCR comparison failed before completing both disk sides:\n{trace[-1000:]}')
            print('1,360 GCR translations:', re.search(r'Stopwatch:\s+(\d+)', trace)[1], 'cycles')
        if variant in ('stock', 'vdc'):
            screen = run / 'display'
            screen.mkdir()
            monitor = 'break 5f10\n'
            for n in range(2):
                monitor += (f'g\nbank vdc\nbsave "chars{n}" 0 0000 077f\n'
                            f'bsave "attrs{n}" 0 0800 0f7f\nbank cpu\nbsave "cursor{n}" 0 5f11 5f12\n')
            boot(screen, screen_disk, 8, 'd71', ['screen'], monitor=monitor+'delete\nbreak 1234\ng\nquit\n')
            if (screen / 'cursor0').read_bytes() == (screen / 'cursor1').read_bytes():
                raise ValueError('Guest did not reach two distinct cursor positions')
            if (screen / 'attrs0').read_bytes() == (screen / 'attrs1').read_bytes():
                raise ValueError('Reverse video did not change the attribute plane')
            if variant == 'vdc':
                for part in ('chars', 'attrs', 'cursor'):
                    for n in range(2):
                        file = f'{part}{n}'
                        actual = (screen / file).read_bytes()
                        if actual != (work / 'stock/display' / file).read_bytes():
                            raise ValueError(f'Display mismatch in {file}')
                print('VDC characters, attributes and cursor match at both checkpoints.')

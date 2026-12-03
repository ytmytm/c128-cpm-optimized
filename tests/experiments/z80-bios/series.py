"""Run independent BIOS prototypes, preserving raw logs and restoring sources."""
from pathlib import Path
import subprocess
import os
import sys

root = Path(__file__).resolve().parents[3]
out = root / 'build/research-series'
out.mkdir(parents=True, exist_ok=True)
files = list((root / 'bios').glob('*')) + [root / 'tools/build.py']
original = {p: p.read_bytes() for p in files if p.is_file()}


def run(label, args):
    if args[0] == 'make':
        args = [*args, 'REU_MOVE=n', *[flag+'='+
                (os.getenv(flag,'y') if label.startswith('restore-') else 'n') for flag in
                ('OPT_CONST','OPT_AUXIST','OPT_GEORAM','OPT_BANK23',
                 'OPT_MOVE_LDI','OPT_ADM31','OPT_PRINTER')]]
    print(label, flush=True)
    with (out / (label + '.log')).open('w') as log:
        subprocess.run(args, cwd=root, stdout=log, stderr=subprocess.STDOUT, check=True)


def restore():
    for p, data in original.items():
        if p.read_bytes() != data:
            p.write_bytes(data)


variants = [
    ('baseline', None, []),
    ('baseline-geo', None, ['GEORAM=y']),
    ('const', 'const-empty.patch', []),
    ('ldi', 'bank1-ldi.patch', []),
    ('geo-direct', 'geo-direct.patch', ['GEORAM=y']),
    ('geo-native', 'geo-native-multio.patch', ['GEORAM=y']),
    ('geo-hybrid', 'geo-hybrid-multio.patch', ['GEORAM=y']),
    ('n-native', 'n-native.patch', []),
    ('n-hybrid', 'n-hybrid.patch', []),
    ('reu-move', 'reu-move.patch', []),
    ('geo-cache20', 'geo-cache20.patch', ['GEORAM=y']),
    ('sector-ldi', 'sector-ldi.patch', []),
    ('uart-off', 'uart-off.patch', []),
    ('adm31', 'adm31-base.patch', []),
    ('slow', 'slow-stage.patch', []),
    ('gcr', 'gcr-endpoints.patch', []),
    ('directory', 'ram-directory.patch', []),
    ('baseline-acia', None, ['ACIA=y', 'ACIA_ADDR=d700']),
    ('acia', 'acia-status.patch', ['ACIA=y', 'ACIA_ADDR=d700']),
    ('printer', 'printer-short.patch', []),
]
# The $3000 staging experiment hangs; all-Z80 N: loses on normal BDOS reads.
selected = sys.argv[1:] or [name for name, _, _ in variants if name not in ('slow', 'n-native')]
if set(selected)-{name for name, _, _ in variants}:
    raise SystemExit('Unknown experiment')
run('revision', ['git', 'rev-parse', 'HEAD'])
run('source-diff', ['git', 'diff', 'HEAD', '--', 'bios', 'tools/build.py'])
run('emulator', ['x128', '-version'])
try:
    for name, patch, opts in variants:
        if name not in selected:
            continue
        restore()
        if patch:
            run(name+'-apply',['git','apply','tests/experiments/z80-bios/'+patch])
        for repeat in range(2):
            run(name+'-benchmark-'+str(repeat+1), ['make', 'benchmark']+opts)
        for profile in ('standard', 'expanded'):
            suffix = ''
            if 'GEORAM=y' in opts:
                suffix = '-geo'
            elif 'ACIA=y' in opts:
                suffix = '-d700'
            (out / (name+'-'+profile+'-build.log')).write_bytes(
                (root / 'build' / (profile+suffix) / 'build.log').read_bytes())
        run(name+'-test',['make','test']+opts)
        if name in ('baseline', 'uart-off'):
            for profile in ('standard', 'expanded'):
                run(name+'-'+profile+'-idle', ['python3', '-B',
                    'tests/experiments/z80-bios/paths.py', 'build/'+profile+'.d71', 'idle'])
        if name in ('baseline','const'):
            for profile in ('standard', 'expanded'):
                run(name+'-'+profile+'-keyfig', ['python3', '-B',
                    'tests/experiments/z80-bios/keyfig.py', 'build/'+profile+'.d71'])
            for profile in ('standard', 'expanded'):
                run(name+'-'+profile+'-const',['python3','-B','tests/experiments/z80-bios/paths.py','build/'+profile+'.d71','const'])
        if name in ('baseline','ldi','sector-ldi','n-native','n-hybrid','reu-move'):
            for profile in ('standard', 'expanded'):
                run(name+'-'+profile+'-multio',['python3','-B','tests/multio.py','build/'+profile+'.d71'])
        if name in ('baseline-geo','geo-direct','geo-native','geo-hybrid'):
            for profile in ('standard','expanded'):
                for mode in ('0', '1', 'app', 'multiapp'):
                    run(name+'-'+profile+'-'+mode,['python3','-B','tests/experiments/z80-bios/paths.py','build/'+profile+'-geo.d71',mode])
            if patch:
                run(name+'-persistence',['make','test-georam'])
        if name in ('baseline', 'n-native', 'n-hybrid'):
            for mode in ('n0', 'n1', 'napp', 'nmultiapp'):
                run(name+'-'+mode, ['python3', '-B',
                    'tests/experiments/z80-bios/paths.py', 'build/expanded.d71', mode])
            if patch:
                run(name+'-full', ['make', 'test-bank23-full'])
                run(name+'-interrupts', ['make', 'test-interrupts', 'BANK23=y'])
        if name in ('geo-native', 'geo-hybrid'):
            for profile in ('standard', 'expanded'):
                run(name+'-'+profile+'-multio', ['python3', '-B', 'tests/multio.py',
                    'build/'+profile+'-geo.d71', '--georam'])
            run(name+'-acia-test', ['make', 'test', 'GEORAM=y', 'ACIA=y', 'ACIA_ADDR=d700'])
            for bank23 in ('n', 'y'):
                run(name+'-acia-irq-'+bank23, ['make', 'test-qterm-irq',
                    'GEORAM=y', 'ACIA=y', 'ACIA_ADDR=d700', 'BANK23='+bank23])
        if name == 'reu-move':
            run(name+'-reu', ['make', 'test-reu'])
            run(name+'-interrupts', ['make', 'test-interrupts'])
        if name in ('baseline', 'directory', 'printer'):
            for profile in ('standard', 'expanded'):
                run(name+'-'+profile+'-startup', ['python3', '-B',
                    'tests/experiments/z80-bios/startup.py', 'build/'+profile+'.d71'])
        if name in ('baseline', 'gcr'):
            for profile in ('standard', 'expanded'):
                run(name+'-'+profile+'-exhaustive', ['python3', '-B',
                    'tests/experiments/z80-bios/gcr.py', 'build/'+profile+'.d71'])
        if name == 'gcr':
            run(name+'-boot', ['make', 'test-boot'])
            run(name+'-full', ['make', 'test-bank23-full'])
        if name in ('baseline-acia', 'acia'):
            for profile in ('standard', 'expanded'):
                run(name+'-'+profile+'-irq', ['python3', '-B', 'tests/qterm_irq.py',
                    'build/'+profile+'-d700.d71'])
            for profile in ('standard', 'expanded'):
                run(name+'-'+profile+'-poll', ['python3', '-B',
                    'tests/experiments/z80-bios/paths.py', 'build/'+profile+'-d700.d71', 'acia'])
            if patch:
                for address in ('de00', 'df00'):
                    run(name+'-'+address+'-test', ['make', 'test', 'ACIA=y', 'ACIA_ADDR='+address])
                    for bank23 in ('n', 'y'):
                        run(name+'-'+address+'-irq-'+bank23, ['make', 'test-qterm-irq',
                            'ACIA=y', 'ACIA_ADDR='+address, 'BANK23='+bank23])
        if name in ('baseline', 'slow'):
            for repeat in range(2):
                run(name+'-1541-write-'+str(repeat+1), ['python3', '-B',
                    'tests/experiments/z80-bios/slow.py', 'build/standard.d64'])
        if name == 'uart-off':
            run(name+'-acia-test', ['make', 'test', 'ACIA=y', 'ACIA_ADDR=d700'])
            run(name+'-interrupts', ['make', 'test-interrupts'])
        if name == 'directory':
            run(name+'-reu',['make','test-reu'])
            run(name+'-full',['make','test-bank23-full'])
finally:
    restore()
    run('restore-default',['make','-j2'])
    run('restore-geo',['make','-j2','GEORAM=y'])
    if set(selected) & {'geo-native', 'geo-hybrid'}:
        run('restore-geo-acia', ['make', '-j2', 'GEORAM=y', 'ACIA=y', 'ACIA_ADDR=d700'])
    if set(selected) & {'baseline-acia', 'acia', 'uart-off', 'geo-native', 'geo-hybrid'}:
        for address in ('de00', 'df00', 'd700'):
            run('restore-'+address, ['make', '-j2', 'ACIA=y', 'ACIA_ADDR='+address])

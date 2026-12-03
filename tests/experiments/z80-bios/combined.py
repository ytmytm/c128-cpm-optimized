"""Test selected runtime prototypes together, then restore sources and images."""
from pathlib import Path
import subprocess
import os
import hashlib
import json

root = Path(__file__).resolve().parents[3]
out = root / 'build/research-series'
out.mkdir(parents=True, exist_ok=True)
original = {p: p.read_bytes() for p in (root / 'bios').iterdir() if p.is_file()}
inputs = [*original, root/'tools/build.py', *(root/'tests/experiments/z80-bios').glob('*.patch')]
(out/'combined-inputs.json').write_text(json.dumps({
    str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
    for p in inputs
}, indent=2)+'\n')



def run(name, args):
    if args[0] == 'make':
        args = [*args, 'REU_MOVE=n', *[flag+'='+
                (os.getenv(flag,'y') if name.startswith('restore-') else 'n') for flag in
                ('OPT_CONST','OPT_AUXIST','OPT_GEORAM','OPT_BANK23',
                 'OPT_MOVE_LDI','OPT_ADM31','OPT_PRINTER')]]
    print(name, flush=True)
    with (out / ('combined-' + name + '.log')).open('w') as log:
        subprocess.run(args, cwd=root, stdout=log, stderr=subprocess.STDOUT, check=True)


run('revision', ['git', 'rev-parse', 'HEAD'])
run('source-diff', ['git', 'diff', 'HEAD', '--', 'bios', 'tools/build.py'])
run('emulator', ['x128', '-version'])
try:
    for patch in ('const-empty', 'acia-status', 'n-hybrid', 'geo-hybrid-multio', 'reu-move'):
        run('apply-' + patch, ['git', 'apply', 'tests/experiments/z80-bios/' + patch + '.patch'])
    run('build-tpa60', ['make', '-j2', 'TPA60=y', 'ACIA=y', 'ACIA_ADDR=d700'])
    run('build-tpa60-geo', ['make', '-j2', 'TPA60=y', 'GEORAM=y', 'ACIA=y', 'ACIA_ADDR=d700'])
    run('reu-geometries', ['make', 'test-reu'])
    run('test', ['make', 'test'])
    run('benchmark', ['make', 'benchmark'])
    for bank in ('n', 'y'):
        run('keyfig-' + bank, ['make', 'test-keyfig', 'BANK23=' + bank])
        run('multio-' + bank, ['make', 'test-multio', 'BANK23=' + bank])
        run('interrupts-' + bank, ['make', 'test-interrupts', 'BANK23=' + bank])
    for addr in ('de00', 'df00', 'd700'):
        run('acia-' + addr, ['make', 'test', 'ACIA=y', 'ACIA_ADDR=' + addr])
        for bank in ('n', 'y'):
            run('acia-irq-' + addr + '-' + bank,
                ['make', 'test-qterm-irq', 'ACIA=y', 'ACIA_ADDR=' + addr, 'BANK23=' + bank])
    run('geo-acia', ['make', 'test', 'GEORAM=y', 'ACIA=y', 'ACIA_ADDR=d700'])
    for bank in ('n', 'y'):
        run('geo-multio-' + bank, ['make', 'test-multio', 'GEORAM=y', 'BANK23=' + bank])
        run('geo-interrupts-' + bank, ['make', 'test-interrupts', 'GEORAM=y', 'BANK23=' + bank])
        run('geo-acia-irq-' + bank,
            ['make', 'test-qterm-irq', 'GEORAM=y', 'ACIA=y', 'ACIA_ADDR=d700', 'BANK23=' + bank])
    run('tpa60-acia', ['make', 'test', 'TPA60=y', 'ACIA=y', 'ACIA_ADDR=d700'])
    run('tpa60-geo-acia', ['make', 'test', 'TPA60=y', 'GEORAM=y', 'ACIA=y', 'ACIA_ADDR=d700'])
    run('full', ['make', 'test-bank23-full'])
    run('full-tpa60', ['make', 'test-bank23-full', 'TPA60=y', 'ACIA=y', 'ACIA_ADDR=d700'])
    for profile in ('standard', 'expanded'):
        for suffix in ('', '-de00', '-df00', '-d700', '-d700-geo', '-tpa60-d700', '-tpa60-d700-geo'):
            stem = profile + suffix
            (out/('combined-'+stem+'-build.log')).write_bytes((root/'build'/stem/'build.log').read_bytes())
finally:
    for path, data in original.items():
        path.write_bytes(data)
    for name, opts in (
        ('default', []),
        ('geo', ['GEORAM=y']),
        ('de00', ['ACIA=y', 'ACIA_ADDR=de00']),
        ('df00', ['ACIA=y', 'ACIA_ADDR=df00']),
        ('acia', ['ACIA=y', 'ACIA_ADDR=d700']),
        ('geo-acia', ['GEORAM=y', 'ACIA=y', 'ACIA_ADDR=d700']),
        ('tpa60', ['TPA60=y', 'ACIA=y', 'ACIA_ADDR=d700']),
        ('tpa60-geo', ['TPA60=y', 'GEORAM=y', 'ACIA=y', 'ACIA_ADDR=d700']),
    ):
        run('restore-' + name, ['make', '-j2'] + opts)

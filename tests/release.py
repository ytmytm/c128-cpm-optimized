"""Run independent release checks with both U35 ROMs, retaining evidence per case."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from desktop import MENUS

if not __debug__:
    raise SystemExit('Python assertions must be enabled for release checks')

root = Path(__file__).resolve().parents[1]
build = root / 'build'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--jobs', type=int, default=4)
parser.add_argument('--rom-project', type=Path, default=root.parent / 'c128-z80-rom-optimized')
parser.add_argument(
    '--group',
    default='all',
    choices=[
        'all',
        'boot',
        'apps',
        'map',
        'ram',
        'absent',
        'menus',
        'bbs',
        'irq',
        'geometry',
        'tools',
        'preload',
        'zbbs',
    ],
)
parser.add_argument('images', nargs='+', type=Path)
args = parser.parse_args()
roms = {
    'original': args.rom_project / 'assets/roms/kernal.318020-05.bin',
    'optimized': args.rom_project / 'build/public/C128-U35-318020-05-Z80-optimized-16K.bin',
}
out = build / 'release-tests' / args.group
out.mkdir(exist_ok=True, parents=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


images = [p.with_suffix('.' + ext) for p in args.images for ext in ('d64', 'd71', 'd81')]
assert len(set(images)) == 36
report = {
    'emulator': subprocess.check_output([os.getenv('VICE_X128', 'x128'), '-version'], text=True).strip(),
    'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
    'roms': {key: digest(p) for key, p in roms.items()},
    'images': {p.name: digest(p) for p in images},
    'cases': [],
}
extra = []
if args.group in ('all', 'ram', 'geometry'):
    extra += [build / 'standard-geo.d71']
if args.group in ('all', 'bbs', 'irq'):
    extra += [build / 'standard-df00.d71', build / 'standard-df00.d81']
if args.group in ('all', 'zbbs'):
    extra += [build / 'expanded-df00-zccp.d81']
report['custom'] = {p.name: digest(p) for p in extra}
assert len(set(report['roms'].values())) == 2, 'The two ROMs must differ'
cases = []


def add(group, name, script, *params):
    if args.group in ('all', group):
        for rom in roms:
            cases.append(
                (group, name, rom, [sys.executable, '-B', 'tests/' + script + '.py', *map(str, params)])
            )


for p in images:
    for unit in range(8, 12):
        add('boot', f'{p.name}-{unit}', 'bootmedia', p.with_suffix('.d71'), unit, p.suffix[1:])

for mode, profile in [('reu', 'standard'), ('geo', 'standard-geo'), ('n', 'expanded')]:
    add('ram', mode, 'ramfiles', build / (profile + '.d71'), mode)

for profile in ('standard', 'standard-zccp', 'expanded', 'expanded-zccp'):
    add('apps', profile, 'desktop', build / (profile + '.d81'), 'apps')

for unit in range(8, 12):
    add('map', str(unit), 'drivemap', build / 'standard.d71', unit)

add('absent', 'expanded-128k', 'bank23_absent', build / 'expanded.d81')
for profile in ('standard', 'standard-zccp'):
    for menu in MENUS:
        add('menus', profile + '-' + menu, 'desktop', build / (profile + '.d81'), menu)

for addr in ('de00', 'd700', 'df00'):
    add('bbs', addr, 'desktop', build / f'standard-{addr}.d81', 'bbs')
    add('zbbs', addr, 'desktop', build / f'expanded-{addr}-zccp.d81', 'bbs')
    add('irq', addr, 'qterm_irq', build / f'standard-{addr}.d71')

for profile in ('standard', 'standard-zccp'):
    add('tools', profile, 'toolkit', build / (profile + '.d71'))
for suffix in ('', '-zccp'):
    add('preload', 'n128' + suffix, 'ramcache', build / f'expanded-d700{suffix}.d71', 'n128')
add('tools', 'diff', 'diff', build / 'standard-zccp.d71')
for kib in (128, 256, 512, 1024, 2048, 4096, 8192, 16384):
    add('geometry', f'reu-{kib}', 'reu', kib)
for kib in (512, 1024, 2048, 4096):
    add('geometry', f'geo-{kib}', 'georam', build / 'standard-geo.d71', kib)
add('geometry', 'reu-boundary', 'reu_boundary', build / 'standard.d71')
add('geometry', 'n-full', 'bank23_full', build / 'expanded.d71')


def execute(case):
    group, name, rom, cmd = case
    log = out / f'{group}-{name}-{rom}.log'
    start = time.monotonic()
    env = dict(os.environ, X128=str(root / 'tools/vice_with_rom.py'), TEST_ROM=str(roms[rom].resolve()))
    with tempfile.TemporaryDirectory() as work, log.open('w') as stream:
        env.update(PROFILE_SUFFIX='', RELEASE_TMP=work)
        rc = subprocess.run(cmd, check=False, env=env, stdout=stream, stderr=subprocess.STDOUT).returncode
    result = {
        'group': group,
        'name': name,
        'rom': rom,
        'command': cmd,
        'exit_code': rc,
        'seconds': round(time.monotonic() - start, 2),
        'log': log.name,
        'log_sha256': digest(log),
    }
    print('FAIL' if rc else 'PASS', log.name, result['seconds'], flush=True)
    return result


def save():
    report['expected'] = len(cases)
    report['complete'] = len(report['cases']) == len(cases)
    (out / 'results.json').write_text(json.dumps(report, indent=2) + '\n')
    lines = [
        '# C128 release checks',
        '',
        report['emulator'],
        '',
        f'Commit `{report["revision"]}`',
        '',
        f'Completed {len(report["cases"])} of {len(cases)} cases.',
        '',
        'The absent-bank probe documents an unsupported configuration. It stops before the first N: read on a 128 KiB machine.',
        '',
        '| Group | Original ROM passed | Optimized ROM passed | Failures |',
        '|---|---:|---:|---:|',
    ]
    for group in sorted({c[0] for c in cases}):
        rows = [r for r in report['cases'] if r['group'] == group]
        passed = [sum(not r['exit_code'] and r['rom'] == rom for r in rows) for rom in roms]
        lines.append(f'| {group} | {passed[0]} | {passed[1]} | {len(rows) - sum(passed)} |')
    lines += [
        '',
        '## Cases',
        '',
        'Times are host seconds, including emulator startup.',
        '',
        '| Case | ROM | Result | Seconds |',
        '|---|---|---|---:|',
    ]
    for r in report['cases']:
        status = 'FAIL' if r['exit_code'] else 'PASS'
        lines.append(
            f'| [{r["group"]} / {r["name"]}]({r["log"]}) | {r["rom"]} | {status} | {r["seconds"]} |'
        )
    lines += ['', '## SHA-256', '', '```']
    for key in ('roms', 'images', 'custom'):
        lines.extend(f'{value}  {name}' for name, value in report[key].items())
    (out / 'results.md').write_text('\n'.join(lines + ['```', '']))


save()
with ThreadPoolExecutor(max_workers=args.jobs) as pool:
    for result in pool.map(execute, cases):
        report['cases'].append(result)
        save()
failed = [r for r in report['cases'] if r['exit_code']]
print(len(cases), 'checks,', len(failed), 'failed')
sys.exit(bool(failed))

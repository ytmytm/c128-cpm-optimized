"""Acceptance matrix for selectable BIOS paths, paired with both U35 ROMs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from optimizations import PATCHES

BASE = ['BANK23=n','GEORAM=n','ACIA=n','ACIA_ADDR=de00','TPA60=n','ZCCP=n','REU_MOVE=n']

out = root/'build/optimization-validation'
out.mkdir(exist_ok=True)
roms = {
    'original': root.parent/'c128-z80-rom-optimized/assets/roms/kernal.318020-05.bin',
    'optimized': root.parent/'c128-z80-rom-optimized/build/public/C128-U35-318020-05-Z80-optimized-16K.bin',
}
assert all(p.is_file() for p in roms.values()), 'Build the companion public ROM first'
report = {'revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
          'rom_sha256':{k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in roms.items()},
          'steps':[]}

def run(label, targets, options=(), disabled=()):
    for rom,path in roms.items():
        name=label+'-'+rom
        args=['make', *targets, *BASE, *options, 'TEST_ROM='+str(path),
              *[flag+'='+('n' if flag in disabled else 'y') for flag in PATCHES]]
        print(name,flush=True)
        log=out/(name+'.log')
        with log.open('w') as stream:
            result=subprocess.run(args,cwd=root,stdout=stream,stderr=subprocess.STDOUT)
        report['steps'].append({'name':name,'command':args,'exit_code':result.returncode,
                               'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest()})
        (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
        if result.returncode:
            raise SystemExit(f'{name} failed: {log}')

# No prototype edits the repository: production flags stage private sources.
run('default', ['test'])
run('keyfig-standard', ['test-keyfig'])
run('keyfig-expanded', ['test-keyfig'], ['BANK23=y'])
run('const-standard', ['benchmark-bios-paths'], ['PATH_MODE=const'])
run('const-expanded', ['benchmark-bios-paths'], ['PATH_MODE=const','BANK23=y'])
for addr in ('de00','df00','d700'):
    options=['ACIA=y','ACIA_ADDR='+addr]
    run('serial-'+addr, ['test'], options)
    for bank in ('n','y'):
        run('serial-irq-'+addr+'-'+bank,['test-qterm-irq'],[*options,'BANK23='+bank])
for bank in ('n','y'):
    options=['BANK23='+bank,'ACIA=y','ACIA_ADDR=d700']
    run('multio-'+bank,['test-multio'], options)
    run('interrupts-'+bank,['test-interrupts'], options)
    run('geo-multio-'+bank,['test-multio'],[*options,'GEORAM=y'])
    run('geo-interrupts-'+bank,['test-interrupts'],[*options,'GEORAM=y'])
run('georam',['test-georam'],['ACIA=y','ACIA_ADDR=d700','GEORAM=y'])
run('geo-serial',['test'],['ACIA=y','ACIA_ADDR=d700','GEORAM=y'])
run('reu',['test-reu'],['ACIA=y','ACIA_ADDR=d700'])
run('reu-move',['test','test-reu','test-multio','test-interrupts'],['REU_MOVE=y'])
run('n-full',['test-bank23-full'],['ACIA=y','ACIA_ADDR=d700'])
for geo in ('n','y'):
    options=['ACIA=y','ACIA_ADDR=d700','TPA60=y','GEORAM='+geo]
    run('60k-'+geo,['test'],options)
    run('60k-zccp-'+geo,['test'],[*options,'ZCCP=y'])
    for bank in ('n','y'):
        run('60k-multio-'+geo+'-'+bank,['test-multio'],[*options,'BANK23='+bank])
run('formats',['test-formats'],['D81=build/standard.d81'])
run('boot-units',['test-boot'],['ACIA=y','ACIA_ADDR=d700'])
run('family',['test-family'])
for zccp in ('n','y'):
    for bank in ('n','y'):
        opts=['ZCCP='+zccp,'BANK23='+bank,'ACIA=y','ACIA_ADDR=d700']
        run('toolkit-'+zccp+'-'+bank,['test-toolkit'],opts)
        if zccp=='y':run('diff-'+bank,['test-diff'],opts)
    for mode in ('reu512','reu1m','geo512','geo1m','n128'):
        opts=['ZCCP='+zccp,'ACIA=y','ACIA_ADDR=d700','RAMCACHE='+mode,
              'BANK23='+('y' if mode=='n128' else 'n'),
              'GEORAM='+('y' if mode.startswith('geo') else 'n')]
        run('cache-'+zccp+'-'+mode,['test-ramcache'],opts)
# Each individual off switch must produce a usable alternative, not just build.
for flag,targets,options in (
    ('OPT_CONST',['benchmark-bios-paths'],['PATH_MODE=const']),
    ('OPT_AUXIST',['benchmark-bios-paths'],['PATH_MODE=acia','ACIA=y','ACIA_ADDR=d700']),
    ('OPT_GEORAM',['benchmark-bios-paths'],['PATH_MODE=multiapp','GEORAM=y']),
    ('OPT_BANK23',['test-bank23-full'],['BANK23=y']),
    ('OPT_MOVE_LDI',['test-multio'],[]),
    ('OPT_ADM31',['test'],[]),
    ('OPT_PRINTER',['test'],[]),
):
    run('disabled-'+flag,targets,options,[flag])
run('all-disabled',['test'],disabled=PATCHES)
# Restore the complete default release family after testing alternate settings.
subprocess.run(['make','-j2','family',*BASE,*[flag+'=y' for flag in PATCHES]],cwd=root,check=True,
               stdout=subprocess.DEVNULL)
subprocess.run(['make','-j2',*BASE,'GEORAM=y',*[flag+'=y' for flag in PATCHES]],
               cwd=root,check=True,stdout=subprocess.DEVNULL)
print('All optimization acceptance steps passed with both ROMs.',flush=True)

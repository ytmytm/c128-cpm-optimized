"""Measure selected runtime paths with all recommended flags on or off."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from optimizations import PATCHES

BASE = ['BANK23=n','GEORAM=n','ACIA=n','ACIA_ADDR=de00','TPA60=n','ZCCP=n','REU_MOVE=n']

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('state',choices=('on','off'))
args=parser.parse_args()
flags=[name+'='+('y' if args.state=='on' else 'n') for name in PATCHES]
out=root/'build/optimization-validation'/('performance-'+args.state)
out.mkdir(parents=True,exist_ok=True)
roms={'original':root.parent/'c128-z80-rom-optimized/assets/roms/kernal.318020-05.bin',
      'optimized':root.parent/'c128-z80-rom-optimized/build/public/C128-U35-318020-05-Z80-optimized-16K.bin'}
report={'state':args.state,'flags':dict(s.split('=') for s in flags),
        'rom_sha256':{k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in roms.items()},'runs':[]}

def run(label,target,options=()):
    for rom,path in roms.items():
        name=label+'-'+rom
        print(name,flush=True)
        cmd=['make',target,*BASE,*options,*flags,'TEST_ROM='+str(path)]
        log=out/(name+'.log')
        with log.open('w') as stream:
            subprocess.run(cmd,cwd=root,stdout=stream,stderr=subprocess.STDOUT,check=True)
        lines=[s for s in log.read_text().splitlines() if 'cycles' in s and not s.startswith(('make','python'))]
        report['runs'].append({'name':name,'command':cmd,'measurements':lines,
                              'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest()})
        (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')

for repeat in (1,2):
    run('files-'+str(repeat),'benchmark')
run('const','benchmark-bios-paths',['PATH_MODE=const'])
run('auxist','benchmark-bios-paths',['PATH_MODE=acia','ACIA=y','ACIA_ADDR=d700'])
for mode in ('0','1','app','multiapp'):
    run('geo-'+mode,'benchmark-bios-paths',['PATH_MODE='+mode,'GEORAM=y'])
for mode in ('n0','n1','napp','nmultiapp'):
    run(mode,'benchmark-bios-paths',['PATH_MODE='+mode,'BANK23=y'])
for bank in ('n','y'):
    run('move-'+bank,'test-multio',['BANK23='+bank])
# Preserve independent image files: switching flags reuses normal filenames.
subprocess.run(['make','-j2',*BASE,*flags],cwd=root,stdout=subprocess.DEVNULL,check=True)
images=root/'build/optimization-validation'/('images-'+args.state)
images.mkdir(exist_ok=True)
for profile in ('standard','expanded'):
    for ext in ('d64','d71','d81'):
        shutil.copyfile(root/'build'/(profile+'.'+ext),images/(profile+'.'+ext))
    shutil.copyfile(root/'build'/profile/'optimizations.json',images/(profile+'-flags.json'))
print(out/'results.json',flush=True)

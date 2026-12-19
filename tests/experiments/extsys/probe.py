"""Run the historical EXTSYS disk routines against a scripted ACIA in RunCPM."""
from pathlib import Path
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[3]
archive = root/'attic/c128cpm/cpm'
source = (archive/'cxext.asm').read_text('ascii').split('\x1a')[0]
equ = (archive/'cxequ.lib').read_bytes()
payload = bytes((i*37+11) % 256 for i in range(128))
sector = payload + bytes([sum(payload) % 256])
# Response to W, followed by the response to R. Both commands use track 2, sector 7.
incoming = b'\0' + sector
expected = b'W\x02\x07' + sector + b'R\x02\x07'


def run(cmd):
    result = subprocess.run([root/'build/RunCPM'], cwd=work, input=(cmd+'\nexit\n').encode(),
                            capture_output=True, timeout=10, check=True)
    return result.stdout.decode('ascii', 'replace')


def stage(name, text):
    (drive/name).write_bytes(text.replace('\n', '\r\n').encode('ascii') + b'\x1a')


with tempfile.TemporaryDirectory() as work:
    drive = Path(work)/'A/0'
    drive.mkdir(parents=True)
    for name in ('cpm3.lib', 'z80.lib', 'mac.com', 'rmac.com'):
        (drive/name.upper()).write_bytes((archive/name).read_bytes())
    enabled = re.sub(rb'EXTSYS\s+equ\s+false', b'EXTSYS equ true', equ)
    syntax = source.replace(': point to data register (TxD)', '; point to data register (TxD)')
    # Only the two polling routines must preserve the live DMA pointer.
    load = '\tlhld\tusart$adr\n\tmov\tb,h\n\tmov\tc,l'
    fixed = syntax
    for label in ('in$stat:', 'out$stat:'):
        assert label+'\n'+load in fixed
        fixed = fixed.replace(label+'\n'+load, label+'\n\tlbcd\tusart$adr', 1)
    for variant, config, module in [('disabled', equ, source), ('enabled', enabled, source),
                                    ('syntax', enabled, syntax), ('fixed', enabled, fixed)]:
        (drive/'CXEQU.LIB').write_bytes(config)
        stage('CXEXT.ASM', module)
        log = run('rmac cxext $pz-s')
        errors = re.findall(r'(?m)^[A-Z?][0-9A-F]{4} .*', log)
        assert 'END OF ASSEMBLY' in log and len(errors) == (variant == 'enabled'), log
        if errors:
            assert 'point to data register' in errors[0]
            print(variant, errors[0].strip())
        if variant in ('disabled', 'enabled'):
            continue

        # Keep the banked data loops and both status checks. Stand in for
        # the MMU with ordinary RAM and replace only IN/OUT with scripted I/O.
        disk = module[module.index('resync:'):module.index('?int65:')]
        start = module.index('\nget:')
        serial = module[start:module.index('\n    else', start)]
        serial = serial.replace('\tinp\ta\n\tmov\tc,a', '\tcall\treceive\n\tmov\tc,a')
        serial = serial.replace('\tinp\ta', '\tmvi\ta,18h').replace('\toutp\ta', '\tcall\ttransmit')
        body = re.sub(r'(?im)^\s*[cd]seg\s*$', '', disk+serial)
        template = Path(__file__).with_name('PROBE.ASM').read_text()
        stage('PROBE.ASM', template.replace('; INSERT EXTSYS', body))
        (drive/'PROBE.HEX').unlink(missing_ok=True)
        log = run('mac probe $pz-s')
        assert 'END OF ASSEMBLY' in log and not re.search(r'(?m)^[A-Z?][0-9A-F]{4} ', log), log
        obj = drive/'PROBE.HEX'
        obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
        com = drive/'PROBE.COM'
        subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, com], check=True)
        with com.open('ab') as out:
            out.write(payload+incoming+expected)
        result = run('probe')
        for op in ('WRITE', 'READ'):
            status = 'match' if variant == 'fixed' else 'mismatch'
            assert op+' '+status in result, result
            print(variant, op, status)

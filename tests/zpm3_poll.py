"""Test-only ZPM3 media checks on A: or B: via the existing IEC channel."""

import re
import shutil
import subprocess

from bootmedia import fun65_address, root
from zpm3_profile import linked_bdos


def assemble(work, name, symbols=''):
    def run(*cmd, **kwargs):
        subprocess.run(cmd, check=True, cwd=work, timeout=30, **kwargs)

    guest = work / 'A/0'
    guest.mkdir(exist_ok=True, parents=True)
    for tool in ('mac.com', 'EXIT.COM'):
        shutil.copyfile(root / 'tools/cpm' / tool, guest / tool.upper())
    (guest / (name + '.ASM')).write_bytes(
        (root / 'tests' / (name + '.ASM')).read_bytes().replace(b'\n', b'\r\n') + b'\x1a'
    )
    if symbols:
        (guest / 'SYMBOLS.LIB').write_bytes(symbols.replace('\n', '\r\n').encode() + b'\x1a')
    run(root / 'build/RunCPM', input=f'mac {name.lower()} $pz-s\nexit\n'.encode(), capture_output=True)
    assert not re.search(rb'(?m)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])', (guest / (name + '.PRN')).read_bytes())
    obj = guest / (name + '.HEX')
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    run('objcopy', '-I', 'ihex', '-O', 'binary', obj, name + '.COM')


def poll_commands(work, system, profile, drive, target=1, search=False):
    # Both snippets occupy spare 40-column screen RAM in this 80-column fixture.
    bank, code = linked_bdos(system)
    assert code[0x1E9C:0x1E9F] == b'\xcc' + (bank + 0x11BF).to_bytes(2, 'little')
    assert system.startswith((root / 'build' / profile / 'CPM+.SYS').read_bytes())
    fun65 = fun65_address(profile)
    flag = 0x25 if drive == '1581' else 0x1C
    symbols = (
        f'target equ {target}\nsearch equ {int(search)}\n'
        f'fun65 equ 0{fun65:04x}h\ndrive equ 0{bank + 0x2824:04x}h\ninvalidate equ 0{bank + 0x11BF:04x}h\n'
    )
    assemble(work, 'SWAPPOLL', symbols)
    listing = (root / 'build' / profile / 'listings/FAST8502.SYM').read_bytes()
    kernal = int(re.search(rb'([0-9A-F]{4}) ENKERNAL', listing)[1], 16)
    subprocess.run(
        [
            'acme',
            '-f',
            'plain',
            '-o',
            'mr.bin',
            f'-Den_kernal={kernal}',
            f'-Dflag={flag}',
            f'-Dchannel={15+target}',  # FAST8502 set$drv$num, boot unit 8
            root / 'tests/swap-poll.asm',
        ],
        cwd=work,
        check=True,
    )
    return [
        'bank ram00',
        'bload "mr.bin" 0 2000',
        'bload "SWAPPOLL.COM" 0 2100',
        f'> {bank + 0x1E9D:04x} 00 21',
        '> 21ff aa',
        'bank cpu',
    ]

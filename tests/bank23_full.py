"""Fill N: using PIP, read it back, and inspect both physical RAM banks."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from bootmedia import boot, root

image = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    try:
        data = work / 'readback.d71'
        tool = root / 'build/ctools/ctools'
        subprocess.run([root / 'build/ctools/cformat', '-2', data], check=True,
                       capture_output=True)
        extra = ['+reu', '-drive9type', '1571', '-drive9truedrive', '-9', data,
                 '-limitcycles', '800000000']
        for address in ('de00', 'df00', 'd700'):
            if address in image.stem.split('-'):
                extra += ['-acia1', '-acia1base', '0x' + address, '-acia1mode', '1',
                          '-myaciadev', '0', '-rsdev1', '|cat']
        monitor = ('trace store ff00 ff04\nbreak 1234\ng\nr\nbank vdc\n'
                   'bsave "screen" 0 0000 07cf\nbank ram02\n'
                   'bsave "bank2" 0 0000 ffff\nbank ram03\n'
                   'bsave "bank3" 0 0000 ffff\nquit\n')
        boot(work, image, 8, 'd71',
             ['pip n:=a:*.*[r]', 'pip b:=n:*.*[r]'], extra, monitor)
        assert b'DISK WRITE NO DATA BLOCK' in (work / 'screen').read_bytes(), \
            'Expected a full N: rather than a reset or a premature PIP failure'
        # PHA stores each sector in descending physical addresses; PLA reverses it.
        physical = (work / 'bank2').read_bytes() + (work / 'bank3').read_bytes()
        assert len(physical) == 128 * 1024
        if physical[:12] in (b' BANKS23 Z80', b' BANKS23 FWD'):
            print('N: physical sectors use forward byte order')
            volume = physical
        else:
            volume = b''.join(physical[i:i+256][::-1] for i in range(0, len(physical), 256))
            assert volume[:12] == b' BANKS23 RAM', 'Unrecognized N: layout'
        files = {}
        allocated = set()
        for offset in range(0, 2048, 32):
            entry = volume[offset:offset+32]
            if entry[0] != 0:
                continue
            name = bytes(c & 127 for c in entry[1:12])
            name = name[:8].decode().rstrip() + '.' + name[8:].decode().rstrip()
            extent = (entry[12] & 31) + 32 * (entry[14] & 63)
            blocks = [b for b in entry[16:32] if b]
            assert all(2 <= b <= 127 for b in blocks), (name, blocks)
            allocated.update(blocks)
            payload = b''.join(volume[b*1024:(b+1)*1024] for b in blocks)
            files.setdefault(name, {})[extent] = payload[:entry[15]*128]
        assert set(range(2, 127)) <= allocated, 'Completed files did not fill the expected blocks'
        # The last block was written by CONF.COM before PIP ran out of space.
        # It can be released again when PIP abandons its temporary output file.
        subprocess.run([tool, image, 'g', 'conf.com'], cwd=work, check=True, capture_output=True)
        assert volume[127*1024:] == (work / 'conf.com').read_bytes()[:1024], \
            'Final physical block (bank 3 FC-FF) does not match CONF.COM'
        checked = 0
        for name, extents in files.items():
            if name.endswith('.$$$'):
                continue  # PIP's unfinished file after running out of data blocks
            subprocess.run([tool, image, 'g', name], cwd=work, check=True, capture_output=True)
            expected = (work / name.lower()).read_bytes()
            actual = b''.join(extents[i] for i in sorted(extents))
            assert actual == expected, f'Physical N: bytes differ for {name}'
            (work / name.lower()).unlink()
            subprocess.run([tool, data, 'g', name], cwd=work, check=True, capture_output=True)
            assert (work / name.lower()).read_bytes() == expected, f'PIP readback differs for {name}'
            checked += 1
        assert checked >= 7, f'Only {checked} complete files survived'
        trace = (work / 'monitor').read_text()
        sites = sorted(set(re.findall(r'^\.C:([0-9a-f]{4}) +[^\n]*\$FF0[0-4]', trace, re.M)))
        print(f'{image.stem}: N: filled through bank 3 page FF; {checked} files verified '
              'in physical RAM and through PIP; disk-full returned to CCP without reset.')
        print('Observed MMU store PCs:', ', '.join(sites))
    except Exception:
        failed = Path(tempfile.mkdtemp(prefix='c128-bank23-full-'))
        shutil.copytree(work, failed, dirs_exist_ok=True)
        print('Failed test artifacts:', failed, flush=True)
        raise

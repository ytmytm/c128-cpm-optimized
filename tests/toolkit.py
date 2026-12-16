"""Exercise the curated D81 utilities on disposable media with synthetic files."""
import binascii
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

from bootmedia import boot, root
from media_contents import contents
from d81 import pack

image = Path(sys.argv[1]).resolve()
work = Path(os.getenv('RELEASE_TMP', root / 'build'))/('toolkit-'+image.stem)
work.mkdir(exist_ok=True)
staged = work/image.name
shutil.copyfile(image, staged)
ctools = root/'build/ctools/ctools'
# The plain D71 can have just one free block. Make space on the staging copy.
subprocess.run([ctools, staged, 'e', 'help.hlp'], check=True)
source = b'ZULU\r\nALPHA\r\nBETA\r\n'
(work/'INPUT.TXT').write_bytes(source+b'\x1a')
payload = bytes(range(256))*2
(work/'PAYLOAD.BIN').write_bytes(payload)
encoded = b'begin 644 UURES.BIN\r\n' + b''.join(
    binascii.b2a_uu(payload[p:p+45]).rstrip(b'\n')+b'\r\n' for p in range(0,len(payload),45)) + b' \r\nend\r\n\x1a'
(work/'SAMPLE.UU').write_bytes(encoded)
with zipfile.ZipFile(work/'SAMPLE.ZIP', 'w', compression=zipfile.ZIP_STORED) as archive:
    archive.writestr('ZIPOUT.TXT', b'ZIP CONTENT VERIFIED\r\n')
subprocess.run([ctools, staged, 'p', *[work/n for n in ('INPUT.TXT','PAYLOAD.BIN','SAMPLE.UU','SAMPLE.ZIP')]], check=True, capture_output=True)
commands = ['grep ALPHA input.txt >match.txt', 'sort <input.txt >sorted.txt',
            'crck input.txt f', 'unzip sample.zip a:', 'uudecode sample.uu',
            'uuencode payload.bin', 'pmarc sample input.txt', 'pmext sample input.txt=restore.txt', 'wc input.txt']
# Some of these tools legitimately execute in the old unconditional DONE range.
monitor = ('break 1234 if HL == $1234\ng\nr\nbank vdc\n'
           'bsave "screen" 0 0000 07cf\nquit\n')
staged.with_suffix('.d81').write_bytes(pack(staged.read_bytes(), (root/'assets/1581-system-track.bin').read_bytes()))
boot(work, staged, 8, 'd81', commands, monitor=monitor)
files, _, _ = contents(work/'boot.d81')
def get(name):
    stem, ext = name.split('.')
    return files[(0,(stem.ljust(8)+ext.ljust(3)).encode())]
matches = get('MATCH.TXT').split(b'\x1a')[0].splitlines()
assert b'ALPHA' in matches and not any(b'ZULU' in line or b'BETA' in line for line in matches)
assert get('SORTED.TXT').split(b'\x1a')[0].split() == [b'ALPHA',b'BETA',b'ZULU']
assert get('ZIPOUT.TXT').startswith(b'ZIP CONTENT VERIFIED\r\n')
assert get('UURES.BIN') == payload
screen = bytes(c & 127 for c in (work/'screen').read_bytes())
assert re.search(rb'INPUT\.TXT:\s+19\s+3\s+3', screen)
assert b'INPUT' in get('CRCKLIST.CRC')
assert get('RESTORE.TXT').split(b'\x1a')[0] == source
encoded_lines = get('PAYLOAD.UUE').split(b'\x1a')[0].splitlines()
assert encoded_lines[0].startswith(b'begin ')
decoded = b''.join(binascii.a2b_uu(line) for line in encoded_lines[1:] if line and line != b'end')
assert decoded == payload
print(image.stem, 'D81 toolkit: text filtering/sorting, checksum, stored ZIP, PMA and uu round trips verified; see', work)

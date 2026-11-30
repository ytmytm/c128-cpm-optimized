"""Rebuild the archived Commodore Z80 ROM modules with the original MAC."""
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
archive = root / 'archive/cxrom'
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    drive = work / 'A/0'
    drive.mkdir(parents=True)
    for library in archive.glob('*.LIB'):
        shutil.copyfile(library, drive / library.name)
    # PIP concatenates CP/M text through the first EOF in each input.
    modules = ('CXROM1', 'CXROMINT', 'CXROM80', 'CXROM02', 'CXROMK')
    source = b''.join((archive / (name + '.ASM')).read_bytes().split(b'\x1a')[0]
                      for name in modules)
    (drive / 'CXROM.ASM').write_bytes(source + b'\x1a')
    shutil.copyfile(root / 'tools/cpm/mac.com', drive / 'MAC.COM')
    subprocess.run([root / 'build/RunCPM'], cwd=work, input=b'mac cxrom $pz-s\nexit\n',
                   stdout=subprocess.DEVNULL, timeout=30, check=True)
    obj = drive / 'CXROM.HEX'
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, work / 'window'], check=True)
    window = bytearray((work / 'window').read_bytes())
    if window[0xf04:0xf0a] != bytes(6):
        raise ValueError('Unexpected contents in the gap before the color table')
    window[0xf04:0xf0a] = bytes.fromhex('9e ff bd 58 6f ce')
    if hashlib.sha256(window).hexdigest() != '39c7656b326e4ad724ff4b50c995cb3b2b8ff9ed3bb2b4d277eb0ecd3cac062f':
        raise ValueError('Reassembled window differs from the 318020-05 reference')
print('CXROM matches the 4 KiB window with the six physical ROM gap bytes restored.')

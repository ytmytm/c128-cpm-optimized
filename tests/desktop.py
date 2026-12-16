"""Drive shipped D81 programs through the BIOS keyboard and inspect saved files."""

import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from bootmedia import root
from demo_gif import Monitor
from media_contents import contents

MENUS = {
    'TINST': 'installation menu',
    'TLIST': 'file to list',
    'TRANS128': 'MS-DOS',
    'RDCBM': 'Select Drives',
    'SUPERZAP': 'Directory list - A:',
    'UNARC': 'Archive File Extractor',
    'UNARJ': 'CPM-UNARJ',
    'UNZOO': 'Zoo archive',
}


def run(image, mode, work):
    disk = work / 'boot.d81'
    shutil.copyfile(image, disk)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    cmd = [
        os.getenv('X128', 'x128'),
        '-default',
        '-console',
        '-warp',
        '+sound',
        '-80col',
        '-drive8type',
        '1581',
        '-drive8truedrive',
        '-8',
        disk,
        '-binarymonitor',
        '-binarymonitoraddress',
        f'ip4://127.0.0.1:{port}',
    ]
    if os.getenv('VICE_DATA'):
        cmd += ['-directory', os.environ['VICE_DATA']]
    if image.stem.startswith('expanded'):
        cmd.append('-c128fullbanks')
    if mode == 'bbs':
        address = next(s for s in image.stem.split('-') if s in ('de00', 'd700', 'df00'))
        pipe = '|' + shlex.join([sys.executable, '-u', str(root / 'tests/bbs.py')])
        cmd += [
            '-acia1',
            '-acia1mode',
            '1',
            '-acia1base',
            '0x' + address,
            '-myaciadev',
            '0',
            '-rsdev1',
            pipe,
        ]
    with (work / 'vice.log').open('w') as log:
        proc = subprocess.Popen(cmd, cwd=work, stdout=log, stderr=log)
        try:
            m = Monitor(proc, port)
            m.symbols = {
                name: int(value, 16)
                for value, name in re.findall(
                    r'\b([0-9A-F]{4}) ([?A-Z0-9]+)',
                    (root / 'build' / image.stem / 'listings/CXIO.SYM').read_text(),
                )
            }
            m.go()
            prompt = 'A0>' if 'zccp' in image.stem else 'A>'

            def ready():
                for _ in range(300):
                    screen = m.screen()
                    m.go()
                    if screen.rstrip().endswith(prompt):
                        time.sleep(0.65)
                        return
                    time.sleep(0.15)
                raise TimeoutError(screen)

            def step(keys, expect):
                print(repr(keys), expect, flush=True)
                m.type(keys)
                if expect == 'A>':
                    ready()
                else:
                    m.wait(expect, 60)

            m.wait('COM, SUB', 60)
            ready()
            if mode in MENUS:
                step(mode + '\r', MENUS[mode])
                return
            if mode == 'bbs':
                step('INITACIA\r', 'A>')
                step('QTERM\r', 'Escape character')
                step('\x0fB', 'Baud rate?')
                step('19200 8N1\r', 'Mode set to 8,N,1')
                assert m.memory(int(address, 16) + 3, 1, 'io') == b'\x1e', 'Expected 19200 8N1'
                m.go()
                step('ATDT5550128\r', 'Login:')
                step('GUEST\r', 'Welcome')
                step('\x0fR', 'Mode?')
                m.type('X\r')
                # Poll the wire instead of interrupting VICE mid-packet.
                deadline = time.monotonic() + 45
                while (work / 'trace').read_bytes().count(b'\x06') < 3:
                    if time.monotonic() > deadline:
                        raise TimeoutError(m.screen())
                    time.sleep(0.1)
                m.wait('TRANSFER OK', 15)
                step('\x0fQ', 'A>')
            else:
                step('TURBO\r', 'Include')
                step('NWTEST.PAS\rE', 'Line')
                step("program Test; begin writeln('PAS=',17*19) end.\x0bDR", 'PAS=323')
                step(' Q', 'Save (Y/N)')
                step('Y', 'A>')
                step('MBASIC\r', 'Ok')
                step('PRINT 37*23\r', '851')
                step('SYSTEM\r', 'A>')
                step('WS WSFILE.TXT\r', 'INSERT')
                step('WS EDIT OK\r\x0bX', 'A>')
                step('VDE VDEFILE.TXT\r', 'Pg 1')
                step('VDE EDIT OK\r\x0bX', 'A>')
            m.command(0xBB)
            proc.wait(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            if (work / 'trace').exists():
                print((work / 'trace').read_bytes()[-200:])
    files, _, _ = contents(disk)
    if mode == 'bbs':
        assert files[0, b'--XFER--000'] == bytes(range(256))
        return
    assert b'program Test;' in files[0, b'TEST    PAS']
    for name in ('WS', 'VDE'):
        data = files[0, (name + 'FILE').ljust(8).encode() + b'TXT']
        assert (name + ' EDIT OK').encode() in bytes(c & 127 for c in data), data[:128]


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(sys.argv[1]).resolve(), sys.argv[2], Path(tmp))

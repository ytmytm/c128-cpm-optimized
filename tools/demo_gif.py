"""Capture real C128 VDC frames and assemble a three-second-per-frame demo."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import time


def modem(log):
    """Local, offline Hayes stand-in; record the actual ACIA transmit stream."""
    line = bytearray()
    with open(log, 'wb', buffering=0) as trace:
        while data := os.read(0, 1):
            trace.write(data)
            os.write(1, data)
            if data == b'\r':
                reply = b'\nNO CARRIER\r\n' if line.upper().startswith(b'ATDT') else b'\nOK\r\n'
                for byte in reply:
                    os.write(1, bytes((byte,)))
                    time.sleep(.01)
                line.clear()
            else:
                line.extend(data)


class Monitor:
    def __init__(self, process, port):
        self.request = 0
        for _ in range(100):
            try:
                self.sock = socket.create_connection(('127.0.0.1', port), timeout=5)
                break
            except OSError:
                if process.poll() is not None:
                    raise RuntimeError('VICE exited; see vice.log')
                time.sleep(.1)
        else:
            raise TimeoutError('VICE binary monitor did not start')
        self.sock.settimeout(30)
        data = self.command(0x82)
        self.banks = {}
        pos = 2
        for _ in range(int.from_bytes(data[:2], 'little')):
            size = data[pos]
            bank, length = struct.unpack_from('<HB', data, pos+1)
            self.banks[data[pos+4:pos+4+length].decode()] = bank
            pos += size+1

    def read(self, length):
        data = bytearray()
        while len(data) < length:
            part = self.sock.recv(length-len(data))
            if not part:
                raise EOFError('VICE closed the monitor')
            data.extend(part)
        return bytes(data)

    def command(self, kind, body=b''):
        self.request += 1
        self.sock.sendall(struct.pack('<BBIIB', 2, 2, len(body), self.request, kind)+body)
        while True:
            header = self.read(12)
            length, _, error, request = struct.unpack('<IBBI', header[2:])
            response = self.read(length)
            if request == self.request:
                if error:
                    raise RuntimeError(f'Monitor command {kind:02x}: error {error:02x}')
                return response

    def memory(self, address, length, bank='ram00'):
        return self.command(1, struct.pack('<BHHBH', 0, address, address+length-1, 0, self.banks[bank]))[2:]

    def write(self, address, data):
        self.command(2, struct.pack('<BHHBH', 0, address, address+len(data)-1, 0, self.banks['ram00'])+data)

    def go(self):
        self.command(0xaa)

    def screen(self):
        raw = self.memory(0, 2000, 'vdc')
        return '\n'.join(bytes(c & 127 for c in raw[i:i+80]).decode('ascii', errors='replace')
                         for i in range(0, 2000, 80))

    def wait(self, needle, timeout=90):
        deadline = time.monotonic()+timeout
        while time.monotonic() < deadline:
            screen = self.screen()
            if needle in screen:
                self.go()
                time.sleep(.15)
                return
            self.go()
            time.sleep(.15)
        raise TimeoutError(f'Waiting for {needle!r}:\n{screen}')

    def type(self, text):
        # Feed the actual BIOS matrix queue, preserving keyboard translation and
        # all application code. Each record is matrix position + modifier byte.
        for char in text:
            table = int.from_bytes(self.memory(self.symbols['KEYTBL'], 2), 'little')
            keys = self.memory(table, 88*4)
            matches = [(p, m) for m in (0, 1, 2, 3) for p in range(88)
                       if keys[p*4+m] == ord(char)]
            if not matches:
                raise ValueError(f'No installed keyboard mapping for {char!r}')
            position, modifier = matches[0]
            pointer = int.from_bytes(self.memory(self.symbols['KEYPUTPTR'], 2), 'little')
            assert self.memory(pointer, 1) == b'\xff', 'Keyboard queue full'
            self.write(pointer, bytes((position, modifier)))
            start = self.symbols['KEYBUFFER']
            next_pointer = start+(pointer-start+2) % self.symbols['KEYBUFSIZE']
            self.write(self.symbols['KEYPUTPTR'], next_pointer.to_bytes(2, 'little'))
            deadline = time.monotonic()+30
            while True:
                self.go()
                time.sleep(.01)
                if self.memory(pointer, 1) == b'\xff':
                    break
                if time.monotonic() > deadline:
                    raise TimeoutError(f'Keyboard did not consume {char!r}:\n{self.screen()}')
        self.go()

    def capture(self, path):
        from PIL import Image
        # Binary monitor Display Get explicitly selects VDC (VC=0), not VIC-II.
        data = self.command(0x84, b'\0\0')
        fields, = struct.unpack_from('<I', data)
        width, height, x, y, inner_w, inner_h, depth = struct.unpack_from('<6HB', data, 4)
        assert depth == 8
        length, = struct.unpack_from('<I', data, 4+fields)
        # VICE 3.8 omits the four-byte length field from its reply size.
        # Only the last four border pixels are missing.
        pixels = data[8+fields:8+fields+length]
        assert length == width*height and length-len(pixels) in (0, 4)
        frame = Image.frombytes('P', (width, height), pixels.ljust(length, pixels[-1:]))
        palette = self.command(0x91, b'\0')
        colors = []
        pos = 2
        for _ in range(int.from_bytes(palette[:2], 'little')):
            size = palette[pos]
            colors.extend(palette[pos+1:pos+4])
            pos += size+1
        frame.putpalette(colors+[0]*(768-len(colors)))
        frame = frame.crop((x, y, x+inner_w, y+inner_h))
        # Correct 640x200 text pixel aspect without smoothing the glyphs.
        frame = frame.resize((inner_w, inner_h*2), Image.Resampling.NEAREST)
        frame.save(path)
        return frame


def main():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root/'tools'))
    from d81 import pack
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, nargs='?', default=root/'build/standard-d700.d81')
    parser.add_argument('--output', type=Path, default=root/'build/demo-gif')
    parser.add_argument('--gif', type=Path, default=root/'docs/images/c128-cpm-demo.gif')
    parser.add_argument('--rom', type=Path, default=Path(os.environ['TEST_ROM']) if os.getenv('TEST_ROM') else None)
    args = parser.parse_args()
    work = args.output.resolve()
    work.mkdir(parents=True, exist_ok=True)
    image = args.image.resolve()
    assert '-d700' in image.stem and '-geo' not in image.stem, 'Use an REU/ACIA D700 image'
    stage = work/'source.d71'
    shutil.copyfile(image.with_suffix('.d71'), stage)
    pascal = """program Demo;
var i: integer;
begin
  writeln('Hello from Turbo Pascal 3.00A!');
  writeln;
  for i := 1 to 5 do
    writeln(i, ' squared = ', i*i);
  writeln;
  writeln('C128 CP/M: REU on M:, ACIA at $D700.');
end.
"""
    document = """CP/M PLUS FOR THE COMMODORE 128

A small machine with a lot to say.

FastCPM console improvements, ZPM3 and a tuned BIOS.
Boot from D64, D71 or D81. Keep your tools on REU drive M:.
Add internal banks 2/3 for a second RAM disk on N:.

Turbo Pascal, WordStar, BASIC-80 and VDE are ready to use.
SwiftLink brings the serial world to the C128.
"""
    for name, text in [('DEMO.PAS', pascal), ('DEMO.TXT', document)]:
        (work/name).write_bytes(text.replace('\n', '\r\n').encode()+b'\x1a')
    subprocess.run([root/'build/ctools/ctools', stage, 'p', work/'DEMO.PAS', work/'DEMO.TXT'], check=True, capture_output=True)
    (work/'boot.d81').write_bytes(pack(stage.read_bytes(), (root/'assets/1581-system-track.bin').read_bytes()))
    symbols = dict((name, int(value, 16)) for value, name in re.findall(
        r'\b([0-9A-F]{4}) ([?A-Z0-9]+)', (root/'build'/image.stem/'listings/CXIO.SYM').read_text()))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    modem_command = '|'+shlex.join([sys.executable, '-u', str(Path(__file__).resolve()), '--modem', str(work/'serial.bin')])
    cmd = [os.getenv('X128', 'x128'), '-default', '-console', '-refreshonbreak', '-warp', '+sound', '-80col', '-pal', '-VDC16KB',
           '-reu', '-reusize', '512', '+georam', '-acia1', '-acia1mode', '1', '-acia1base', '0xd700',
           '-myaciadev', '0', '-rsdev1', modem_command,
           '-drive8type', '1581', '-drive8truedrive', '-8', str(work/'boot.d81'),
           '-binarymonitor', '-binarymonitoraddress', f'ip4://127.0.0.1:{port}']
    if args.rom:
        cmd += ['-kernal', str(args.rom.resolve())]
    if os.getenv('VICE_DATA'):
        cmd += ['-directory', os.environ['VICE_DATA']]
    frames, records = [], []
    with (work/'vice.log').open('w') as log:
        process = subprocess.Popen(cmd, cwd=work, stdout=log, stderr=log)
        try:
            mon = Monitor(process, port)
            mon.symbols = symbols
            mon.go()
            mon.wait('COM, SUB')
            mon.wait('A>')
            time.sleep(.65)

            def capture(name):
                path = work/(name+'.png')
                mon.go()
                time.sleep(.25)
                text = mon.screen()
                (work/(name+'.txt')).write_text(text)
                frames.append(mon.capture(path))
                records.append(dict(frame=name, seconds=3, screen=text))
                print(name, flush=True)
                mon.go()

            capture('01-boot')
            mon.type('DIR\r')
            mon.wait('README')
            capture('02-directory')
            mon.type('SUBMIT RAM512\r')
            mon.wait('M:SETDEF M:,*,A:')
            capture('03-ram-preload')
            mon.type('DISKINFO M:\r')
            mon.wait('data tracks')
            capture('04-reu-diskinfo')
            mon.type('TURBO\r')
            mon.wait('Include')
            mon.type('NWDEMO.PAS\rE')
            mon.wait('program Demo;')
            capture('05-pascal-source')
            mon.type('\x0bDR')
            mon.wait('5 squared = 25')
            mon.wait('C128 CP/M: REU on M:')
            capture('06-pascal-run')
            mon.type(' Q')
            mon.wait('A>')
            mon.type('WS DEMO.TXT\r')
            mon.wait('A small machine')
            mon.type('\x11C\rEdited with WordStar on the C128.\r')
            mon.wait('Edited with WordStar')
            capture('07-wordstar')
            mon.type('\x0bX')
            mon.wait('A>')
            mon.type('QTERM\r')
            mon.wait('Escape character')
            mon.type('AT\r')
            mon.wait('OK')
            mon.type('ATDT5550128\r')
            mon.wait('NO CARRIER')
            capture('08-qterm-acia')
            assert b'ATDT5550128\r' in (work/'serial.bin').read_bytes()
            args.gif.parent.mkdir(parents=True, exist_ok=True)
            frames[0].save(args.gif, save_all=True, append_images=frames[1:], duration=3000, loop=0, disposal=2, optimize=False)
            report = dict(emulator=subprocess.check_output([os.getenv('X128', 'x128'), '-version'], text=True).strip(),
                          image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                          rom=str(args.rom) if args.rom else 'VICE default original ROM',
                          rom_sha256=hashlib.sha256(args.rom.read_bytes()).hexdigest() if args.rom else None,
                          hardware='PAL C128, 16 KiB VDC, 1581 unit 8, 512 KiB REU, ACIA D700',
                          keyboard='Unmodified BIOS matrix queue; no application input patches',
                          modem='Offline Hayes simulator; ATDT is recorded, no external connection', frames=records)
            (work/'capture.json').write_text(json.dumps(report, indent=2)+'\n')
            print(args.gif, flush=True)
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == '__main__':
    if sys.argv[1:2] == ['--modem']:
        modem(sys.argv[2])
    else:
        main()

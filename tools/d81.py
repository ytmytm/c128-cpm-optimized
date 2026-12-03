"""Pack the files from a FastCPM D71 onto a Commodore-format system D81."""
import hashlib
import json
import sys
from pathlib import Path

from ramcache import scripts


def sectors(source):
    for side in range(2):
        offset = side * 683
        for count, width, skip in ((17, 21, 2), (7, 19, 1), (6, 18, 0), (5, 17, 0)):
            for n in range(skip, count * width):
                sector = offset + n // width * width + (5 * n) % width
                yield source[sector * 256:(sector + 1) * 256]
            offset += count * width


def toolkit_files(zccp=False):
    directory = Path(__file__).resolve().parents[1] / "assets/d81"
    files = []
    for item in json.loads((directory / "manifest.json").read_text()):
        if item.get("requires") == "zccp" and not zccp:
            continue
        data = (directory / item["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise ValueError(f"D81 tool checksum mismatch: {item['file']}")
        terminal = {"TURBO.COM": "turbo-terminal.json", "WS.COM": "wordstar-terminal.json"}.get(item["file"])
        if terminal:
            patch = json.loads((directory / terminal).read_text())
            configured = bytearray(data)
            for offset, old, new in patch["bytes"]:
                if configured[offset] != old:
                    raise ValueError("Unexpected application terminal settings")
                configured[offset] = new
            data = bytes(configured)
            if hashlib.sha256(data).hexdigest() != patch["sha256"]:
                raise ValueError("Configured application checksum mismatch")
        files.append((item["file"], data))
    text = (directory / "README.TXT").read_text().replace("\n", "\r\n").encode("ascii")
    return files + [("README.TXT", text + b"\x1a")]


def pack(source, system_track, additions=None):
    logical = b''.join(sectors(source))
    disk = bytearray([0xe5]) * (819200 - 5120)
    slot = 0
    block = 2
    available = {}
    for pos in range(0, 4096, 32):
        entry = logical[pos:pos + 32]
        if entry[0] >= 16:
            continue
        extent = entry[12] + (entry[14] << 5)
        records = (extent % 2) * 128 + entry[15]
        if entry[0] == 0:
            rawname = bytes(c & 127 for c in entry[1:12])
            name = rawname[:8].decode().rstrip() + '.' + rawname[8:].decode().rstrip()
            available[name] = available.get(name, 0) + records*128
        for half in range(max(1, (records + 127) // 128)):
            header = bytearray(entry[:16])
            number = (extent & ~1) + half
            header[12], header[14] = number % 32, number // 32
            header[15] = min(128, records - 128 * half)
            alloc = bytearray(16)
            for i in range((header[15] + 15) // 16):
                src = entry[16 + half * 8 + i] * 2048
                disk[block * 2048:(block + 1) * 2048] = logical[src:src + 2048]
                alloc[2*i:2*i+2] = block.to_bytes(2, 'little')
                block += 1
            if slot >= 128:
                raise ValueError('D81 directory full')
            disk[slot * 32:(slot + 1) * 32] = header + alloc
            slot += 1
    zccp = any(logical[p] == 0 and bytes(c & 127 for c in logical[p+1:p+12]) == b'STARTZPMCOM'
               for p in range(0, 4096, 32))
    extra = toolkit_files(zccp=zccp) if additions is None else additions
    if additions is None:
        available.update((name, (len(data)+127)//128*128) for name,data in extra)
        extra += scripts(available)
    for name, data in extra:
        stem, ext = name.upper().split('.')
        key = stem.ljust(8).encode() + ext.ljust(3).encode()
        if len(key) != 11 or any(disk[p] == 0 and bytes(c & 127 for c in disk[p+1:p+12]) == key
                                 for p in range(0, slot * 32, 32)):
            raise ValueError(f'Duplicate or invalid D81 addition: {name}')
        data = data.ljust((len(data) + 127) // 128 * 128, b'\x1a')
        for number, start in enumerate(range(0, len(data), 16384)):
            chunk = data[start:start+16384]
            header = bytearray(32)
            header[1:12] = key
            header[12], header[14], header[15] = number % 32, number // 32, len(chunk) // 128
            for i, offset in enumerate(range(0, len(chunk), 2048)):
                if (block + 1) * 2048 > len(disk):
                    raise ValueError('D81 data area full')
                disk[block*2048:(block+1)*2048] = chunk[offset:offset+2048].ljust(2048, b'\x1a')
                header[16+2*i:18+2*i] = block.to_bytes(2, 'little')
                block += 1
            if slot >= 128:
                raise ValueError('D81 directory full')
            disk[slot*32:(slot+1)*32] = header
            slot += 1
    track = bytearray(system_track)
    for offset in (0x52c, 0x874):
        if track[offset:offset+2] != b'\xa2\x08':
            raise ValueError('Unexpected 1581 boot loader')
        track[offset:offset+2] = b'\xa6\xba'  # LDX FA for SETLFS
    return disk[:0x61800] + track + disk[0x61800:]


if __name__ == '__main__':
    source, track, target = map(Path, sys.argv[1:])
    target.write_bytes(pack(source.read_bytes(), track.read_bytes()))

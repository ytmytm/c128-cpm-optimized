"""Pack the files from a FastCPM D71 onto a Commodore-format system D81."""
import sys
from pathlib import Path


def sectors(source):
    for side in range(2):
        offset = side * 683
        for count, width, skip in ((17, 21, 2), (7, 19, 1), (6, 18, 0), (5, 17, 0)):
            for n in range(skip, count * width):
                sector = offset + n // width * width + (5 * n) % width
                yield source[sector * 256:(sector + 1) * 256]
            offset += count * width


def pack(source, system_track):
    logical = b''.join(sectors(source))
    disk = bytearray([0xe5]) * (819200 - 5120)
    slot = 0
    block = 2
    for pos in range(0, 4096, 32):
        entry = logical[pos:pos + 32]
        if entry[0] >= 16:
            continue
        extent = entry[12] + (entry[14] << 5)
        records = (extent % 2) * 128 + entry[15]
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
    track = bytearray(system_track)
    for offset in (0x52c, 0x874):
        if track[offset:offset+2] != b'\xa2\x08':
            raise ValueError('Unexpected 1581 boot loader')
        track[offset:offset+2] = b'\xa6\xba'  # LDX FA for SETLFS
    return disk[:0x61800] + track + disk[0x61800:]


if __name__ == '__main__':
    source, track, target = map(Path, sys.argv[1:])
    target.write_bytes(pack(source.read_bytes(), track.read_bytes()))

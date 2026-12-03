"""Verify shipped files, including patched QTERM, survive D71-to-D81 packaging."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'tools'))
from d81 import sectors


def contents(path):
    raw = path.read_bytes()
    if path.suffix == '.d71':
        logical, width, exm = b''.join(sectors(raw)), 1, 1
    else:
        assert path.suffix == '.d81' and len(raw) == 819200
        logical, width, exm = raw[:0x61800] + raw[0x62c00:], 2, 0
    files, allocated, slots = {}, set(), 0
    for pos in range(0, 4096, 32):
        entry = logical[pos:pos+32]
        if entry[0] >= 16:
            continue
        slots += 1
        key = (entry[0], bytes(c & 127 for c in entry[1:12]))
        extent = (entry[12] & 31) + (entry[14] << 5)
        records = (extent & exm)*128 + entry[15]
        blocks = [int.from_bytes(entry[i:i+width], 'little') for i in range(16, 32, width)]
        blocks = blocks[:(records+15)//16]
        assert all(2 <= n < len(logical)//2048 for n in blocks), (path, key, blocks)
        allocated.update(blocks)
        data = b''.join(logical[n*2048:(n+1)*2048] for n in blocks)[:records*128]
        files.setdefault(key, []).append((extent & ~exm, data))
    files = {key: b''.join(data for _, data in sorted(parts)) for key, parts in files.items()}
    free_kib = (len(logical)//2048 - 2 - len(allocated))*2
    return files, free_kib, slots


if __name__ == '__main__':
    image = Path(sys.argv[1])
    source, free71, slots71 = contents(image)
    target, free81, slots81 = contents(image.with_suffix('.d81'))
    for key, data in source.items():
        assert target.get(key) == data, ('D81 file changed or missing', key)
    if (0, b'QTERM   COM') not in source:
        raise SystemExit('QTERM packaging check requires ACIA=y')
    qterm = source[(0, b'QTERM   COM')]
    assert qterm[0x1bb:0x1bf] == bytes.fromhex('21 ba fd 00'), 'Unpatched QTERM IRQ destination'
    assert source[(0, b'INITACIACOM')], 'INITACIA missing'
    from d81 import toolkit_files
    zccp = (0, b'STARTZPMCOM') in source
    assert ((0, b'DIFF    COM') in target) == zccp, 'DIFF must follow ZCCP availability'
    for name, data in toolkit_files(zccp=zccp):
        stem, ext = name.split('.')
        key = (0, (stem.ljust(8)+ext.ljust(3)).encode())
        assert target[key][:len(data)] == data, ('D81 addition changed or missing', name)
    from ramcache import PROFILES, scripts
    available = {(key[1][:8].decode().rstrip()+'.'+key[1][8:].decode().rstrip()): len(data)
                 for key,data in target.items() if key[0] == 0}
    for name in PROFILES:
        available.pop(name)
    # Recreate the plan from installed binaries, including all optional tools.
    for name,data in scripts(available):
        stem,ext = name.split('.')
        assert target[(0,(stem.ljust(8)+ext.ljust(3)).encode())][:len(data)] == data, name
    print(f'{image.stem}: QTERM {len(qterm)} bytes; all {len(source)} D71 files verified byte-for-byte on D81')
    print(f'D71: {free71} KiB free, {slots71}/128 directory entries used')
    print(f'D81: {free81} KiB free, {slots81}/128 directory entries used')

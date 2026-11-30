"""Time complete ADM-31 commands and check character and attribute planes."""
import re

from bootmedia import boot


def test_block(work, disk, repair_pc=None):
    work.mkdir()
    chars = bytes(33 + (i * 17 + i // 80) % 90 for i in range(1920))
    attrs = bytes(0x80 | ((i * 3 + i // 80) % 16) for i in range(1920))
    (work / 'chars').write_bytes(chars)
    (work / 'attrs').write_bytes(attrs)
    # In the repair run, model a fill that stopped three bytes early on
    # each plane. Inject the pointer before the ROM reads R18 and R19.
    # The repair must readdress the VDC and replace the poisoned cells.
    monitor = ['break 5f20', 'break 5f21', 'break 5f22', 'break 5f23']
    if repair_pc is None:
        # Force the charset initializer past its $3004 signature check.
        (work / 'font-seed').write_bytes(bytes((i*31 + (i >> 7)*11 + 19) % 256 for i in range(8192)))
        monitor[:0] = ['break 05bd', 'g', 'delete', 'bank vdc', 'bload "font-seed" 0 2000', 'bank cpu']
    for op in range(5):
        monitor += ['g', 'bank vdc', 'bload "chars" 0 0000', 'bload "attrs" 0 0800',
                    f'bsave "before{op}" 0 0000 3fff', 'bank cpu', 'stopwatch reset']
        if repair_pc and op == 0:
            monitor += [f'break {repair_pc:04x}']
            for end in (880, 0x800 + 880):
                addr = end - 3
                monitor += ['g', 'bank vdc', f'> {addr:04x} 5a 5a 5a', 'bank io',
                            '> d600 12', f'> d601 {addr >> 8:02x}', '> d600 13',
                            f'> d601 {addr & 255:02x}', 'bank cpu']
            monitor += ['delete 5']
        monitor += ['g', 'stopwatch', 'bank vdc', f'bsave "after{op}" 0 0000 3fff', 'bank cpu',
                    'g', 'stopwatch reset', 'g', 'stopwatch']
    monitor += ['delete', 'break 1234', 'g', 'r', 'quit']
    boot(work, disk, 8, 'd71', ['block'], monitor='\n'.join(monitor) + '\n')
    for op in range(5):
        expected = bytearray((work / f'before{op}').read_bytes())
        actual = (work / f'after{op}').read_bytes()
        for start, plane, blank in ((0, chars, 32), (0x800, attrs, 0x8e)):
            row = 10 * 80
            line = bytes([blank]) * 80
            result = (plane[:row] + line + plane[row+80:], bytes([blank])*1920,
                      plane[:row] + plane[row+80:] + line,
                      plane[:row] + line + plane[row:-80], plane[80:] + line)[op]
            expected[start:start+1920] = result
        if actual != expected:
            offset = next(i for i in range(len(expected)) if actual[i] != expected[i])
            raise ValueError(f'Command {op} mismatch at ${offset:04X}: {actual[offset]:02X} vs {expected[offset]:02X}')
    times = re.findall(r'Stopwatch:\s+(\d+)', (work / 'monitor').read_text())
    assert len(times) == 10
    print('Clear line / screen, delete / insert line, scroll (cycles):', *times[::2], flush=True)
    print('32 repetitions (cycles):', *times[1::2], flush=True)

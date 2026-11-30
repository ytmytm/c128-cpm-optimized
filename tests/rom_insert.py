"""Time ADM-31 ESC Q at each column and verify the VRAM shift."""
import re

from bootmedia import boot


def test_insert(work, disk, patched):
    # Readouts cover 16 KiB, including the status row, both scratch planes
    # and the font. The two timer markers exclude setup and verification.
    work.mkdir()
    monitor = ['break 5f1f', 'command 1 "quit"', 'break 5f10', 'break 5f11']
    for col in range(80):
        for phase in ('before', 'after'):
            monitor.append('g')
            if phase == 'after':
                monitor.append('stopwatch')
            monitor += ['bank vdc', f'bsave "{phase}{col}" 0 0000 3fff', 'bank cpu']
            if phase == 'before':
                monitor.append('stopwatch reset')
    monitor += ['delete', 'break 1234', 'g', 'r', 'quit']
    boot(work, disk, 8, 'd71', ['insert'], monitor='\n'.join(monitor) + '\n')
    for col in range(80):
        before = (work / f'before{col}').read_bytes()
        after = (work / f'after{col}').read_bytes()
        expected = bytearray(before)
        count = 79 - col
        char = 10 * 80 + col
        attr = 0x800 + char
        plain = before[0x800 + 10 * 80]
        assert len(before) == 0x4000 and before[attr] == plain ^ (0x40 if col % 2 else 0)
        for address, blank in ((char, 32), (attr, plain)):
            expected[address+1:address+1+count] = before[address:address+count]
            expected[address] = blank
        if patched and count > 1:
            expected[0x1000:0x1000+count] = before[char:char+count]
            expected[0x1800:0x1800+count] = before[attr:attr+count]
        if not patched and count:
            # The original blanks the cursor cell between the two planes.
            expected[attr+1] = plain
        if expected != after:
            offset = next(i for i in range(len(after)) if expected[i] != after[i])
            raise ValueError(f'Insert at column {col}: VRAM mismatch at ${offset:04X}')
    cycles = re.findall(r'Stopwatch:\s+(\d+)', (work / 'monitor').read_text())
    assert len(cycles) == 80
    print('ESC Q cycles at columns 0 / 39 / 78 / 79:', *(cycles[i] for i in (0, 39, 78, 79)))

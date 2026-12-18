"""Measure the ZPM3 paths in the unmodified BENCH.COM workload."""
import re

from media_contents import contents


def linked_bdos(system):
    bank = int(re.search(rb'BNKBDOS3 SPR +([0-9A-F]{4})', system[:256])[1], 16)
    linked = b''.join(reversed([system[i:i+128] for i in range(0, len(system), 128)]))
    table = bytes.fromhex('0f 10 11 13 16 17 1e 23 63 64 66 67 00')
    assert linked.count(table) == 1
    start = linked.index(table) - 0x2837
    assert linked[start:start+6] == b'SIMEON'
    return bank, linked[start:]


def directory_table(system):
    bank, _ = linked_bdos(system)
    return bank + 0x2837


def media_commands(table, restore=False):
    # The test media remain mounted. Suppress invalidation by OPEN, CLOSE
    # and Search First only in emulator RAM. Keep the table length intact.
    values = '0f 10 11' if restore else '13 13 13'
    return ['bank ram00', f'> {table:04x} {values}', 'bank cpu']


def checkpoints(image, guest):
    system = contents(image)[0][0, b'CPM+    SYS']
    bios = int.from_bytes(system[4:6], 'little')
    bank, code = linked_bdos(system)
    read = bios + 39
    assert code[0xe8a:0xe8f] == b'\xcd' + read.to_bytes(2, 'little') + b'\xb7\xc8'
    assert code[0x11bf:0x11c4] == b'\x2a' + (bank+0x27f4).to_bytes(2, 'little') + b'\x06\x01'
    resident = int(re.search(rb'RESBDOS3 SPR +([0-9A-F]{4})', system[:256])[1], 16)
    points = {'hash_skip': resident+0x35a, 'read': read, 'return': bank+0xe8d, 'write': bios+42,
              'invalidate': bank+0x11bf}
    for name, fn in [('open', 15), ('close', 16), ('first', 17), ('next', 18)]:
        pattern = bytes([0x0e, fn, 0xc3 if fn == 16 else 0xcd, 5, 0])
        assert guest.count(pattern) == 1
        points[name] = 0x102 + guest.index(pattern)
    # The lookup loop calls OPENFILE, then CLOSEFILE (which jumps to BDOS).
    loop = re.search(rb'\x06\x40\xc5\xcd..\xcd..\xc1\x05\xc2', guest, re.S)
    assert loop and int.from_bytes(loop[0][7:9], 'little') == points['close'] - 5
    points['opened'] = 0x100 + loop.start() + 6
    points['closed'] = points['opened'] + 3
    return points, bank+0x2837


def profile_directory(log, times, points):
    report = {}
    names = {f'{addr:04x}': name for name, addr in points.items()}
    for stage, part, total in zip(('cold', 'warm', 'lookups', 'scans'),
                                  log.split('Stopwatch:')[2:6], times[2:]):
        events = re.findall(r'(?im)^\.C:([0-9a-f]{4}) +[0-9a-f]{2} .*? +(\d+) *$', part)
        rows = [(names[a.lower()], int(c)) for a, c in events if a.lower() in names]
        calls = [name for name, _ in rows]
        io = [(name, c) for name, c in rows if name in ('read', 'return')]
        assert [n for n, _ in io] == ['read', 'return'] * calls.count('read')
        elapsed = sum(end-start for (_, start), (_, end) in zip(io[::2], io[1::2]))
        assert 0 <= elapsed <= int(total) and 'write' not in calls
        stats = report[stage] = dict(cycles=int(total), read_cycles=elapsed,
                                     other_cycles=int(total)-elapsed)
        for key in ('hash_skip', 'read', 'invalidate', 'open', 'close', 'first', 'next'):
            stats[key] = calls.count(key)
        if stage == 'lookups':
            boundaries = ('open', 'opened', 'close', 'closed')
            assert [n for n in calls if n in boundaries] == list(boundaries)*64
            for fn, stop in [('open', 'opened'), ('close', 'closed')]:
                begin = [c for n, c in rows if n == fn]
                end = [c for n, c in rows if n == stop]
                stats[fn+'_cycles'] = sum(b-a for a, b in zip(begin, end))
                stats[fn+'_reads'] = sum(a < c < b for a, b in zip(begin, end) for _, c in io[::2])
    assert report['scans']['first'] == 8 and report['scans']['next'] > 0
    assert report['cold']['read']
    return report


def session_points(system):
    """Pairs of trace points in the linked -media family, including nested costs."""
    bank, code = linked_bdos(system)
    res = int(re.search(rb'RESBDOS3 SPR +([0-9A-F]{4})', system[:256])[1], 16)
    bios = int.from_bytes(system[4:6], 'little')
    points = {'bdos': (res+0x27, res+0x30f), 'banked': (res+0x11a, res+0x121)}
    for label, offset, target in [('read', 0xe8a, bios+39), ('write', 0xe7e, bios+42),
                                  ('lookup', 0x28e5, bank+0x2a08)]:
        assert code[offset+1:offset+3] == target.to_bytes(2, 'little')
        points[label] = bank+offset, bank+offset+3
    # The conditional lookup includes the cost of the untaken CALL.
    probe, = re.finditer(rb'\xfe\x24\x3e\x1c\x20\x02\x3e\x25\x32\x06\xfd\x3e\x14\xc3', code)
    target = (bank + probe.start()).to_bytes(2, 'little')
    for label, prefix in [('media_check', b'\x79\xc5'), ('write_check', b'\xf5')]:
        pattern = prefix + b'\xcd' + target
        assert code.count(pattern) == 1
        pc = bank + code.index(pattern) + len(prefix)
        points[label] = pc, pc+3
    return points


def session_costs(trace, points):
    events = re.findall(r'(?im)^\.C:([0-9a-f]{4}) +[0-9a-f]{2} .*? +(\d+) *$', trace)
    costs = {}
    for label, (start, end) in points.items():
        stamps = [(int(pc, 16), int(t)) for pc, t in events if int(pc, 16) in (start, end)]
        assert stamps and [pc for pc, _ in stamps] == [start, end] * (len(stamps)//2), label
        costs[label] = [len(stamps)//2, sum(b-a for (_, a), (_, b) in zip(stamps[::2], stamps[1::2]))]
    return costs


def read_points(system):
    """Count commands at RDFAST and 512-byte sectors at RDMULTISECT."""
    bank, code = linked_bdos(system)
    read, = re.finditer(rb'\x3e\x03\xcd..\xe6\x0e\x20.\xcd..\x14\x1c\xcd..'
                        rb'\x01\x00\xdd\xed\x78\xee\x10\xed\x79\x3a\x05\xfd\xf5\xd5', code, re.S)
    return {'read_commands': bank + read.start(), 'sectors_512': bank + read.end() - 2}

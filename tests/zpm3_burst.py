"""Check linked native 1581 burst commands before IEC dispatch. Requires z80 1.2.0."""
import re

from z80 import Z80Machine

from bootmedia import root
from zpm3_profile import linked_bdos


def check(name):
    path = root / 'build' / name
    bank, code = linked_bdos((path / 'CPM+.SYS').read_bytes())
    symbols = (path / 'listings/CXDISK.SYM').read_bytes()
    sym = {k:int(v, 16) for v,k in re.findall(rb'([0-9A-F]{4}) ([A-Z0-9@]+)', symbols)}
    base = int.from_bytes(code[0x1e9d:0x1e9f], 'little') - sym[b'MEDIAENTRY']
    cpu = Z80Machine()
    cpu.set_memory_block(bank, code[:0xe000-bank])
    fast = base + sym[b'RDFAST']
    assert cpu.memory[fast:fast+3] == bytes.fromhex('3e 03 cd')
    cpu.set_breakpoint(fast)
    cpu.set_breakpoint(0x100)
    for count in range(65):
        for start in range(5):
            cpu.memory[sym[b'@CNT']] = count
            for i in range(max(count, 1)):
                # Straddle the reserved head at the DOS directory.
                track, sector = divmod(77*5 + start + i, 5)
                cpu.memory[sym[b'@TRK']] = track
                cpu.memory[sym[b'@SECT']] = sector
                cpu.pc = base + sym[b'BURSTREAD']
                cpu.sp = 0x7000
                cpu.set_memory_block(cpu.sp, b'\x00\x01')
                for _ in range(2):
                    cpu.ticks_to_stop = 1000
                    cpu.run()
                    if cpu.pc in (fast, 0x100):
                        break
                if i and sector:
                    assert cpu.pc == 0x100 and cpu.sp == 0x7002 and cpu.a == 0
                else:
                    assert cpu.pc == fast and cpu.sp == 0x7000
                    tr, side = divmod(track + (track >= 78), 2)
                    assert cpu.memory[sym[b'VICTRK']] == tr
                    assert cpu.memory[sym[b'VICSECT']] == side*128 + sector*2 + 1
                    size = min(5-sector, max(1, count-i))
                    assert cpu.memory[sym[b'VICCOUNT']] == 2*size
            assert cpu.memory[sym[b'@CNT']] == 0
    print(name, '325 native 1581 runs passed')


for variant in ('standard-stream', 'expanded-stream', 'expanded-stream-d700'):
    check(variant)

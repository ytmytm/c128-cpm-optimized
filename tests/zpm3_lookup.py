"""Differential checks of the linked ZPM3 routines. Requires z80 1.2.0."""

from random import Random

from z80 import Z80Machine

from bootmedia import root
from zpm3_profile import linked_bdos


def machine(name):
    bank, code = linked_bdos((root / 'build' / name / 'CPM+.SYS').read_bytes())
    cpu = Z80Machine()
    cpu.set_memory_block(bank, code[:0x2e00])
    cpu.set_breakpoint(0x100)
    return bank, cpu


def run(cpu, pc):
    cpu.pc = pc
    cpu.sp = 0x7ffe
    cpu.set_memory_block(cpu.sp, b'\x00\x01')
    cpu.ticks_to_stop = 100000
    for _ in range(3):  # The emulator also stops at frame boundaries.
        cpu.run()
        if cpu.pc == 0x100:
            assert cpu.sp == 0x8000
            return
    raise AssertionError(hex(cpu.pc))


def compare(profile, suffix):
    bank, original = machine(profile + '-media' + suffix)
    other, new = machine(profile + '-lookup' + suffix)
    assert bank == other
    for table in (0x2837, 0x2844, 0x284a):
        # Function zero goes straight to WBOOT. Zero terminates these tables.
        for fn in range(1, 256):
            for cpu in (original, new):
                cpu.ix = 0xfb9c
                cpu.memory[0xfbdf] = fn
                cpu.hl = bank + table
                run(cpu, bank + 0x1169)
                assert cpu.b == fn
            assert (original.f ^ new.f) & 0x40 == 0, (table, fn)

    # Exercise the actual linked selector, including its original tail.
    # Return HL, MRU links, dirty flags and subsector state must all match.
    rand = Random(128)
    for case in range(12000):
        n = rand.choice((1, 2, 3, 4, 8, 20))
        nodes = rand.sample(range(0x2003, 0x3900, 17), n)
        drive = rand.randrange(4)
        mask = rand.choice((0, 1, 3, 7))
        mode = rand.choice((1, 2, 3))
        sub = rand.randint(0, mask)
        key = bytes([drive]) + rand.randbytes(3)
        hit = rand.randrange(2 * n)
        entries = []
        for i, link in enumerate(nodes[1:] + [0]):
            prefix = rand.randrange(4)
            tag = key[:prefix] + rand.randbytes(4-prefix)
            if not prefix:
                tag = bytes([rand.choice((255, drive ^ 1))]) + tag[1:]
            if hit == i:
                tag = key
            state = bytes([rand.choice((0, 255)), rand.randint(0, mask+1)])
            entries.append(tag + state + rand.randbytes(7) + link.to_bytes(2, 'little'))
        for cpu in (original, new):
            cpu.hl = 0x1800
            cpu.set_memory_block(cpu.hl, nodes[0].to_bytes(2, 'little'))
            for node, entry in zip(nodes, entries):
                cpu.set_memory_block(node, entry)
            cpu.set_memory_block(bank + 0x2825, key)
            cpu.memory[bank + 0x280b] = mask
            cpu.memory[bank + 0x2865] = sub
            cpu.a = mode
            run(cpu, bank + 0x2a08)
        assert original.hl == new.hl, (case, nodes, original.hl, new.hl)
        assert original.memory[0x1800:0x390f] == new.memory[0x1800:0x390f], case
    print(profile + suffix, '765 table checks and 12000 BCB chains passed')


for profile, suffix in [('standard', ''), ('expanded', ''), ('expanded', '-d700')]:
    compare(profile, suffix)

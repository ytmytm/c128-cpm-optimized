"""Check the RAM interrupt vectors and the Z80 IFF state after a port read."""
import subprocess
import tempfile
from pathlib import Path

from bootmedia import boot, root

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    image = root / 'build/standard.d71'
    system = (root / 'build/standard/CPM+.SYS').read_bytes()
    # The call following the REU register setup resolves the banked ?fun65.
    signature = bytes.fromhex('2e00630ced690ced617acd')
    assert system.count(signature) == 1
    pos = system.index(signature) + len(signature)
    fun65 = int.from_bytes(system[pos:pos+2], 'little')
    subprocess.run(['acme', f'-Dfun65={fun65}', '-o', 'guest.bin',
                    root / 'tests/interrupts.asm'], cwd=work, check=True)
    fail = 0x4800 + (work / 'guest.bin').stat().st_size - 1
    monitor = f'''break 1234
g
delete
bank ram
bload "guest.bin" 0 4800
bank cpu
bload "guest.bin" 0 4800
break {fail:04x}
command 1 "quit"
break {fail-1:04x}
g 5000
quit
'''
    boot(work, image, 8, 'd71', [], monitor=monitor)
    trace = (work / 'monitor').read_text()
    assert f'Stop on  exec {fail-1:04x}' in trace, trace[-600:]
    print('Port read preserved DI/EI. RAM BRK and NMI vector frames returned with MMU and registers intact.')

"""Check the RAM interrupt vectors and the Z80 IFF state after a port read."""
import subprocess
import sys
import tempfile
from pathlib import Path

from bootmedia import boot, fun65_address, root

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    image = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / 'build/standard.d71'
    fun65 = fun65_address(image.stem)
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
    print('Port read preserved DI/EI. RAM BRK and NMI vector frames returned with MMU and registers intact. Both CPU-return paths selected 1 MHz.')

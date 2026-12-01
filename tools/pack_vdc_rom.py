"""Package the CP/M VDC patch for U35, DCR U32 and the private dual-bank ROM.

Layouts and reference digests follow diagnostic-rom-full in c128-z80-8mhz.
Only the 4 KiB Z80 region is replaced in each private C128 ROM bank.
"""
import argparse
from hashlib import sha256
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('kind', choices=('32', '64'))
parser.add_argument('patched', type=Path)
parser.add_argument('source', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('--kernal64', type=Path)
args = parser.parse_args()


def reference(path, size, digest):
    data = path.read_bytes()
    if len(data) != size or sha256(data).hexdigest() != digest:
        raise SystemExit(f'Unexpected reference ROM: {path}')
    return data


patched = args.patched.read_bytes()
if len(patched) != 16384:
    raise SystemExit('Expected a 16 KiB patched U35')
if args.kind == '32':
    if args.kernal64 is None:
        parser.error('--kernal64 is required for U32')
    basic = reference(args.source, 8192,
                      '89878cea0a268734696de11c4bae593eaaa506465d2029d619c0e0cbccdfa62d')
    kernal = reference(args.kernal64, 8192,
                       '83c60d47047d7beab8e5b7bf6f67f80daa088b7a6a27de0d7e016f6484042721')
    result = basic + kernal + patched
else:
    result = bytearray(reference(args.source, 65536,
                       '8e32c781a8b4a827ab2a882339728a1c11b2e20bdcb307f47728304e645f37b6'))
    for region in (0x4000, 0xc000):
        result[region + 0x1000:region + 0x2000] = patched[0x1000:0x2000]
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_bytes(result)
print(args.output)

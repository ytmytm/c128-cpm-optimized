#!/usr/bin/env python3
"""X128 wrapper for the local 15x1-ramexp-github drive ROM fixtures."""

import os
import sys
from pathlib import Path

root = Path(os.environ['RAMEXP']).resolve()
d81 = root / '1581-RAMBOard-FirstBank'
vice = d81 / 'vice/vice'
args = sys.argv[1:]
exe = Path(os.getenv('VICE_X128', vice / 'src/x128'))
if '-version' in args:
    os.execv(exe, [exe, *args])
model = os.environ['DRIVE_MODEL']
requested = '1571' if model == '1571cr' else model
variant = os.environ['DRIVE_ROM']
units = [
    i
    for i in ('8', '9')
    if f'-drive{i}type' in args and args[args.index(f'-drive{i}type') + 1] == requested
]
assert units
if model == '1571cr':
    units = units[-1:]  # Keep the 1571 boot drive stock for a 1571CR work disk.
    for i in units:
        args[args.index(f'-drive{i}type') + 1] = '1573'
if model == '1541':
    for i in units:
        args[args.index(f'-drive{i}type') + 1] = '1542'
    model = '1541II'
if variant != 'stock':
    if model == '1541II':
        assert variant == 'track'
        addr = '8000'
        firmware = root / '1541-RAMBOard-FirstBank/dos1541ii-251968-03-patched.bin'
    elif model in ('1571', '1571cr'):
        assert variant == 'track'
        addr = '6000'
        name = '1571cr-rom.318047-01' if model == '1571cr' else '1571-rom.310654-05'
        firmware = root / '1571-TrackCacheROM' / (name + '-patched.bin')
    else:
        assert model == '1581' and variant in ('directory', 'cylinder', 'combined')
        addr = '2000'
        firmware = d81 / 'build' / variant / '1581-318045-02-patched.bin'
    assert firmware.is_file()
    args += ['-dos' + model, firmware, *[f'-drive{i}ram{addr}' for i in units]]
if '-kernal' not in args:
    args += ['-kernal', os.environ['TEST_ROM']]
if 'VICE_X128' not in os.environ:
    args += ['-directory', vice / 'data']
os.execv(exe, [exe, *args])

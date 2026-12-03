#!/usr/bin/env python3
"""Run VICE with the requested test ROM, preserving explicit fixture ROMs."""
import os
from pathlib import Path
import sys

args = sys.argv[1:]
rom = Path(os.environ['TEST_ROM']).resolve()
if not rom.is_file():
    raise SystemExit(f'Test ROM does not exist: {rom}')
if '-kernal' not in args and '-version' not in args:
    args += ['-kernal', str(rom)]
exe = os.getenv('VICE_X128', 'x128')
os.execvp(exe, [exe, *args])

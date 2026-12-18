"""Production optimization switches and a content-sensitive Make dependency."""
import json
import os
from pathlib import Path
import sys

PATCHES = {
    'OPT_CONST': 'const-empty',
    'OPT_AUXIST': 'acia-status',
    'OPT_GEORAM': 'geo-hybrid-multio',
    'OPT_BANK23': 'n-hybrid',
    'OPT_MOVE_LDI': 'bank1-ldi',
    'OPT_ADM31': 'adm31-base',
    'OPT_PRINTER': 'printer-short',
    'OPT_ZPM3': None,  # Applied by zpm3/patches.py before and after GENCPM.
}


def settings():
    flags = {name: os.getenv(name, 'y') for name in PATCHES}
    for name,value in flags.items():
        if value not in ('y', 'n'):
            raise ValueError(f'{name} must be y or n')
    return flags


if __name__ == '__main__':
    target = Path(sys.argv[1])
    data = json.dumps(settings(), indent=2)+'\n'
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.read_text() != data:
        target.write_text(data)

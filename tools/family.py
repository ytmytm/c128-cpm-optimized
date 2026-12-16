"""Publish hardware-readable names without changing the assembler's working paths."""

import hashlib
import shutil
import sys
import tempfile
from pathlib import Path


def names(disks):
    result = {}
    for disk in disks:
        profile, *options = disk.stem.split('-')
        memory = {'standard': '128k', 'expanded': '256k'}[profile]
        if 'geo' in options:
            options.remove('geo')
            driver = 'georam'
        else:
            driver = 'no-m' if 'df00' in options else 'reu'
        stem = '-'.join([memory, driver, *options])
        for ext in ('.d64', '.d71', '.d81'):
            result[stem + ext] = disk.with_suffix(ext)
    if len(result) != 72 or len(set(result.values())) != 72:
        raise ValueError('Expected 72 distinct release images')
    return result


if __name__ == '__main__':
    target = Path('build/release')
    images = names(map(Path, sys.argv[1:]))
    if target.exists():
        unexpected = {p.name for p in target.iterdir()} - images.keys() - {'SHA256SUMS'}
        if unexpected:
            raise SystemExit(f'Unexpected files in {target}: {sorted(unexpected)}')
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp)
        hashes = []
        for name, src in sorted(images.items()):
            shutil.copyfile(src, stage / name)
            hashes.append(f'{hashlib.sha256((stage / name).read_bytes()).hexdigest()}  {name}\n')
        (stage / 'SHA256SUMS').write_text(''.join(hashes))
        target.mkdir(exist_ok=True)
        for path in stage.iterdir():
            path.replace(target / path.name)

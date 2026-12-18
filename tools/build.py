"""Assemble the BIOS with MAC/RMAC and install it on the FastCPM D71."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from optimizations import PATCHES, settings

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from zpm3 import patches

variant = sys.argv[1]
zccp = variant.endswith('-zccp')
hardware = variant.removesuffix('-zccp')
geo = hardware.endswith('-geo')
parts = hardware.removesuffix('-geo').split('-')
profile = parts.pop(0)
mode = parts.pop(0) if parts and parts[0] in patches.modes else None
flags = settings()
if mode is None and flags['OPT_ZPM3'] == 'y':
    mode = 'mfmdir'
media = mode in patches.media_modes
mfm = mode in ('mfm', 'mfmdir')
tpa60 = parts[:1] == ['tpa60']
if tpa60:
    parts.pop(0)
reu_move = parts[:1] == ['reumove']
if reu_move:
    parts.pop(0)
port = '-'.join(parts)
if profile not in ('standard', 'expanded') or port not in ('', 'de00', 'df00', 'd700'):
    sys.exit('Unknown hardware profile')
if geo and port in ('de00', 'df00'):
    sys.exit('GeoRAM and SwiftLink overlap unless ACIA_ADDR=d700')
if reu_move and (geo or port == 'df00'):
    sys.exit('REU MOVE requires REU support')
output = root / 'build' / variant
output.mkdir(exist_ok=True)
log = output / 'build.log'

# RMAC does many small file operations. Use local temporary storage even
# when the checkout lives on a network volume.
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    drive = work / 'A/0'
    drive.mkdir(parents=True)
    for src in (root / 'tools/cpm').iterdir():
        shutil.copyfile(src, drive / src.name.upper())
    enabled = []
    for flag,patch in PATCHES.items():
        if patch is None:
            continue
        applicable = {'OPT_AUXIST': bool(port), 'OPT_GEORAM': geo,
                      'OPT_BANK23': profile == 'expanded', 'OPT_MOVE_LDI': not tpa60}.get(flag, True)
        if flags[flag] == 'y' and applicable:
            enabled.append(patch)
    if reu_move:
        enabled.append('reu-move')
    sources = root / 'bios'
    if enabled:
        sources = work / 'sources/bios'
        shutil.copytree(root / 'bios', sources)
        for patch in enabled:
            subprocess.run(['git', 'apply', str(root/'tests/experiments/z80-bios'/(patch+'.patch'))],
                           cwd=sources.parent, check=True)
    (output/'optimizations.json').write_text(json.dumps({
        **({'zpm3_experiment': mode} if mode else {}),
        'flags': flags, 'applied_patches': enabled,
        'tpa60_omits_common_ldi': tpa60,
    }, indent=2)+'\n')
    (output/'CXEQU.LIB').write_bytes((sources/'CXEQU.LIB').read_bytes())
    # Reserve one data buffer for MFM checks when ACIA or expanded REU MOVE
    # also needs banked space.
    reserve = mfm and (bool(port) or (reu_move and profile == 'expanded'))
    for src in sources.iterdir():
        data = src.read_bytes()
        if src.suffix != '.SPR':
            if src.name == 'CZ.SUB' and profile == 'standard':
                data = data.replace(b'rmac cxram23d $$pz-s\n', b'').replace(b',cxram23d,', b',')
            if geo and src.name == 'CZ.SUB':
                data = data.replace(b'cxramdsk', b'cxgeo')
                data = b'mac geoinit $$pz-s\n' + data
            data = data.replace(b'\n', b'\r\n') + b'\x1a'
        if mode in ('dir1', 'dir3', 'dir4') and src.name == 'GENCPM.DAT':
            directories = int(mode[-1])
            data = data.replace(b'NDIRRECA = 02', f'NDIRRECA = {directories:02X}'.encode())
            data = data.replace(b'NDTARECA = 14', f'NDTARECA = {22-directories:02X}'.encode())
        if src.name == 'GENCPM.DAT' and not geo and port != 'df00':
            data = data.replace(b'HASHDRVM = Y', b'HASHDRVM = N')
        if src.name == 'GENCPM.DAT' and (tpa60 or geo or reserve):
            buffers = 20 - 2 * tpa60 - geo - reserve
            data = data.replace(b'NDTARECA = 14', f'NDTARECA = {buffers:02X}'.encode())
        if src.name == 'GENCPM.DAT' and port == 'df00':
            # M: has no DPH in this configuration. N: owns its buffers.
            data = data.replace(b'NDIRRECN = 00', b'NDIRRECN = 01')
            data = data.replace(b'NDTARECN = 00', b'NDTARECN = 01')
        (drive / src.name).write_bytes(data)
    listings = output/'listings'
    listings.mkdir(exist_ok=True)
    if mode and not mode.startswith('dir'):
        zcode = patches.patch_spr(mode, work, listings)
    if port:
        submit = drive / 'CZ.SUB'
        submit.write_bytes(b'mac qtermirq $$pz-s\r\n' + submit.read_bytes())
    (drive / 'PROFILE.LIB').write_bytes((
        f"zburst equ {int(mfm or mode in ('burst', 'stream'))}\r\n"
        f"zkeep equ {int(mfm or mode in ('keep', 'stream'))}\r\n"
        f"zclean equ {int(mode == 'clean')}\r\n"
        f"zmfmdir equ {int(mode == 'mfmdir')}\r\n"
        f"zmfm equ {int(mfm)}\r\n"
        f"zmedia equ {int(media)}\r\n"
        f"bank23 equ {int(profile == 'expanded')}\r\nacia equ {int(bool(port))}\r\n"
        f"tpa60 equ {int(tpa60)}\r\n"
        f"georam equ {int(geo)}\r\n"
        f"port65 equ 0{port or 'de00'}h\r\nwithreu equ {int(port != 'df00')}\r\n\x1a"
    ).encode())
    with log.open('wb') as out:
        try:
            subprocess.run([root / 'build/RunCPM'], cwd=work, input=b'submit cz\nexit\n',
                           stdout=out, stderr=subprocess.STDOUT, timeout=90, check=True)
        except subprocess.TimeoutExpired:
            sys.exit(f'CP/M build timed out. See {log}')
    trace = log.read_bytes()
    if (re.search(rb'(?im)^[A-Z?](?: +\t|[0-9A-F]{4}[ \t])|UNDEFINED SYMBOL|^ERROR:', trace)
            or b'SYSTEM GENERATION DONE' not in trace or b'Closing CPM+.SYS file' not in trace):
        sys.exit(f'CP/M build failed. See {log}')
    # The 6502 macros emit a byte displacement even for an unreachable label.
    listing = (drive / 'FAST8502.PRN').read_bytes()
    symbols = {name: int(value, 16) for value, name in re.findall(
        rb'([0-9A-F]{4}) ([A-Z0-9_?@]+)', (drive / 'FAST8502.SYM').read_bytes())}
    if media and symbols[b'MRCMD'] + (7 if mfm else 6) > 0x2c00:
        sys.exit('8502 media probe overlaps the VIC screen')
    branches = re.findall(rb'(?m)^ ([0-9A-F]{4})[ \t]+(?:[\w$]+:[ \t]*)?'
                          rb'@B(?:CC|CS|EQ|MI|NE|PL|VC|VS)[ \t]+([\w$]+)', listing)
    if not branches:
        sys.exit('No 8502 branch addresses in assembler listing')
    for pc, label in branches:
        offset = symbols[label.replace(b'$', b'')] - int(pc, 16) - 2
        if not -128 <= offset <= 127:
            sys.exit(f'8502 branch at ${pc.decode()} to {label.decode()} exceeds range ({offset})')
    # RMAC's JR macros silently truncate out-of-range displacements.
    # Check every emitted relative branch against normalized 16-char symbols.
    for prn in drive.glob('*.PRN'):
        sym = prn.with_suffix('.SYM')
        if not sym.exists():
            continue
        symbols = {name:int(value,16) for value,name in re.findall(
            rb'([0-9A-F]{4}) ([A-Z0-9_?@]+)', sym.read_bytes())}
        branches = re.findall(
            rb'(?mi)^[ \t]*(?:[\w$?@]+:[ \t]*)?(jr(?:z|nz|c|nc)?|djnz)'
            rb'[ \t]+([\w$?@]+)[^\r\n]*\r?\n ([0-9A-F]{4})\+([0-9A-F]{4})',
            prn.read_bytes())
        for _,label,pc,encoded in branches:
            target = symbols[label.upper().replace(b'$',b'')[:16]]
            offset = target-int(pc,16)-2
            if not -128 <= offset <= 127 or int(encoded[2:],16) != offset & 255:
                sys.exit(f'{prn.name}: relative branch {label.decode()} at {pc.decode()} exceeds range or has wrong encoding')
    for listing in [*drive.glob('*.PRN'), *drive.glob('*.SYM')]:
        shutil.copyfile(listing, listings/listing.name)
    system = drive / 'CPM+.SYS'
    if mfm and not tpa60 and b' 58K TPA' not in system.read_bytes()[128:256]:
        sys.exit('GENCPM did not preserve the 58K TPA')
    if tpa60 and b' 60K TPA' not in system.read_bytes()[128:256]:
        sys.exit('GENCPM did not produce the requested 60K TPA')
    if media:
        patches.patch_system(mode, work, listings, zcode)
    image = output / 'system.d71'
    shutil.copyfile(root / 'assets/cpmfast.d71', image)
    ctools = root / 'build/ctools/ctools'
    programs = root / 'assets/programs'
    # FORMAT81 v1.1 assumes the target's command channel is already open
    # and overwrites the fast-drive mask for every other IEC device.
    # Use the same BIOS drive inquiry as Commodore FORMAT before the transfer.
    fmt = bytearray((programs / 'FORMAT81.COM').read_bytes())
    if fmt[0x197:0x1a0] != bytes.fromhex('3a 0f 01 32 02 fd 32 08 fd'):
        sys.exit('Unknown FORMAT81 drive setup')
    fmt[0x18c:0x18f] = bytes.fromhex('cd 02 03')  # CALL probe
    fmt[0x197:0x1a0] = bytes(9)
    probe = bytes.fromhex(
        '3a 0f 01 32 02 fd '  # target drive bit -> vic$drv
        '3e 04 2e 05 cd fa 02 '  # C128 special BIOS call, disk inquiry
        '3a 08 fd 21 02 fd a6 ca c3 02 '  # refuse the slow-drive fallback
        '21 07 01 c9'  # displaced LD HL,format parameters
    )
    fmt[0x202:0x202 + len(probe)] = probe
    fmt[0x1aa:0x1ac] = bytes.fromhex('b7 00')  # any nonzero BIOS result is an error
    (work / 'FORMAT81.COM').write_bytes(fmt)
    # DISKINFO divides a 24-bit record count by records per track using
    # repeated subtraction. Count a partial final track and stop on borrow.
    info = bytearray((programs / 'DISKINFO.COM').read_bytes())
    if info[0x625:0x62b] != bytes.fromhex('20 f5 7c b5 20 f1'):
        sys.exit('Unknown DISKINFO track-count loop')
    info[0x625:0x628] = bytes.fromhex('38 04 b4')  # JR C,done / OR H (A = high byte)
    (work / 'DISKINFO.COM').write_bytes(info)
    files = [system, work / 'FORMAT81.COM', work / 'DISKINFO.COM']
    remove = ['cpm+.sys', 'screen40.com']
    if zccp:
        zfiles = root / 'assets/zccp'
        # STARTZPM is a Z-System alias whose archived command line sets
        # a named path, prompts for the date and populates drive M:.
        alias = bytearray((zfiles / 'STARTZPM.COM').read_bytes())
        start = alias.index(b'LOADSEG NAMES.NDR')
        end = alias.index(0, start)
        alias[start:end] = b'LOADSEG C128-XGR.Z3T;SUBMIT PROFILE'.ljust(end-start, b'\0')
        (work / 'STARTZPM.COM').write_bytes(alias)
        installer = bytearray((zfiles / 'ZINSTAL.ZPM').read_bytes())
        clock = installer.index(b'*MHZ*>') + 6  # immediate loaded into the Z3ENV speed field
        installer[clock] = 2
        (work / 'ZINSTAL.ZPM').write_bytes(installer)
        remove += ['ccp.com', 'conf.hlp', 'keyfig.hlp']
        files += [zfiles / name for name in ('CCP.COM', 'LOADSEG.COM', 'C128-XGR.Z3T')]
        files += [work / 'STARTZPM.COM', work / 'ZINSTAL.ZPM']
    if geo:
        remove.append('initdir.com')
        hexf = drive / 'GEOINIT.HEX'
        hexf.write_bytes(hexf.read_bytes().split(b'\x1a')[0])
        subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', hexf, work / 'GEOINIT.COM'], check=True)
        program = work / 'GEOINIT.COM'
        with program.open('ab') as pad:
            pad.write(bytes(-pad.tell() % 128))
        files.append(work / 'GEOINIT.COM')
    if port:
        if 'initdir.com' not in remove:
            remove.append('initdir.com')  # available on the original utilities disk
        for name, offsets in (
            ('QTERM.COM', (0x33, 0x43, 0x86, 0x1d5, 0x1ef, 0x207, 0x222, 0x23a)),
            ('INITACIA.COM', (0x1b,)),
        ):
            program = bytearray((programs / name).read_bytes())
            for pos in offsets:
                # LD BC,$DExx followed by IN A,(C) or OUT (C),A.
                if (program[pos] != 1 or program[pos+1] > 3 or program[pos+2] != 0xde
                        or program[pos+3:pos+5] not in (b'\xed\x78', b'\xed\x79')):
                    sys.exit(f'Unexpected SwiftLink operand in {name} at {pos:#x}')
                program[pos+2] = int(port, 16) >> 8
            if name == 'QTERM.COM':
                # QT-C128X.Z: enable b19200 with the double-clocked 6551 divisor.
                if program[0xa2:0xa6] != bytes.fromhex('00 00 0c ff'):
                    sys.exit('Unexpected QTERM baud table')
                program[0xa2:0xa4] = bytes.fromhex('0e ff')
                hexf = drive / 'QTERMIRQ.HEX'
                hexf.write_bytes(hexf.read_bytes().split(b'\x1a')[0])
                subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', hexf,
                                work / 'irq.bin'], check=True)
                assembled = (work / 'irq.bin').read_bytes()
                slot = int.from_bytes(assembled[:2], 'little')
                hook = assembled[2:]
                assert slot == 0xfdba and slot+64 <= 0xfdfd
                assert len(hook) <= 64
                assert program[0x300:0x300+len(hook)] == bytes(len(hook))
                assert program[0x1bb:0x1bf] == bytes.fromhex('11 01 01 19')
                program[0x1bb:0x1bf] = b'\x21'+slot.to_bytes(2, 'little')+b'\x00'
                assert hook.count(b'\x21\x00\x00') == 1 and hook[-3:] == b'\xc3\x00\x00'
                for pos, original, replacement in (
                    (0x199, 0xfed3, (-261) & 0xffff),
                    (0x1ac, 0x02f9, 0x400 + hook.index(b'\x21\x00\x00') + 1),
                    (0x1b5, 0x0311, 0x400 + len(hook) - 2),
                    (0x1c2, 0x02eb, 0x400),
                    (0x1c5, 0x0028, len(hook)),
                ):
                    assert int.from_bytes(program[pos:pos+2], 'little') == original
                    program[pos:pos+2] = replacement.to_bytes(2, 'little')
                program[0x300:0x300+len(hook)] = hook
            (work / name).write_bytes(program)
            files.append(work / name)
    for name in remove:
        subprocess.run([ctools, image, 'e', name], check=True)
    subprocess.run([ctools, image, 'p', *files], check=True)
    subprocess.run([ctools, image, 'c'], check=True)
    extracted = work / 'verify'
    extracted.mkdir()
    for file in files:
        name = file.name.lower()
        subprocess.run([ctools, image, 'g', name], cwd=extracted, check=True)
        if (extracted / name).read_bytes() != file.read_bytes():
            sys.exit(f'{name} changed during disk packaging')
    shutil.copyfile(system, output / system.name)
    with image.open('r+b') as disk:
        disk.write((root / 'build/1571.bin').read_bytes())
    image.replace(output.with_suffix('.d71'))

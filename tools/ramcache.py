"""Build explicit, capacity-bounded RAM-disk cache SUBMIT files for D81."""

N128 = '''PIP.COM SUBMIT.COM SETDEF.COM SETPTH10.COM TYPE.COM VDE.COM
TURBO.COM TURBO.MSG TURBO.OVR TURBOMSG.OVR MBASIC.COM CRCK.COM DIFF.COM'''.split()
M512 = '''PIP.COM SUBMIT.COM SETDEF.COM SETPTH10.COM TYPE.COM DIR.COM
ERASE.COM RENAME.COM SET.COM SHOW.COM DEVICE.COM DATE.COM DISKINFO.COM
VDE.COM TURBO.COM TURBO.MSG TURBO.OVR TURBOMSG.OVR
WS.COM WSMSGS.OVR WSOVLY1.OVR MBASIC.COM CRCK.COM GREP.COM WC.COM SORT.COM
PMARC.COM PMEXT.COM UNARC.COM UNZIP.COM UNARJ.COM UNZOO.COM
UUENCODE.COM UUDECODE.COM QTERM.COM INITACIA.COM DIFF.COM README.TXT'''.split()
BOOT_FILES = {'CPM+.SYS', 'CCP.COM', 'PROFILE.SUB', 'STARTZPM.COM',
              'ZINSTAL.ZPM', 'LOADSEG.COM', 'C128-XGR.Z3T'}
# Budget for the smallest supported volume, retaining useful workspace.
# REU_MOVE may reserve 64 KiB; the two M: budgets also accommodate that layout.
PROFILES = {'RAMN128.SUB': ('N', 1024, 114, N128),
            'RAM512.SUB': ('M', 2048, 416, M512),
            'RAMBIG.SUB': ('M', 4096, 832, None)}


def scripts(available):
    """available maps installed user-zero filenames to CP/M byte counts."""
    result = []
    for name, (drive, block, budget, selection) in PROFILES.items():
        names = ([n for n in selection if n in available] if selection is not None
                 else [n for n in available if n not in BOOT_FILES])
        # Bootstrap once from disk, including the full-toolkit profile.
        names.remove('PIP.COM')
        names.insert(0, 'PIP.COM')
        allocated = sum((available[n]+block-1)//block*block for n in names)
        if allocated > budget*1024:
            raise ValueError(f'{name} exceeds its {budget} KiB cache budget: {allocated} bytes')
        # USER 0 is a documented precondition. A: follows the boot device;
        # no physical IEC unit is hard-coded. Only the listed names are updated.
        lines = [f'A:PIP {drive}:=A:PIP.COM[ORW]']
        lines += [f'{drive}:PIP {drive}:=A:{n}[ORW]' for n in names[1:]]
        if 'SETPTH10.COM' in available:
            # SUBMIT turns $$$$ into the literal $$ (current drive/user).
            lines.append(f'{drive}:SETPTH10 /C {drive}0 $$$$ A0')
        lines.append(f'{drive}:SETDEF {drive}:,*,A:')
        result.append((name, ('\r\n'.join(lines)+'\r\n\x1a').encode('ascii')))
    return result

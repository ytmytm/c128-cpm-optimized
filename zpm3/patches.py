"""Install Simeon Cran ZPM3 edits in the private RunCPM build drive."""
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess

source = Path(__file__).resolve().parent
lookup_modes = ('lookup', 'burst', 'keep', 'stream', 'mfm', 'mfmdir', 'clean')
media_modes = ('media', 'ordered', 'walk', *lookup_modes)
modes = ('both', 'read', 'head', 'dir1', 'dir3', 'dir4', 'cpir', 'hash', 'combined', *media_modes)


def assemble(name, work, listings):
    drive = work / 'A/0'
    asm = (source / (name+'.ASM')).read_bytes()
    (drive / (name+'.ASM')).write_bytes(asm.replace(b'\n', b'\r\n') + b'\x1a')
    result = subprocess.run([source.parent/'build/RunCPM'], cwd=work,
                            input=f'mac {name} $pz-s\nexit\n'.encode(),
                            capture_output=True, timeout=30, check=True)
    for ext in ('.PRN', '.SYM'):
        shutil.copyfile(drive/(name+ext), listings/(name+ext))
    trace = result.stdout + b'\n' + (drive/(name+'.PRN')).read_bytes()
    if re.search(rb'(?im)^[A-Z?](?: +[+\t]|[0-9A-F]{4}[ +\t])|UNDEFINED SYMBOL|^ERROR:', trace):
        raise SystemExit(f'MAC failed. See {listings}/{name}.PRN')
    obj = drive/(name+'.HEX')
    obj.write_bytes(obj.read_bytes().split(b'\x1a')[0])
    binary = work/(name+'.bin')
    subprocess.run(['objcopy', '-I', 'ihex', '-O', 'binary', obj, binary], check=True)
    return binary.read_bytes()


def patch_spr(mode, work, listings):
    """Apply fixed offsets only to the two known SPR revisions."""
    drive = work / 'A/0'
    res = drive/'RESBDOS3.SPR'
    bnk = drive/'BNKBDOS3.SPR'
    resident = bytearray(res.read_bytes())
    banked = bytearray(bnk.read_bytes())
    if sha256(resident).hexdigest() != '8db1316df7ba3e3ccfd1e76113a6845164ee8a8b3af0bfc2b2c9c58a1ba991e9':
        raise SystemExit('Unexpected RESBDOS3.SPR revision')
    if sha256(banked).hexdigest() != '974711103bef5a74fbda0957fb313d7a219913f407082fd2b5cd49f6352ada1f':
        raise SystemExit('Unexpected BNKBDOS3.SPR revision')
    code = assemble('ZPATCH', work, listings)
    if len(code) != 0x2bd4:
        raise SystemExit('Unexpected ZPATCH layout')
    media = mode in media_modes
    if media or mode in ('hash', 'combined'):
        resident[0x45a:0x466] = code[0x45a:0x466]
    if media or mode in ('cpir', 'combined'):
        resident[0x1e9:0x1f1] = code[0x1e9:0x1f1]
    if media or mode in ('head', 'combined'):
        banked[0x2bd1:0x2bd4] = code[0x2bd1:0x2bd4]
    if mode == 'read':
        banked[0x1a7c:0x1a82] = code[0x1a7c:0x1a82]
        # Keep the LDA operand relocation and drop the old JC high byte.
        banked[0x3230] &= ~0x40
    if mode == 'both':
        banked[0x1acf:0x1ad1] = code[0x1acf:0x1ad1]
    res.write_bytes(resident)
    bnk.write_bytes(banked)
    return code


def patch_system(mode, work, listings, code):
    """Link the BIOS vectors and install the relocated banked BDOS routines."""
    if not __debug__:
        raise SystemExit('ZPM3 linked patch checks require Python assertions')
    drive = work / 'A/0'
    system = drive/'CPM+.SYS'
    # GENCPM stores linked 128-byte records in descending address order.
    # Resolve the cross-module calls only in the private system image.
    raw = system.read_bytes()
    def reverse_records(data):
        return b''.join(reversed([data[i:i+128] for i in range(0, len(data), 128)]))
    memory = bytearray(reverse_records(raw))
    bank = int(re.search(rb'BNKBDOS3 SPR +([0-9A-F]{4})', raw[:256])[1], 16)
    start = memory.index(bytes.fromhex('0f 10 11 13 16 17 1e 23 63 64 66 67 00')) - 0x2837
    def word(offset):
        return (bank + offset).to_bytes(2, 'little')
    assert memory[start:start+6] == b'SIMEON'
    assert memory[start+0xe11:start+0xe16] == b'\x3e\xff\x32' + word(0x2824)
    hook = start + 0x1e9c
    assert memory[hook:hook+3] == b'\xcc' + word(0x11bf)
    assert memory[start+0x11ba:start+0x11c4] == b'\x2a' + word(0x27f6) + b'\x18\x03\x2a' + word(0x27f4) + b'\x06\x01'
    # CXDISK emits two LHLD/RET pairs, three JPs and the linked entry.
    vectors = bytes.fromhex('2a e2 27 c9 2a f6 27 c9 c3 ba 11 c3 bf 11 c3 11 0e')
    assert memory.count(vectors) == 1
    table = memory.index(vectors)
    entry = memory[table+len(vectors):table+len(vectors)+2]
    pc = start + int.from_bytes(entry, 'little') - bank
    assert memory[pc:pc+3] == b'\xcd' + word(table-start)
    memory[hook+1:hook+3] = entry
    for index in (1, 5, 9, 12, 15):
        memory[table+index:table+index+2] = word(int.from_bytes(vectors[index:index+2], 'little'))
    if mode in ('mfm', 'mfmdir'):
        ro = table + len(vectors) + 2
        assert memory[ro:ro+3] == bytes.fromhex('c3 3e 11')
        assert memory[start+0xea:start+0xec] == word(0x113e)
        assert memory[start+0x113e:start+0x1147] == b'\x3a' + word(0x281f) + b'\x11' + word(0x27dc) + b'\xcd' + word(0x1dfa)
        memory[ro+1:ro+3] = word(0x113e)
    if mode == 'ordered' or mode in lookup_modes:
        # Three sorted, zero-terminated tables share this loop. CP B
        # returns NC with Z on equality and NZ on a larger entry.
        # SUB 1 wraps the terminator to FF, preserving a miss as NZ.
        assert memory[start+0x2837:start+0x284d] == bytes.fromhex(
            '0f 10 11 13 16 17 1e 23 63 64 66 67 00 14 15 21 22 28 00 10 12 00')
        pos = start + 0x116c
        assert memory[pos:pos+9] == bytes.fromhex('7e b8 c8 23 b7 20 f9 3c c9')
        memory[pos:pos+9] = code[0x116c:0x1175]
    if mode == 'walk' or mode in lookup_modes:
        # Assemble against this GENCPM address. Leave the existing
        # one-buffer path, relink and subsector accounting in place.
        (drive/'SYMBOLS.LIB').write_bytes(f'base equ 0{bank:04x}h\r\n\x1a'.encode())
        patch = assemble('ZWALK', work, listings)
        assert patch[:7] == b'\x11\0\0\xed\x53' + word(0x286e)
        pos = start + 0x2a20
        assert memory[pos:pos+7] == patch[:7] and len(patch) <= 0x6f
        memory[pos:pos+0x6f] = patch.ljust(0x6f, b'\0')
    system.write_bytes(reverse_records(memory))

"""1571 MFM application images. Allocation blocks are 2 KiB in all three DPBs."""

def layout(fmt):
    if fmt == 'ibm':
        # The second side runs from cylinder 39 down to cylinder 0.
        return 2048, [8192*(t if t < 40 else 79-t) + 4096*(t >= 40)
                      for t in range(1, 80)]
    return 4096, list(range(5120 if fmt == 'kaypro' else 0, 409600, 5120))


def pack_mfm(fmt, files):
    directory, tracks = layout(fmt)
    size = 4096 if fmt == 'ibm' else 5120
    data = bytearray([229]) * (len(tracks)*size)
    pos, block = 0, directory//2048
    for name, content in files:
        stem, ext = name.split('.')
        for start in range(0, len(content), 32768):
            chunk = content[start:start+32768]
            count = (len(chunk)+2047)//2048
            extent, records = divmod((len(chunk)-1)//128, 128)
            assert pos < directory and (block+count)*2048 <= len(data)
            data[pos:pos+32] = (f'\0{stem:8}{ext:3}'.encode()
                + bytes([start//16384+extent, 0, 0, records+1])
                + bytes(range(block, block+count)).ljust(16, b'\0'))
            data[block*2048:block*2048+len(chunk)] = chunk
            block += count
            pos += 32
    image = bytearray([229])*819200
    for i, offset in enumerate(tracks):
        image[offset:offset+size] = data[i*size:(i+1)*size]
    return image


def read_mfm(fmt, image, name):
    directory, tracks = layout(fmt)
    size = 4096 if fmt == 'ibm' else 5120
    data = b''.join(image[t:t+size] for t in tracks)
    stem, ext = name.split('.')
    chunks = {}
    for pos in range(0, directory, 32):
        entry = data[pos:pos+32]
        if bytes(x & 127 for x in entry[:12]) != f'\0{stem:8}{ext:3}'.encode():
            continue
        records = (entry[12] % 2)*128 + entry[15]
        chunks[entry[12]//2] = b''.join(data[b*2048:(b+1)*2048] for b in entry[16:] if b)[:128*records]
    assert chunks, name
    return b''.join(chunks[i] for i in range(len(chunks)))


def menu(fmt, system):
    import re
    match, = re.finditer(rb'\xcd..\x04\x28\xfa\x05\x78\xfe\x01\x20\x16\x79\xe6\x04\x28\x02\x3e\x80\x32..\xcd(..)', system, re.S)
    pc = int.from_bytes(match[1], 'little') - 0x73
    choice = []
    if fmt != 'maxi':  # Maxi is the only match. KayPro IV is first, IBM-8 DS second.
        choice = [f'break {pc:04x}', 'g']
        if fmt == 'ibm':
            choice += ['bank ram', '> fd5f 63 fd 65 fd 56 00', 'g']
        choice += ['delete', 'bank vdc', 'bsave "choice48" 0 0000 07cf', 'bank ram',
                   '> fd5f 63 fd 65 fd 01 04', 'bank cpu']
    return choice

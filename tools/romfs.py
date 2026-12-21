"""Розпакувати RomFS (і ExeFS) з розшифрованого .3ds (NCSD, NoCrypto): romfs.py ROM.3ds OUTDIR"""
import struct, sys, os
from pathlib import Path

def main(rom, out):
    f = open(rom, 'rb'); h = f.read(0x200)
    if h[0x100:0x104] == b'NCCH': base = 0  # окремий .cxi/.app (оновлення з GodMode9)
    else:
        assert h[0x100:0x104] == b'NCSD'
        base = struct.unpack('<I', h[0x120:0x124])[0] * 0x200
    f.seek(base); n = f.read(0x200)
    assert n[0x100:0x104] == b'NCCH' and n[0x18F] & 4, 'дамп зашифрований: у GodMode9 вибери розшифрований (decrypted) .3ds'
    print('title', n[0x118:0x120][::-1].hex(), 'ver', struct.unpack('<H', n[0x112:0x114])[0])
    out = Path(out)
    eo, el = (x * 0x200 for x in struct.unpack('<II', n[0x1A0:0x1A8]))
    f.seek(base + eo); ex = f.read(el)
    for i in range(10 if el else 0):  # системні архіви без ExeFS
        name, o, l = struct.unpack('<8sII', ex[i*16:i*16+16])
        name = name.rstrip(b'\0').decode()
        if name:
            (out / 'exefs').mkdir(parents=True, exist_ok=True)
            (out / 'exefs' / name).write_bytes(ex[0x200 + o:0x200 + o + l])
    ro, rl = (x * 0x200 for x in struct.unpack('<II', n[0x1B0:0x1B8]))
    f.seek(base + ro); iv = f.read(0x60)
    assert iv[:4] == b'IVFC'
    # level 3 lies after the IVFC header (master hash), aligned to its block size
    master = struct.unpack('<I', iv[0x08:0x0C])[0]
    l3bs = 1 << struct.unpack('<I', iv[0x4C:0x50])[0]
    l3 = base + ro + ((0x60 + master + l3bs - 1) // l3bs) * l3bs
    f.seek(l3); hd = struct.unpack('<10I', f.read(40))
    _, dho, dhl, dmo, dml, fho, fhl, fmo, fml, fdo = hd
    f.seek(l3 + dmo); dm = f.read(dml)
    f.seek(l3 + fmo); fm = f.read(fml)
    cnt = 0
    def walk_dir(off, path):
        nonlocal cnt
        parent, sib, child, file, nxt, nl = struct.unpack('<6I', dm[off:off+24])
        fo = file
        while fo != 0xFFFFFFFF:
            p, s, do, dl, _nx, fnl = struct.unpack('<IIQQII', fm[fo:fo+32])
            name = fm[fo+32:fo+32+fnl].decode('utf-16le')
            dst = out / 'romfs' / path / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            f.seek(l3 + fdo + do); dst.write_bytes(f.read(dl)); cnt += 1
            fo = s
        c = child
        while c != 0xFFFFFFFF:
            cnl = struct.unpack('<I', dm[c+20:c+24])[0]
            walk_dir(c, Path(path) / dm[c+24:c+24+cnl].decode('utf-16le'))
            c = struct.unpack('<I', dm[c+4:c+8])[0]
    walk_dir(0, Path(''))
    print('files', cnt)

if __name__ == '__main__':
    main(*sys.argv[1:3])

#!/usr/bin/env python3
"""Build code.ips: Tomodachi Life EUR loads rom:/font/cbf_std.bcfnt instead of the shared font.

  python3 build.py [code.bin] [out.ips]
  defaults: ../../work/upd/code.bin (update 0004000E0008C400)  ->  ./code.ips

Luma applies code.ips to the code that runs: with the update installed that is the update's
code, so the IPS must match it (a base-game IPS crashed there, 2026-12-16). VERSIONS holds both;
the version is picked by the bytes at the patch site. The other way round crashes too: update IPS on a
cartridge without the update (prefetch abort at 0x852f00, dump 2026-12-22), so the base has its own file:
  python3 build.py ../../work/orig/code.bin ./code_base.ips

Install: SD:/luma/titles/000400000008C400/code.ips  +  .../romfs/font/cbf_std.bcfnt (CFNT v3).
IPS offsets are relative to code.bin start (load address 0x100000). See hook.s for the RE notes.
"""
import os, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
BIN = '/opt/devkitpro/devkitARM/bin/arm-none-eabi-'
BASE = 0x100000
LF_ROOM = 0x200             # word chain hook: still ~2x Luma's measured payload
LUMA_ROOM = 0x300           # Luma payload ~0x110 B + path fallback; keep 0x300 free
SITE_ORIG = 0xE5912004     # ldr r2,[r1,#4]  ->  bl hook_font
# SITE, CAVE..CAVE_END (zero padding after .text) and the hook's callees, per game version.
# CAVE sits at the END of the padding: Luma's LayeredFS writes its romfsredir payload (~0x110 B)
# at the START of it (textSize) after applying code.ips, and overwrote a hook placed there
# (crash 2026-12-16: bl into Luma's payload). LUMA_ROOM keeps that start free.
# Update addresses: found by masked byte signatures of the base functions, bodies compared.
VERSIONS = {
    'base':   dict(SITE=0x1042ec, CAVE=0x851f00, CAVE_END=0x852000, TEXT_END=0x851514, FS_TryOpenFile=0x19b11c,
                   FS_TryGetSize=0x18cfcc, FS_TryRead=0x183cac, FS_Close=0x183bb4, Heap_Alloc=0x129810,
                   LF=0x4ce908, SING=0x4a5228, Sing=0x7422d4, SUNG=0x741c58, SUNG_END=0x741f8c, UPPER=0x3dfd88),
    'update': dict(SITE=0x1042f0, CAVE=0x852f00, CAVE_END=0x853000, TEXT_END=0x852b54, FS_TryOpenFile=0x19b214,
                   FS_TryGetSize=0x18d0c4, FS_TryRead=0x183da4, FS_Close=0x183cac, Heap_Alloc=0x129904,
                   LF=0x4cf79c, SING=0x4a5ff0, Sing=0x743504, SUNG=0x742e88, SUNG_END=0x7431bc, UPPER=0x3e0308),
}
# Word chain fix (lf.s): original words at LF..LF+0x68 and what goes there.
LF_ORIG = bytes.fromhex('b010dde1412041e2190052e3200000 8a'.replace(' ', ''))  # ldrh r1,[sp]; sub r2,r1,#0x41; cmp; bhi
UPPER_ORIG = bytes.fromhex('433e41e2210053e30600008a013b41e24f3053e230109f05f5ffff0a')
NOP, MOV_R0_R1 = struct.pack('<I', 0xE320F000), struct.pack('<I', 0xE1A00001)


def assemble(v, src='hook.s', at=None, entry='hook_font', sym=None):
    with tempfile.TemporaryDirectory() as t:
        o, elf, raw = (os.path.join(t, n) for n in ('hook.o', 'hook.elf', 'hook.bin'))
        syms = [a for k in ('FS_TryOpenFile', 'FS_TryGetSize', 'FS_TryRead', 'FS_Close', 'Heap_Alloc')
                for a in ('--defsym', '%s=%#x' % (k, v[k]))]
        if 'UPPER' in v: syms += ['--defsym', 'NONE=%#x' % (v['UPPER'] + 0x28)]
        if 'Sing' in v: syms += ['--defsym', 'Sing=%#x' % v['Sing']]
        subprocess.run([BIN + 'as', '-mcpu=mpcore', *syms, '-o', o, os.path.join(HERE, src)], check=True)
        subprocess.run([BIN + 'ld', '-Ttext=%#x' % (at or v['CAVE']), '-e', entry, '-o', elf, o], check=True)
        subprocess.run([BIN + 'objcopy', '-O', 'binary', '-j', '.text', elf, raw], check=True)
        if sym:
            nm = subprocess.run([BIN + 'nm', elf], check=True, capture_output=True, text=True).stdout
            return open(raw, 'rb').read(), next(int(l.split()[0], 16) for l in nm.splitlines() if l.endswith(' ' + sym))
        return open(raw, 'rb').read()


def bl(src, dst):
    off = (dst - (src + 8)) >> 2
    assert -(1 << 23) <= off < (1 << 23)
    return struct.pack('<I', 0xEB000000 | (off & 0xFFFFFF))


def ips(records):
    out = bytearray(b'PATCH')
    for off, data in records:
        assert off < 1 << 24 and len(data) < 1 << 16 and off != 0x454F46  # 'EOF'
        out += off.to_bytes(3, 'big') + len(data).to_bytes(2, 'big') + data
    return bytes(out + b'EOF')


def apply_ips(code, patch):
    code, i = bytearray(code), 5
    while patch[i:i + 3] != b'EOF':
        off = int.from_bytes(patch[i:i + 3], 'big'); n = int.from_bytes(patch[i + 3:i + 5], 'big')
        code[off:off + n] = patch[i + 5:i + 5 + n]; i += 5 + n
    return bytes(code)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'work/upd/code.bin')
    dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'code.ips')
    code = open(src, 'rb').read()
    # guards: right binary, cave still empty
    ver = [k for k, v in VERSIONS.items() if struct.unpack_from('<I', code, v['SITE'] - BASE)[0] == SITE_ORIG]
    assert len(ver) == 1, 'patch site differs: unknown code.bin'
    v = VERSIONS[ver[0]]; SITE, CAVE, CAVE_END = v['SITE'], v['CAVE'], v['CAVE_END']
    hook = assemble(v)
    assert CAVE + len(hook) <= CAVE_END, 'hook too big for the cave'
    assert CAVE - v['TEXT_END'] >= LUMA_ROOM, "hook would overlap Luma's LayeredFS payload"
    assert code[v['TEXT_END'] - BASE:CAVE_END - BASE] == bytes(CAVE_END - v['TEXT_END']), 'padding not empty'
    assert code[CAVE - BASE:CAVE - BASE + len(hook)] == bytes(len(hook)), 'cave not empty'
    recs = [(SITE - BASE, bl(SITE, CAVE)), (CAVE - BASE, hook)]
    if 'LF' in v:  # word chain: hook right below the font hook; Luma keeps >= LF_ROOM at the start
        LF, n = v['LF'], len(assemble(v, 'lf.s', CAVE, 'hook_lf'))
        at = (CAVE - n) & ~7
        lf = assemble(v, 'lf.s', at, 'hook_lf')
        assert at - v['TEXT_END'] >= LF_ROOM, 'lf hook too big: %d B' % len(lf)
        assert code[LF - BASE:LF - BASE + 16] == LF_ORIG, 'word chain site differs'
        assert code[LF + 0x60 - BASE:LF + 0x68 - BASE] == bytes.fromhex('b20051e1410040e2'), 'word chain site 2 differs'
        recs += [(at - BASE, lf), (LF - BASE, bl(LF, at) + NOP), (LF + 0x10 - BASE, NOP * 7),
                 (LF + 0x60 - BASE, MOV_R0_R1 + NOP)]
        S, F, E = v['SING'], v['SUNG'], v['SUNG_END']  # songs: sing.s replaces the body of the char filter
        sing, entry = assemble(v, 'sing.s', F, 'hook_sing', 'hook_sing')
        assert len(sing) <= E - F, 'sing hook too big: %d B' % len(sing)
        assert code[S - BASE:S - BASE + 4] == bl(S, v['Sing']), 'song site differs'
        assert code[F - BASE:F - BASE + 8] == bytes.fromhex('70402de90040a0e1'), 'char filter differs'
        recs += [(F - BASE, sing), (S - BASE, bl(S, entry))]
        U = v['UPPER']; up = assemble(v, 'upper.s', U, 'upper')  # capital я і ї є ґ
        assert len(up) == 28 and code[U - BASE:U - BASE + 28] == UPPER_ORIG, 'to_upper differs'
        recs += [(U - BASE, up)]
        print('sing hook %d bytes at %#x (room %d)' % (len(sing), F, E - F))
        print('lf hook %d bytes at %#x (free to %#x)' % (len(lf), at, CAVE))
    patch = ips(recs)
    # self-check: patched site branches to the cave, cave holds the hook
    p = apply_ips(code, patch)
    w = struct.unpack_from('<I', p, SITE - BASE)[0]
    assert w >> 24 == 0xEB and SITE + 8 + (((w & 0xFFFFFF) ^ 0x800000) - 0x800000) * 4 == CAVE
    assert p[CAVE - BASE:CAVE - BASE + len(hook)] == hook and len(p) == len(code)
    assert 'rom:/font/cbf_std.bcfnt'.encode('utf-16le') in hook
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(patch)
    print(ver[0], end=' ')
    print('%s: %d bytes, hook %d bytes at %#x (cave free to %#x)' % (dst, len(patch), len(hook), CAVE, CAVE_END))


if __name__ == '__main__':
    main()

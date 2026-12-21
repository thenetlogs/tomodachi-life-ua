"""BCLIM (3DS layout image) <-> PIL RGBA. Лише нестиснені формати (ETC1 у мовних текстурах гри нема).
Пікселі: тайли 8x8, усередині — Z-порядок (Morton); рядки тайлів знизу вгору не перевертаються,
рядок 0 — верх картинки; вирівнювання до степеня 2 — справа й знизу."""
import struct
from PIL import Image

# код CLIM -> (назва, біт на піксель)
FMT = {0: ('L8', 8), 1: ('A8', 8), 2: ('LA4', 8), 3: ('LA8', 16), 5: ('RGB565', 16), 6: ('RGB8', 24),
       7: ('RGBA5551', 16), 8: ('RGBA4', 16), 9: ('RGBA8', 32), 12: ('L4', 4), 13: ('A4', 4)}


def _morton(n=8):
    o = []
    for i in range(n * n):
        x = y = 0
        for b in range(3):
            x |= ((i >> (2 * b)) & 1) << b
            y |= ((i >> (2 * b + 1)) & 1) << b
        o.append((x, y))
    return o


MORTON = _morton()


def pot(n):
    p = 8
    while p < n: p *= 2
    return p


def info(d):
    h = d[-0x28:]
    assert h[:4] == b'CLIM', h[:4]
    w, hh, f = struct.unpack('<HHI', d[-0x14 + 8:-0x14 + 16])
    return w, hh, f


def _dec_px(f, raw, i):
    n, bpp = FMT[f]
    if bpp == 4:
        v = raw[i // 2] >> (4 * (i & 1)) & 15; v = v * 17
        return (255, 255, 255, v) if n == 'A4' else (v, v, v, 255)
    k = bpp // 8; b = raw[i * k:(i + 1) * k]
    if n == 'L8': return (b[0],) * 3 + (255,)
    if n == 'A8': return (255, 255, 255, b[0])
    if n == 'LA4': l = (b[0] >> 4) * 17; return (l, l, l, (b[0] & 15) * 17)
    if n == 'LA8': return (b[1], b[1], b[1], b[0])
    if n == 'RGB8': return (b[2], b[1], b[0], 255)
    if n == 'RGBA8': return (b[3], b[2], b[1], b[0])
    v = b[0] | b[1] << 8
    if n == 'RGB565': return ((v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31, 255)
    if n == 'RGBA5551': return ((v >> 11) * 255 // 31, (v >> 6 & 31) * 255 // 31, (v >> 1 & 31) * 255 // 31, (v & 1) * 255)
    if n == 'RGBA4': return ((v >> 12) * 17, (v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17)


def _enc_px(f, p):
    n, bpp = FMT[f]; r, g, b, a = p
    l = (r * 299 + g * 587 + b * 114) // 1000
    if n == 'L8': return bytes([l])
    if n == 'A8': return bytes([a])
    if n == 'LA4': return bytes([(l // 17) << 4 | a // 17])
    if n == 'LA8': return bytes([a, l])
    if n == 'RGB8': return bytes([b, g, r])
    if n == 'RGBA8': return bytes([a, b, g, r])
    if n == 'RGB565': v = (r * 31 // 255) << 11 | (g * 63 // 255) << 5 | b * 31 // 255
    elif n == 'RGBA5551': v = (r * 31 // 255) << 11 | (g * 31 // 255) << 6 | (b * 31 // 255) << 1 | (a > 127)
    elif n == 'RGBA4': v = (r // 17) << 12 | (g // 17) << 8 | (b // 17) << 4 | a // 17
    return struct.pack('<H', v)


def _blank(f, W, H, img):  # старі пікселі (поза картинкою) у новому форматі
    px = img.load(); return b''.join(_enc_px(f, px[x, y]) for x, y in _order(W, H))


def _order(W, H):
    for ty in range(0, H, 8):
        for tx in range(0, W, 8):
            for x, y in MORTON:
                yield tx + x, ty + y


def decode(d, full=False):
    w, h, f = info(d); W, H = pot(w), pot(h)
    img = Image.new('RGBA', (W, H))
    px = img.load()
    for i, (x, y) in enumerate(_order(W, H)):
        px[x, y] = _dec_px(f, d, i)
    return img if full else img.crop((0, 0, w, h))


def encode(img, orig, fmt=None):
    """Нові пікселі в обгортці orig (той самий розмір і футер). fmt='RGBA8' — інший формат (футер переписується)."""
    w, h, f = info(orig); W, H = pot(w), pot(h)
    if fmt and fmt != FMT[f][0]:  # напр. RGBA4 -> RGBA8: повний колір без 4-бітних сходинок
        nf = next(k for k, v in FMT.items() if v[0] == fmt); size = W * H * FMT[nf][1] // 8
        ft = bytearray(orig[-0x28:]); struct.pack_into('<I', ft, 0x0C, size + 0x28); struct.pack_into('<I', ft, 0x20, nf); struct.pack_into('<I', ft, 0x24, size)
        orig = _blank(nf, W, H, decode(orig, full=True)) + bytes(ft)
        w, h, f = info(orig)
    assert img.size == (w, h), (img.size, (w, h))
    full = decode(orig, full=True); full.paste(img.convert('RGBA'), (0, 0)); px = full.load()   # поза картинкою — як було
    n, bpp = FMT[f]
    if bpp == 4:
        out = bytearray(W * H // 2)
        for i, (x, y) in enumerate(_order(W, H)):
            r, g, b, a = px[x, y]
            v = a // 17 if n == 'A4' else ((r * 299 + g * 587 + b * 114) // 1000) // 17
            out[i // 2] |= v << (4 * (i & 1))
    else:
        out = b''.join(_enc_px(f, px[x, y]) for x, y in _order(W, H))
    body = len(orig) - 0x28
    assert len(out) == body, (len(out), body)
    return bytes(out) + orig[-0x28:]


if __name__ == '__main__':
    import sys, lz, darc
    from pathlib import Path
    R = Path(__file__).resolve().parent.parent / 'work/orig/romfs/layout'
    n = 0
    for f in sorted(R.glob('*.ge')):
        for p, d in darc.parse(lz.dec(f.read_bytes())):
            if p.endswith('.bclim') and info(d)[2] in FMT:
                im = decode(d)
                assert encode(im, d) == d or FMT[info(d)[2]][0] in ('RGB565', 'RGBA5551'), (f.name, p)
                n += 1
    print('roundtrip ok', n)

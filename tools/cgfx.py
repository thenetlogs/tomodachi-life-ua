"""Текстури в 3D-моделях CGFX (model/*/*.bin.<мова> після LZ): перелік, декодування, заміна на місці (той самий розмір і формат).
textures(d) -> [{name, w, h, fmt, off, size, mips}]; decode(d, t) -> PIL RGBA. python3 cgfx.py -> work/gfx/model/<файл>__<текстура>.<мова>.png лише ті, що різні між мовами"""
import re, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image

FMT = ['RGBA8', 'RGB8', 'RGBA5551', 'RGB565', 'RGBA4', 'LA8', 'HILO8', 'L8', 'A8', 'LA4', 'L4', 'A4', 'ETC1', 'ETC1A4']
BPP = dict(zip(FMT, (32, 24, 16, 16, 16, 16, 16, 8, 8, 8, 4, 4, 4, 8)))
MOD = np.array([[2, 8], [5, 17], [9, 29], [13, 42], [18, 60], [24, 80], [33, 106], [47, 183]])
MORT = [(sum(((i >> 2 * b) & 1) << b for b in range(3)), sum(((i >> 2 * b + 1) & 1) << b for b in range(3))) for i in range(64)]


def textures(d):
    out = []
    for m in re.finditer(b'TXOB', d):
        o = m.start(); u = lambda k: struct.unpack_from('<I', d, o + k)[0]
        if struct.unpack_from('<I', d, o - 4)[0] != 0x20000011: continue  # лише самі текстури, не посилання
        n = o + 8 + u(8); name = d[n:d.index(b'\0', n)].decode()
        h, w, mips, fmt = u(20), u(24), u(36), u(48); size, off = u(64), o + 68 + u(68)
        out.append(dict(name=name, w=w, h=h, fmt=FMT[fmt], mips=mips, size=size, off=off))
    return out


def _etc_block(v):
    """8 байтів ETC1 (u64 LE) -> 4×4×3"""
    diff, flip = v >> 33 & 1, v >> 32 & 1; b = np.zeros((2, 3), int)
    for c, s in enumerate((56, 48, 40)):
        x = v >> s & 255
        if diff:
            a = x >> 3; e = x & 7; e -= 8 * (e > 3); k = (a + e) & 31; b[0, c] = a << 3 | a >> 2; b[1, c] = k << 3 | k >> 2
        else: b[0, c] = (x >> 4) * 17; b[1, c] = (x & 15) * 17
    t = (v >> 37 & 7, v >> 34 & 7); px = np.zeros((4, 4, 3), int)
    for x in range(4):
        for y in range(4):
            i = x * 4 + y; s = (y if flip else x) >= 2; m = MOD[t[s]][v >> i & 1] * (-1 if v >> 16 + i & 1 else 1); px[y, x] = b[int(s)] + m
    return px.clip(0, 255)


def decode(d, t):
    W, H, f = t['w'], t['h'], t['fmt']; raw = d[t['off']:]; a = np.zeros((H, W, 4), np.uint8); p = 0
    for ty in range(0, H, 8):
        for tx in range(0, W, 8):
            if f.startswith('ETC1'):
                for by, bx in ((0, 0), (0, 4), (4, 0), (4, 4)):
                    al = np.full((4, 4), 255)
                    if f == 'ETC1A4':
                        q = int.from_bytes(raw[p:p + 8], 'little'); p += 8
                        for i in range(16): al[i % 4, i // 4] = (q >> 4 * i & 15) * 17
                    a[ty + by:ty + by + 4, tx + bx:tx + bx + 4] = np.dstack([_etc_block(int.from_bytes(raw[p:p + 8], 'little')), al]); p += 8
                continue
            for i, (x, y) in enumerate(MORT):
                b = BPP[f]
                if b == 4: v = raw[p + i // 2] >> 4 * (i & 1) & 15
                else: v = int.from_bytes(raw[p + i * b // 8:p + (i + 1) * b // 8], 'little')
                a[ty + y, tx + x] = px(f, v)
            p += 8 * b
    return Image.fromarray(a, 'RGBA')


def px(f, v):
    if f == 'RGBA8': return v >> 24, v >> 16 & 255, v >> 8 & 255, v & 255
    if f == 'RGB8': return v >> 16, v >> 8 & 255, v & 255, 255
    if f == 'RGBA5551': return *((v >> s & 31) * 255 // 31 for s in (11, 6, 1)), (v & 1) * 255
    if f == 'RGB565': return (v >> 11) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31, 255
    if f == 'RGBA4': return tuple((v >> s & 15) * 17 for s in (12, 8, 4, 0))
    if f == 'LA8': return v >> 8, v >> 8, v >> 8, v & 255
    if f == 'HILO8': return v >> 8, v & 255, 0, 255
    if f == 'L8': return v, v, v, 255
    if f == 'A8': return 255, 255, 255, v
    if f == 'LA4': return (v >> 4) * 17, (v >> 4) * 17, (v >> 4) * 17, (v & 15) * 17
    if f == 'L4': return v * 17, v * 17, v * 17, 255
    return 255, 255, 255, v * 17


def _etc_enc(px4):
    """4×4×3 -> u64 ETC1 (найменша квадратична похибка: обидва поділи, обидва режими, база ±1 рівень яскравості)"""
    px4 = px4.astype(int); best = None
    for flip in (0, 1):
        hs = (px4[:2], px4[2:]) if flip else (px4[:, :2], px4[:, 2:])
        def half(h, bits):  # найкраща база в сітці bits, таблиця, індекси
            r = None; q = (1 << bits) - 1; c0 = np.round(h.reshape(-1, 3).mean(0) * q / 255).astype(int); ex = (lambda c: c << 3 | c >> 2) if bits == 5 else (lambda c: c * 17)
            for dl in (-1, 0, 1):
                c = (c0 + dl).clip(0, q); v = (ex(c) + MODS[:, :, None]).clip(0, 255)  # 8×4×3
                e = ((h[None, :, :, None] - v[:, None, None]) ** 2).sum(-1); k = e.argmin(-1); err = np.take_along_axis(e, k[..., None], -1).sum((1, 2, 3)); t = int(err.argmin())
                if r is None or err[t] < r[0]: r = (err[t], c, t, k[t])
            return r
        A5, B5 = half(hs[0], 5), half(hs[1], 5); d = B5[1] - A5[1]; opts = []
        if (d >= -4).all() and (d <= 3).all(): opts.append((1, A5, B5))
        opts.append((0, half(hs[0], 4), half(hs[1], 4)))
        for diff, a, b in opts:
            if best is None or a[0] + b[0] < best[0]: best = (a[0] + b[0], flip, diff, a, b)
    _, flip, diff, a, b = best; v = diff << 33 | flip << 32 | a[2] << 37 | b[2] << 34
    for c, s in enumerate((56, 48, 40)): v |= (int(a[1][c]) << 3 | (int(b[1][c] - a[1][c]) & 7) if diff else int(a[1][c]) << 4 | int(b[1][c])) << s
    idx = np.concatenate([a[3], b[3]], 0 if flip else 1)
    for x in range(4):
        for y in range(4): k = int(idx[y, x]); i = x * 4 + y; v |= (k & 1) << i | (k >> 1) << 16 + i
    return v


def _etc_hq(px4, al):
    """Як _etc_enc, але база підбирається уточненням з багатьох стартів і сусідів, пари половин — спільно, прозорі пікселі не рахуються (вага = альфа). Повільніше (~10 мс/блок)."""
    px4 = px4.astype(np.float32); best = None; NB = np.stack(np.meshgrid(*[[-1, 0, 1]] * 3), -1).reshape(-1, 3); W4 = np.maximum(al.astype(np.float32), 1) / 255
    for flip in (0, 1):
        sl = ((slice(0, 2), slice(None)), (slice(2, 4), slice(None))) if flip else ((slice(None), slice(0, 2)), (slice(None), slice(2, 4)))
        def cands(q, bits):  # -> похибки, бази, таблиці, індекси (кращі перші)
            h = px4[q].reshape(8, 3); w = W4[q].reshape(8); n = (1 << bits) - 1; ex = (lambda c: c << 3 | c >> 2) if bits == 5 else (lambda c: c * 17); mu = (h * w[:, None]).sum(0) / w.sum()
            st = np.concatenate([mu + np.arange(-120, 121, 30)[:, None], h]).astype(np.float32); T_ = np.repeat(np.arange(8), len(st)); c = np.tile(st, (8, 1)); md = MODS[T_].astype(np.float32)  # N×4
            for _ in range(3):
                v = (c[:, None] + md[..., None]).clip(0, 255); k = ((h[None, :, None] - v[:, None]) ** 2).sum(-1).argmin(-1); m = np.take_along_axis(md, k, 1)  # N×8
                # канал, що впирається в 0/255, базу не тягне
                u = c[:, None] + m[..., None]; ok = ~(((u > 255) & (h[None] >= 250)) | ((u < 0) & (h[None] <= 5))) * w[None, :, None]; c = np.where(ok.sum(1) > 0, ((h[None] - m[..., None]) * ok).sum(1) / np.maximum(ok.sum(1), 1e-6), c).clip(0, 255)
            cq = np.round(c * n / 255).astype(int); al_ = np.unique(np.c_[(cq[:, None] + NB[None]).clip(0, n).reshape(-1, 3), np.repeat(T_, 27)], axis=0); b, tt = al_[:, :3], al_[:, 3]
            v = (ex(b)[:, None] + MODS[tt][..., None]).clip(0, 255); e = ((h[None, :, None] - v[:, None]) ** 2).sum(-1); k = e.argmin(-1); err = (np.take_along_axis(e, k[..., None], -1)[..., 0] * w).sum(1); o = err.argsort()[:300]; return err[o], b[o], tt[o], k[o]
        for diff, bits in ((1, 5), (0, 4)):
            A, B = cands(sl[0], bits), cands(sl[1], bits); E = A[0][:, None] + B[0][None]
            if diff: D = B[1][None] - A[1][:, None]; E = np.where(((D >= -4) & (D <= 3)).all(-1), E, np.inf)
            i, j = np.unravel_index(E.argmin(), E.shape)
            if best is None or E[i, j] < best[0]: best = (E[i, j], flip, diff, A[1][i], B[1][j], int(A[2][i]), int(B[2][j]), A[3][i], B[3][j])
    _, flip, diff, a, b, ta, tb, ka, kb = best; v = diff << 33 | flip << 32 | ta << 37 | tb << 34
    for c, s in enumerate((56, 48, 40)): v |= (int(a[c]) << 3 | (int(b[c] - a[c]) & 7) if diff else int(a[c]) << 4 | int(b[c])) << s
    sh = (2, 4) if flip else (4, 2); idx = np.concatenate([ka.reshape(sh), kb.reshape(sh)], 0 if flip else 1)
    for x in range(4):
        for y in range(4): k = int(idx[y, x]); i = x * 4 + y; v |= (k & 1) << i | (k >> 1) << 16 + i
    return v


MODS = np.stack([MOD[:, 0], MOD[:, 1], -MOD[:, 0], -MOD[:, 1]], 1)


def enc_px(f, p):
    r, g, b, a = (int(v) for v in p); l = (r * 299 + g * 587 + b * 114) // 1000; q = lambda v, m: (v * m + 127) // 255
    if f == 'LA8': return l << 8 | a
    if f == 'RGBA4': return q(r, 15) << 12 | q(g, 15) << 8 | q(b, 15) << 4 | q(a, 15)
    if f == 'RGB565': return q(r, 31) << 11 | q(g, 63) << 5 | q(b, 31)
    raise ValueError(f)


def encode(d, t, img, hq=False):
    """Нова текстура на місці старої. Тайли, де картинка не змінилась, лишаються байт у байт; дрібніші рівні (mips) — зменшена копія."""
    out = bytearray(d); off = t['off']; W, H, f = t['w'], t['h'], t['fmt']; new = img.convert('RGBA')
    for lv in range(t['mips']):
        w, h = W >> lv, H >> lv; tt = dict(t, w=w, h=h, off=off); old = np.array(decode(d, tt)); a = np.array(new if lv == 0 else new.resize((w, h), Image.BOX))
        if lv: base = np.array(decode(d, t).resize((w, h), Image.BOX)).astype(int); same = (np.abs(base - a) <= 1).all(-1); a = np.where(same[..., None], old, a)
        p = off
        for ty in range(0, h, 8):
            for tx in range(0, w, 8):
                if f.startswith('ETC1'):
                    for by, bx in ((0, 0), (0, 4), (4, 0), (4, 4)):
                        s = (slice(ty + by, ty + by + 4), slice(tx + bx, tx + bx + 4)); ch = (a[s] != old[s]).any()
                        if f == 'ETC1A4':
                            if ch: q = 0; al = a[s][..., 3]; q = sum(((int(al[i % 4, i // 4]) + 8) // 17) << 4 * i for i in range(16)); out[p:p + 8] = q.to_bytes(8, 'little')
                            p += 8
                        if ch: out[p:p + 8] = (_etc_hq(a[s][..., :3], a[s][..., 3]) if hq else _etc_enc(a[s][..., :3])).to_bytes(8, 'little')
                        p += 8
                    continue
                k = BPP[f] // 8
                for x, y in MORT:
                    if (a[ty + y, tx + x] != old[ty + y, tx + x]).any(): out[p:p + k] = enc_px(f, a[ty + y, tx + x]).to_bytes(k, 'little')
                    p += k
        off = p
    return bytes(out)


if __name__ == '__main__':
    import lz
    R = Path(__file__).resolve().parent.parent / 'work'; O = R / 'gfx/model'; O.mkdir(exist_ok=True)
    for g in sorted((R / 'orig/romfs/model').glob('*/*.ge')):
        D = {l: lz.dec(p.read_bytes()) for l in ('ge', 'en', 'fr', 'it', 'sp', 'du') if (p := g.with_suffix('.' + l)).exists()}
        T = {l: {t['name']: t for t in textures(d)} for l, d in D.items()}
        for n, t in T['ge'].items():
            body = lambda l: D[l][T[l][n]['off']:T[l][n]['off'] + T[l][n]['size']] if n in T[l] else None
            if all(body(l) == body('ge') for l in D): continue
            print(g.name, n, t['w'], t['h'], t['fmt'], 'mips', t['mips'], 'size', t['size'], flush=True)
            for l in D:
                if n in T[l]: decode(D[l], T[l][n]).save(O / f'{g.name.split("_LZ")[0]}__{n}.{l}.png')

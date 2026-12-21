"""Логотип «Томодачі Лайф» (титулка, layout_title): літери Т о м о а і — силуети оригіналу, Д Ч Л й ф — власні контури тієї ж ваги.
python3 gfx_logo.py -> work/gfx/title__Title_*~Own-1.uk.png + цілий логотип logo.{de,uk}.png"""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import bclim, darc, lz

ROOT = Path(__file__).resolve().parent.parent; G = ROOT / 'work/gfx'; K = 8
_a = dict(darc.parse(lz.dec((ROOT / 'work/orig/romfs/layout/layout_title_LZ.bin.ge').read_bytes())))
T = lambda n: np.array(bclim.decode(_a[f'/./timg/{n}.bclim']).convert('RGBA'))
W, H = 292, 240  # полотно Title_Bg; центри панелей з Title_U.bclyt
P1 = (W / 2 + 0 - 140, H / 2 - 43 - 33); P2 = (W / 2 + 2 - 102, H / 2 + 36 - 49)  # лівий верх шарів TOMODACHI (280×66) і LIFE (164×98)


def smooth(m, s): return (cv2.GaussianBlur(m.astype(np.float32), (0, 0), s * K) > .5).astype(np.uint8)


def orig(n):  # силует оригінальної літери, K×, обрізаний по межах
    al = T(f'Title_obj_{n}_00')[..., 3]; b = cv2.resize(al, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC); m = (cv2.GaussianBlur(b, (0, 0), K * .5) > 127).astype(np.uint8)
    y, x = np.nonzero(m); return m[y.min():y.max() + 1, x.min():x.max() + 1]


def curve(p):  # контур: (x, y) — пряма, (x1, y1, x2, y2, x, y) — крива Безьє
    out = [p[0]]; t = np.linspace(0, 1, 40)[1:, None]
    for q in p[1:]:
        if len(q) == 2: out.append(q); continue
        a, b, c, d = np.array(out[-1]), np.array(q[:2]), np.array(q[2:4]), np.array(q[4:]); out += [tuple(v) for v in (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d]
    return out


def poly(w, h, body, holes=(), r=.45):  # контури в px; r — м'якість кутів; точність 1/16 підпікселя
    m = np.zeros((round((h + 8) * K), round((w + 8) * K)), np.uint8); c = lambda p: np.int32([[round((x + 4) * K * 16), round((y + 4) * K * 16)] for x, y in curve(p)])
    for p in body: cv2.fillPoly(m, [c(p)], 1, shift=4)
    for p in holes: cv2.fillPoly(m, [c(p)], 0, shift=4)
    m = smooth(m, r); y, x = np.nonzero(m); return m[y.min():y.max() + 1, x.min():x.max() + 1]


def _D(side, dy, hole=False):
    """ручка «ф» = дуга оригінальної «D» (праворуч від її ніжки), висота ×1.17; side=-1 — дзеркально; hole — отвір із прямою стінкою вздовж ніжки.
    Штрих як в «o» оригіналу: ліва дуга товща за праву, верх товщий за низ."""
    w = 1 if side > 0 else .84
    p = [(13.8, 14.6), (14.6, 14.4), (19, 14.6, 21.8, 18.6, 21.8, 23.6), (21.8, 28.4, 19, 32.6, 14.8, 33.4), (13.8, 33.4)] if hole else [(6, 0), (17.5, 0), (28, .8, 33.6, 8, 34, 17), (34, 24), (33.5, 36, 24.5, 44.4, 13.8, 45.6), (6, 45.8)]
    X = lambda x: 29.8 + side * (9.4 + (x - 13.8) * (w if hole else 1)); return [tuple(X(v) if k % 2 == 0 else 17 + dy + v * 1.17 for k, v in enumerate(q)) for q in p]


# Штрих оригіналу (міряно): ніжки звужуються донизу на 15–20 %, ліва товща за праву, верхня горизонталь товща за нижню, зрізи навскіс
LET = {'Т': orig('T'), 'о': orig('O'), 'а': orig('A'), 'і': orig('I_small'),
       'м': poly(48, 42, [[(0, 2.4), (16.8, .4), (24.6, 18.5), (31.6, .9), (47.8, 0), (46.2, 39.6), (35.2, 40.4), (34.4, 20.5), (28.2, 36.4), (20.8, 37), (14.4, 22), (13.9, 40.8), (1.4, 41.6)]]),
       'Д': poly(42, 55, [[(8.2, 1.6), (35.8, 0), (35, 34.4), (41.6, 34), (40.2, 52.8), (30, 53.6), (29.5, 45.2), (12, 46), (11.6, 54.4), (1.2, 55), (0, 35.6), (6.4, 32, 8, 19, 8.2, 1.6)]], [[(21, 13), (23.4, 12.9), (23.7, 34.2), (16.4, 34.6), (19.6, 28, 20.8, 21, 21, 13)]]),
       'Ч': poly(35, 48, [[(0, 2.6), (14.6, 1.3), (14.3, 17.5), (14.3, 25, 16.5, 27, 21.4, 26), (20.7, .9), (35.4, 0), (33.7, 46.8), (21.8, 47.7), (21.5, 36.6), (9.5, 40, 1.3, 35, .9, 21)]]),  # низ горизонталі — як у «H» оригіналу (76 % висоти)
       'А': poly(38, 55, *[[[tuple(v * 1.4 for v in q) for q in p] for p in P] for P in (  # велика «а» другого рядка: контур оригінальної «a» кривими, ×1.4
           [[(6.7, 0), (17, -.4, 26.6, 4.6, 27, 13.6), (26.9, 28), (26.7, 36.7), (21.3, 36.3), (17, 39.4, 11, 40, 6, 37.4), (-1, 33.6, -1.6, 26.8, 2, 22), (5, 18, 8.6, 17.1, 12.6, 16.8), (14.8, 16.4, 14, 14, 11, 13.8), (4.7, 12.8)]],
           [[(14.2, 25.7), (14.8, 25.8, 15, 26.1, 15, 26.7), (15, 29.8), (15, 30.5, 14.7, 30.8, 14, 30.8), (12.8, 30.8), (10.2, 30.2, 10.1, 27.4, 12, 26.3), (12.7, 25.8, 13.4, 25.6, 14.2, 25.7)]])], r=.3),
       'Л': poly(52, 75, [[(11.6, 3.6), (52, 0), (49.6, 72), (31.8, 73.6), (30.8, 18.4), (28.6, 18.6), (28.4, 49, 25, 71, 9.6, 74.2), (6, 74.9, 2.5, 75, .8, 74.6), (0, 58.6), (8.6, 56.6, 11.2, 36, 11.6, 3.6)]]),
       'й': poly(45, 74, [[(0, 24), (18.6, 22.4), (17.6, 43), (25.6, 21.8), (44.6, 20.2), (43, 70.8), (28.6, 72.2), (28.2, 50), (18.2, 72.2), (1.6, 73.6)], [(5, 1.4), (15.5, -.4), (18, 7, 26.4, 6.2, 28, -1.8), (37.6, -3), (38, 20, 8, 23, 5, 1.4)]]),
       'ф': poly(58, 88, [_D(1, 0), _D(-1, 1), [(19, 2.2), (40.2, 0), (39, 86.6), (20.6, 88.4)]], [_D(1, 0, True), _D(-1, 1, True)])}
fit = lambda m, z: (cv2.GaussianBlur(cv2.resize(m * 255, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC), (0, 0), K * .7 * z) > 127).astype(np.uint8) if z != 1 else m
# рядок 1 (верх літери, y) і рядок 2: (літера, x зліва, y зверху, масштаб) у координатах шару
L1 = [('Т', 1.5, 1.5, 1), ('о', 33, 15, 1), ('м', 65.5, 15.5, 1), ('о', 113.5, 14.5, 1), ('Д', 145.5, 8.5, .96), ('а', 186, 16.5, 1.08), ('Ч', 217, 9.5, 1), ('і', 254.5, 6, 1)]
LW = 204  # шар «Лайф» ширший за «Life» (164): змінюється і панель у макеті
L2 = [('Л', 1, 12, .97), ('А', 53, 32.5, 1), ('й', 95.5, 19.5, .88), ('ф', 137.5, 7.5, .9)]


def layer(w, h, L):
    out = []
    for c, x, y, z in L:
        m = np.zeros((h * K, w * K), np.uint8); g = fit(LET[c], z); y0, x0 = round(y * K), round(x * K); g = g[:h * K - y0, :w * K - x0]; m[y0:y0 + g.shape[0], x0:x0 + g.shape[1]] = g; out.append(m)
    return out


down = lambda m: m.astype(np.float32).reshape(m.shape[0] // K, K, m.shape[1] // K, K).mean((1, 3))


GREY = 67  # наскільки нижня грань темніша за білу (міряно в оригіналі)


def render(ms, dx, dy, flat=0):
    """літери зліва направо: наступна лягає поверх об'єму попередньої. Колір грані — за нормаллю контуру: праворуч біла, знизу рівно сіра, на кривих плавний перехід, на кутах чітке ребро."""
    h, w = ms[0].shape; rgb = np.zeros((h, w, 3), np.float32); al = np.zeros((h, w), np.uint8); n = round(max(dx, dy) * K)
    for m in ms:
        ker = np.exp(-.5 * (np.arange(-12, 13) / (.45 * K)) ** 2); ker /= ker.sum(); side = np.zeros((h, w), np.uint8); ex = np.zeros((h, w), np.uint8); segs = []
        for c in cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
            c = c[:, 0].astype(np.float32); N = len(c)
            if N < 30: continue
            f = lambda v: np.convolve(np.concatenate([v[-12:], v, v[:12]]), ker, 'valid')
            p = np.stack([f(c[:, 0]), f(c[:, 1])], 1); t = np.roll(p, -2, 0) - np.roll(p, 2, 0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
            nrm = np.stack([-t[:, 1], t[:, 0]], 1); q = np.round(c + nrm * 3).astype(int).clip(0, [w - 1, h - 1]); nrm *= -1 if np.median(m[q[:, 1], q[:, 0]]) else 1  # назовні
            segs.append((c, nrm, (255 - GREY * ((nrm[:, 1] - flat) / (1 - flat)).clip(0, 1) ** 1.5).round()))
        for i in range(n, -1, -1):  # від дальнього зрізу до ближнього
            o = np.float32([i / n * dx * K, i / n * dy * K])
            for c, nrm, g in segs:
                v = np.nonzero(nrm @ np.float32([dx, dy]) > 0)[0]; x, y = np.round(c[v] + o).astype(int).T
                for ax in (0, 1):
                    for ay in (0, 1): X, Y = (x - ax).clip(0, w - 1), (y - ay).clip(0, h - 1); side[Y, X] = g[v]; ex[Y, X] = 1
        rgb = np.where(ex[..., None] > 0, side[..., None].astype(np.float32), rgb); rgb = np.where(m[..., None] > 0, np.float32([255, 0, 0]), rgb); al |= ex | m
    a = down(al); c = np.dstack([down(rgb[..., i] * al) for i in range(3)]) / np.maximum(a, 1e-3)[..., None]
    return np.dstack([c, a * 255]).clip(0, 255).round().astype(np.uint8)


def over(b, t, x, y):
    o = Image.fromarray(b); o.alpha_composite(Image.fromarray(t), (round(x), round(y))); return np.array(o)


def shadow(a, b):  # тінь на жовтому: той самий помаранчевий, що в оригіналі, м'який край
    bg = T('Title_Bg_b').astype(np.float32); sh = np.zeros((H, W), np.float32)
    for q, (x, y), d in ((a, P1, 5), (b, P2, 8)):
        x, y = round(x + d), round(y + d); t = q[..., 3] / 255; v = np.zeros((H + 40, W + 40), np.float32); v[y:y + t.shape[0], x:x + t.shape[1]] = t; sh = np.maximum(sh, v[:H, :W])
    sh = cv2.GaussianBlur(sh, (0, 0), 1.8) * (T('Title_Bg_b')[..., 1] > 200); bg[..., :3] = bg[..., :3] * (1 - sh[..., None]) + np.float32([255, 162, 0]) * sh[..., None]; return bg.round().astype(np.uint8)


# --- гра: текстури, панелі Title_U.bclyt, ключі анімації ---
# панель з літерою -> (текстура, літера, масштаб, вузол, чиї X/Y рухає анімація); перший рядок — підскакують на місці, другий — влітають
ROW1 = [('P_T', 'T', 0, 'N_T', 20.5), ('P_O_1', 'O', 1, 'N_O_1', 48.5), ('P_M', 'M', 2, 'N_M', 87), ('P_O_2', 'O', 3, 'N_O_2', 126.5), ('P_D', 'D', 4, 'N_D', 160),
        ('P_A', 'A', 5, 'N_A', 186.5), ('P_H', 'H', 6, 'N_H', 241), ('P_I_s', 'I_small', 7, 'N_I_s', 267)]  # останнє — центр літери оригіналу в шарі TOMODACHI
ROW2 = [('P_L', 'L', 0, -57, -39, 82), ('P_I_t', 'I_tall', 1, -18, -35, 82), ('P_F', 'F', 2, 18, -35, 90), ('P_E', 'E', 3, 58, -49, 56)]  # x, y у спокої, висота оригіналу
HIDE = ('P_C_e', 'P_Effect_C')  # «ТОМОДАЧІ» на літеру коротше: місце «C» порожнє
even = lambda v: int(np.ceil(v / 2) * 2)


def white(c, z):  # біла літера по центру текстури
    g = fit(LET[c], z); h, w = g.shape; W_, H_ = even(w / K + 2), even(h / K + 2); m = np.zeros((H_ * K, W_ * K), np.uint8); y, x = (H_ * K - h) // 2, (W_ * K - w) // 2; m[y:y + h, x:x + w] = g
    return np.dstack([np.full((H_, W_, 3), 255), (down(m) * 255).round()]).astype(np.uint8)


def resize(orig, w, h):  # порожня BCLIM іншого розміру в тому ж форматі
    import struct
    _, _, f = bclim.info(orig); size = bclim.pot(w) * bclim.pot(h) * bclim.FMT[f][1] // 8; ft = bytearray(orig[-0x28:])
    struct.pack_into('<I', ft, 0x0C, size + 0x28); struct.pack_into('<HH', ft, 0x1C, w, h); struct.pack_into('<I', ft, 0x24, size); r = bytes(size) + bytes(ft); assert bclim.info(r) == (w, h, f); return r


def small(logo):  # маленький логотип 64×54: та сама пляма, що в оригіналі
    s = T('Title_BgSmall_00'); box = lambda a: (lambda y, x: (x.min(), y.min(), x.max() + 1, y.max() + 1))(*np.nonzero(a[..., 3] > 128)); a, b = box(s), box(logo)
    p = logo.astype(np.float32); p[..., :3] *= p[..., 3:] / 255; M = np.float32([[(a[2] - a[0]) / (b[2] - b[0]), 0, 0], [0, (a[3] - a[1]) / (b[3] - b[1]), 0]]); c = p[b[1]:b[3], b[0]:b[2]]
    c = cv2.resize(c, (a[2] - a[0], a[3] - a[1]), interpolation=cv2.INTER_AREA); c[..., :3] /= np.maximum(c[..., 3:], 1) / 255; o = np.zeros_like(s); o[a[1]:a[3], a[0]:a[2]] = c.clip(0, 255).round(); return o


def parts():
    """-> (текстури {назва: RGBA}, панелі {ім'я: (w, h)}, зсуви ключів {вузол: (dx, dy)}, цілий логотип, позиції літер у спокої)"""
    m1, m2 = layer(280, 66, L1), layer(LW, 98, L2); a, b = render(m1, 4.6, 4.6), render(m2, 8.4, 6.8); bg = shadow(a, b); logo = over(over(bg, a, *P1), b, *P2)
    tex = {'Title_Bg': bg, 'Title_Bg_TOMODACHI': a, 'Title_Bg_LIFE': b, 'Title_BgSmall_00': small(logo), 'Title_obj_C_00': np.zeros_like(T('Title_obj_C_00'))}; size, move, pos = {'P_LIFE': (LW, 98)}, {'P_LIFE': (2 - 6, 0)}, {}
    cx = lambda c, x, z: x + fit(LET[c], z).shape[1] / K / 2
    for p, t, i, n, ox in ROW1:
        c, x, y, z = L1[i]; tex[f'Title_obj_{t}_00'] = w = white(c, z); size[p] = w.shape[1], w.shape[0]; move[n] = (cx(c, x, z) - ox, 0)
    xs = [cx(c, x, z) for c, x, y, z in L2]; mid = (xs[0] + xs[-1]) / 2
    for p, t, i, x, y, h in ROW2:
        c, _, _, z = L2[i]; tex[f'Title_obj_{t}_00'] = w = white(c, z); size[p] = w.shape[1], w.shape[0]; bot = y - h / 2 + 1; ny = bot + (w.shape[0] - 2) / 2; move[p] = (xs[i] - mid - x, ny - y); pos[p] = (xs[i] - mid, ny)
    return tex, size, move, logo, pos


def patch(files):
    """files — DARC layout_title: повертає змінені файли"""
    import struct
    tex, size, move, _, _ = parts(); out = {}
    for n, im in tex.items():
        k = f'/./timg/{n}.bclim'; o = files[k]; h, w = im.shape[:2]; out[k] = bclim.encode(Image.fromarray(im), o if bclim.info(o)[:2] == (w, h) else resize(o, w, h))
    k = '/./blyt/Title_U.bclyt'; d = bytearray(files[k]); p = struct.unpack_from('<H', d, 6)[0]; done = set()
    while p < len(d):
        nm = bytes(d[p + 12:p + 28]).split(b'\0')[0].decode('latin1')
        if d[p:p + 4] in (b'pic1', b'pan1'):
            if nm in size: struct.pack_into('<2f', d, p + 0x44, *map(float, size[nm])); done.add(nm)
            if nm in move: x, y = struct.unpack_from('<2f', d, p + 0x24); struct.pack_into('<2f', d, p + 0x24, x + move[nm][0], y + move[nm][1]); done.add(nm)
            if nm in HIDE: d[p + 8] &= ~1; done.add(nm)
        p += struct.unpack_from('<I', d, p + 4)[0]
    assert done == set(size) | set(move) | set(HIDE), done; out[k] = bytes(d)
    k = '/./anim/Title_U_Anim_Loop.bclan'; d = bytearray(files[k]); p = struct.unpack_from('<H', d, 6)[0]; done = set(); u = lambda f, o: struct.unpack_from('<' + f, d, o)[0]
    while p < len(d):
        if d[p:p + 4] == b'pai1':
            nc, eo = u('H', p + 14), u('I', p + 16)
            for i in range(nc):
                e = p + u('I', p + eo + 4 * i); nm = bytes(d[e:e + 20]).split(b'\0')[0].decode('latin1')
                if nm not in move: continue
                for j in range(d[e + 20]):
                    g = e + u('I', e + 24 + 4 * j)
                    for c in range(d[g + 4]) if d[g:g + 4] == b'CLPA' else ():
                        q = g + u('I', g + 8 + 4 * c)
                        if d[q + 1] > 1: continue
                        for z in range(u('H', q + 4)): o = q + u('I', q + 8) + 12 * z + 4; struct.pack_into('<f', d, o, u('f', o) + move[nm][d[q + 1]])
                        done.add((nm, d[q + 1]))
        p += u('I', p + 4)
    assert done == {(n, a) for n in move for a in (0, 1)}, done; out[k] = bytes(d); return out


if __name__ == '__main__':
    m1, m2 = layer(280, 66, L1), layer(LW, 98, L2)
    a, b = render(m1, 4.6, 4.6), render(m2, 8.4, 6.8)
    for n, t in (('T', 'Title_Bg_TOMODACHI'), ('L', 'Title_Bg_LIFE')): print(t, T(t).shape)
    Image.fromarray(over(over(T('Title_Bg'), T('Title_Bg_TOMODACHI'), *P1), T('Title_Bg_LIFE'), W / 2 + 6 - 82, P2[1])).save(G / 'logo.de.png')
    Image.fromarray(over(over(shadow(a, b), a, *P1), b, *P2)).save(G / 'logo.uk.png')
    Image.open(G / 'logo.uk.png').save(G / 'title__logo~Own-1.uk.png')
    o = Image.new('RGBA', (1500, 1130), (110, 140, 110, 255)); o.alpha_composite(Image.fromarray(np.array(Image.open(G / 'logo.de.png').resize((730, 600), 3)))); o.alpha_composite(Image.open(G / 'logo.uk.png').resize((730, 600), 3), (760, 0))
    o.alpha_composite(Image.fromarray(a).resize((280 * 3, 66 * 3), 3), (0, 620)); o.alpha_composite(Image.fromarray(b).resize((LW * 3, 98 * 3), 3), (880, 620)); o.save(G / 'logo_sheet.png')

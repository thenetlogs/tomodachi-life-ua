"""Написи на 3D-моделях (model/*/*.ge, CGFX): бульбашки мапи, «НОВЕ» на речах, вивіски ланцюжка слів, «Дивних питань», реп-батлу; і «50-ті!» у рок-пісні.
python3 gfx_model.py -> work/gfx/model__<назва>~Own-1.uk.png (на сторінку огляду) + .en/.de. build() вставляє погоджені в моделі (кличе build.py)."""
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent))
import cgfx, lz

ROOT = Path(__file__).resolve().parent.parent; G = ROOT / 'work/gfx'; M = G / 'model'; F = ROOT / 'work/fonts_gf'; K = 8
# назва -> [(файл, текстура)]
TEX = {'model__event': [('map/map_event', 'event00')], 'model__mapNew': [('map/map_mapNew', 'mapNew00')], 'model__newArrival': [('map/map_newArrival', 'newArrival00')],
       'model__itemNew': [('obj/obj_itemNew', 'itemNew00'), ('obj/obj_present', 'itemNew00')], 'model__wordChain': [('obj/obj_LastAndFirstScn', 'signboard')],
       'model__askMii': [('obj/obj_askMii', 'askMiiSign00')], 'model__rapBattle': [('obj/obj_rapBattle', 'signboard')], 'model__quest': [('obj/obj_RPG', 'RPG.3')],
       'model__gameOver': [('obj/obj_RPG', 'RPG.8')], 'model__theEnd': [('obj/obj_RPG', 'RPG.9')],
       # ефекти: усі мови в одному файлі без суфікса .ge, мова — в назві текстури (EU_Ge)
       'model__levelUp': [('effect/effect_mii', 'LevelUpT00EU_Ge'), ('effect/effect_miiTouchMii', 'LevelUpT00EU_Ge')]}
src = lambda f: f'{f}_LZ.bin' if f.startswith('effect/') else f'model/{f}_LZ.bin.ge'  # шлях у romfs
LANGS = ('ge', 'en', 'fr', 'it', 'sp', 'du')
img = lambda n, l='ge': np.array(Image.open(M / f"{TEX[n][0][0].split('/')[1]}__{TEX[n][0][1]}.{l}.png").convert('RGBA')).astype(np.float32)
down = lambda m: m.astype(np.float32).reshape(m.shape[0] // K, K, m.shape[1] // K, K).mean((1, 3))[..., None]
ell = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, round(r * K)) + 1,) * 2)
over = lambda a, c, m: a * (1 - m) + np.array(c, np.float32) * m


def text(W, H, t, font, size, cx, base, track=0., bold=0., slant=0., gap=0.):
    """маска K× (0/1): напис із центром cx і базовою лінією base (px)"""
    f = ImageFont.truetype(str(F / font), round(size * K)); im = Image.new('L', (W * K, H * K)); d = ImageDraw.Draw(im)
    adv = lambda i: f.getlength(t[:i]) + track * size * K * i - gap * size * K * t[:i].count(' ')  # gap: наскільки вужчий пробіл
    x = cx * K - adv(len(t)) / 2
    for i, c in enumerate(t): d.text((x + adv(i), base * K), c, font=f, fill=255, anchor='ls')
    m = (np.array(im) > 127).astype(np.uint8)
    if bold: m = cv2.dilate(m, ell(bold))
    if slant: m = cv2.warpAffine(m, np.float32([[1, -slant, slant * base * K], [0, 1, 0]]), (W * K, H * K), flags=cv2.INTER_NEAREST)
    y, x = np.nonzero(m); print(f'  {t}: x {x.min() / K:.1f}…{x.max() / K:.1f}, y {y.min() / K:.1f}…{y.max() / K:.1f}'); return m


def outlined(n, size, base):  # білі літери, чорна обвідка 2 px, прозоро навколо
    a = img(n); H, W = a.shape[:2]; m = text(W, H, 'НОВЕ', 'Rubik-900.ttf', size, 30.5, base); o = down(cv2.dilate(m, ell(2.1))); f = down(m)
    return np.dstack([np.repeat(f, 3, 2) * 255, o * 255])


def bubble_bg(n, box, white):  # чиста бульбашка: під літерами — медіана тих мов, де в цьому пікселі нема літери; решта — сусіди по рядку
    L = np.stack([img(n, l) for l in LANGS]); x0, y0, x1, y1 = box; ink = np.stack([cv2.dilate((a[..., :3].min(-1) > white).astype(np.uint8), np.ones((3, 3))) > 0 for a in L])
    b = np.where(ink[..., None], np.nan, L); import warnings
    with warnings.catch_warnings(): warnings.simplefilter('ignore'); med = np.nanmedian(b, 0)
    out = L[0].copy(); s = (slice(y0, y1), slice(x0, x1)); out[s] = med[s]; hole = np.isnan(out).any(-1); out[hole] = 0
    return np.dstack([cv2.inpaint(out[..., :3].astype(np.uint8), hole.astype(np.uint8), 4, cv2.INPAINT_TELEA), L[0][..., 3]]).astype(np.float32)


def event():
    a = bubble_bg('model__event', (8, 13, 119, 40), 185); H, W = a.shape[:2]; m = text(W, H, 'ПОДІЯ', 'Arimo-700.ttf', 28.5, 63.5, 36, track=.03, bold=.35)
    sh = down(np.roll(m, (K, K), (0, 1))) * .18; a[..., :3] = over(a[..., :3], (150, 60, 0), sh); a[..., :3] = over(a[..., :3], (255, 255, 255), down(m)); return a


PIX = {'Н': '#...#|#...#|#...#|#####|#...#|#...#|#...#', 'О': '.###.|#...#|#...#|#...#|#...#|#...#|.###.', 'В': '####.|#...#|#...#|####.|#...#|#...#|####.', 'Е': '#####|#....|#....|####.|#....|#....|#####'}


def new_arrival():
    a = bubble_bg('model__newArrival', (14, 8, 113, 40), 200); u = 3.5; h = 24; x = 63.5 - (4 * 5 * u + 3 * u) / 2; y0 = 14; ys = [round(y0 + i * h / 7) for i in range(8)]
    for c in 'НОВЕ':
        for r, line in enumerate(PIX[c].split('|')):
            for i, p in enumerate(line):
                if p == '#': a[ys[r]:ys[r + 1], round(x + i * u):round(x + (i + 1) * u), :3] = 255
        x += 6 * u
    return a


def word_chain(font='Bad_Script-400.ttf', size=36, bold=1.25, slant=0., gap=.03):
    L = np.stack([img('model__wordChain', l) for l in LANGS]); H, W = L.shape[1:3]; g = L[..., :3].max(-1)
    ink = np.stack([cv2.dilate((x < 150).astype(np.uint8), np.ones((5, 5))) > 0 for x in g]); s = np.sort(np.where(ink, np.nan, g), 0); import warnings
    with warnings.catch_warnings(): warnings.simplefilter('ignore'); bg = np.nanmedian(np.where(ink, np.nan, g), 0)
    hole = np.isnan(bg); bg = cv2.inpaint(np.nan_to_num(bg).astype(np.uint8), hole.astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(np.float32)
    m = text(W, H, 'Ланцюжок слів', font, size, 128, 44, bold=bold, slant=slant, gap=gap); rng = np.random.default_rng(3)
    n = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 2.2, sigmaY=.8); c = 58 + n / n.std() * 7  # чорнило трохи плямисте, як в оригіналі
    v = bg * (1 - down(m)[..., 0]) + c * down(m)[..., 0]; return np.dstack([v, v, v, np.full((H, W), 255)])


def ask():
    a = img('model__askMii'); n = np.array(Image.open(M / 'obj_askMii__askMiiSign00_NRM.ge.png').convert('RGBA')).astype(np.float32); H, W = a.shape[:2]; yy, xx = np.mgrid[:H, :W]
    s = np.hypot(np.maximum(np.maximum(130 - xx, xx - 383), 0), yy - 63.5) < 46  # середина жовтого овала, без його краю
    a[s] = np.median(a[20:24, 150:360].reshape(-1, 4), 0); n[s] = np.median(n[20:32, 150:360].reshape(-1, 4), 0)
    m = text(W, H, 'Дивні питання', 'Sofia_Sans_Extra_Condensed-800.ttf', 65, 255.5, 82, track=.012, bold=.35); f = down(m)
    a[..., :3] = over(a[..., :3], (255, 94, 27), down(np.maximum.reduce([np.roll(m, (round(i * K / 2), round(i * K / 2)), (0, 1)) for i in range(1, 5)]))); a[..., :3] = over(a[..., :3], (255, 255, 255), f)
    # рельєф: випуклі літери; знаки осей зняті з оригіналу (ліва грань — синя, права — рожева, верх — бірюзовий, низ — фіолетовий)
    h = cv2.GaussianBlur(f[..., 0], (0, 0), .8); dx = np.gradient(h, axis=1); dy = np.gradient(h, axis=0); k = 2.6; v = np.dstack([-dx * k, dy * k, np.ones_like(h)]); v /= np.linalg.norm(v, axis=2, keepdims=True)
    e = np.abs(dx) + np.abs(dy) > .01; n[..., :3][e] = (v[e] * .5 + .5) * 255; return a, n


RAP = {  # кутасті літери графіті: контури в клітинці 100×100 (y вниз), перший контур — тіло, решта — дірки
    'Р': [[(4, 6), (70, 0), (98, 22), (90, 56), (52, 66), (44, 104), (8, 98), (18, 40)], [(42, 24), (66, 22), (66, 40), (40, 44)]],
    'е': [[(8, 34), (60, 22), (92, 38), (84, 66), (40, 72), (44, 82), (88, 76), (78, 100), (24, 104), (2, 78)], [(36, 46), (60, 42), (58, 54), (34, 58)]],
    'п': [[(2, 32), (94, 22), (98, 102), (66, 98), (64, 50), (36, 54), (40, 104), (6, 98)]],
    '-': [[(4, 54), (90, 46), (96, 66), (0, 74)]],
    'б': [[(20, 14), (88, -6), (82, 20), (46, 30), (42, 42), (84, 38), (100, 66), (76, 102), (22, 104), (0, 72), (6, 34)], [(38, 62), (64, 60), (62, 80), (38, 82)]],
    'а': [[(10, 34), (64, 20), (94, 36), (90, 80), (102, 100), (68, 104), (58, 94), (26, 106), (0, 78), (22, 58), (56, 56), (54, 46), (14, 54)], [(36, 74), (58, 70), (56, 82), (38, 86)]],
    'т': [[(-2, 28), (98, 18), (92, 48), (66, 50), (72, 104), (34, 100), (34, 54), (4, 56)]],
    'л': [[(24, 26), (96, 18), (100, 104), (66, 98), (64, 48), (50, 50), (40, 98), (-6, 106), (0, 78), (14, 76)]]}


def rap():
    L = np.stack([img('model__rapBattle', l) for l in LANGS]); H, W = L.shape[1:3]; far = []
    for a in L:  # напис = різкі краї й насичені червоне/синє; тло — розмиті плями
        r, g, b = a[..., 0], a[..., 1], a[..., 2]; hi = np.abs(a[..., :3] - cv2.GaussianBlur(a[..., :3], (0, 0), 5)).max(-1)
        far.append(cv2.dilate(((hi > 26) | (r > 130) & (g < 90) | (b > 130) & (r < 60) & (g < 110)).astype(np.uint8), np.ones((7, 7))) > 0)
    far = np.stack(far); w = (~far).astype(np.float32)[..., None]; bg = (L[..., :3] * w).sum(0) / np.maximum(w.sum(0), 1); hole = (w.sum(0)[..., 0] == 0).astype(np.uint8)
    small = cv2.inpaint(bg.clip(0, 255).astype(np.uint8), hole, 9, cv2.INPAINT_TELEA); bg = np.where(hole[..., None] > 0, cv2.GaussianBlur(small, (0, 0), 4), small).astype(np.float32)
    g0 = L[0][..., :3]; weave = g0 - cv2.GaussianBlur(g0, (0, 0), 1.2); edge = (~far[0]); amp = weave[edge].std(); bg += np.random.default_rng(1).normal(0, amp, (H, W, 1)) * (hole[..., None] > 0)
    m = np.zeros((H * K, W * K), np.uint8); x = 11.
    for ch, w_, dy, rot, sc in (('Р', 38, -2, -4, 1.08), ('е', 28, 1, 3, .94), ('п', 31, 2, -3, .92), ('-', 14, 0, -6, .9), ('б', 32, -1, 4, 1.02), ('а', 30, 2, -2, .92), ('т', 27, 0, 4, .96), ('л', 31, 1, -3, .95)):
        c = np.array((x + w_ / 2, 28 + dy)); r = np.deg2rad(rot); R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]]); one = np.zeros_like(m)
        for i, p in enumerate(RAP[ch]):
            q = (np.array(p, float) / 100 - .5) * [w_, 40 * sc]; q = q @ R.T + c; cv2.fillPoly(one, [np.round(q * K).astype(np.int32)], 0 if i else 1)
        m |= one; x += w_ - 1.2 + (2 if ch in 'Рп-' else 0)
    print('  Реп-батл: до x', round(x)); yy = np.arange(H, dtype=np.float32)[:, None, None]; xx = np.arange(W, dtype=np.float32)[None, :, None]
    body = cv2.dilate(m, ell(3)); ext = body.copy()
    for i in range(1, 6 * K, 2): ext |= np.roll(body, i, 0)  # об'єм униз
    t = np.clip((yy - 10) / 42, 0, 1); dark = np.array((52, 8, 14)) * (1 - t) + np.array((14, 66, 178)) * t  # обвідка: бордова вгорі, синя внизу
    u = np.clip((yy - 12 + (xx - 60) * -.05 + 6 * np.sin(xx / 17)) / 26, 0, 1); fill = np.array((40, 128, 142)) * (1 - u) + np.array((190, 40, 62)) * u
    out = over(bg, (64, 178, 134), down(cv2.dilate(ext, ell(1.6)))); e = down(ext); out = out * (1 - e) + dark * e; rim = down(cv2.dilate(m, ell(.9))); out = over(out, (168, 26, 44), rim * .8); f = down(m); out = out * (1 - f) + fill * f
    out += (np.random.default_rng(2).normal(0, amp, (H, W, 1))) * e; return np.dstack([out, np.full((H, W), 255)])


def quest():
    a = img('model__quest'); H, W = a.shape[:2]; sky = a[2, 2].copy(); a[60:112] = sky; m = text(W, H, 'Томодачі-', 'Old_Standard_TT-700.ttf', 22, 64, 79, track=-.02, bold=.15) | text(W, H, 'квест', 'Old_Standard_TT-700.ttf', 22, 64, 97, track=-.02, bold=.15)
    a[..., :3] = over(a[..., :3], (0, 60, 130), down(np.roll(m, (K, K), (0, 1))) * .8); a[..., :3] = over(a[..., :3], (255, 140, 10), down(m)); return a


def rock(lang):  # макет і текстури сцени
    import bclim, darc
    a = dict(darc.parse(lz.dec((ROOT / f'work/orig/romfs/layout/layout_song_LZ.bin.{lang}').read_bytes())))
    return lambda i: bclim.decode(a[f'/./timg/BgRock_50s0{i}.bclim']).convert('RGBA')


def fifties():
    """«50er!» -> «50-ті!»: дві літерні текстури A4 64×64. «і» — справжня літера з італійської версії, «т» — її ніжка + перекладина тієї ж ваги."""
    ge, it, en = rock('ge'), rock('it'), rock('en'); al = lambda im: np.array(im)[..., 3]; ra = al(ge(6)); ys, xs = np.nonzero(ra > 100); top, bot = ys.min(), ys.max() + 1
    i_ = al(it(7)); y, x = np.nonzero(i_ > 100); x0, x1, y1 = x.min(), x.max() + 1, y.max() + 1; rows = [v for v in range(y.min(), y1) if (i_[v] > 100).any()]
    gap = min(range(y.min() + 4, y1 - 8), key=lambda v: (i_[v] > 100).sum()); z = .93 * (bot - top) / (y1 - gap - 1)  # x-висота: як у німецької «r»
    big = cv2.resize(i_, None, fx=z * K, fy=z * K, interpolation=cv2.INTER_CUBIC); big = (cv2.GaussianBlur(big, (0, 0), K * .45) > 127).astype(np.uint8)
    gy, gx = np.nonzero(big); big = big[gy.min():gy.max() + 1, gx.min():gx.max() + 1]; hb, wb = big.shape; X = bot * K
    ci = np.zeros((64 * K, 64 * K), np.uint8); h = min(hb, X); ci[X - h:X, 36 * K - wb // 2:36 * K - wb // 2 + wb] = big[hb - h:]
    ct = np.zeros_like(ci); q = [(-17.5, 0), (17.5, 0), (18.3, 13), (16.6, 13), (11.5, 6.6), (6.6, 6.2), (6.8, 30), (11.5, 35), (-11.5, 35), (-7.6, 30), (-6.4, 6.2), (-11.5, 6.6), (-16.6, 13), (-18.3, 13)]  # «т»: одна вага з «і», клини як у «r» та «А»
    cv2.fillPoly(ct, [np.int32([((45 + a) * K, (top + b * (bot - top) / 35) * K) for a, b in q])], 1); ct = (cv2.GaussianBlur(ct * 255, (0, 0), K * .6) > 127).astype(np.uint8); ct[bot * K:] = 0
    hy = (top + bot) // 2 * K; cv2.fillPoly(ct, [np.int32([(8 * K, hy - 2 * K), (21 * K, hy - 4 * K), (20 * K, hy + 3 * K), (7 * K, hy + 5 * K)])], 1)
    T = {}
    for n, m in ((5, ct), (6, ci)):
        T[n] = Image.fromarray(np.dstack([np.full((64, 64, 3), 255), (down(m)[..., 0] * 15).round() * 17]).astype(np.uint8), 'RGBA'); T[n].save(G / f'song__BgRock_50s0{n}~Own-1.uk.png')
    W = {}  # увесь напис, як його складає макет гри (тінь + літери)
    D = [(-104, 7.77, 15), (-40, 22.77, 5), (19, 11, -5), (67, 18.84, -10.02), (103, 8.11, -20)]; E = [(-100, 7, 15), (-36, 22, 5), (19, 11, -5), (61, 20, -10.02), (88, 11, -20)]
    for ims, P, out in (([ge(0), ge(1), T[5], T[6], ge(3)], D, 'uk'), ([ge(0), ge(1), ge(5), ge(6), ge(3)], D, 'de'), ([en(0), en(1), en(2), None, en(3)], E, 'en')):
        c = Image.new('RGBA', (290, 130), (196, 60, 40, 255))
        for dx, col in ((-4, (40, 20, 20)), (0, (255, 255, 255))):
            for im, (x, y, a) in zip(ims, P):
                if im is None: im = Image.new('RGBA', (32, 64)); im.paste(en(4), (0, 0))
                q = Image.new('RGBA', im.size, col); q.putalpha(im.getchannel('A')); q = q.resize((round(im.width * 1.2), round(im.height * 1.2)), Image.BICUBIC).rotate(a, Image.BICUBIC, expand=True)
                c.alpha_composite(q, (round(145 + x + dx - q.width / 2), round(75 - y - dx - q.height / 2)))
        W[out] = c
    for l in W: W[l].save(G / f'rock50.{l}.png')  # сторінка огляду показує весь напис, а не шматки


def level_up():
    """«НОВИЙ РІВЕНЬ» у сітці оригіналу: рядки 7–25, штрих 4+3 px, сірі верх і лівий край, чорна обвідка 2 px"""
    a = img('model__levelUp'); H, W = a.shape[:2]; F, S, L = 'OOOOOOOOO', 'OOOO..OOO', 'OOOO.....'
    g = lambda *r: np.array([[c == 'O' for c in row] for row, n in r for _ in range(n)])
    I = g(('OOO..OOOO', 5), ('OOO.OOOOO', 3), (F, 3), ('OOOOO.OOO', 3), ('OOOO..OOO', 5)); G = {'Н': g((S, 7), (F, 4), (S, 8)), 'О': g((F, 4), (S, 11), (F, 4)), 'В': g(('OOOOOOOO.', 1), (F, 3), (S, 3), ('OOOOOOOO.', 4), (S, 4), (F, 3), ('OOOOOOOO.', 1)), 'И': I, 'Й': I,
        'Р': g((F, 4), (S, 3), (F, 4), (L, 8)), 'І': g(('OOOO', 19)), 'Е': g((F, 4), (L, 3), (F, 4), (L, 4), (F, 4)), 'Ь': g((L, 7), (F, 4), (S, 4), (F, 4))}
    t = 'НОВИЙ РІВЕНЬ'; m = np.zeros((H, W), bool); v = np.zeros((H, W), np.float32); x = (W - sum(6 - 2 if c == ' ' else G[c].shape[1] + 2 for c in t) + 2) // 2
    for c in t:
        if c == ' ': x += 4; continue
        k = G[c]; n = k.shape[1]; m[7:26, x:x + n] |= k; m[6, x:x + n] |= k[0]; v[7:26, x:x + n][k] = 255; v[6, x:x + n][k[0]] = 170; v[7:26, x][k[:, 0]] = 190
        if c == 'Й':
            for y, r in enumerate(('OO...OO', 'OOOOOOO', '.OOOOO.')): b = np.array([q == 'O' for q in r]); m[1 + y, x + 1:x + 8] |= b; v[1 + y, x + 1:x + 8][b] = 255
        x += n + 2
    r1 = cv2.morphologyEx(cv2.dilate(m.astype(np.uint8), np.ones((3, 3))), cv2.MORPH_CLOSE, np.ones((3, 3))) > 0; r2 = cv2.dilate(r1.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))) > 0
    return np.dstack([v, v, v, np.where(r1, 255, np.where(r2, a[4, 6:60, 3].mean(), 0))])


CAP = {'К': '##...##|##..##.|##.##..|####...|####...|##.##..|##..##.|##...##', 'І': '##|##|##|##|##|##|##|##', 'Н': '##..##|##..##|##..##|######|######|##..##|##..##|##..##', 'Е': '#####|##...|##...|####.|##...|##...|##...|#####',
       'Ц': '##..##.|##..##.|##..##.|##..##.|##..##.|##..##.|##..##.|#######|.....##', 'Ь': '##....|##....|##....|#####.|##..##|##..##|##..##|#####.', 'Г': '#####|##...|##...|##...|##...|##...|##...|##...',
       'Р': '#####.|##..##|##..##|##..##|#####.|##....|##....|##....', 'И': '##..##|##..##|##.###|##.###|###.##|###.##|##..##|##..##'}


def ending(n, t):
    """білі піксельні літери 8 px, як в оригіналі: одноколірне тло, рядки 58–65"""
    a = img(n); a[50:76] = a[2, 2]; x = 64 - (sum(4 if c == ' ' else CAP[c].index('|') + 1 for c in t) - 1) // 2
    for c in t:
        if c == ' ': x += 4; continue
        for y, r in enumerate(CAP[c].split('|')):
            for i, q in enumerate(r):
                if q == '#': a[58 + y, x + i, :3] = 255
        x += len(r) + 1
    return a


DRAW = {'model__event': event, 'model__mapNew': lambda: outlined('model__mapNew', 19.5, 22.6), 'model__newArrival': new_arrival, 'model__itemNew': lambda: outlined('model__itemNew', 19.5, 22.6),
        'model__wordChain': word_chain, 'model__askMii': ask, 'model__rapBattle': rap, 'model__quest': quest, 'model__levelUp': level_up,
        'model__gameOver': lambda: ending('model__gameOver', 'КІНЕЦЬ ГРИ'), 'model__theEnd': lambda: ending('model__theEnd', 'КІНЕЦЬ')}


def build(out, approved):
    """погоджені текстури -> out/romfs/model/…; повертає кількість"""
    import pack; files = {}; n = 0
    for name, where in TEX.items():
        if name not in approved: continue
        n += 1
        for f, t in where: files.setdefault(f, []).append((t, G / f'{name}.uk.png'))
        if name == 'model__askMii': files[where[0][0]].append((where[0][1] + '_NRM', G / 'model/askMii_NRM.uk.png'))
    for f, L in files.items():
        d = lz.dec((ROOT / 'work/orig/romfs' / src(f)).read_bytes())
        for t, p in L: d = cgfx.encode(d, next(x for x in cgfx.textures(d) if x['name'] == t), Image.open(p))
        o = Path(out) / 'romfs' / src(f); o.parent.mkdir(parents=True, exist_ok=True); o.write_bytes(pack.lz11_compress(d))
        assert lz.dec(o.read_bytes()) == d
    return n


if __name__ == '__main__':
    for n, fn in DRAW.items():
        if sys.argv[1:] and n not in sys.argv[1:]: continue
        r = fn(); print(n)
        if isinstance(r, tuple): Image.fromarray(r[1].clip(0, 255).round().astype(np.uint8), 'RGBA').save(M / 'askMii_NRM.uk.png'); r = r[0]
        Image.fromarray(r.clip(0, 255).round().astype(np.uint8), 'RGBA').save(G / f'{n}~Own-1.uk.png')
        for l, e in (('en', 'en'), ('ge', 'de')): Image.fromarray(img(n, l).astype(np.uint8), 'RGBA').save(G / f'{n}.{e}.png')
    if not sys.argv[1:]: fifties()

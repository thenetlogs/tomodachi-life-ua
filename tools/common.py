"""Спільне: читання всіх мов, читабельні теги, міряння рядків."""
import re, sys, os, json, collections
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
from msbt import parse
import forms

ROOT = Path(__file__).resolve().parents[1]
LANGS = ['en', 'de', 'fr', 'es', 'it', 'nl']
# довжина заголовка тегів з формами (виміряно на всіх 6 мовах, tools/forms.detect_headers)
HDR = {(8,0):2,(8,1):0,(8,2):2,(8,3):0,(8,4):2,(8,5):2,(8,7):2,(8,8):2,(8,9):2,(8,12):2,(9,0):2,(9,1):2,(9,2):0,(9,3):2,
       (9,4):0,(9,5):2,(9,7):0,(9,8):2,(9,9):2,(9,10):2,(10,0):2,(10,1):2,(10,3):2,(10,4):0,(10,5):2,(10,7):2,(10,8):2,(11,2):0}
HEX_TAG = re.compile(r'\{(\d+)\.(\d+):([0-9a-f]*)\}')
READ_TAG = re.compile(r'\{(\d+)\.(\d+):([0-9a-f]*)((?:\|[^|{}]*)+)\}')

def to_read(t):
    """hex-теги з формами -> {g.t:HDR|ф1|ф2}"""
    def r(m):
        k = (int(m.group(1)), int(m.group(2)))
        if k in HDR and m.group(3):
            sp = forms.split_forms(m.group(3), HDR[k])
            if sp: return '{%d.%d:%s|%s}' % (k[0], k[1], sp[0], '|'.join(sp[1]))
        return m.group(0)
    return HEX_TAG.sub(r, t)

def to_hex(t):
    def r(m):
        b = bytes.fromhex(m.group(3))
        for f in m.group(4).split('|')[1:]:
            e = f.encode('utf-16le'); b += len(e).to_bytes(2, 'little') + e
        return '{%s.%s:%s}' % (m.group(1), m.group(2), b.hex())
    return READ_TAG.sub(r, t)

def tag_width(m):
    g, t = int(m.group(1)), int(m.group(2))
    if g == 1: return 10          # ім'я Mii / прізвисько
    if g == 2: return 10          # ім'я іншого Mii
    if g == 4: return 3 if t in (9, 16, 18) else 14   # число / назва речі
    if g == 3: return 4
    if g == 5: return 0
    return 0

def strip_for_width(t):
    """Рядок -> рядок, де теги замінено на x потрібної ширини, форми -> найдовша форма."""
    t = READ_TAG.sub(lambda m: max(m.group(4).split('|')[1:], key=len), to_read(t))
    t = re.sub(r'\{(\d+)\.(\d+):[0-9a-f]*\}', lambda m: 'x' * tag_width(m), t)
    return re.sub(r'\{/?[^}]*\}', '', t)

def pages(t):
    return [strip_for_width(p).split('\n') for p in re.split(r'\{0\.4:\}', to_read(t))]

def load_lang(lang):
    """{(Group, ArcBase|ArcVoice, file_stem, label): text}"""
    out = {}
    for p in sorted((ROOT / 'work' / lang).rglob('*.msbt')):
        g, kind = p.parts[-3], p.parts[-2]
        for l, t in parse(p.read_bytes()):
            out[(g, kind, p.stem, l)] = t
    return out

from PIL import ImageFont
_F = None
for _p in ('/System/Library/Fonts/Supplemental/Arial.ttf', 'C:/Windows/Fonts/arial.ttf', 'LiberationSans-Regular.ttf', 'Arial.ttf'):  # Liberation Sans має ті самі ширини, що Arial
    try: _F = ImageFont.truetype(_p, 16); break
    except OSError: pass
assert _F, 'потрібен шрифт Arial або Liberation Sans'
def px(line):
    """Ширина рядка в пікселях Arial 16 (наближення системного шрифту 3DS)."""
    return _F.getlength(line)
UK_AVG = px('Привіт, як справи? Це звичайне речення українською мовою.') / len('Привіт, як справи? Це звичайне речення українською мовою.')

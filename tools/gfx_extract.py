"""Витягти мовні текстури (DE відрізняється від EN/бази) у work/gfx/*.de.png, *.en.png + index.json + аркуші."""
import json
from pathlib import Path
from PIL import Image, ImageDraw
import lz, darc, bclim
R = Path(__file__).resolve().parent.parent / 'work/orig/romfs/layout'
O = R.parent.parent.parent / 'gfx'; O.mkdir(exist_ok=True)
items = []
SAME = {'logo_Park'}  # німецькою й англійською слово однакове, тож порівняння їх не бачить
for ge in sorted(R.glob('*.ge')):
    ref = ge.with_suffix('.en') if ge.with_suffix('.en').exists() else ge.with_suffix('')
    A = dict(darc.parse(lz.dec(ge.read_bytes()))); B = dict(darc.parse(lz.dec(ref.read_bytes())))
    for p, d in A.items():
        if p.endswith('.bclim') and (B.get(p) != d or Path(p).stem in SAME):
            name = ge.name.split('_LZ')[0].replace('layout_', '') + '__' + Path(p).stem
            w, h, f = bclim.info(d)
            items.append({'name': name, 'arc': ge.name, 'path': p, 'fmt': bclim.FMT[f][0], 'w': w, 'h': h})
            bclim.decode(d).save(O / f'{name}.de.png')
            if p in B: bclim.decode(B[p]).save(O / f'{name}.en.png')
json.dump(items, open(O / 'index.json', 'w'), indent=1)


def sheet(its, fn, cols=('en', 'de')):
    rows = [(it['name'], [Image.open(O / f"{it['name']}.{c}.png") if (O / f"{it['name']}.{c}.png").exists() else None for c in cols]) for it in its]
    W = 530 * len(cols); H = sum(max(i.height for i in r[1] if i) + 18 for r in rows)
    s = Image.new('RGBA', (W, H), (70, 70, 90, 255)); dr = ImageDraw.Draw(s); y = 0
    for n, ims in rows:
        dr.text((4, y), n, fill='white'); y += 14
        for k, im in enumerate(ims):
            if im: s.alpha_composite(im.crop((0, 0, min(im.width, 520), im.height)), (530 * k, y))
        y += max(i.height for i in ims if i) + 4
    s.save(O / fn)


if __name__ == '__main__':
    half = len(items) // 2
    sheet(items[:half], 'sheet1.png'); sheet(items[half:], 'sheet2.png'); print(len(items))

"""Графіка в репозиторії — лише змінені пікселі: gfx/<текстура>.png подвійної висоти (зверху нові пікселі, знизу маска).
gfx_apply.py          накласти їх на текстури з твого дампа (work/orig/romfs) -> work/gfx/*.uk.png для build.py
gfx_apply.py pack DIR зворотне: work/gfx/*.uk.png -> DIR/*.png (без пікселів гри)"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent))
import bclim, cgfx, darc, gfx_logo, gfx_model, lz

ROOT = Path(__file__).resolve().parent.parent; G = ROOT / 'work/gfx'; ORIG = ROOT / 'work/orig/romfs'


def originals():
    """(файл у work/gfx без .uk.png, оригінальна текстура) для всіх текстур збірки, крім логотипа (його креслить gfx_logo.py)"""
    ap = set(json.load(open(ROOT / 'translation/gfx_approved.json'))); arcs = {}
    for it in json.load(open(G / 'index.json')):
        if it['name'] not in ap: continue
        a = arcs.get(it['arc']) or arcs.setdefault(it['arc'], dict(darc.parse(lz.dec((ORIG / 'layout' / it['arc']).read_bytes()))))
        yield it['name'], bclim.decode(a[it['path']])
    for n, where in gfx_model.TEX.items():
        if n not in ap: continue
        f, t = where[0]; d = lz.dec((ORIG / f'model/{f}_LZ.bin.ge').read_bytes()); tex = {x['name']: x for x in cgfx.textures(d)}
        yield n, cgfx.decode(d, tex[t])
        if n == 'model__askMii': yield 'model/askMii_NRM', cgfx.decode(d, tex[t + '_NRM'])


def main():
    pack = sys.argv[1:2] == ['pack']; S = Path(sys.argv[2]) if pack else ROOT / 'gfx'; S.mkdir(parents=True, exist_ok=True); (G / 'model').mkdir(parents=True, exist_ok=True); n = 0
    for name, o in originals():
        o = np.array(o.convert('RGBA')); p = S / (name.replace('/', '__') + '.png')
        en = G / f'{name}.en.png'; same = lambda a: en.exists() and np.array_equal(np.array(Image.open(en).convert('RGBA')), a)
        if pack:
            u = np.array(Image.open(G / f'{name}.uk.png').convert('RGBA')); assert u.shape == o.shape, name
            if same(u): print(f'{name}: англійська текстура з дампа, не зберігаємо'); continue
            m = (u != o).any(2); u[~m] = 0; Image.fromarray(np.vstack([u, np.repeat(m[..., None] * np.uint8(255), 4, 2)])).save(p, optimize=True)
            print(f'{name}: змінено {m.mean():.0%}')
        else:
            if not p.exists(): Image.open(en).save(G / f'{name}.uk.png'); n += 1; continue  # лишається англійська з дампа
            q = np.array(Image.open(p)); h = len(o); assert q.shape == (2 * h, *o.shape[1:]), name
            Image.fromarray(np.where(q[h:, :, 3:] > 0, q[:h], o)).save(G / f'{name}.uk.png')
        n += 1
    if not pack: Image.fromarray(gfx_logo.parts()[3]).save(G / 'title__logo.uk.png')
    print('текстур:', n)


if __name__ == '__main__': main()

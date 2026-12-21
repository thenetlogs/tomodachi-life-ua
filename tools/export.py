"""Експорт унікальних англ. рядків ArcBase у пакети для перекладу: translation/src/NNN.json"""
import json, collections
from common import *

BUDGET = 9000
langs = {L: load_lang(L) for L in LANGS}
en = langs['en']
_fw = collections.defaultdict(list)
for L in LANGS:
    for k, t in langs[L].items():
        if k[1] == 'ArcBase':
            for pg in pages(t):
                for line in pg: _fw[(k[0], k[2])].append(px(line))
filew = {f: sorted(v)[int(len(v) * 0.98) - 1 if len(v) > 1 else 0] for f, v in _fw.items()}
def strw(k):
    own = max((px(line) for L in LANGS if k in langs[L] for pg in pages(langs[L][k]) for line in pg), default=0)
    en_w = max((px(line) for pg in pages(en[k]) for line in pg), default=0)
    return max(min(own, filew[(k[0], k[2])]), en_w)
seen = {}; items = []
for k, t in en.items():
    g, kind, stem, label = k
    if kind != 'ArcBase' or stem.endswith('_Attr') or not strip_for_width(t).strip(): continue
    if t in seen: seen[t]['keys'].append('/'.join(k)); continue
    wpx = strw(k); w = int(wpx / UK_AVG)
    lp = max((len(pg) for L in LANGS if k in langs[L] for pg in pages(langs[L][k])), default=1)
    e = {'id': len(items), 'ctx': f'{g}/{stem}/{label}', 'en': to_read(t),
         **{L: to_read(langs[L].get(k, '')) for L in LANGS[1:3]},
         **{L: strip_for_width(langs[L].get(k, '')) for L in LANGS[3:]},
         'maxw': w, 'maxpx': round(wpx), 'maxlines': lp, 'keys': ['/'.join(k)]}
    seen[t] = e; items.append(e)
for i, (p, w, n) in json.load(open(ROOT / 'translation/limits.json')).items():  # ліміти, уточнені вручну за справжніми полями гри
    items[int(i)].update(maxpx=p, maxw=w, maxlines=n)
out = ROOT / 'translation' / 'src'; out.mkdir(parents=True, exist_ok=True)
batch, size, n = [], 0, 0
def flush():
    global batch, size, n
    if batch:
        (out / f'{n:03d}.json').write_text(json.dumps(batch, ensure_ascii=False, indent=1)); n += 1
    batch, size = [], 0
prev = None
for e in items:
    f = e['ctx'].rsplit('/', 1)[0]
    if size > BUDGET and f != prev: flush()
    if size > BUDGET * 1.6: flush()
    batch.append(e); size += len(strip_for_width(e['en'])); prev = f
flush()
json.dump({e['id']: e['keys'] for e in items}, open(ROOT / 'translation' / 'keys.json', 'w'))
print('unique', len(items), 'batches', n, 'chars', sum(len(strip_for_width(e['en'])) for e in items))

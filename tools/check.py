"""Перевірка перекладу пакета: check.py NNN [NNN...]  (translation/uk/NNN.json проти translation/src/NNN.json)"""
import json, re, sys, collections
from common import *

DROPPABLE = {(7, 0), (7, 1), (11, 0), (11, 1), (11, 5), (4, 18), (0, 4)}
FREE = {(0, 4)}  # можна додавати
# кількість форм для кожного типу, виміряна на всіх мовах
NFORMS = collections.defaultdict(set)
for L in ('en', 'de', 'fr'):
    for t in load_lang(L).values():
        for m in READ_TAG.finditer(to_read(t)):
            NFORMS[(int(m.group(1)), int(m.group(2)))].add(len(m.group(4).split('|')) - 1)

def tags(t):
    return collections.Counter((int(m.group(1)), int(m.group(2)), m.group(3)) for m in HEX_TAG.finditer(READ_TAG.sub('', t)))

def check(e, uk):
    errs = []
    en = e['en']
    if not uk.strip() and strip_for_width(en).strip(): return ['порожньо']
    a, b = tags(en), tags(uk)
    for k, n in a.items():
        if (k[0], k[1]) in DROPPABLE: continue
        if b[k] < n: errs.append('бракує тегу {%d.%d:%s}' % k)
    for k, n in b.items():
        if (k[0], k[1]) in FREE: continue
        if n > a[k]: errs.append('зайвий тег {%d.%d:%s}' % k)
    refs = {m.group(3)[:2] for m in HEX_TAG.finditer(uk) if int(m.group(1)) in (1, 2, 4)}
    src_hdr = {m.group(3) for s in (en, e.get('de', ''), e.get('fr', '')) for m in READ_TAG.finditer(s)}
    for m in READ_TAG.finditer(uk):
        k = (int(m.group(1)), int(m.group(2))); hdr = m.group(3); nf = len(m.group(4).split('|')) - 1
        if k not in HDR: errs.append('невідомий тег форм %d.%d' % k); continue
        if NFORMS[k] and nf not in NFORMS[k]: errs.append('тег %d.%d: форм %d, треба %s' % (k + (nf, sorted(NFORMS[k]))))
        if len(hdr) != HDR[k] * 2: errs.append('тег %d.%d: заголовок %r' % (k + (hdr,)))
        elif hdr and hdr not in src_hdr and hdr[:2] not in refs: errs.append('тег %d.%d: посилання %s не на тег імені/речі в рядку' % (k + (hdr[:2],)))
    if re.search(r'\{(?!\d+\.\d+:[0-9a-f]*(\|[^|{}]*)*\}|/\d+\.\d+\})', uk): errs.append('зіпсований тег')
    fmt = lambda x: sorted(re.findall(r'%[-+0-9.]*[a-zA-Z]', x))
    if fmt(en) != fmt(uk): errs.append('плейсхолдери %s ≠ %s' % (fmt(en), fmt(uk)))
    if re.search('[ыэъёЫЭЪЁ₴]', uk): errs.append('заборонена літера')
    if re.search(r'[a-zA-Z][а-яіїєґА-ЯІЇЄҐ]|[а-яіїєґА-ЯІЇЄҐ][a-zA-Z]', READ_TAG.sub('', HEX_TAG.sub('', uk))): errs.append('латиниця всередині слова')
    for pg in pages(to_hex(uk)):
        if len(pg) > max(e['maxlines'], 1): errs.append('рядків на сторінці %d > %d' % (len(pg), e['maxlines']))
        for line in pg:
            if px(line) > e['maxpx'] * 1.03 + 2: errs.append('задовгий рядок (%d > %d px): %s' % (px(line), e['maxpx'], line))
    return errs

if __name__ == '__main__':
    bad = 0
    for n in sys.argv[1:] or sorted(p.stem for p in (ROOT / 'translation/src').glob('*.json')):  # без аргументів — усі пакети
        src = json.load(open(ROOT / 'translation' / 'src' / f'{n}.json'))
        try: uk = json.load(open(ROOT / 'translation' / 'uk' / f'{n}.json'))
        except FileNotFoundError: print(n, 'нема перекладу'); bad += 1; continue
        skip = set(json.load(open(ROOT / 'translation' / 'skip.json')))
        for e in src:
            if e['id'] in skip: continue   # однакове в усіх мовах = внутрішнє, лишаємо англ.
            t = uk.get(str(e['id']))
            if t is None: print(f"{n} #{e['id']}: нема"); bad += 1; continue
            for er in check(e, t): print(f"{n} #{e['id']} [{e['ctx']}]: {er}"); bad += 1
    # X_S — біла обводка рядка X окремим написом: текст має бути той самий (лише без кольорів), інакше шари розійдуться на екрані
    uk = {k: v for p in (ROOT / 'translation/uk').glob('*.json') for k, v in json.load(open(p)).items()}
    ids = {k: i for i, ks in json.load(open(ROOT / 'translation/keys.json')).items() for k in ks}; plain = lambda i: re.sub(r'\{0\.3:[0-9a-f]+\}', '', uk.get(i, ''))
    for k, i in ids.items():
        j = ids.get(k + '_S')
        if j and plain(i) != plain(j): print(f'#{j} [{k}_S]: обводка не збігається з рядком #{i}'); bad += 1
    print('помилок:', bad)
    sys.exit(1 if bad else 0)

"""Зібрати мод LayeredFS: build.py OUTDIR
Український текст іде в НІМЕЦЬКИЙ слот (голос ged читає нашу транслітерацію), locale.txt = EUR DE.
Неперекладені рядки — англійською."""
import json, re, sys, glob, collections
from pathlib import Path
from common import *
import lz, darc, pack, voice

out = Path(sys.argv[1])
keys = json.load(open(ROOT / 'translation' / 'keys.json'))
uk_read = {}
for f in sorted((ROOT / 'translation' / 'uk').glob('*.json')):
    for i, t in json.load(open(f)).items():
        for k in keys[i]: uk_read[tuple(k.split('/'))] = t
# спільний рядок не пасує до контексту (вкладка магазину з тегом роду -> квадрати) — переклад для окремого ключа
for k, t in json.load(open(ROOT / 'translation' / 'uk_keys.json')).items():
    if k != '_': assert tuple(k.split('/')) in uk_read, k; uk_read[tuple(k.split('/'))] = t
en = load_lang('en')
de = load_lang('de')   # _Attr: база німецька, рід/число — українські з translation/attr_uk.json
_ap = ROOT / 'translation' / 'attr_uk.json'
attr_uk = json.load(open(_ap)) if _ap.exists() else {}

def clean(t):
    return re.sub(r'\{7\.\d+:\}', '', t)          # артиклі з _Attr українській не потрібні

def voice_tags(b, v):
    """Відповідність тег видимого рядка -> тег голосового (з англійської пари)."""
    tb = [m.group(0) for m in HEX_TAG.finditer(b)]; tv = [m.group(0) for m in HEX_TAG.finditer(v)]
    if len(tb) == len(tv) and all(x.split(':')[0] == y.split(':')[0] for x, y in zip(tb, tv)):
        return dict(zip(tb, tv))
    return {}

def generic_voice_tag(m):
    g, p = int(m.group(1)), m.group(3)
    if g in (1, 2, 4) and p:
        b = bytearray.fromhex(p); b[1 if len(b) == 4 else 0] = 1
        return '{%s.%s:%s}' % (m.group(1), m.group(2), b.hex())
    return m.group(0)

def make_voice(uk, b, v):
    mp = voice_tags(b, v)
    t = HEX_TAG.sub(lambda m: mp.get(m.group(0)) or generic_voice_tag(m), uk)
    t = READ_TAG.sub(lambda m: '{%s.%s:%s|%s}' % (m.group(1), m.group(2), m.group(3),
                     '|'.join(voice.to_voice(x) for x in m.group(4).split('|')[1:])), t)
    return voice.to_voice(t)

stat = collections.Counter()
for f in sorted(glob.glob(str(ROOT / 'work/orig/romfs/message/*/*_EU_German_LZ.bin'))):
    raw = lz.dec(open(f, 'rb').read()); files = {}
    for p, data in darc.parse(raw):
        if not p.endswith('.msbt'): continue
        kind, stem = p.strip('/').split('/')[-2], Path(p).stem
        g = Path(f).parent.name
        labels = [l for l, _ in parse(data)]
        texts = []
        for l in labels:
            k = (g, kind, stem, l); kb = (g, 'ArcBase', stem, l)
            if stem.endswith('_Attr'):
                t = de[k]; c = attr_uk.get(f'{g}/{stem}/{l}')
                if c and t: t = c + t[3:]; stat['attr_uk'] += 1
                texts.append(t); continue
            if kind == 'ArcBase':
                if stem == 'Time' and l.endswith('_Voice') and k in uk_read:
                    # *_Voice у Time — лише для TTS (Week_Sun «So» / Week_Sun_Voice «Sonntag»): транслітерація, дні — «п'ятнадцяте»
                    t = uk_read[k]
                    if l.startswith('Day_') and t.isdigit(): t = voice.ord_uk(int(t), True)
                    texts.append(to_hex(voice.to_voice(t))); stat['time_voice'] += 1
                elif k in uk_read: texts.append(to_hex(clean(uk_read[k]))); stat['base_uk'] += 1
                else: texts.append(en[k]); stat['base_en'] += 1
            else:
                v = en.get(k, '')
                if not v and kb in uk_read and re.search(r'_Name(_P)?$|^Color$', stem):
                    # порожній голос назви = TTS читає ArcBase, а там кирилиця, якої німецький голос не вміє
                    texts.append(to_hex(voice.to_voice(re.sub(r' ?[♂♀]', '', clean(uk_read[kb]))))); stat['voice_name'] += 1; continue
                if not v: texts.append(''); continue
                if kb in uk_read and '<\\sing>' in v:
                    plain = re.sub(r'\{[^}]*\}|♪', ' ', uk_read[kb]).replace('\n', ' ')
                    texts.append(voice.to_song(plain, v)); stat['song_uk'] += 1
                elif kb in uk_read:
                    lead = re.match(r'(?:@\\[^\\]*\\|<\\[^>]*>)*', v).group(0)   # TTS-розмітка на початку
                    texts.append(lead + to_hex(make_voice(clean(uk_read[kb]), en.get(kb, ''), v))); stat['voice_uk'] += 1
                else: texts.append(v); stat['voice_en'] += 1
        files[p] = pack.msbt_build(data, texts)
    o = out / 'romfs' / Path(f).relative_to(ROOT / 'work/orig/romfs')
    o.parent.mkdir(parents=True, exist_ok=True)
    o.write_bytes(pack.lz11_compress(pack.darc_build(raw, files)))
(out / 'locale.txt').write_text('EUR DE')
print(dict(stat))

# Графіка: лише текстури зі списку translation/gfx_approved.json (погоджені) -> out/romfs/layout/*.ge
import json as _json, bclim
from PIL import Image
_ap = ROOT / 'translation' / 'gfx_approved.json'
approved = set(_json.load(open(_ap))) if _ap.exists() else set()
rgba8 = set(_json.load(open(ROOT / 'translation' / 'gfx_rgba8.json')))  # у грі RGBA4 -> RGBA8: плавне згладжування без 4-бітних сходинок
by_arc = collections.defaultdict(list)
for it in _json.load(open(ROOT / 'work/gfx/index.json')):
    if it['name'] in approved: by_arc[it['arc']].append(it)
for arc, its in by_arc.items():
    src = ROOT / 'work/orig/romfs/layout' / arc
    raw = lz.dec(src.read_bytes()); arcd = dict(darc.parse(raw)); files = {}
    for it in its:
        files[it['path']] = bclim.encode(Image.open(ROOT / 'work/gfx' / f"{it['name']}.uk.png"), arcd[it['path']], 'RGBA8' if it['name'] in rgba8 else None)
        stat['gfx'] += 1
    if arc == 'layout_title_LZ.bin.ge' and 'title__Touch_00' in approved:  # «Тиць!»: 5 літер замість 9
        import touch_layout
        files['/./blyt/Title.bclyt'] = touch_layout.patch_layout(arcd['/./blyt/Title.bclyt'], _json.load(open(touch_layout.LAYOUT))['x'])
    if arc == 'layout_title_LZ.bin.ge' and 'title__logo' in approved:  # «Томодачі Лайф»: текстури + панелі й ключі анімації
        import gfx_logo, numpy as _np
        assert (_np.array(Image.open(ROOT / 'work/gfx/title__logo.uk.png')) == gfx_logo.parts()[3]).all(), 'логотип змінився після погодження'
        files.update(gfx_logo.patch(arcd)); stat['gfx'] += 1
    o = out / 'romfs/layout' / arc; o.parent.mkdir(parents=True, exist_ok=True)
    o.write_bytes(pack.lz11_compress(pack.darc_build(raw, files)))
import gfx_model
stat['gfx'] += gfx_model.build(out, approved)  # написи на 3D-моделях -> out/romfs/model
print('gfx', stat['gfx'], 'з', len([n for n in approved if not n.startswith('home__')]))  # home__ — обкладинка меню HOME, не файли гри (gfx_cover.py)
# Звуки з німецьким голосом (_EU_GE: Варіо на Wii U, освідчення, карта) -> англійські записи
import sound_en
(out / 'romfs/sound').mkdir(parents=True, exist_ok=True)
(out / 'romfs/sound/clone_sound.bcsar').write_bytes(sound_en.patch((ROOT / 'work/orig/romfs/sound/clone_sound.bcsar').read_bytes())[0])
print('sound GE->EN ok')

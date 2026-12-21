"""Український текст -> запис для німецького голосу Nuance (ged): транслітерація під німецьку вимову.

Ідея як у DS-версії (катакана для японського рушія): рушій читає «рідну» орфографію,
а ми пишемо нею українські звуки. Німецька має х (ch), ш (sch), ц (z), ч (tsch), й (j), г≈h, коротке и≈i.
"""
import re

ONES = ['нуль', 'один', 'два', 'три', 'чотири', "п'ять", 'шість', 'сім', 'вісім', "дев'ять", 'десять',
        'одинадцять', 'дванадцять', 'тринадцять', 'чотирнадцять', "п'ятнадцять", 'шістнадцять',
        'сімнадцять', 'вісімнадцять', "дев'ятнадцять"]
TENS = ['', '', 'двадцять', 'тридцять', 'сорок', "п'ятдесят", 'шістдесят', 'сімдесят', 'вісімдесят', "дев'яносто"]
HUND = ['', 'сто', 'двісті', 'триста', 'чотириста', "п'ятсот", 'шістсот', 'сімсот', 'вісімсот', "дев'ятсот"]

def num_uk(n):
    """Ціле 0..999999 словами (називний, чол. рід)."""
    if n < 20: return ONES[n]
    if n < 100: return (TENS[n // 10] + ('' if n % 10 == 0 else ' ' + ONES[n % 10])).strip()
    if n < 1000: return (HUND[n // 100] + ('' if n % 100 == 0 else ' ' + num_uk(n % 100))).strip()
    th, r = divmod(n, 1000)
    t = num_uk(th)
    t = re.sub(r'один$', 'одна', t); t = re.sub(r'два$', 'дві', t)
    w = 'тисяча' if th % 10 == 1 and th % 100 != 11 else 'тисячі' if th % 10 in (2, 3, 4) and th % 100 not in (12, 13, 14) else 'тисяч'
    t = ('' if th == 1 else t + ' ') + w
    return t + ('' if r == 0 else ' ' + num_uk(r))

ORD = ['нульова', 'перша', 'друга', 'третя', 'четверта', "п'ята", 'шоста', 'сьома', 'восьма', "дев'ята", 'десята',
       'одинадцята', 'дванадцята', 'тринадцята', 'чотирнадцята', "п'ятнадцята", 'шістнадцята', 'сімнадцята',
       'вісімнадцята', "дев'ятнадцята", 'двадцята']

def ord_uk(n, neut=False):
    """Порядковий 0..39, жін. рід («перша») або середній («перше», для дат)."""
    w = ORD[n] if n <= 20 else 'тридцята' if n == 30 else ('двадцять ' if n < 30 else 'тридцять ') + ORD[n % 10]
    return w[:-1] + ('є' if w.endswith('я') else 'е') if neut else w

def time_uk(h, m, loc=False):
    """«13:00» -> «тринадцята година», після «о» -> «тринадцятій» (порядковий жін. рід, як «година»)."""
    w = ord_uk(h)
    if loc: w = w[:-1] + 'ій'   # лише останнє слово: перша->першій, третя->третій
    elif m == 0: w += ' година'
    return w + ('' if m == 0 else ' ' + num_uk(m))

TIME = re.compile(r'(\b[оО]б?\s+)?\b([01]?\d|2[0-4]):([0-5]\d)\b')
# «о 7:00 та 19:00»: друге «о» опущене, тож місцевий тримаємо до кінця переліку
TIME_LIST = re.compile(r'([оО]б?\s+)(\d{1,2}:\d\d)((?:\s*(?:,|та|і|й|або)\s*\d{1,2}:\d\d)+)')

def times(s):
    s = TIME_LIST.sub(lambda m: m.group(1) + m.group(2) + re.sub(r'(\d{1,2}:\d\d)', r'о \1', m.group(3)), s)
    return TIME.sub(lambda m: (m.group(1) or '') + time_uk(int(m.group(2)), int(m.group(3)), bool(m.group(1))), s)

VOWELS = 'аеєиіїоуюя'
BASE = {'а': 'a', 'б': 'b', 'в': 'w', 'г': 'h', 'ґ': 'g', 'д': 'd', 'е': 'e', 'ж': 'sch', 'з': 's', 'и': 'i',
        'і': 'i', 'ї': 'ji', 'й': 'j', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r',
        'с': 'ss', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'ch', 'ц': 'z', 'ч': 'tsch', 'ш': 'sch', 'щ': 'schtsch',
        'ь': '', 'ю': 'ju', 'я': 'ja', 'є': 'je'}

def word_de(w):
    lw = w.lower(); out = []
    isv = lambda ch: ch != '' and ch in VOWELS
    for i, c in enumerate(lw):
        nxt = lw[i + 1] if i + 1 < len(lw) else ''
        prv = lw[i - 1] if i else ''
        if c == 'с' and nxt in ('х', 'ш', 'ч', 'щ') and nxt: s = 'ß'         # щоб не злиплось у «sch»
        elif c == 'с' and (i == 0 or not isv(prv)) and not isv(nxt): s = 's'  # «ss» лише біля голосних
        elif c == 'х' and i == 0: s = 'h'            # нім. початкове Ch читається як «к»
        elif c == 'е' and not nxt: s = 'ä'          # кінцеве -е: [ɛ], не німецьке «шва»
        elif c == 'в' and not isv(nxt) and i > 0: s = 'u'   # «вчора», «прав» -> [u̯]
        elif c == 'ь' and nxt == 'о': s = 'j'
        elif c == "'": s = ''
        else: s = BASE.get(c, c)
        out.append(s)
    r = ''.join(out)
    return r[:1].upper() + r[1:] if w[:1].isupper() else r

CYR = re.compile(r"[а-яіїєґА-ЯІЇЄҐ'’]+")

def to_voice(t):
    """Текст з тегами -> голосовий текст (теги не чіпаємо, числа словами)."""
    parts = re.split(r'(\{[^}]*\}|<\\[^>]*>)', t)
    for i in range(0, len(parts), 2):
        parts[i] = times(parts[i])
        s = re.sub(r'\d+', lambda m: num_uk(int(m.group(0))) if len(m.group(0)) <= 6 else m.group(0), parts[i])
        s = s.replace('«', '').replace('»', '').replace('—', ',')
        parts[i] = CYR.sub(lambda m: word_de(m.group(0).replace('’', "'")), s)
    return ''.join(parts)

if __name__ == '__main__':
    assert num_uk(25) == 'двадцять п\'ять' and num_uk(2100) == 'дві тисячі сто' and num_uk(1000) == 'тисяча'
    assert word_de('щастя') == 'schtschasstja' and word_de('Привіт') == 'Priwit'
    assert to_voice('Привіт, {1.0:000100cd}! Маю 5 яблук.') == 'Priwit, {1.0:000100cd}! Maju pjat jabluk.'
    for s in ['Добрий ранок!', 'Я така щаслива сьогодні!', 'Хочеш поговорити про щось цікаве?', "Сім'я — це важливо."]:
        print(s, '->', to_voice(s))
    assert word_de('їв') == 'jiu' and word_de('Ха') == 'Ha' and word_de('схід') == 'ßchid'
    assert to_voice('13:00') == word_de('тринадцята') + ' ' + word_de('година')
    assert to_voice('щодня о 7:00 та 19:00!') == to_voice("щодня о сьомій та о дев'ятнадцятій!")
    assert time_uk(21, 30, True) == 'двадцять першій тридцять' and time_uk(3, 0, True) == 'третій'
    assert ord_uk(15, True) == "п'ятнадцяте" and ord_uk(3, True) == 'третє' and ord_uk(31, True) == 'тридцять перше' and ord_uk(30, True) == 'тридцяте'
    print('ok')


def syllables_uk(text):
    """Склади українського тексту (кирилиця): кожна голосна — ядро, приголосні між ядрами
    віддаємо наступному складу (крім першої з 2+), апостроф/ь — до попереднього."""
    out = []
    for w in re.findall(r"[А-ЯІЇЄҐа-яіїєґ'’ь]+|\d+", text):
        if w.isdigit(): out += syllables_uk(num_uk(int(w))); continue
        lw = w.lower(); idx = [i for i, ch in enumerate(lw) if ch in VOWELS]
        if not idx: (out.append(w) if not out else out.__setitem__(-1, out[-1] + w)); continue
        cuts = [0]
        for a, b in zip(idx, idx[1:]):
            gap = b - a - 1
            cut = a + 1 + (1 if gap >= 2 else 0)
            while cut < b and lw[cut] in "ь'’": cut += 1
            cuts.append(cut)
        cuts.append(len(w))
        out += [w[x:y] for x, y in zip(cuts, cuts[1:]) if w[x:y]]
    return out


def fit(sy, n):
    """Рівно n токенів зі складів: зайві склеюємо (найкоротші пари); якщо нот більше —
    рівномірно розтягуємо: нота j бере склад floor(j*S/n), повтор складу = протяжна голосна."""
    sy = list(sy) or ['ла']
    while len(sy) > n:
        i = min(range(len(sy) - 1), key=lambda j: len(sy[j]) + len(sy[j + 1]))
        sy[i:i + 2] = [sy[i] + sy[i + 1]]
    if len(sy) == n: return sy
    out, prev = [], -1
    for j in range(n):
        k = j * len(sy) // n
        if k == prev:
            vv = next((c for c in reversed(sy[k]) if c.lower() in VOWELS), 'а').lower()
            out.append({'я': 'а', 'ю': 'у', 'є': 'е', 'ї': 'і'}.get(vv, vv))
        else: out.append(sy[k])
        prev = k
    return out


SONG_NOTE = re.compile(r'(\{5\.0:([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})cd\})([^\n{<]*)')


def to_song(uk_plain, v):
    """Партитура v (англ. голос) з українськими складами замість англійських."""
    notes = list(SONG_NOTE.finditer(v))
    counts = [int(m.group(4), 16) for m in notes]
    toks = fit(syllables_uk(uk_plain), sum(counts))
    it = iter(toks); parts = []; pos = 0
    for m, c in zip(notes, counts):
        seg = ' '.join(word_de(next(it)) for _ in range(c))
        parts.append(v[pos:m.start(5)] + seg); pos = m.end(5)
    rest = v[pos:]
    rest = re.sub(r'(<\\lyrics>).*$', lambda mm: mm.group(1) + to_voice(uk_plain), rest, flags=re.S)
    return ''.join(parts) + rest


if __name__ == '__main__':
    assert syllables_uk('мама') == ['ма', 'ма'], syllables_uk('мама')
    assert len(fit(['a', 'b', 'c'], 2)) == 2 and len(fit(['a'], 3)) == 3
    v = '<\\sing><\\bpm=94>\n{5.0:001802cd}I used\n{5.0:011803cd}to take it\n<\\lyrics>I used to take it'
    s = to_song('Я пила каву', v)
    assert s.count('{5.0') == 2 and '<\\lyrics>' in s, s
    print(s); print('song ok')

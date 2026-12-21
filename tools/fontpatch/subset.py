"""Урізати шрифт для хука: без японських/китайських/корейських гліфів (крім тих, що є в текстах гри).
python3 subset.py IN.bcfnt OUT.bcfnt

Повний системний шрифт (3 МБ) у пам'яті гри забирав місце: гра падала, коли не могла виділити
574 КБ для моделі кімнати (дамп 2026-12-16, room_room034). Урізаний шрифт ~0.4 МБ.
Нова збірка: заголовок + FINF + заголовок TGLP як в оригіналі, далі лише потрібні листи, один CWDH
на всі гліфи, один CMAP-скан (метод 2) з усіма парами код->індекс."""
import glob, os, struct, sys
import numpy as np
from cfnt import Font

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import darc, lz, msbt  # noqa: E402

ROOT = os.path.join(HERE, '..', '..')


def cjk(c):
    # широкі форми (U+FF00–FFEF) і кану з пунктуацією (U+3000–30FF) лишаємо про запас (заготовки макетів «％»).
    # Квадрати «?» на вкладці магазину були НЕ через шрифт: у Sys_ButtonSeasonItem потрапив тег роду {10.8},
    # а кнопка теги не обробляє (виправлено в translation/uk_keys.json, 2026-12-17)
    return 0x3100 <= c <= 0x31FF or 0x3400 <= c <= 0x9FFF or 0xAC00 <= c <= 0xD7AF or 0xF900 <= c <= 0xFAFF


def text_chars():
    """Усі символи текстів гри: наша збірка + оригінальні EN/DE."""
    used = set()
    pats = ['out/**/romfs/message/**/*_LZ.bin', 'work/orig/romfs/message/**/*EU_German*_LZ.bin',
            'work/orig/romfs/message/**/*EU_English*_LZ.bin']
    for pat in pats:
        for p in glob.glob(os.path.join(ROOT, pat), recursive=True):
            d = lz.dec(open(p, 'rb').read())
            blobs = [d] if d[:8] == b'MsgStdBn' else [b for _, b in darc.parse(d) if b[:8] == b'MsgStdBn'] if d[:4] == b'darc' else []
            for b in blobs:
                for _, t in msbt.parse(b): used |= {ord(ch) for ch in t}
    assert len(used) > 100, 'тексти гри не знайдено'
    return used


def blk(magic, body):
    body += b'\0' * (-len(body) % 4); return magic + struct.pack('<I', 8 + len(body)) + body


def build(src, used):
    f = Font(src); cm = f.cmap()
    keep = {c: i for c, i in cm.items() if not cjk(c) or c in used}
    alt_codes = [c for c, i in cm.items() if i == f.alt]
    old = sorted(set(keep.values()) | {f.alt})  # порядок гліфів як в оригіналі
    new_of = {i: k for k, i in enumerate(old)}
    per = f.nc * f.nr; ns = -(-len(old) // per)
    d = f.d; tglp = f.pg - 8
    head = bytearray(d[:f.sp])  # CFNT + FINF + заголовок TGLP (+ вирівнювання до листів)
    t_size = struct.unpack_from('<I', d, tglp + 4)[0] - f.ns * f.ss + ns * f.ss
    struct.pack_into('<I', head, tglp + 4, t_size)
    struct.pack_into('<H', head, f.pg + 8, ns)
    g = Font(bytes(head) + bytes(ns * f.ss))  # порожні листи; шапка вже з новою кількістю
    for i in old: g.put(new_of[i], f.get(i))
    out = g.d
    assert len(out) == tglp + t_size, 'TGLP не впритул до кінця листів'
    pw = len(out) + 8
    out += blk(b'CWDH', struct.pack('<HHI', 0, len(old) - 1, 0) + b''.join(struct.pack('<bBB', *f.widths(i)) for i in old))
    pm = len(out) + 8
    pairs = sorted((c, new_of[i]) for c, i in keep.items())
    out += blk(b'CMAP', struct.pack('<HHHHIH', 0, 0xFFFF, 2, 0, 0, len(pairs)) + b''.join(struct.pack('<HH', *p) for p in pairs))
    struct.pack_into('<H', out, f.finf + 8 + 2, new_of[f.alt])  # alterCharIndex
    struct.pack_into('<II', out, f.finf + 8 + 12, pw, pm)        # ptrWidth, ptrMap
    struct.pack_into('<I', out, 12, len(out)); struct.pack_into('<I', out, 16, 4)
    return bytes(out), keep, old, alt_codes


def check(src, out, keep, old):
    f, g = Font(src), Font(out); cm = g.cmap()
    assert cm == {c: old.index(i) for c, i in keep.items()}, 'мапа'
    assert g.alt == old.index(f.alt)
    for k, i in enumerate(old):
        assert g.widths(k) == f.widths(i) and np.array_equal(g.get(k), f.get(i)), i
    p = struct.unpack_from('<H', out, 6)[0]; n = 0
    while p < len(out): n += 1; p += struct.unpack_from('<I', out, p + 4)[0]
    assert p == len(out) == struct.unpack_from('<I', out, 12)[0] and n == 4
    assert g.sp % 0x80 == 0, 'листи мають бути вирівняні на 0x80'


if __name__ == '__main__':
    src = open(sys.argv[1], 'rb').read(); used = text_chars()
    out, keep, old, alt = build(src, used); check(src, out, keep, old)
    lost = sorted(c for c in used if c >= 0x20 and c not in keep)
    assert not lost, ['%04x' % c for c in lost]
    open(sys.argv[2], 'wb').write(out)
    print('%d -> %d байт, гліфів %d, кодів %d, alt=%s' % (len(src), len(out), len(old), len(keep), [hex(c) for c in alt]))

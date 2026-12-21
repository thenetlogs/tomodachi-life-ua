"""Системний шрифт 3DS (cbf_std.bcfnt, CFNT v3) + українські літери -> romfs/font/cbf_std.bcfnt для хука code.ips.
python3 ua_font.py SYSTEM.bcfnt OUT.bcfnt
- є Є ґ Ґ — нові гліфи у вільних клітинках останнього листа (є/Є — дзеркало э/Э, ґ/Ґ — г/Г з вусиком);
- і ї І Ї — на гліфи латинських i ï I Ï;
- нові CMAP-блоки стоять першими в ланцюжку, діапазони точні (лише ці коди), тож решту мапи не зачіпають."""
import struct, sys
import numpy as np
from cfnt import Font

H = '.123456789ABCDEF'


def blk(magic, body):
    body += b'\0' * (-len(body) % 4); return magic + struct.pack('<I', 8 + len(body)) + body


def build(src):
    f = Font(src); d = f.d; cm = f.cmap(); n = f.ns * f.nc * f.nr
    last = max(cm.values()); free = list(range(last + 1, n)); assert len(free) >= 4, free
    new = {}
    for ch, base in (('є', 'э'), ('Є', 'Э')):  # дзеркало в межах ширини гліфа
        i = cm[ord(base)]; l, gw, cw = f.widths(i); g = f.get(i); g[:, :gw] = g[:, :gw][:, ::-1]
        new[ch] = (g, (cw - l - gw, gw, cw))
    for ch, base, rows, cols in (('ґ', 'г', range(8, 11), (7, 8, 9)), ('Ґ', 'Г', range(2, 6), (9, 10, 11))):
        i = cm[ord(base)]; g = f.get(i).copy(); top = int(np.nonzero(g.any(1))[0][0])
        stem = g[top + 4, :3]  # профіль вертикального штриха (ліва ніжка)
        for y in list(rows) + list(range(top, top + 3)): g[y, list(cols)] = np.maximum(g[y, list(cols)], stem)
        new[ch] = (g, f.widths(i))
    order = ['є', 'Є', 'ґ', 'Ґ']; idx = {}
    for ch, i in zip(order, free):
        f.put(i, new[ch][0]); idx[ch] = i
    for a, b in (('і', 'i'), ('ї', 'ï'), ('І', 'I'), ('Ї', 'Ï')): idx[a] = cm[ord(b)]
    end = len(d); assert end % 4 == 0
    # CWDH для нових гліфів, у кінець ланцюжка ширин
    s, e = idx['є'], idx['Ґ']
    cw = blk(b'CWDH', struct.pack('<HHI', s, e, 0) + b''.join(struct.pack('<bBB', *new[ch][1]) for ch in order))
    p = f.pw
    while struct.unpack_from('<I', d, p + 4)[0]: p = struct.unpack_from('<I', d, p + 4)[0]
    struct.pack_into('<I', d, p + 4, end + 8); d += cw
    # CMAP: таблиця (метод 1) на кожен суцільний діапазон кодів
    codes = sorted(ord(c) for c in idx); runs = []
    for c in codes:
        if runs and runs[-1][-1] == c - 1: runs[-1].append(c)
        else: runs.append([c])
    head = struct.unpack_from('<I', d, f.finf + 24)[0]; first = None; prev = None
    for r in runs:
        at = len(d)
        d += blk(b'CMAP', struct.pack('<HHHHI', r[0], r[-1], 1, 0, 0) + b''.join(struct.pack('<H', idx[chr(c)]) for c in r))
        if prev is None: first = at + 8
        else: struct.pack_into('<I', d, prev + 8, at + 8)
        prev = at + 8
    struct.pack_into('<I', d, prev + 8, head); struct.pack_into('<I', d, f.finf + 24, first)
    nb = struct.unpack_from('<I', d, 16)[0] + 1 + len(runs)
    struct.pack_into('<I', d, 12, len(d)); struct.pack_into('<I', d, 16, nb)
    return bytes(d), idx


def check(out, idx):
    f = Font(out); cm = f.cmap(); d = f.d
    for ch, i in idx.items(): assert cm[ord(ch)] == i, ch
    # блоки йдуть суцільно від заголовка до кінця файла, кількість збігається
    p = struct.unpack_from('<H', d, 6)[0]; k = 0
    while p < len(d): k += 1; p += struct.unpack_from('<I', d, p + 4)[0]
    assert p == len(d) == struct.unpack_from('<I', d, 12)[0] and k == struct.unpack_from('<I', d, 16)[0], (p, len(d), k)


if __name__ == '__main__':
    src = open(sys.argv[1], 'rb').read(); out, idx = build(src); check(out, idx)
    old = Font(src).cmap(); new = Font(out).cmap()
    assert all(new[c] == i for c, i in old.items()), 'стара мапа змінилась'
    open(sys.argv[2], 'wb').write(out); print(len(src), '->', len(out), {k: v for k, v in idx.items()})

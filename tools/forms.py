"""Теги з варіантами форм (8.x рід, 9.x число, 10.x комбо): hex <-> читабельний запис {g.t:HDR|форма1|форма2...}"""
import re, struct, collections
FORM_GROUPS = {8, 9, 10, 11}

def split_forms(hexp, h):
    b = bytes.fromhex(hexp); p = h; out = []
    while p < len(b):
        if p + 2 > len(b): return None
        n = struct.unpack_from('<H', b, p)[0]; p += 2
        if n % 2 or p + n > len(b): return None
        out.append(b[p:p+n].decode('utf-16le')); p += n
    return (b[:h].hex(), out) if out else None

def detect_headers(texts):
    """Для кожного типу тегу 8-11 знайти довжину заголовка, з якою розбираються ВСІ входження."""
    seen = collections.defaultdict(set)
    for t in texts:
        for m in re.finditer(r'\{(\d+)\.(\d+):([0-9a-f]+)\}', t):
            if int(m.group(1)) in FORM_GROUPS: seen[(int(m.group(1)), int(m.group(2)))].add(m.group(3))
    res = {}
    for k, vals in seen.items():
        for h in (0, 1, 2, 3, 4):
            if all(split_forms(v, h) for v in vals): res[k] = h; break
        else: res[k] = None
    return res

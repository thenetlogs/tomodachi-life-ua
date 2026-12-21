"""Запис форматів Tomodachi Life: MSBT (новий TXT2), DARC, LZ11."""
import struct, re

TAG = re.compile(r'\{(\d+)\.(\d+):([0-9a-f]*)\}|\{/(\d+)\.(\d+)\}')

def enc_text(s):
    """Рядок у форматі msbt.parse ({g.t:hex}, {/g.t}) -> UTF-16LE з нулем у кінці."""
    out = bytearray(); p = 0
    for m in TAG.finditer(s):
        out += s[p:m.start()].encode('utf-16le')
        if m.group(1) is not None:
            prm = bytes.fromhex(m.group(3))
            out += struct.pack('<HHHH', 0xE, int(m.group(1)), int(m.group(2)), len(prm)) + prm
        else:
            out += struct.pack('<HHH', 0xF, int(m.group(4)), int(m.group(5)))
        p = m.end()
    out += s[p:].encode('utf-16le') + b'\0\0'
    return bytes(out)

def msbt_build(orig, texts):
    """orig: байти MSBT (LE); texts: список рядків у порядку TXT2. Інші секції без змін."""
    assert orig[:8] == b'MsgStdBn' and orig[8:10] == b'\xff\xfe'
    nsec = struct.unpack_from('<H', orig, 0xE)[0]
    out = bytearray(orig[:0x20]); p = 0x20
    for _ in range(nsec):
        mg = orig[p:p+4]; sz = struct.unpack_from('<I', orig, p+4)[0]
        body = orig[p+16:p+16+sz]
        if mg == b'TXT2':
            n = struct.unpack_from('<I', body, 0)[0]; assert n == len(texts), (n, len(texts))
            enc = [enc_text(t) for t in texts]; off = 4 + 4*n; tab = bytearray(struct.pack('<I', n))
            for e in enc: tab += struct.pack('<I', off); off += len(e)
            body = bytes(tab) + b''.join(enc)
        out += mg + struct.pack('<I', len(body)) + orig[p+8:p+16] + body
        out += b'\xab' * (-len(out) % 16)
        p = p + 16 + sz; p = (p + 15) & ~15
    struct.pack_into('<I', out, 0x12, len(out))
    return bytes(out)

def darc_build(orig, files):
    """orig: байти DARC; files: {шлях: байти} (шляхи як у darc.parse). Таблиця й порядок даних як в оригіналі."""
    to, tl, do = struct.unpack_from('<III', orig, 0x10)
    n = struct.unpack_from('<I', orig, to+8)[0]
    ents = [list(struct.unpack_from('<III', orig, to+i*12)) for i in range(n)]
    noff = to + n*12
    def name(o):
        e = orig.index(b'\0\0', noff+o); e += (e - noff - o) & 1
        return orig[noff+o:e].decode('utf-16le')
    paths = {}; dirs = []
    for i, (a, b, c) in enumerate(ents):
        while dirs and i >= dirs[-1][0]: dirs.pop()
        nm = name(a & 0xFFFFFF); p = '/'.join([x[1] for x in dirs] + [nm])
        if a >> 24: dirs.append((c, nm))
        else: paths[i] = p
    order = sorted(paths, key=lambda i: ents[i][1])
    out = bytearray(orig[:do]); 
    for i in order:
        a, b, c = ents[i]
        out += b'\0' * (-len(out) % (0x80 if paths[i].endswith('.bclim') else 0x20))  # текстури — як в оригіналі
        data = files.get(paths[i], orig[b:b+c])
        ents[i][1], ents[i][2] = len(out), len(data)
        out += data
    for i, e in enumerate(ents): struct.pack_into('<III', out, to+i*12, *e)
    struct.pack_into('<I', out, 0xC, len(out))
    return bytes(out)

def lz11_compress(d):
    """Жадібний LZ11 (вікно 4096, довжина до 0x10110)."""
    out = bytearray([0x11]) + (len(d).to_bytes(3, 'little') if len(d) < 1 << 24 else b'\0\0\0' + len(d).to_bytes(4, 'little'))
    if len(d) >= 1 << 24: out = bytearray([0x11, 0, 0, 0]) + len(d).to_bytes(4, 'little')
    heads = {}; i = 0; n = len(d)
    while i < n:
        fpos = len(out); out.append(0); flags = 0
        for bit in range(8):
            if i >= n: break
            best_len = best_dist = 0
            key = d[i:i+3]
            if len(key) == 3:
                for j in reversed(heads.get(key, ())):
                    if i - j > 4096: break
                    l = 3; mx = min(0x10110, n - i)
                    while l < mx and d[j+l] == d[i+l]: l += 1
                    if l > best_len: best_len, best_dist = l, i - j
                    if l == mx: break
            if best_len >= 3:
                flags |= 0x80 >> bit; ds = best_dist - 1; L = best_len
                if L <= 0x10: out += bytes([((L-1) << 4) | (ds >> 8), ds & 0xFF])
                elif L <= 0x110: L -= 0x11; out += bytes([L >> 4, ((L & 0xF) << 4) | (ds >> 8), ds & 0xFF])
                else: L -= 0x111; out += bytes([0x10 | (L >> 12), (L >> 4) & 0xFF, ((L & 0xF) << 4) | (ds >> 8), ds & 0xFF])
                step = best_len
            else:
                out.append(d[i]); step = 1
            for k in range(i, i + step):
                kk = d[k:k+3]
                if len(kk) == 3:
                    lst = heads.setdefault(kk, [])
                    lst.append(k)
                    if len(lst) > 64: del lst[:32]
            i += step
        out[fpos] = flags
    out += b'\0' * (-len(out) % 4)
    return bytes(out)

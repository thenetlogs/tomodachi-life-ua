"""Німецькі записи голосу (*_EU_GE) -> англійські (*_EU_EN) у clone_sound.bcsar.
Гра з locale EUR DE бере звуки з суфіксом _EU_GE (Варіо на Wii U, освідчення, карта). Переводимо в INFO
посилання кожного _EU_GE-звуку/банку на запис його _EU_EN-пари: працює і для пошуку за назвою, і за ID.
sound_en.py SRC.bcsar OUT.bcsar"""
import struct, sys

def u16(d, o): return struct.unpack_from('<H', d, o)[0]
def u32(d, o): return struct.unpack_from('<I', d, o)[0]

def patch(d):
    d = bytearray(d)
    assert d[:4] == b'CSAR'
    blocks = {u16(d, 0x14 + i * 12): u32(d, 0x14 + i * 12 + 4) for i in range(u16(d, 0x10))}
    strg, info = blocks[0x2000] + 8, blocks[0x2001] + 8
    st = strg + u32(d, strg + 4); tree = strg + u32(d, strg + 12)
    names = []
    for i in range(u32(d, st)):
        o, sz = u32(d, st + 4 + i * 12 + 4), u32(d, st + 4 + i * 12 + 8)
        names.append(bytes(d[st + o:st + o + sz]).rstrip(b'\0').decode())
    item = {}
    for i in range(u32(d, tree + 4)):
        n = tree + 8 + i * 20
        if u16(d, n) & 1: item[names[u32(d, n + 12)]] = u32(d, n + 16)
    tables = {1: info + u32(d, info + 4), 3: info + u32(d, info + 12)}  # 0x2100 звуки, 0x2101 банки
    done = []
    for name, ge in item.items():
        if not name.endswith('_EU_GE'): continue
        en = item[name[:-6] + '_EU_EN']
        assert ge >> 24 == en >> 24 and ge >> 24 in tables, name
        t = tables[ge >> 24]
        d[t + 4 + (ge & 0xffffff) * 8 + 4:t + 4 + (ge & 0xffffff) * 8 + 8] = d[t + 4 + (en & 0xffffff) * 8 + 4:t + 4 + (en & 0xffffff) * 8 + 8]
        done.append(name)
    return bytes(d), sorted(done)

if __name__ == '__main__':
    src = open(sys.argv[1], 'rb').read()
    out, done = patch(src)
    # self-check: кожен _EU_GE тепер вказує туди ж, куди _EU_EN; інших змін нема
    again, _ = patch(out)
    assert again == out and len(out) == len(src)
    assert sum(a != b for a, b in zip(src, out)) <= len(done) * 4
    open(sys.argv[2], 'wb').write(out)
    print(len(done), 'GE->EN:', ' '.join(done))

"""«Тиць!» на титулці: 5 літер замість 9 — позиції панелей у Title.bclyt, зайві ховаємо (кличе build.py)."""
import struct
from pathlib import Path

LAYOUT = Path(__file__).resolve().parent.parent / 'translation/title_touch.json'


def patch_layout(d, xs):
    """Title.bclyt (DE, 9 літер): Null_00..04 -> позиції xs, панелі Touch_05_00..08_00 сховати (анімація видимість не чіпає)."""
    d = bytearray(d); o = struct.unpack_from('<H', d, 6)[0]; done = set()
    for _ in range(struct.unpack_from('<I', d, 0x10)[0]):
        mg = bytes(d[o:o + 4]); nm = bytes(d[o + 0xc:o + 0x1c]).split(b'\0')[0].decode('latin1')
        if mg == b'pan1' and nm in [f'Null_0{k}' for k in range(len(xs))]:
            struct.pack_into('<f', d, o + 0x24, float(xs[int(nm[-1])])); done.add(nm)
        if mg == b'pic1' and nm in [f'Touch_0{k}_00' for k in range(len(xs), 9)]:
            d[o + 8] &= ~1; done.add(nm)
        o += struct.unpack_from('<I', d, o + 4)[0]
    assert len(done) == 9, done
    return bytes(d)

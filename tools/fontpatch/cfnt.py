"""Читання/запис гліфів системного шрифту 3DS (CFNT v3, TGLP A4, листи 128×32 з тайлами 8×8 у порядку Мортона)."""
import struct
import numpy as np


class Font:
    def __init__(self, d):
        self.d = bytearray(d); d = self.d
        o = struct.unpack_from('<H', d, 6)[0]; self.finf = o
        (_, _, _, self.alt, _, _, _, _, self.pg, self.pw, self.pm, *_x) = struct.unpack_from('<IBBHBBBBIIIBBBB', d, o + 4)
        t = self.pg
        (self.cw, self.ch, self.bl, self.mcw, self.ss, self.ns, self.fmt, self.nc, self.nr, self.sw, self.sh, self.sp) = struct.unpack_from('<BBBBIHHHHHHI', d, t)
        assert self.fmt == 11, 'очікую A4'

    def cmap(self):
        """{код: індекс} з усіх секцій CMAP (перший збіг діапазону виграє, як у nn::font)."""
        out = {}; p = self.pm; secs = []
        while p:
            b, e, m, _, nx = struct.unpack_from('<HHHHI', self.d, p); secs.append((b, e, m, p + 12)); p = nx
        for b, e, m, q in reversed(secs):  # пізніші перезаписуються ранішими
            if m == 0:
                off = struct.unpack_from('<H', self.d, q)[0]; out.update({c: off + c - b for c in range(b, e + 1)})
            elif m == 1:
                out.update({c: struct.unpack_from('<H', self.d, q + 2 * (c - b))[0] for c in range(b, e + 1)})
            else:
                n = struct.unpack_from('<H', self.d, q)[0]
                out.update(dict(struct.unpack_from('<%dH' % (2 * n), self.d, q + 2)[i:i + 2] for i in range(0, 2 * n, 2)))
        return {c: i for c, i in out.items() if i != 0xFFFF}

    def widths(self, i):
        p = self.pw
        while p:
            s, e, nx = struct.unpack_from('<HHI', self.d, p)
            if s <= i <= e: return tuple(struct.unpack_from('<bBB', self.d, p + 8 + 3 * (i - s)))
            p = nx

    def _pos(self, i):
        sheet, cell = divmod(i, self.nc * self.nr); r, c = divmod(cell, self.nc)
        return self.sp + sheet * self.ss, c * (self.cw + 1) + 1, r * (self.ch + 1) + 1

    @staticmethod
    def _addr(x, y, w):  # A4: тайли 8×8, всередині — Мортон; 2 пікселі в байті (нижні 4 біти — парний)
        tile = (y // 8) * (w // 8) + x // 8; mx = my = 0
        for b in range(3): mx |= ((x >> b) & 1) << (2 * b); my |= ((y >> b) & 1) << (2 * b + 1)
        return tile * 64 + (mx | my)

    def get(self, i):
        base, x0, y0 = self._pos(i); g = np.zeros((self.ch, self.cw), np.uint8)
        for y in range(self.ch):
            for x in range(self.cw):
                a = self._addr(x0 + x, y0 + y, self.sw); v = self.d[base + a // 2]
                g[y, x] = (v >> 4) if a & 1 else (v & 15)
        return g

    def put(self, i, g):
        base, x0, y0 = self._pos(i)
        for y in range(self.ch):
            for x in range(self.cw):
                a = self._addr(x0 + x, y0 + y, self.sw); p = base + a // 2; v = int(g[y, x]) & 15
                self.d[p] = (self.d[p] & 0x0F) | (v << 4) if a & 1 else (self.d[p] & 0xF0) | v

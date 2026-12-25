"""Self-check for upper.s: the game's patched to_upper in unicorn against Python's str.upper. VER=base for the base game."""
import os, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
VER = os.environ.get('VER', 'update')
orig = open(os.path.join(build.ROOT, 'work/%s/code.bin' % ('orig' if VER == 'base' else 'upd')), 'rb').read()
new = build.apply_ips(orig, open(os.path.join(build.HERE, 'code_base.ips' if VER == 'base' else 'code.ips'), 'rb').read())
FN = build.VERSIONS[VER]['UPPER'] - 0x150; ST = 0x30000000


def table(code):
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM); u.mem_map(0x100000, (len(code) + 0xfff) & ~0xfff); u.mem_write(0x100000, code); u.mem_map(ST, 0x1000)
    out = {}
    for c in range(0x20, 0x600):
        u.mem_write(ST, b'\0\0'); u.reg_write(UC_ARM_REG_R0, ST); u.reg_write(UC_ARM_REG_R1, c)
        u.reg_write(UC_ARM_REG_LR, ST + 0x800); u.reg_write(UC_ARM_REG_SP, ST + 0x700); u.emu_start(FN, ST + 0x800, count=200)
        out[c] = int.from_bytes(u.mem_read(ST, 2), 'little') if u.reg_read(UC_ARM_REG_R0) else c
    return out


a, b = table(orig), table(new)
for c in 'абвгґдеєжзиіїйклмнопрстуфхцчшщьюя': assert chr(b[ord(c)]) == c.upper(), (c, chr(b[ord(c)]))
for c in range(0x20, 0x600): assert a[c] == b[c] or 0x44f <= c <= 0x45f or c == 0x491, hex(c)
assert all(b[c] == c for c in range(0x400, 0x430))
print('upper ok; before:', ''.join(chr(a[ord(c)]) for c in 'яіїєґ'), 'after:', ''.join(chr(b[ord(c)]) for c in 'яіїєґ'))

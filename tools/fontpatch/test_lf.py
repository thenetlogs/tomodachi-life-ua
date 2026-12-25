"""Self-check for lf.s: run the patched code.bin hook in unicorn on real UA item names.
python3 test_lf.py  (needs ../../work/upd/code.bin and a built code.ips; VER=base: work/orig and code_base.ips)"""
import glob, json, os, re, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
VER = os.environ.get('VER', 'update')

ROOT = build.ROOT
code = build.apply_ips(open(os.path.join(ROOT, 'work/%s/code.bin' % ('orig' if VER == 'base' else 'upd')), 'rb').read(),
                       open(os.path.join(build.HERE, 'code_base.ips' if VER == 'base' else 'code.ips'), 'rb').read())
w = struct.unpack_from('<I', code, build.VERSIONS[VER]['LF'] - build.BASE)[0]
HOOK = build.VERSIONS[VER]['LF'] + 8 + (((w & 0xFFFFFF) ^ 0x800000) - 0x800000) * 4
GROUPS = 'а б в гґ д еє ж з іиїй к л м н о п р с т у ф х ц ч шщ ю я'.split()
CLS = {c: i for i, g in enumerate(GROUPS) for c in g + g.upper()}
SCENE, STACK, RET = 0x20000000, 0x30000000, 0x40000000


def run(word, bucket_count=0):
    u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    u.mem_map(0x100000, (len(code) + 0xfff) & ~0xfff); u.mem_write(0x100000, code)
    for a in (SCENE, STACK, RET): u.mem_map(a, 0x10000)
    for k in range(26): u.mem_write(SCENE + 0x913c + 2 * k, struct.pack('<H', bucket_count))
    sp = STACK + 0x8000
    u.mem_write(sp, word.encode('utf-16le') + b'\0\0')
    u.reg_write(UC_ARM_REG_SP, sp); u.reg_write(UC_ARM_REG_R4, SCENE)
    u.reg_write(UC_ARM_REG_R0, len(word)); u.reg_write(UC_ARM_REG_LR, RET)
    for r in (UC_ARM_REG_R3, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7): u.reg_write(r, 0x1234)
    u.emu_start(HOOK, RET, count=2000)
    assert u.reg_read(UC_ARM_REG_SP) == sp and u.reg_read(UC_ARM_REG_R4) == SCENE
    assert all(u.reg_read(r) == 0x1234 for r in (UC_ARM_REG_R3, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7))
    return u.reg_read(UC_ARM_REG_R2), u.reg_read(UC_ARM_REG_R1)


def expect(word):
    f = CLS.get(word[0]); l = next((CLS[c] for c in reversed(word) if c in CLS), None)
    return (0xff, None) if f is None else (f, l)


assert run('сіль') == (CLS['с'], CLS['л'])
assert run('ҐАНОК') == (CLS['г'], CLS['к'])
assert run('їжак') == (CLS['і'], CLS['к']) and run('яйце') == (CLS['я'], CLS['е'])
assert run('консоль NES') == (CLS['к'], CLS['л'])
assert run('R.O.B.')[0] == 0xff and run('Eiswaffel')[0] == 0xff
assert run('кіт', bucket_count=64)[0] == 0xff and run('кіт', bucket_count=63)[0] == CLS['к']
n = 0
for f in glob.glob(os.path.join(ROOT, 'translation/uk/*.json')):
    d = json.load(open(f))
    for v in (d.values() if isinstance(d, dict) else d):
        if isinstance(v, str) and 0 < len(v) < 60 and '\n' not in v and '{' not in v:
            got, want = run(v), expect(v)
            assert got[0] == want[0] and (got[0] == 0xff or got[1] == want[1]), (v, got, want)
            n += 1
print('lf ok: %d strings' % n)

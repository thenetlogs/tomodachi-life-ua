"""Self-check for sing.s: run the patched hook in unicorn on every song line, compare with voice.word_de.
python3 test_sing.py  (needs ../../work/upd/code.bin and a built code.ips; VER=base: work/orig and code_base.ips)"""
import glob, json, os, re, struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import *
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
import build, voice
VER = os.environ.get('VER', 'update')

V = build.VERSIONS[VER]
code = build.apply_ips(open(os.path.join(build.ROOT, 'work/%s/code.bin' % ('orig' if VER == 'base' else 'upd')), 'rb').read(),
                       open(os.path.join(build.HERE, 'code_base.ips' if VER == 'base' else 'code.ips'), 'rb').read())
STACK = 0x30000000
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
        UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11]
u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
u.mem_map(0x100000, (len(code) + 0xfff) & ~0xfff); u.mem_write(0x100000, code); u.mem_map(STACK, 0x10000)


def sing(text):
    sp = STACK + 0x8000; buf = sp + 0x10
    raw = text.encode('utf-16le') + b'\0\0'; assert len(raw) <= 0x200
    u.mem_write(sp, b'\xAA' * 0x300); u.mem_write(buf, raw)
    u.reg_write(UC_ARM_REG_SP, sp); u.reg_write(UC_ARM_REG_R2, buf)
    for i, r in enumerate(REGS): u.reg_write(r, 0x1000 + i)
    u.emu_start(V['SING'], V['Sing'], count=200000)     # from the patched call to the original callee
    assert u.reg_read(UC_ARM_REG_PC) == V['Sing'] and u.reg_read(UC_ARM_REG_LR) == V['SING'] + 4
    assert u.reg_read(UC_ARM_REG_SP) == sp and u.reg_read(UC_ARM_REG_R2) == buf
    assert all(u.reg_read(r) == 0x1000 + i for i, r in enumerate(REGS))
    assert u.mem_read(sp, 0x10) == b'\xAA' * 0x10 and u.mem_read(buf + 0x200, 0x20) == b'\xAA' * 0x20
    return bytes(u.mem_read(buf, 0x200)).decode('utf-16le').split('\0')[0]


def sung(ch):
    u.reg_write(UC_ARM_REG_R0, ord(ch)); u.reg_write(UC_ARM_REG_LR, STACK); u.reg_write(UC_ARM_REG_SP, STACK + 0x8000)
    u.emu_start(V['SUNG'], STACK, count=50)
    return u.reg_read(UC_ARM_REG_R0)


def expect(t):
    t = re.sub(r"(?<![а-яіїєґА-ЯІЇЄҐ'’])([бвгґджзйклмнпрстфхцчшщБВГҐДЖЗЙКЛМНПРСТФХЦЧШЩ]) (?=[а-яіїєґА-ЯІЇЄҐ'’])",
               lambda m: voice.word_de(m.group(1)), t)
    return voice.CYR.sub(lambda m: voice.word_de(m.group(0).replace('’', "'")), t)


assert [sung(c) for c in 'azAZ09äß'] == [1] * 8 and [sung(c) for c in " .-!'я€♪"] == [0] * 8
assert sing('Je suis 1, ok!') == 'Je suis 1, ok!' and sing('') == ''
sing('щ' * 255)                                          # the longest possible line stays in the buffer
if __name__ == '__main__':
    lines = [l.strip('\n') for l in open(sys.argv[1], encoding='utf-8')] if len(sys.argv) > 1 else []
    lines += ['Спати ніколи не хочу', "Сім'я — це П’ять", 'З тобою й без тебе', 'ЩО Є? Їжак, Ґава!', 'Він прийшов у Львів', 'сьогодні схід щастя', 'Е']
    bad = 0
    for l in lines:
        g, w = sing(l), expect(l)
        if g != w: bad += 1; print('DIFF', repr(l), repr(g), repr(w))
        assert not l.strip() or not voice.CYR.search(l) or any(sung(c) for c in g), l
    for l in lines[-7:]: print(l, '->', sing(l))
    print('sing: %d lines, differ %d, longest %d' % (len(lines), bad, max(len(sing(l)) for l in lines)))
    sys.exit(bool(bad))

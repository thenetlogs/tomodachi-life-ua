"""Розпакувати message/*_EU_<Lang>_LZ.bin у work/<lang>/<Group>/...: unpack.py ROMFS LANG OUT"""
import sys, os
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))
import lz, darc
romfs, lang, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
for f in sorted((romfs / 'message').glob(f'*/*_EU_{lang}_LZ.bin')):
    grp = f.parent.name
    for p, b in darc.parse(lz.dec(f.read_bytes())):
        o = out / grp / p.strip('/')
        o.parent.mkdir(parents=True, exist_ok=True); o.write_bytes(b)

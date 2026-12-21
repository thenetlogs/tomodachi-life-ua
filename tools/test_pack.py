"""Перевірка: усі англ. архіви message -> розпакувати -> зібрати заново -> однаково."""
import sys, os, glob, time
sys.path.insert(0, os.path.dirname(__file__))
import lz, darc, msbt, pack
t = time.time(); bad = 0; n = 0
for f in sorted(glob.glob(sys.argv[1] + '/message/*/*_EU_English_LZ.bin')):
    raw = lz.dec(open(f, 'rb').read()); files = {}
    for p, b in darc.parse(raw):
        if p.endswith('.msbt'):
            nb = pack.msbt_build(b, [t for _, t in msbt.parse(b)])
            if nb != b: bad += 1; print('MSBT differs', f, p)
            files[p] = nb
    d2 = pack.darc_build(raw, files)
    if d2 != raw: bad += 1; print('DARC differs', f, len(d2), len(raw))
    if lz.dec(pack.lz11_compress(raw)) != raw: bad += 1; print('LZ differs', f)
    n += 1
print('archives', n, 'bad', bad, '%.0fs' % (time.time() - t))

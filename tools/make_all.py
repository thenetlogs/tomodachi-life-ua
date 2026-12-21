"""Зібрати переклад із твого власного дампа: make_all.py ГРА.3ds cbf_std.bcfnt -> out/luma/titles/000400000008C400/
ГРА.3ds — розшифрований дамп Tomodachi Life (Europe) Rev 2; cbf_std.bcfnt — системний шрифт консолі (див. README): у ньому домальовуються і ї є ґ."""
import hashlib, json, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
T = Path(__file__).resolve().parent; R = T.parent; W = R / 'work'; O = R / 'out/luma/titles/000400000008C400'


def run(*a): subprocess.run([sys.executable, '-W', 'ignore', *map(str, a)], check=True, cwd=T)


def differ(kind, base):  # файли, що відрізняються від зразка з tools/manifest.json
    sha = lambda p: hashlib.sha1(p.read_bytes()).hexdigest() if p.is_file() else ''
    return [f for f, h in json.loads((T / 'manifest.json').read_text())[kind].items() if sha(base / f) != h]


def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    rom, font = (Path(a).resolve() for a in sys.argv[1:])
    for f in (rom, font):
        if not f.is_file(): sys.exit(f'нема файла: {f}')
    if font.read_bytes()[:4] != b'CFNT': sys.exit(f'{font.name}: це не розпакований шрифт BCFNT')
    if not (W / 'orig/romfs/message').exists(): run('romfs.py', rom, W / 'orig')
    bad = differ('in', W / 'orig/romfs')
    if bad: sys.exit(f'Це не та версія гри: {len(bad)} файлів інші ({bad[0]}…). Потрібна Tomodachi Life (Europe) Rev 2. Видали теку work і запусти з правильним дампом.')
    if O.exists(): shutil.rmtree(O)  # без залишків попередньої збірки
    lang = dict(en='English', de='German', fr='French', es='Spanish', it='Italian', nl='Dutch')
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda k: run('unpack.py', W / 'orig/romfs', lang[k], W / k), lang))
    run('gfx_extract.py'); run('gfx_apply.py'); run('build.py', O)
    shutil.copy(T / 'fontpatch/code.ips', O / 'code.ips'); (O / 'romfs/font').mkdir(exist_ok=True)
    run('fontpatch/ua_font.py', font, W / 'cbf_std.ua.bcfnt'); run('fontpatch/subset.py', W / 'cbf_std.ua.bcfnt', O / 'romfs/font/cbf_std.bcfnt')
    bad = differ('out', O); print('перевірка: збіглося з випущеною збіркою' if not bad else f'УВАГА: відрізняється від випущеної збірки: {bad}')
    print('готово:', O)


if __name__ == '__main__': main()

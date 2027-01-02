"""SkyGrind combined resource pack v2.38.0 (2027-01-02): v2.37.0 plus the painted chest menus "The Engine"
(drawn by tools/menu_engine.py into pack/).
    python3 -I tools/build_v2_38_0.py
Builds releases/...-v2.38.0.zip from the v2.37.0 zip and the new pack/ files."""
from pathlib import Path
import hashlib, json, zipfile

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.37.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.38.0.zip'
STAMP = (2027, 1, 2, 0, 0, 0)
NEW_FILES = ['assets/nexum/font/menu_engine.json', 'assets/nexum/items/menu_close.json', 'assets/nexum/models/item/menu_close.json',
             'assets/nexum/textures/item/menu_close.png'] + sorted(
    p.relative_to(ROOT / 'pack').as_posix() for p in (ROOT / 'pack/assets/nexum/textures/font/menu').glob('*.png'))
REPLACED = ['assets/minecraft/font/default.json']
with zipfile.ZipFile(BASE) as z:
    base = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    infos = {n: z.getinfo(n) for n in base}
assert not any(n in base for n in NEW_FILES), 'already in the base pack'
meta = json.loads(base['pack.mcmeta'])
meta['pack']['description'] = meta['pack']['description'].replace('v2.37.0', 'v2.38.0') + ', painted menus'
meta_b = (json.dumps(meta, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
changed = {n: (ROOT / 'pack' / n).read_bytes() for n in NEW_FILES + REPLACED}
changed['pack.mcmeta'] = meta_b
with zipfile.ZipFile(NEW, 'w', zipfile.ZIP_DEFLATED) as out:
    for n, b in base.items():
        if n not in changed:
            out.writestr(infos[n], b, zipfile.ZIP_DEFLATED)
    for n in sorted(changed):
        out.writestr(zipfile.ZipInfo(n, STAMP), changed[n], zipfile.ZIP_DEFLATED)
(ROOT / 'pack/pack.mcmeta').write_bytes(meta_b)
with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None and set(z.namelist()) == set(base) | set(NEW_FILES)
print('sha1', hashlib.sha1(NEW.read_bytes()).hexdigest())

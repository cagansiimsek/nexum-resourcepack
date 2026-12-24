"""SkyGrind combined resource pack v2.33.0 (2026-12-24): v2.32.0 plus the Frost Fair winter cosmetics of the Snowfall Crate
(three hats acc_woolly_winter_hat, acc_midwinter_hood, acc_frost_crown and two Town ornaments ornament_snowman,
ornament_midwinter_tree; drawn by tools/winter_cosmetics.py into pack/) and the [Rime Breaker] tag badge (U+E2BB, from Skygrind rank-badges).
    python3 -I tools/build_v2_33_0.py
Builds releases/...-v2.33.0.zip from the v2.32.0 zip and the new pack/ files."""
from pathlib import Path
import hashlib, json, zipfile

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.32.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.33.0.zip'
STAMP = (2026, 12, 24, 0, 0, 0)
NEW_FILES = []
for ns, kind in (('grindcore', ''), ('nexum', 'ornament/')):
    ids = ('acc_woolly_winter_hat', 'acc_midwinter_hood', 'acc_frost_crown') if ns == 'grindcore' else ('ornament_snowman', 'ornament_midwinter_tree')
    for i in ids:
        NEW_FILES += [f'assets/{ns}/items/{i}.json', f'assets/{ns}/models/item/{kind}{i}.json', f'assets/{ns}/textures/item/{kind}{i}.png']
NEW_FILES += ['assets/nexum/textures/font/rank_badges/tag-rime-breaker.png']
REPLACED = ['assets/nexum/font/rank_badges.json']
with zipfile.ZipFile(BASE) as z:
    base = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    infos = {n: z.getinfo(n) for n in base}
assert not any(n in base for n in NEW_FILES), 'already in the base pack'
meta = json.loads(base['pack.mcmeta'])
meta['pack']['description'] = meta['pack']['description'].replace('v2.32.0', 'v2.33.0') + ', winter cosmetics'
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

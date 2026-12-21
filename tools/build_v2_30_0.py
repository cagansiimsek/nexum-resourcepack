"""SkyGrind combined resource pack v2.30.0 (2026-12-21): v2.29.0 plus the Fishing Rod look (feedback #250, owner "yep"):
grindcore:fishing_rod, a 16x16 rod (wrapped grip, gold ferrules and reel, teal line) with a light that runs up the shaft every
few seconds (animated texture), and its cast state (no line) through the minecraft:fishing_rod/cast condition.
    (vanilla fishing_rod.png + fishing_rod_cast.png of the 1.21.4 assets in /tmp/vrod) python3 tools/fishing_rod.py
    python3 -I tools/build_v2_30_0.py /tmp/rod"""
from pathlib import Path
import json, sys, zipfile

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve()
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.29.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.30.0.zip'
STAMP = (2026, 12, 21, 0, 0, 0)
J = lambda o: (json.dumps(o, indent=2) + '\n').encode()
# 10 frames: 7 shimmer steps (2 ticks each), then 3 still frames, the last held 60 ticks (3 s) before the next shimmer
ANIM = J({"animation": {"frames": [{"index": i, "time": 2} for i in range(9)] + [{"index": 9, "time": 60}]}})
files = {
    'assets/grindcore/items/fishing_rod.json': J({"model": {"type": "minecraft:condition", "property": "minecraft:fishing_rod/cast",
        "on_true": {"type": "minecraft:model", "model": "grindcore:item/fishing_rod_cast"},
        "on_false": {"type": "minecraft:model", "model": "grindcore:item/fishing_rod"}}}),
    'assets/grindcore/models/item/fishing_rod.json': J({"parent": "minecraft:item/handheld_rod",
        "textures": {"layer0": "grindcore:item/tools/fishing_rod"}}),
    'assets/grindcore/models/item/fishing_rod_cast.json': J({"parent": "minecraft:item/handheld_rod",
        "textures": {"layer0": "grindcore:item/tools/fishing_rod_cast"}}),
}
for name in ('fishing_rod', 'fishing_rod_cast'):
    files[f'assets/grindcore/textures/item/tools/{name}.png'] = (SRC / f'{name}.png').read_bytes()
    files[f'assets/grindcore/textures/item/tools/{name}.png.mcmeta'] = ANIM
with zipfile.ZipFile(BASE) as z:
    base = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    infos = {n: z.getinfo(n) for n in base}
assert not any(n in base for n in files), 'already in the base pack'
meta = json.loads(base['pack.mcmeta'])
meta['pack']['description'] = meta['pack']['description'].replace('v2.29.0', 'v2.30.0') + ', fishing rod'
meta_b = J(meta)
with zipfile.ZipFile(NEW, 'w', zipfile.ZIP_DEFLATED) as out:
    for n, b in base.items():
        if n == 'pack.mcmeta':
            continue
        out.writestr(infos[n], b, zipfile.ZIP_DEFLATED)
    out.writestr(zipfile.ZipInfo('pack.mcmeta', STAMP), meta_b, zipfile.ZIP_DEFLATED)
    for n in sorted(files):
        out.writestr(zipfile.ZipInfo(n, STAMP), files[n], zipfile.ZIP_DEFLATED)
for n, b in files.items():
    p = ROOT / 'pack' / n
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b)
(ROOT / 'pack/pack.mcmeta').write_bytes(meta_b)
with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None
import hashlib
print('added', sorted(files)); print('sha1', hashlib.sha1(NEW.read_bytes()).hexdigest())

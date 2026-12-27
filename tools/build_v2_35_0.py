"""SkyGrind combined resource pack v2.35.0 (2026-12-27): v2.34.0 plus one item picture per chat emoji for the /emojis menu
(owner note 69; drawn by tools/emoji_icons.py into pack/).
    python3 -I tools/build_v2_35_0.py
Builds releases/...-v2.35.0.zip from the v2.34.0 zip and the new pack/ files."""
from pathlib import Path
import hashlib, json, zipfile

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.34.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.35.0.zip'
STAMP = (2026, 12, 27, 0, 0, 0)
NEW_FILES = []
for code in sorted(p.stem for p in (ROOT / 'pack/assets/nexum/textures/item/emoji').glob('*.png')):
    NEW_FILES += [f'assets/nexum/items/emoji_{code}.json', f'assets/nexum/models/item/emoji/{code}.json',
                  f'assets/nexum/textures/item/emoji/{code}.png']
assert len(NEW_FILES) == 60, 'twenty emojis expected'
REPLACED = []
with zipfile.ZipFile(BASE) as z:
    base = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    infos = {n: z.getinfo(n) for n in base}
assert not any(n in base for n in NEW_FILES), 'already in the base pack'
meta = json.loads(base['pack.mcmeta'])
meta['pack']['description'] = meta['pack']['description'].replace('v2.34.0', 'v2.35.0') + ', emoji menu icons'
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

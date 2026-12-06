"""SkyGrind combined resource pack v2.12.0 (2026-12-06): v2.11.0 plus the owner's 3D axe, sickle and hoe tier looks (no swords).

The owner's design (Downloads/Nexum_Aletler_3D_Paket.zip, owner 2026-12-06 "i want all thats in there like this, except swords") holds `assets/nexum/`: eight item definitions `nexum:pickaxe_t1` ... `t8`,
their cube models (tiers 3, 6, 7 and 8 as 16 frames chosen by custom_model_data) and textures. Only `assets/nexum/` is taken; the
design's own pack.mcmeta and pack.png are not used. Everything of v2.10.0 stays byte for byte; only pack.mcmeta is rewritten.
    python tools/build_v2_12.py <path to Nexum_Aletler_3D_Paket.zip>
The v2.11.0 pickaxe files stay as they are (owner: "they look perfect"); only files v2.11.0 does not have are added, sword files never.
Writes only inside this folder: releases/...-v2.12.0.zip, pack/pack.mcmeta, pack/assets/nexum/..., docs/validation-v2.12.0.json."""
from pathlib import Path
import hashlib, json, sys, zipfile

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.11.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.12.0.zip'
DESIGN = Path(sys.argv[1])
STAMP = (2026, 12, 6, 0, 0, 0)
PREFIX = 'assets/nexum/'
META = {'pack': {'description': 'SkyGrind Combined Assets v2.12.0 | Java 1.21.4–1.21.11 | items, workstations, relics, automatons, profession spirits, forage bush, boss and Silk Road models, armour skins, accessories, 3D pickaxe, axe, sickle and hoe tiers',
                 'pack_format': 46, 'supported_formats': [46, 75], 'min_format': [46, 0], 'max_format': [75, 0]}}
sha = lambda b: hashlib.sha256(b).hexdigest()
with zipfile.ZipFile(BASE) as src, zipfile.ZipFile(DESIGN) as design:
    base_names = src.namelist()
    have = set(base_names)
    added = sorted(n for n in design.namelist() if n.startswith(PREFIX) and not n.endswith('/') and n not in have and 'sword' not in n)
    for n in added:
        assert '..' not in n and '\\' not in n, n
        assert n.endswith(('.json', '.png', '.mcmeta')), n
        if n.endswith(('.json', '.mcmeta')):
            json.loads(design.read(n).decode('utf-8'))
    items = [n for n in added if n.startswith(PREFIX + 'items/')]
    assert len(items) == 13 and not any("pickaxe" in n for n in items), items
    before = {}
    meta = (json.dumps(META, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    with zipfile.ZipFile(NEW, 'w', zipfile.ZIP_DEFLATED) as out:
        for n in base_names:
            if n == 'pack.mcmeta':
                out.writestr(zipfile.ZipInfo(n, STAMP), meta, zipfile.ZIP_DEFLATED)
            elif not n.endswith('/'):
                b = src.read(n); before[n] = sha(b)
                out.writestr(src.getinfo(n), b, zipfile.ZIP_DEFLATED)
        for n in added:
            out.writestr(zipfile.ZipInfo(n, STAMP), design.read(n), zipfile.ZIP_DEFLATED)
            target = ROOT / 'pack' / n
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(design.read(n))
(ROOT / 'pack/pack.mcmeta').write_bytes(meta)
with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None
    changed = sorted(n for n in before if sha(z.read(n)) != before[n])
    total = len(z.namelist())
assert changed == [], changed
data = NEW.read_bytes()
report = {'base': BASE.name, 'pack': NEW.name, 'entries': total, 'nexum_added': len(added),
          'changed_from_base': changed, 'bytes': len(data), 'sha1': hashlib.sha1(data).hexdigest()}
(ROOT / 'docs/validation-v2.12.0.json').write_text(json.dumps(report, indent=2) + '\n', 'utf-8')
print(json.dumps(report))

"""SkyGrind combined resource pack v2.20.1 (2026-12-13): v2.20.0 with the Tier 1 pickaxe (Rough Flint, nexum:pickaxe_t1) turned round.

/bug #201 (and the earlier #182, never fixed): "t1 pickaxe faces the wrong way". Its one-sided flint head pointed back at the player.
The same mirror as v2.12.1 (Tier 7, bug #167): x -> 16 - x before the shared -45 degree tilt about [8, 8, 8], east/west swap, u flipped.
Tiers 2-8 checked: 2, 5, 6, 8 are symmetric and 3, 4, 7 already lean forward like the fixed Tier 7, so only Tier 1 changes.
    python -I tools/build_v2_20_1.py
Writes only inside this folder: releases/...-v2.20.1.zip, pack/pack.mcmeta, pack/assets/nexum/models/item/pickaxe_t1.json,
docs/validation-v2.20.1.json."""
from pathlib import Path
import hashlib, json, zipfile

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.20.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.20.1.zip'
STAMP = (2026, 12, 13, 0, 0, 0)
T1 = 'assets/nexum/models/item/pickaxe_t1.json'
META = {'pack': {'description': 'SkyGrind Combined Assets v2.20.1 | Java 1.21.4–1.21.11 | items, workstations, relics, automatons, profession spirits, forage bush, boss and Silk Road models, armour skins, accessories, 3D pickaxe, axe, sickle and hoe tiers',
                 'pack_format': 46, 'supported_formats': [46, 75], 'min_format': [46, 0], 'max_format': [75, 0]}}
sha = lambda b: hashlib.sha256(b).hexdigest()
SWAP = {'east': 'west', 'west': 'east'}


def flip_u(uv):
    return [uv[2], uv[1], uv[0], uv[3]]


def mirror(model):
    for e in model['elements']:
        rot = e.get('rotation')
        assert rot and rot['axis'] == 'z' and rot['origin'] == [8, 8, 8], rot  # the mirror keeps only this pivot in place
        x1, x2 = e['from'][0], e['to'][0]
        e['from'][0], e['to'][0] = 16 - x2, 16 - x1
        faces = {}
        for side, face in e.get('faces', {}).items():
            face = dict(face)
            if 'uv' in face:
                face['uv'] = flip_u(face['uv'])
            faces[SWAP.get(side, side)] = face
        e['faces'] = faces
    return model


with zipfile.ZipFile(BASE) as src:
    names = src.namelist()
    frames = [T1]
    assert T1 in names
    meta = (json.dumps(META, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    before, written = {}, {}
    with zipfile.ZipFile(NEW, 'w', zipfile.ZIP_DEFLATED) as out:
        for n in names:
            if n.endswith('/'):
                continue
            b = src.read(n)
            if n == 'pack.mcmeta':
                out.writestr(zipfile.ZipInfo(n, STAMP), meta, zipfile.ZIP_DEFLATED)
            elif n in frames:
                new = json.dumps(mirror(json.loads(b.decode('utf-8'))), separators=(',', ':')).encode('utf-8')
                written[n] = new
                out.writestr(zipfile.ZipInfo(n, STAMP), new, zipfile.ZIP_DEFLATED)
            else:
                before[n] = sha(b)
                out.writestr(src.getinfo(n), b, zipfile.ZIP_DEFLATED)
for n, b in written.items():
    (ROOT / 'pack' / n).write_bytes(b)
(ROOT / 'pack/pack.mcmeta').write_bytes(meta)
with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None
    changed = sorted(n for n in before if sha(z.read(n)) != before[n])
    total = len(z.namelist())
assert changed == [], changed
data = NEW.read_bytes()
report = {'base': BASE.name, 'pack': NEW.name, 'entries': total, 'mirrored': sorted(written),
          'changed_from_base_other': changed, 'bytes': len(data), 'sha1': hashlib.sha1(data).hexdigest()}
(ROOT / 'docs/validation-v2.20.1.json').write_text(json.dumps(report, indent=2) + '\n', 'utf-8')
print(json.dumps({k: v for k, v in report.items() if k != 'mirrored'}))

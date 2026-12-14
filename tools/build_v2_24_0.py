"""SkyGrind combined resource pack v2.24.0 (2026-12-14): v2.21.0 plus the 8 crate ornaments (Town decorations stage 3).

5 shapes (sheaf, geode, stump, herbs, quill) x 3 metals (bronze, silver, gold): item models nexum:trophy_<shape>_<metal>, made by
Skygrind/Images/resource-pack/ornaments/build_ornaments.py (copied in from its assets folder: pass that folder as argument 1).
GrindCore shows one as an item display over an invisible block on a polished deepslate foot (decorations.yml trophies.model).
    python -I tools/build_v2_22_0.py <Skygrind>/Images/resource-pack/trophies
Writes only inside this folder: pack/assets/nexum/..., pack/pack.mcmeta, releases/...-v2.24.0.zip, docs/validation-v2.24.0.json,
previews/ornaments.png."""
from pathlib import Path
import hashlib, json, shutil, sys, zipfile

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve()
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.23.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.24.0.zip'
STAMP = (2026, 12, 14, 0, 0, 0)
META = {'pack': {'description': 'SkyGrind Combined Assets v2.24.0 | Java 1.21.4–1.21.11 | items, workstations, relics, automatons, profession spirits, forage bush, boss and Silk Road models, armour skins, accessories, 3D tools, NPC speech bubbles, milestone trophies, legendary tag badges, crate ornaments',
                 'pack_format': 46, 'supported_formats': [46, 75], 'min_format': [46, 0], 'max_format': [75, 0]}}
files = {}
for p in sorted((SRC / 'assets').rglob('*')):
    if p.is_file():
        files[p.relative_to(SRC).as_posix()] = p.read_bytes()
assert len(files) == 24, len(files)
meta = (json.dumps(META, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
sha = lambda b: hashlib.sha256(b).hexdigest()
with zipfile.ZipFile(BASE) as src:
    names = [n for n in src.namelist() if not n.endswith('/')]
    assert not any(n in names for n in files), 'ornament files already in the base pack'
    before = {}
    with zipfile.ZipFile(NEW, 'w', zipfile.ZIP_DEFLATED) as out:
        for n in names:
            b = src.read(n)
            if n == 'pack.mcmeta':
                out.writestr(zipfile.ZipInfo(n, STAMP), meta, zipfile.ZIP_DEFLATED)
            else:
                before[n] = sha(b)
                out.writestr(src.getinfo(n), b, zipfile.ZIP_DEFLATED)
        for n, b in sorted(files.items()):
            out.writestr(zipfile.ZipInfo(n, STAMP), b, zipfile.ZIP_DEFLATED)
for n, b in files.items():
    p = ROOT / 'pack' / n
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b)
(ROOT / 'pack/pack.mcmeta').write_bytes(meta)
shutil.copyfile(SRC / 'sheet.png', ROOT / 'previews/ornaments.png')
with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None
    changed = sorted(n for n in before if sha(z.read(n)) != before[n])
    total = len(z.namelist())
assert changed == [], changed
data = NEW.read_bytes()
report = {'base': BASE.name, 'pack': NEW.name, 'entries': total, 'added': len(files),
          'changed_from_base': changed, 'bytes': len(data), 'sha1': hashlib.sha1(data).hexdigest()}
(ROOT / 'docs/validation-v2.24.0.json').write_text(json.dumps(report, indent=2) + '\n', 'utf-8')
print(json.dumps(report))

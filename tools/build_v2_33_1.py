"""SkyGrind combined resource pack v2.33.1 (2026-12-25): v2.33.0 with its BetterModel part replaced by the one the live server
generated at the 4.24.0 boot (`plugins/BetterModel/build.zip`, 2026-12-24 21:21:56 UTC). v2.33.0 had no Rime Engine model (the 37
rime_engine item files and their models were missing), so the boss showed as purple and black squares. Everything outside
`assets/bettermodel/` is v2.33.0 byte for byte; only pack.mcmeta gets the new version in its description.
    python -I tools/build_v2_33_1.py <path to BetterModel build.zip>
Writes only inside this folder: releases/...-v2.33.1.zip, pack/pack.mcmeta, docs/validation-v2.33.1.json."""
from pathlib import Path
import hashlib, json, sys, zipfile

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.33.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.33.1.zip'
BM = Path(sys.argv[1])
STAMP = (2026, 12, 25, 0, 0, 0)
PREFIX = 'assets/bettermodel/'
sha = lambda b: hashlib.sha256(b).hexdigest()
with zipfile.ZipFile(BASE) as src, zipfile.ZipFile(BM) as bm:
    base_names = [n for n in src.namelist() if not n.endswith('/')]
    kept = [n for n in base_names if not n.startswith(PREFIX)]
    old_bm = [n for n in base_names if n.startswith(PREFIX)]
    new_bm = [n for n in bm.namelist() if n.startswith(PREFIX) and not n.endswith('/')]
    assert any('rime_engine' in n for n in new_bm), 'build.zip has no rime_engine'
    for n in new_bm:
        if n.endswith('.json'):
            json.loads(bm.read(n).decode('utf-8'))
    meta = json.loads(src.read('pack.mcmeta'))
    meta['pack']['description'] = meta['pack']['description'].replace('v2.33.0', 'v2.33.1')
    meta_b = (json.dumps(meta, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
    before = {}
    with zipfile.ZipFile(NEW, 'w', zipfile.ZIP_DEFLATED) as out:
        for n in kept:
            if n == 'pack.mcmeta':
                out.writestr(zipfile.ZipInfo(n, STAMP), meta_b, zipfile.ZIP_DEFLATED)
            else:
                b = src.read(n); before[n] = sha(b)
                out.writestr(src.getinfo(n), b, zipfile.ZIP_DEFLATED)
        for n in sorted(new_bm):
            out.writestr(zipfile.ZipInfo(n, STAMP), bm.read(n), zipfile.ZIP_DEFLATED)
(ROOT / 'pack/pack.mcmeta').write_bytes(meta_b)
with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None
    changed = sorted(n for n in before if sha(z.read(n)) != before[n])
    total = len(z.namelist())
assert changed == [], changed
data = NEW.read_bytes()
report = {'base': BASE.name, 'pack': NEW.name, 'entries': total, 'bettermodel_old': len(old_bm), 'bettermodel_new': len(new_bm),
          'rime_engine_files': sum('rime_engine' in n for n in new_bm),
          'changed_outside_bettermodel': changed, 'bytes': len(data), 'sha1': hashlib.sha1(data).hexdigest()}
(ROOT / 'docs/validation-v2.33.1.json').write_text(json.dumps(report, indent=2) + '\n', 'utf-8')
print(json.dumps(report))

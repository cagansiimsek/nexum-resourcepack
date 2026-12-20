"""SkyGrind combined resource pack v2.27.0 (2026-12-20): v2.26.0 plus the QoL round glyphs of the rank-badge font:
currency icons (U+E2C0-E2C2), the painted /menu hub background (U+E2D1 with space glyphs U+E2D0/E2D2) and 20 chat emojis
(U+E2D3-E2E6). Source: Skygrind/Images/resource-pack/rank-badges (made by tools/rank-badges.js in the Skyblock repo).
    python -I tools/build_v2_27_0.py <Skygrind>/Images/resource-pack/rank-badges
Copies rank_badges.json again (replaced) and every picture of the font folder that is new; a picture that exists in the base
with different bytes is replaced and listed. Writes pack/assets/nexum/..., pack/pack.mcmeta, releases/...-v2.27.0.zip."""
from pathlib import Path
import hashlib, json, sys, zipfile

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve()
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.26.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.27.0.zip'
STAMP = (2026, 12, 20, 0, 0, 0)
sha = lambda b: hashlib.sha256(b).hexdigest()
FONT = 'assets/nexum/font/rank_badges.json'
TEX = 'assets/nexum/textures/font/rank_badges/'
src_files = {FONT: (SRC / FONT).read_bytes()}
for p in sorted((SRC / TEX).glob('*.png')):
    src_files[TEX + p.name] = p.read_bytes()
with zipfile.ZipFile(BASE) as z:
    base = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    infos = {n: z.getinfo(n) for n in base}
added, replaced = [], []
for n, b in src_files.items():
    if n not in base:
        added.append(n)
    elif sha(base[n]) != sha(b):
        replaced.append(n)
# every glyph the font file names must exist in the pack
font = json.loads(src_files[FONT])
for prov in font['providers']:
    if prov.get('type') == 'bitmap':
        f = prov['file'].split(':', 1)[1]
        rel = 'assets/nexum/textures/' + f
        assert rel in src_files or rel in base, 'missing ' + rel
dflt = json.loads(base['assets/minecraft/font/default.json'])
assert any(p.get('type') == 'reference' and p.get('id') == 'nexum:rank_badges' for p in dflt['providers'])
meta = json.loads(base['pack.mcmeta'])
meta['pack']['description'] = meta['pack']['description'].replace('v2.26.0', 'v2.27.0') + ', currency icons, menu hub, chat emojis'
meta_b = (json.dumps(meta, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
with zipfile.ZipFile(NEW, 'w', zipfile.ZIP_DEFLATED) as out:
    for n, b in base.items():
        if n in src_files or n == 'pack.mcmeta':
            continue
        out.writestr(infos[n], b, zipfile.ZIP_DEFLATED)
    out.writestr(zipfile.ZipInfo('pack.mcmeta', STAMP), meta_b, zipfile.ZIP_DEFLATED)
    for n in sorted(src_files):
        out.writestr(zipfile.ZipInfo(n, STAMP), src_files[n], zipfile.ZIP_DEFLATED)
for n in added + replaced:
    p = ROOT / 'pack' / n
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(src_files[n])
(ROOT / 'pack/pack.mcmeta').write_bytes(meta_b)
with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None
    total = len(z.namelist())
data = NEW.read_bytes()
print('added', len(added), [Path(a).name for a in added])
print('replaced', replaced)
print('files', total, 'base', len(base), 'size', len(data))
print('sha1', hashlib.sha1(data).hexdigest())

# v2.19.0 = v2.18.0 with the sword and armour looks v2 (Antigravity, 2026-12-08): 32x32 voxel swords and armour icons and
# 128x64 worn armour sets, all four tiers. Same 84 paths as before (one-for-one replacement, nothing added or removed).
# Owner 2026-12-08 ("here is agy's armour"). Source: Skyblock repo Images/resource-pack/gear-looks/pack (commit fa8344c).
# Usage: python -I tools/build_v2_19.py <Skyblock Images/resource-pack folder>
import hashlib, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.18.0.zip')
OUT = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.19.0.zip')
BASE = os.path.join(sys.argv[1], 'gear-looks', 'pack')
new = {}
for d, _, files in os.walk(os.path.join(BASE, 'assets')):
    for f in files:
        rel = os.path.relpath(os.path.join(d, f), BASE).replace(os.sep, '/')
        new[rel] = open(os.path.join(d, f), 'rb').read()
assert len(new) == 84, len(new)

with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
    replaced = 0
    for info in zin.infolist():
        if info.filename in new:
            replaced += 1
            continue
        zout.writestr(info, zin.read(info.filename))
    for name, data in sorted(new.items()):
        zout.writestr(name, data)
assert replaced == 84, replaced
print('replaced', replaced)
print('sha1', hashlib.sha1(open(OUT, 'rb').read()).hexdigest())

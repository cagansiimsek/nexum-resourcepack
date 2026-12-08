# v2.19.0 = v2.18.0 + the rebuilt 4-tier sword and armour looks (looks v2: 32x32 voxel items, 128x64 worn textures).
# Owner 2026-12-08 18:47 UTC "update" (release 4.3.0). Source: Skyblock repo Images/resource-pack/gear-looks/pack (generated drop-in).
# Usage: python -I tools/build_v2_19.py <Skyblock Images/resource-pack/gear-looks/pack folder>
import hashlib, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.18.0.zip')
OUT = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.19.0.zip')
GEAR = sys.argv[1]
new = {}
for d, _, files in os.walk(os.path.join(GEAR, 'assets')):
    for f in files:
        rel = os.path.relpath(os.path.join(d, f), GEAR).replace(os.sep, '/')
        new[rel] = open(os.path.join(d, f), 'rb').read()
assert new, 'no gear files found'
assert all(r.startswith('assets/nexum/') for r in new), 'gear files outside assets/nexum'

with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
    replaced = 0
    for info in zin.infolist():
        if info.filename in new:
            replaced += 1
            continue
        zout.writestr(info, zin.read(info.filename))
    for name, data in sorted(new.items()):
        zout.writestr(name, data)
print('gear files', len(new), 'replaced', replaced, 'added', len(new) - replaced)
print('sha1', hashlib.sha1(open(OUT, 'rb').read()).hexdigest())

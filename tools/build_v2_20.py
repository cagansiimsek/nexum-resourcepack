# v2.20.0 = v2.19.0 with the long-sword redraw (owner 2026-12-11: swords "too short"): 4 sword models and 6 sword textures
# replaced, nothing added or removed. Source: Skyblock repo Images/resource-pack/gear-looks/pack (commit 0704a4d4).
# Goes live with GrindCore 4.6.0. Usage: python -I tools/build_v2_20.py <Skyblock Images/resource-pack folder>
import hashlib, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.19.0.zip')
OUT = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.20.0.zip')
BASE = os.path.join(sys.argv[1], 'gear-looks', 'pack')
CHANGED = ['assets/nexum/models/item/sword_t%d.json' % t for t in (1, 2, 3, 4)] + \
          ['assets/nexum/textures/item/sword_t%d_base.png' % t for t in (1, 2, 3, 4)] + \
          ['assets/nexum/textures/item/sword_t3_glow.png', 'assets/nexum/textures/item/sword_t4_glow.png']
new = {rel: open(os.path.join(BASE, rel), 'rb').read() for rel in CHANGED}

with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
    replaced = 0
    for info in zin.infolist():
        if info.filename in new:
            replaced += 1
            continue
        zout.writestr(info, zin.read(info.filename))
    for name, data in sorted(new.items()):
        zout.writestr(name, data)
assert replaced == len(CHANGED), replaced
print('replaced', replaced)
print('sha1', hashlib.sha1(open(OUT, 'rb').read()).hexdigest())

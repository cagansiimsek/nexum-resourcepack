# v2.17.0 = v2.16.0 + the Farmer and Miner sell NPC skins (owner approved the 9 sell NPCs incl. skins, 2026-12-08).
# Source: Skyblock repo Images/resource-pack/sell-npcs/java/assets/nexum/textures/entity/npc/{farmer,miner}.png
# Usage: python -I tools/build_v2_17.py <sell-npcs java folder (the one holding assets/)>
import hashlib, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.16.0.zip')
OUT = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.17.0.zip')
BASE = sys.argv[1]
new = {}
for d, _, files in os.walk(os.path.join(BASE, 'assets')):
    for f in files:
        p = os.path.join(d, f)
        new[os.path.relpath(p, BASE).replace(os.sep, '/')] = open(p, 'rb').read()
assert sorted(new) == ['assets/nexum/textures/entity/npc/farmer.png', 'assets/nexum/textures/entity/npc/miner.png'], sorted(new)

with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
    replaced = 0
    for info in zin.infolist():
        if info.filename in new:
            replaced += 1
            continue
        zout.writestr(info, zin.read(info.filename))
    for name, data in new.items():
        zout.writestr(name, data)
print('replaced', replaced, 'added', len(new) - replaced)
print('sha1', hashlib.sha1(open(OUT, 'rb').read()).hexdigest())

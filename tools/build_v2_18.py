# v2.18.0 = v2.17.0 + herb models on dry dead coral (5 blockstates, 5 models, 5 textures) + the Herbalist NPC skin,
# minus the 5 repainted vanilla plant textures (lily of the valley, dead bush, both fungi, torchflower look normal again).
# Owner 2026-12-08 00:34 UTC ("1,2 ... you can also do more major things"). Source: Skyblock repo Images/resource-pack.
# Usage: python -I tools/build_v2_18.py <Skyblock Images/resource-pack folder>
import hashlib, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.17.0.zip')
OUT = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.18.0.zip')
RP = sys.argv[1]
DROP = ['assets/minecraft/textures/block/' + n + '.png' for n in
        ('lily_of_the_valley', 'dead_bush', 'crimson_fungus', 'warped_fungus', 'torchflower')]
new = {}
def collect(base, keep):
    for d, _, files in os.walk(os.path.join(base, 'assets')):
        for f in files:
            rel = os.path.relpath(os.path.join(d, f), base).replace(os.sep, '/')
            if keep(rel):
                new[rel] = open(os.path.join(d, f), 'rb').read()
collect(os.path.join(RP, 'herb-looks', 'java'),
        lambda r: r.startswith('assets/minecraft/blockstates/') or r.startswith('assets/nexum/'))
collect(os.path.join(RP, 'sell-npcs', 'java'), lambda r: r.endswith('/herbalist.png'))
assert len(new) == 16, sorted(new)

with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
    dropped = replaced = 0
    for info in zin.infolist():
        if info.filename in DROP:
            dropped += 1
            continue
        if info.filename in new:
            replaced += 1
            continue
        zout.writestr(info, zin.read(info.filename))
    for name, data in sorted(new.items()):
        zout.writestr(name, data)
print('dropped', dropped, 'replaced', replaced, 'added', len(new) - replaced)
print('sha1', hashlib.sha1(open(OUT, 'rb').read()).hexdigest())

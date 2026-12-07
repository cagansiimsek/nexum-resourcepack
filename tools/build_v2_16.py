# v2.16.0 = v2.15.0 + the 8 custom herb textures (owner 2026-12-07 "custom flowers please", approved "Yes, go live with these").
# Source: Skyblock repo Images/resource-pack/herb-looks/java/assets/minecraft/textures/block/*.png
# Usage: python -I tools/build_v2_16.py <herb-looks java texture folder>
import hashlib, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.15.0.zip')
OUT = os.path.join(ROOT, 'releases', 'SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.16.0.zip')
HERBS = sys.argv[1]
names = sorted(n for n in os.listdir(HERBS) if n.endswith('.png'))
assert len(names) == 8, names
new = {'assets/minecraft/textures/block/' + n: open(os.path.join(HERBS, n), 'rb').read() for n in names}

with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
    replaced = 0
    for info in zin.infolist():
        if info.filename in new:
            replaced += 1
            continue
        data = zin.read(info.filename)
        if info.filename == 'pack.mcmeta':
            data = data.replace(b'v2.15.0', b'v2.16.0')
        zout.writestr(info, data)
    for name, data in new.items():
        zout.writestr(name, data)
print('replaced', replaced, 'added', len(new) - replaced)
print('sha1', hashlib.sha1(open(OUT, 'rb').read()).hexdigest())
print('size', os.path.getsize(OUT))

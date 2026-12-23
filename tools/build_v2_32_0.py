"""SkyGrind combined resource pack v2.32.0 (2026-12-23): v2.31.0 plus the new Treated Timber look (feedback #254, owner picked
option 1 "Green, treated wood"): a green pressure-treated board, so it no longer looks like the other timbers.
    python3 -I tools/build_v2_32_0.py
Draws the 32x32 texture, writes it to pack/ and previews/sprites/, and builds releases/...-v2.32.0.zip."""
from pathlib import Path
import hashlib, io, json, zipfile
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.31.0.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.32.0.zip'
STAMP = (2026, 12, 23, 0, 0, 0)
TEX = 'assets/grindcore/textures/item/parts/treated_timber.png'
N = 32
BODY, LIGHT, GRAIN, SIDE, END, RING, DENT, LINE = ('7f8f45', 'b3bf72', '66763a', '47552b', 'c9c489', '8b8a4c', '566631', '23291a')


def rgba(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def treated_timber():
    # u = x - y runs along the board, w = x + y - 21 runs across it (0 = the lit edge); the end grain is at the lower left
    px = {}
    for y in range(N):
        for x in range(N):
            u, w = x - y, x + y - 21
            if not (-22 <= u <= 18 and 0 <= w <= 12):
                continue
            if u < -17:
                colour = RING if w % 4 == 2 and u in (-20, -21) else END
            elif w == 12:
                colour = SIDE
            elif w <= 1:
                colour = LIGHT
            else:
                colour = GRAIN if w % 4 == 3 and (u + 21) % 11 > 2 else BODY
            if any(abs(u - ku) <= 1 and abs(w - kw) <= 1 for ku, kw in ((4, 7), (-8, 4))):
                colour = RING  # knots
            if -15 < u < 17 and w in (5, 9) and (u + w) % 6 in (0, 1):
                colour = DENT  # the small cuts of pressure-treated wood
            px[x, y] = colour
    for x, y in list(px):
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            px.setdefault(q, LINE)
    image = Image.new('RGBA', (N, N))
    for (x, y), colour in px.items():
        if 0 <= x < N and 0 <= y < N:
            image.putpixel((x, y), rgba(colour))
    return image


buffer = io.BytesIO()
treated_timber().save(buffer, 'PNG')
png = buffer.getvalue()
with zipfile.ZipFile(BASE) as z:
    base = {n: z.read(n) for n in z.namelist() if not n.endswith('/')}
    infos = {n: z.getinfo(n) for n in base}
assert TEX in base
meta = json.loads(base['pack.mcmeta'])
meta['pack']['description'] = meta['pack']['description'].replace('v2.31.0', 'v2.32.0') + ', green treated timber'
meta_b = (json.dumps(meta, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
changed = {TEX: png, 'pack.mcmeta': meta_b}
with zipfile.ZipFile(NEW, 'w', zipfile.ZIP_DEFLATED) as out:
    for n, b in base.items():
        if n not in changed:
            out.writestr(infos[n], b, zipfile.ZIP_DEFLATED)
    for n in sorted(changed):
        out.writestr(zipfile.ZipInfo(n, STAMP), changed[n], zipfile.ZIP_DEFLATED)
for n, b in changed.items():
    (ROOT / 'pack' / n).write_bytes(b)
(ROOT / 'previews/sprites/treated_timber.png').write_bytes(png)
with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None and set(z.namelist()) == set(base)
print('sha1', hashlib.sha1(NEW.read_bytes()).hexdigest())

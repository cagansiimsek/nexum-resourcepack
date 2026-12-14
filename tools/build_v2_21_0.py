"""SkyGrind combined resource pack v2.21.0 (2026-12-14): v2.20.1 plus the parchment speech bubbles of the King's Errands.

Owner 2026-12-14 (card "Which speech bubble look should the NPCs use?" -> "B Parchment"): NPC talk bubbles drawn like comic speech
bubbles: cream parchment, brown outline, rounded corners, a tail pointing down at the NPC. GrindCore shows one as an item display
(minecraft:paper with item_model nexum:bubble_parchment_<w>_<l>) behind the transparent text display of the line.
<w> = width of the text area in font pixels (40, 60, ... 200), <l> = text lines (1 to 8). One texture pixel = one font pixel.
The geometry below must match ErrandBubbles in GrindCore (PAD_X, PAD_Y, TAIL, LINE).
    python -I tools/build_v2_21_0.py
Writes only inside this folder: pack/assets/nexum/{textures/item/bubble,models/item/bubble,items}/..., pack/pack.mcmeta,
releases/...-v2.21.0.zip, docs/validation-v2.21.0.json, previews/bubbles.png."""
from pathlib import Path
import hashlib, io, json, zipfile
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.20.1.zip'
NEW = ROOT / 'releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.21.0.zip'
STAMP = (2026, 12, 14, 0, 0, 0)
META = {'pack': {'description': 'SkyGrind Combined Assets v2.21.0 | Java 1.21.4–1.21.11 | items, workstations, relics, automatons, profession spirits, forage bush, boss and Silk Road models, armour skins, accessories, 3D tools, NPC speech bubbles',
                 'pack_format': 46, 'supported_formats': [46, 75], 'min_format': [46, 0], 'max_format': [75, 0]}}
PAD_X, PAD_Y, TAIL, LINE, RADIUS, TAIL_W = 7, 6, 12, 10, 7, 18
WIDTHS = list(range(40, 201, 20))
LINES = list(range(1, 9))
FILL, EDGE, LIGHT, DARK = (240, 226, 190, 255), (92, 58, 30, 255), (250, 241, 214, 255), (214, 194, 150, 255)


def inside(x, y, w, h, r):
    if x < 0 or y < 0 or x >= w or y >= h:
        return False
    cx, cy = min(max(x, r), w - 1 - r), min(max(y, r), h - 1 - r)
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r * 0.8


def bubble(tw, lines):
    w, h = tw + 2 * PAD_X, lines * LINE - 1 + 2 * PAD_Y
    H = h + TAIL
    m = [[False] * w for _ in range(H)]
    for y in range(h):
        for x in range(w):
            m[y][x] = inside(x, y, w, h, RADIUS)
    c = w // 2
    for k in range(TAIL + 2):  # the tail, centred (the item display may show the model from either side)
        half = int(TAIL_W / 2 * (1 - k / (TAIL + 1)) + 0.5)
        for x in range(c - half, c + half):
            if 0 <= h - 2 + k < H:
                m[h - 2 + k][x] = True
    img = Image.new('RGBA', (w, H), (0, 0, 0, 0))
    px = img.load()
    on = lambda x, y: 0 <= x < w and 0 <= y < H and m[y][x]
    for y in range(H):
        for x in range(w):
            if not m[y][x]:
                continue
            edge = any(not on(x + dx, y + dy) for dx in (-2, -1, 0, 1, 2) for dy in (-2, -1, 0, 1, 2) if abs(dx) + abs(dy) <= 2)
            if edge:
                px[x, y] = EDGE
            elif not on(x, y - 3) or not on(x - 3, y):
                px[x, y] = LIGHT  # a lit rim at the top and left
            elif not on(x, y + 3) or not on(x + 3, y):
                px[x, y] = DARK  # a shaded rim at the bottom and right
            else:
                px[x, y] = FILL
    return img


def png(img):
    b = io.BytesIO()
    img.save(b, 'PNG', optimize=True)
    return b.getvalue()


files = {}
for tw in WIDTHS:
    for n in LINES:
        name = f'bubble_parchment_{tw}_{n}'
        files[f'assets/nexum/textures/item/bubble/{name}.png'] = png(bubble(tw, n))
        model = {'textures': {'b': f'nexum:item/bubble/{name}', 'particle': f'nexum:item/bubble/{name}'},
                 'elements': [{'from': [0, 0, 8], 'to': [16, 16, 8], 'shade': False,
                               'faces': {'north': {'uv': [0, 0, 16, 16], 'texture': '#b'},
                                         'south': {'uv': [0, 0, 16, 16], 'texture': '#b'}}}],
                 'display': {'fixed': {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [1, 1, 1]}}}
        files[f'assets/nexum/models/item/bubble/{name}.json'] = (json.dumps(model, indent=1) + '\n').encode()
        item = {'model': {'type': 'minecraft:model', 'model': f'nexum:item/bubble/{name}'}}
        files[f'assets/nexum/items/{name}.json'] = (json.dumps(item, indent=1) + '\n').encode()

meta = (json.dumps(META, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
sha = lambda b: hashlib.sha256(b).hexdigest()
with zipfile.ZipFile(BASE) as src:
    names = [n for n in src.namelist() if not n.endswith('/')]
    assert not any(n in names for n in files), 'bubble files already in the base pack'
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
with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None
    changed = sorted(n for n in before if sha(z.read(n)) != before[n])
    total = len(z.namelist())
assert changed == [], changed
sheet = Image.new('RGBA', (8 + sum(w + 2 * PAD_X + 8 for w in WIDTHS[::2]), 8 + sum(n * LINE + 2 * PAD_Y + TAIL + 8 for n in (1, 3, 5))), (60, 60, 70, 255))
y = 8
for n in (1, 3, 5):
    x = 8
    for tw in WIDTHS[::2]:
        sheet.alpha_composite(bubble(tw, n), (x, y))
        x += tw + 2 * PAD_X + 8
    y += n * LINE + 2 * PAD_Y + TAIL + 8
sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(ROOT / 'previews/bubbles.png')
data = NEW.read_bytes()
report = {'base': BASE.name, 'pack': NEW.name, 'entries': total, 'added': len(files),
          'changed_from_base': changed, 'bytes': len(data), 'sha1': hashlib.sha1(data).hexdigest()}
(ROOT / 'docs/validation-v2.21.0.json').write_text(json.dumps(report, indent=2) + '\n', 'utf-8')
print(json.dumps(report))

"""Draws the gold Steward item (owner 2026-12-31): a round gold seal with an N, 32x32, into pack/.
    python3 -I tools/steward_seal.py"""
from pathlib import Path
import json
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SIZE, MID, R = 32, 15.5, 15.2
EDGE, DARK, RIM, GOLD, LIGHT, SHINE = '#3d2205', '#8a5210', '#c47d18', '#eeb02c', '#ffd45a', '#fff3b0'
N = ['##....##', '###...##', '####..##', '##.##.##', '##.##.##', '##..####', '##...###', '##....##', '##....##', '##....##']


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
for y in range(SIZE):
    for x in range(SIZE):
        dx, dy = x - MID, y - MID
        d = (dx * dx + dy * dy) ** 0.5
        if d > R:
            continue
        lit = -(dx + dy) / max(d, 1)  # light from the upper left
        if d > R - 1.3:
            c = EDGE
        elif d > R - 3.4:
            c = SHINE if lit > 1.15 else LIGHT if lit > 0.3 else RIM if lit > -0.9 else DARK
        elif d > R - 4.5:
            c = DARK if lit > -0.2 else RIM
        else:
            c = LIGHT if dx + dy < -9 else GOLD if dx + dy < 9 else RIM
        img.putpixel((x, y), rgb(c))
ox, oy = 12, 11
for part in ('shine', 'letter'):
    for j, row in enumerate(N):
        for i, on in enumerate(row):
            if on == '#':
                img.putpixel((ox + i + (part == 'shine'), oy + j + (part == 'shine')), rgb(SHINE if part == 'shine' else EDGE))
base = ROOT / 'pack/assets/nexum'
for path, data in ((base / 'items/steward_seal.json', {'model': {'type': 'minecraft:model', 'model': 'nexum:item/steward_seal'}}),
                   (base / 'models/item/steward_seal.json', {'parent': 'minecraft:item/generated',
                                                             'textures': {'layer0': 'nexum:item/steward_seal'}})):
    path.write_text(json.dumps(data, indent=2) + '\n')
img.save(base / 'textures/item/steward_seal.png')
big = Image.new('RGBA', (SIZE * 12, SIZE * 12), rgb('#8b8b8b'))
big.alpha_composite(img.resize(big.size, Image.NEAREST))
big.save(ROOT / 'previews/steward-seal.png')

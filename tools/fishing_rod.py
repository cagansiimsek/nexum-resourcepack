"""The Nexum Fishing Rod look (feedback #250; owner 2026-12-21 "maybe take more info from the original mc rod"): vanilla's own
rod shape pixel for pixel, recoloured: darker oak, gold reel, two gold rings, a teal line, the silver hook kept; a light runs up the
shaft. Reads vanilla's fishing_rod.png and fishing_rod_cast.png (1.21.4 assets) from /tmp/vrod and writes the animated strips to
/tmp/rod (frames stacked, 16x16 each) plus /tmp/rod/preview.png next to vanilla."""
import os
from PIL import Image

SRC, OUT = '/tmp/vrod', '/tmp/rod'
WOOD = {(40, 30, 11): (34, 22, 10), (73, 54, 21): (74, 46, 22), (104, 78, 30): (112, 72, 36), (137, 103, 39): (158, 108, 58)}
REEL = {(180, 179, 179): (255, 222, 110), (150, 150, 150): (224, 177, 30), (100, 100, 100): (160, 118, 20)}
LINE = {(53, 53, 53): (31, 143, 135), (68, 68, 68): (31, 143, 135), (100, 100, 100): (53, 201, 190), (116, 116, 116): (53, 201, 190)}
RING = [(224, 177, 30), (160, 118, 20)]  # light, dark
SHINE = (255, 246, 200)
RING_ROWS = (4, 8)     # rows of the shaft that become gold rings


def recolour(name):
    im = Image.open(f'{SRC}/{name}.png').convert('RGBA'); px = im.load()
    for y in range(16):
        for x in range(16):
            r, g, b, a = px[x, y]
            if not a:
                continue
            c = (r, g, b)
            if c in WOOD:
                c = WOOD[c]
                if y in RING_ROWS:
                    c = RING[0] if (r, g, b) in ((104, 78, 30), (137, 103, 39)) else RING[1]
            elif x >= 9 and y >= 11 and c in REEL and y <= 12 and x <= 8:
                pass
            elif 6 <= x <= 8 and 11 <= y <= 12 and c in REEL:   # the reel
                c = REEL[c]
            elif x >= 12 and y >= 4 and c in LINE:               # the line on the right (the tip stays dark)
                c = LINE[c]
            px[x, y] = c + (a,)
    return im


def shaft_lights(im):
    """The brightest wood pixel of each shaft row, from the grip up to the tip."""
    px = im.load(); bright = WOOD[(137, 103, 39)]
    out = []
    for y in range(10, 1, -1):
        xs = [x for x in range(16) if px[x, y][:3] == bright]
        if xs:
            out.append((xs[0], y))
    return out


def strip(name):
    base = recolour(name); lights = shaft_lights(base); frames = []
    for k in range(len(lights) + 2):
        f = base.copy(); p = f.load()
        if k < len(lights):
            p[lights[k]] = SHINE + (255,)
        frames.append(f)
    while len(frames) < 10:
        frames.append(base.copy())
    frames = frames[:10]
    s = Image.new('RGBA', (16, 160))
    for i, f in enumerate(frames):
        s.paste(f, (0, 16 * i))
    return s


os.makedirs(OUT, exist_ok=True)
for n in ('fishing_rod', 'fishing_rod_cast'):
    strip(n).save(f'{OUT}/{n}.png')
cells = [Image.open(f'{SRC}/fishing_rod.png').convert('RGBA'), Image.open(f'{SRC}/fishing_rod_cast.png').convert('RGBA'),
         Image.open(f'{OUT}/fishing_rod.png').crop((0, 0, 16, 16)), Image.open(f'{OUT}/fishing_rod.png').crop((0, 64, 16, 80)),
         Image.open(f'{OUT}/fishing_rod_cast.png').crop((0, 144, 16, 160))]
pv = Image.new('RGBA', (len(cells) * 276, 256), (48, 60, 42, 255))
for i, c in enumerate(cells):
    pv.alpha_composite(c.resize((256, 256), Image.NEAREST), (i * 276, 0))
pv.save(f'{OUT}/preview.png')
print('ok')

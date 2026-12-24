#!/usr/bin/env python3
"""Snowfall Crate (Midwinter 2026): 3 hats and 2 Town ornaments, drawn as boxes like the other crate models.

Hats (cosmetics.yml hat-model, shown on the head by HatDisplays, same display block as acc_straw_hat):
  grindcore:acc_woolly_winter_hat   assets/grindcore/{items,models/item,textures/item}/acc_woolly_winter_hat.*
  grindcore:acc_frost_crown         ...
  grindcore:acc_midwinter_hood      ...
  Head space: the player head fills about x/y/z 1.6..14.4 of the model; the face is north (-z).
Ornaments (cosmetics.yml model, shown by TrophyDisplays as a FIXED ItemDisplay on an invisible block, like build_ornaments.py):
  nexum:ornament_snowman            assets/nexum/items/ornament_snowman.json, models/item/ornament/, textures/item/ornament/
  nexum:ornament_midwinter_tree     ...  (display.fixed scale 1.25 so it stands about 2.5 blocks; TREE_SCALE = 1.0 keeps it at 2)
  The front is south (+z), as with the other ornaments.

Texture style is the trophy/ornament packer (Skygrind Images/resource-pack/trophies/build_trophies.py): every box face gets its
own patch, 2 texels per model pixel, baked face shade, light noise and a darker bottom/right edge, plus a few winter patterns
(knit, fur, ice, needles, glow). Deterministic. Needs Pillow.

Usage: python3 -I tools/winter_cosmetics.py [--check]     (writes into pack/; --check only compares)
"""
import hashlib
import io
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, 'pack')
PX = 2
FACES = ('north', 'south', 'west', 'east', 'up', 'down')
SHADE = {'up': 1.0, 'down': 0.55, 'north': 0.8, 'south': 0.84, 'west': 0.7, 'east': 0.76}
TREE_SCALE = 1.25

# palette
RED, RED2, RED3 = '#7e1a1e', '#a8262a', '#c8403a'
CREAM, CREAM2 = '#d8ccb0', '#f2ead6'
WHITE, WHITE2 = '#dfe8ee', '#f8fbfd'
ICE, ICE2, ICE3, ICE4 = '#5e9ec8', '#8cc8e8', '#bfe6f8', '#effaff'
STEEL, STEEL2 = '#8a96a6', '#c2ccd8'
SAPPHIRE = '#2a56b8'
COAL, COAL2 = '#1c1c22', '#33333c'
CARROT, CARROT2 = '#d0661c', '#f08a2c'
STICK, STICK2 = '#4a3020', '#6b4a2e'
HATBLK, HATBLK2 = '#22202a', '#3a3644'
SCARF, SCARF2 = '#8c1e24', '#2e6a3a'
SPRUCE, SPRUCE2, SPRUCE3 = '#1f4028', '#2c5634', '#3c6e40'
DW, MW, LW = '#2e2018', '#4a3222', '#6b4a2e'
BR, BR2, BR3 = '#8a5a22', '#c08a3a', '#e8c070'
GOLD, GOLD2 = '#e0b11e', '#fff1a0'
LAMP, LAMP2 = '#ff9a2a', '#ffe08a'
IRON = '#3a3e46'


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def noise(*key):
    return hashlib.sha256(repr(key).encode()).digest()[0] / 255.0


def face_size(b, face):
    x0, y0, z0, x1, y1, z1 = b[:6]
    if face in ('north', 'south'):
        return x1 - x0, y1 - y0
    if face in ('west', 'east'):
        return z1 - z0, y1 - y0
    return x1 - x0, z1 - z0


def B(x0, y0, z0, x1, y1, z1, col, pat=None, arg=None, rot=None):
    """A box: corners in model pixels, a colour, an optional pattern and an optional Java element rotation."""
    return {'b': (x0, y0, z0, x1, y1, z1), 'c': col, 'p': pat, 'a': arg, 'r': rot}


def texel(box, face, px, py, pw, ph, key):
    """Colour of one texel of one face, before the edge darkening."""
    base = rgb(box['c'])
    pat, arg = box['p'], box['a']
    n = noise(key, face, px, py)
    f = SHADE[face] * (0.94 + 0.12 * n)
    col = base
    side = face not in ('up', 'down')
    if pat == 'knit':                                   # V stitches: columns of chevrons, rows of a second colour
        f *= 1.07 if (py + (px % 2)) % 2 == 0 else 0.9
        if arg and side:
            period, band, c2 = arg
            if (py // band) % period == 1:
                col = rgb(c2)
    elif pat == 'fur':                                  # clumpy fur: strong noise and a few bright tufts
        f = SHADE[face] * (0.86 + 0.24 * n)
        if noise(key, 'tuft', px, py) > 0.88:
            f *= 1.12
    elif pat == 'ice':                                  # lighter towards the top, a few sparkle texels
        if side and ph > 1:
            f *= 1.12 - 0.22 * (py / max(1, ph - 1))
        if noise(key, 'spark', px, py) > 0.94:
            col, f = rgb(ICE4), 1.0
    elif pat == 'needle':                               # spruce needles: dark clumps and light tips
        m = noise(key, 'clump', px // 2, py // 2)
        f *= 0.82 + 0.3 * m
        if noise(key, 'tip', px, py) > 0.9:
            col = rgb(SPRUCE3)
    elif pat == 'snow':
        f = max(f, 0.9) * (0.96 + 0.06 * n)
        if noise(key, 'blue', px, py) > 0.85:
            col = tuple(int(c * 0.93) for c in col[:2]) + (col[2],)
    elif pat == 'glow':                                 # lamps and gems: bright, almost unshaded, hot centre
        f = 0.96 + 0.06 * n
        if arg and 0 < px < pw - 1 and 0 < py < ph - 1:
            col = rgb(arg)
    elif pat == 'metal' and face != 'down':             # soft diagonal shine band (trophy metals)
        f *= 1.0 + 0.18 * max(0.0, 1 - abs((px - py) / max(1, pw + ph) * 4 - 0.5) * 2)
    elif pat == 'wood' and side:                        # planks: grain lines every 3 texels
        if py % 3 == 2:
            f *= 0.84
    return col, f, pat


def pack_model(boxes, key):
    """Smallest square texture (64, 128, 256 or 512) that holds every face patch."""
    for size in (64, 128, 256, 512):
        try:
            return pack_into(boxes, size, key)
        except OverflowError:
            pass
    raise SystemExit(f'{key}: does not fit a 512 texture')


def pack_into(boxes, tex_size, key):
    image = Image.new('RGBA', (tex_size, tex_size), (0, 0, 0, 0))
    cx = cy = row = 0
    elements = []
    for index, box in enumerate(boxes):
        faces = {}
        for face in FACES:
            w, h = face_size(box['b'], face)
            pw, ph = max(1, round(w * PX)), max(1, round(h * PX))
            if cx + pw > tex_size:
                cx, cy, row = 0, cy + row, 0
            if cy + ph > tex_size:
                raise OverflowError(key)
            for py in range(ph):
                for px in range(pw):
                    col, f, pat = texel(box, face, px, py, pw, ph, (key, index))
                    if pat != 'glow' and pw > 3 and ph > 3 and (px == pw - 1 or py == ph - 1):
                        f *= 0.86
                    image.putpixel((cx + px, cy + py), tuple(max(0, min(255, int(c * f))) for c in col) + (255,))
            k = 16.0 / tex_size
            faces[face] = {'texture': '#0', 'uv': [round(cx * k, 4), round(cy * k, 4), round((cx + pw) * k, 4), round((cy + ph) * k, 4)]}
            cx += pw
            row = max(row, ph)
        el = {'from': [round(v, 3) for v in box['b'][0:3]], 'to': [round(v, 3) for v in box['b'][3:6]]}
        if box['r']:
            axis, angle, origin = box['r']
            el['rotation'] = {'angle': angle, 'axis': axis, 'origin': list(origin)}
        el['faces'] = faces
        elements.append(el)
    for b in boxes:
        for v in b['b']:
            assert -16 <= v <= 32, (key, b['b'])
    png = io.BytesIO()
    image.save(png, 'PNG', optimize=False)
    return elements, png.getvalue()


# ---------------------------------------------------------------- hats (head 1.6..14.4, face north)

def woolly_winter_hat():
    stripe = (2, 2, CREAM2)                               # every other 2-texel row cream
    out = [B(1.1, 12.6, 1.1, 14.9, 15.6, 14.9, CREAM, 'knit', (2, 2, RED2)),   # folded cuff, cream with red rows
           B(1.5, 15.6, 1.5, 14.5, 18.4, 14.5, RED2, 'knit', stripe),           # body
           B(2.6, 18.4, 2.6, 13.4, 20.2, 13.4, RED2, 'knit'),
           B(4.2, 20.2, 4.2, 11.8, 21.4, 11.8, RED, 'knit'),
           B(6.0, 21.4, 6.0, 10.0, 22.2, 10.0, RED, 'knit')]
    # the pompom: three crossed boxes so it reads round
    out += [B(5.2, 22.0, 6.0, 10.8, 26.4, 10.0, WHITE2, 'fur'), B(6.0, 22.0, 5.2, 10.0, 26.4, 10.8, WHITE2, 'fur'),
            B(6.0, 21.6, 6.0, 10.0, 27.2, 10.0, WHITE, 'fur')]
    # a small knitted snowflake patch on the front of the cuff
    out += [B(7.3, 13.4, 0.8, 8.7, 14.8, 1.1, WHITE2), B(6.4, 13.9, 0.8, 9.6, 14.3, 1.1, WHITE2)]
    return out


def frost_crown():
    out = [B(1.2, 13.4, 1.2, 14.8, 16.0, 14.8, STEEL, 'metal'),                 # frosted steel band
           B(1.0, 13.4, 1.0, 15.0, 14.2, 15.0, STEEL2, 'metal'),                # lower rim
           B(1.0, 15.4, 1.0, 15.0, 16.2, 15.0, ICE3, 'ice')]                    # rime on the upper rim
    # ice spikes: (centre along the side, height); each spike is 3 stacked boxes narrowing upward
    spikes = [(3.0, 4.5), (5.5, 6.0), (8.0, 9.5), (10.5, 6.0), (13.0, 4.5)]
    side_spikes = [(4.5, 5.0), (8.0, 7.0), (11.5, 5.0)]

    def spike(cx, cz, h, alongx):
        segs = []
        y = 16.2
        for i, (half, frac, col) in enumerate(((1.0, 0.45, ICE), (0.7, 0.35, ICE2), (0.35, 0.2, ICE4))):
            y1 = y + h * frac
            hx, hz = (half, 0.5) if alongx else (0.5, half)
            if i == 2:
                hx, hz = (half, 0.3) if alongx else (0.3, half)
            segs.append(B(cx - hx, y, cz - hz, cx + hx, y1, cz + hz, col, 'ice' if i < 2 else 'glow', ICE4 if i == 2 else None))
            y = y1
        return segs

    for x, h in spikes:
        out += spike(x, 1.6, h, True)                     # front (north)
        out += spike(x, 14.4, h * 0.8, True)              # back
    for z, h in side_spikes:
        out += spike(1.6, z, h, False)
        out += spike(14.4, z, h, False)
    out += [B(7.0, 14.0, 0.7, 9.0, 15.8, 1.2, SAPPHIRE, 'glow', '#6aa8ff'),     # the front gem
            B(3.6, 14.4, 0.8, 4.8, 15.2, 1.2, ICE3, 'glow', ICE4), B(11.2, 14.4, 0.8, 12.4, 15.2, 1.2, ICE3, 'glow', ICE4)]
    return out


def midwinter_hood():
    out = [B(0.8, 14.4, 1.6, 15.2, 15.8, 15.2, RED2, 'fur'),                   # top
           B(0.8, 5.0, 14.4, 15.2, 14.4, 15.2, RED, 'fur'),                     # back
           B(0.8, 5.0, 2.2, 1.6, 14.4, 14.4, RED, 'fur'),                       # sides
           B(14.4, 5.0, 2.2, 15.2, 14.4, 14.4, RED, 'fur'),
           B(0.4, 3.8, 1.6, 15.6, 5.2, 15.6, WHITE, 'fur'),                     # white fur hem round the neck
           # white fur trim round the face opening
           B(0.2, 13.4, 0.4, 15.8, 16.6, 2.4, WHITE2, 'fur'),
           B(0.2, 4.4, 0.4, 2.4, 13.4, 2.4, WHITE2, 'fur'),
           B(13.6, 4.4, 0.4, 15.8, 13.4, 2.4, WHITE2, 'fur')]
    # the long tip rises from the crown and droops down over the left (west) side, behind the ear
    out += [B(2.6, 15.8, 4.0, 13.4, 17.8, 14.6, RED2, 'fur'),
            B(4.2, 17.8, 6.0, 11.8, 19.4, 14.0, RED2, 'fur'),
            B(1.0, 18.2, 8.0, 6.0, 19.8, 13.0, RED, 'fur'),
            B(-1.0, 16.0, 8.5, 2.0, 19.0, 12.5, RED, 'fur'),
            B(-1.6, 13.0, 9.0, 1.0, 16.0, 12.0, RED3, 'fur')]
    out += [B(-2.8, 9.4, 8.4, 1.4, 13.2, 12.6, WHITE2, 'fur'), B(-2.3, 9.0, 8.9, 0.9, 13.6, 12.1, WHITE, 'fur')]   # pompom
    return out


HAT_DISPLAY = {
    'head': {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [1, 1, 1]},
    'gui': {'rotation': [25, 225, 0], 'translation': [0, -7, 0], 'scale': [0.55, 0.55, 0.55]},
    'ground': {'translation': [0, -2, 0], 'scale': [0.4, 0.4, 0.4]},
    'fixed': {'translation': [0, -6, 0], 'scale': [0.6, 0.6, 0.6]},
    'thirdperson_righthand': {'rotation': [75, 45, 0], 'translation': [0, -2, 0], 'scale': [0.35, 0.35, 0.35]},
    'firstperson_righthand': {'rotation': [0, 45, 0], 'translation': [0, -3, 0], 'scale': [0.4, 0.4, 0.4]},
}


# ---------------------------------------------------------------- ornaments (block 0..16, front south)

def snowman():
    out = [B(2.5, 0, 2.5, 13.5, 1.5, 13.5, WHITE, 'snow'), B(3.0, 1.5, 3.0, 13.0, 2.0, 13.0, WHITE2, 'snow')]   # snow drift base
    # three balls, each a cross of boxes so the silhouette reads round
    for (lo, hi, y0, y1, inset) in ((3.0, 13.0, 2.0, 12.0, 0.8), (4.5, 11.5, 11.5, 19.0, 0.6), (5.5, 10.5, 18.8, 24.0, 0.5)):
        h = (y1 - y0)
        out += [B(lo, y0 + h * 0.15, lo + inset * 1.2, hi, y1 - h * 0.15, hi - inset * 1.2, WHITE, 'snow'),
                B(lo + inset * 1.2, y0 + h * 0.15, lo, hi - inset * 1.2, y1 - h * 0.15, hi, WHITE, 'snow'),
                B(lo + inset, y0, lo + inset, hi - inset, y1, hi - inset, WHITE2, 'snow')]
    out += [B(7.3, 14.4, 11.5, 8.7, 15.8, 11.9, COAL), B(7.3, 16.8, 11.4, 8.7, 18.2, 11.8, COAL),   # coal buttons
            B(7.3, 6.4, 13.0, 8.7, 7.8, 13.4, COAL), B(7.3, 9.0, 12.8, 8.7, 10.4, 13.2, COAL)]
    out += [B(6.3, 21.6, 10.5, 7.5, 22.8, 10.9, COAL2), B(8.5, 21.6, 10.5, 9.7, 22.8, 10.9, COAL2),  # eyes
            B(7.5, 20.4, 10.5, 8.5, 21.4, 13.6, CARROT), B(7.7, 20.6, 13.6, 8.3, 21.2, 14.6, CARROT2),  # carrot nose
            B(6.4, 19.6, 10.5, 7.0, 20.1, 10.8, COAL2), B(7.4, 19.3, 10.5, 8.6, 19.8, 10.8, COAL2), B(9.0, 19.6, 10.5, 9.6, 20.1, 10.8, COAL2)]
    out += [B(4.4, 18.4, 4.4, 11.6, 20.0, 11.6, SCARF, 'knit', (2, 2, SCARF2)),                     # scarf and its tail
            B(9.4, 13.6, 11.6, 11.0, 18.4, 12.2, SCARF, 'knit', (2, 2, SCARF2))]
    out += [B(4.6, 24.0, 4.6, 11.4, 24.8, 11.4, HATBLK),                                          # top hat
            B(5.8, 24.8, 5.8, 10.2, 30.2, 10.2, HATBLK2),
            B(5.7, 24.8, 5.7, 10.3, 25.8, 10.3, RED2, 'knit')]
    out += [B(-1.0, 15.2, 7.6, 4.6, 16.0, 8.4, STICK, 'wood', rot=('z', -22.5, (4.6, 15.6, 8))),     # stick arms, raised
            B(11.4, 15.2, 7.6, 17.0, 16.0, 8.4, STICK, 'wood', rot=('z', 22.5, (11.4, 15.6, 8)))]
    return out


def midwinter_tree():
    out = [B(4.0, 0, 4.0, 12.0, 4.0, 12.0, MW, 'wood'),                          # planter tub with brass bands
           B(3.8, 0.6, 3.8, 12.2, 1.4, 12.2, BR2, 'metal'), B(3.8, 2.8, 3.8, 12.2, 3.6, 12.2, BR2, 'metal'),
           B(4.4, 4.0, 4.4, 11.6, 4.4, 11.6, WHITE, 'snow'),
           B(7.0, 4.4, 7.0, 9.0, 7.0, 9.0, DW, 'wood')]                         # trunk
    tiers = [(6.5, 9.4, 1.5), (9.4, 11.6, 2.6), (11.4, 14.4, 3.0), (14.4, 16.6, 4.0), (16.4, 19.2, 4.6), (19.2, 21.2, 5.5),
             (21.0, 23.8, 6.0), (23.8, 26.4, 6.8)]
    for i, (y0, y1, lo) in enumerate(tiers):
        hi = 16 - lo
        out.append(B(lo, y0, lo, hi, y1, hi, SPRUCE2 if i % 2 == 0 else SPRUCE, 'needle'))
        if i % 2 == 1:                                    # snow on top of each tier
            out.append(B(lo + 0.4, y1, lo + 0.4, hi - 0.4, y1 + 0.4, hi - 0.4, WHITE2, 'snow'))
    # the gold star
    out += [B(7.5, 26.4, 7.6, 8.5, 31.4, 8.4, GOLD, 'metal'), B(5.8, 28.4, 7.6, 10.2, 29.4, 8.4, GOLD, 'metal'),
            B(6.8, 27.4, 7.4, 9.2, 30.4, 8.6, GOLD2, 'glow', '#ffffff')]
    # small brass lanterns hanging from the tier edges (iron cap, glowing body)
    lamps = [(1.9, 8.0, 7.4), (14.1, 8.0, 8.6), (5.0, 2.3, 6.8), (11.0, 13.7, 6.8), (8.0, 3.4, 12.4), (8.0, 12.6, 12.0),
             (4.4, 8.0, 15.2), (11.6, 8.0, 15.6), (6.3, 5.0, 19.8), (9.7, 11.0, 19.6), (8.0, 6.4, 23.0), (8.0, 9.6, 22.6)]
    for (x, z, y) in lamps:
        out += [B(x - 0.6, y - 1.6, z - 0.6, x + 0.6, y - 0.2, z + 0.6, LAMP, 'glow', LAMP2),
                B(x - 0.75, y - 0.3, z - 0.75, x + 0.75, y + 0.2, z + 0.75, BR, 'metal'),
                B(x - 0.75, y - 1.9, z - 0.75, x + 0.75, y - 1.6, z + 0.75, BR, 'metal')]
    return out


def ornament_display(scale):
    lift = round(8 * (scale - 1), 3)                      # keep the foot on the block when scaled about the centre
    return {
        'gui': {'rotation': [25, 205, 0], 'translation': [0, -1.5, 0], 'scale': [0.62, 0.62, 0.62]},
        'ground': {'rotation': [0, 0, 0], 'translation': [0, 2, 0], 'scale': [0.3, 0.3, 0.3]},
        'fixed': {'rotation': [0, 0, 0], 'translation': [0, lift, 0], 'scale': [scale, scale, scale]},
        'head': {'rotation': [0, 180, 0], 'translation': [0, 13, 0], 'scale': [0.6, 0.6, 0.6]},
    }


HATS = {
    'woolly_winter_hat': ('Woolly Winter Hat', 'Common', woolly_winter_hat),
    'frost_crown': ('Frost Crown', 'Legendary', frost_crown),
    'midwinter_hood': ('Midwinter Hood', 'Rare', midwinter_hood),
}
ORNAMENTS = {
    'snowman': ('Snowman', 'Rare', snowman, 1.0),
    'midwinter_tree': ('Midwinter Tree', 'Epic', midwinter_tree, TREE_SCALE),
}
CREDIT = 'Nexum Snowfall Crate (Midwinter 2026), made by tools/winter_cosmetics.py'


def dump(obj):
    return (json.dumps(obj, indent=2) + '\n').encode()


def build():
    files = {}
    for short, (_, _, make) in HATS.items():
        name = f'acc_{short}'
        elements, png = pack_model(make(), name)
        tex = f'grindcore:item/{name}'
        model = {'credit': CREDIT, 'ambientocclusion': False, 'textures': {'0': tex, 'particle': tex},
                 'elements': elements, 'display': HAT_DISPLAY}
        files[f'assets/grindcore/items/{name}.json'] = dump({'model': {'type': 'minecraft:model', 'model': f'grindcore:item/{name}'}})
        files[f'assets/grindcore/models/item/{name}.json'] = dump(model)
        files[f'assets/grindcore/textures/item/{name}.png'] = png
    for short, (_, _, make, scale) in ORNAMENTS.items():
        name = f'ornament_{short}'
        elements, png = pack_model(make(), name)
        tex = f'nexum:item/ornament/{name}'
        model = {'credit': CREDIT, 'ambientocclusion': False, 'gui_light': 'front', 'textures': {'0': tex, 'particle': tex},
                 'elements': elements, 'display': ornament_display(scale)}
        files[f'assets/nexum/items/{name}.json'] = dump({'model': {'type': 'minecraft:model', 'model': f'nexum:item/ornament/{name}'}})
        files[f'assets/nexum/models/item/ornament/{name}.json'] = dump(model)
        files[f'assets/nexum/textures/item/ornament/{name}.png'] = png
    return files


def main():
    files = build()
    stale = []
    for rel, data in sorted(files.items()):
        path = os.path.join(PACK, rel)
        if not os.path.exists(path) or open(path, 'rb').read() != data:
            stale.append(rel)
            if '--check' not in sys.argv:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'wb') as fh:
                    fh.write(data)
    if '--check' in sys.argv:
        print('up to date' if not stale else 'OUT OF DATE: ' + ', '.join(stale))
        sys.exit(1 if stale else 0)
    print(f'{len(files)} files, written: {len(stale)}')


if __name__ == '__main__':
    main()

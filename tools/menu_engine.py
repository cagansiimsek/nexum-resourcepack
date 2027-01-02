"""Draws the Java menu look "The Engine" (owner 2027-01-02: "lets go number 2"; look by Sage) into pack/.
    python3 -I tools/menu_engine.py
A painted menu is a chest window whose title holds these pictures as letters: a background as big as the window, a name plate, a gauge
with the colour of the menu's area and one plate per button. GrindCore (gui/painted/EngineGlyphs) writes the letters; the numbers here
and there belong together. 1 pixel = 1 menu pixel. The letters live in the default font (private use area U+E800 to U+E85F)."""
import json, math, random
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'pack/assets'
BASELINE = 13                       # the title's baseline, in pixels under the window's top edge
OX, OY, CW, CH = 30, 20, 240, 260   # canvas offset: art may stick out of the window
h = lambda s: tuple(int(s[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
mix = lambda a, b, t: tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)
IRON, IRON_L, IRON_D = h('#33363b'), h('#4a4f55'), h('#17181b')
BRASS, BRASS_L, BRASS_D = h('#b8863b'), h('#f0cd7f'), h('#694717')
COPPER, COPPER_L, COPPER_D = h('#b5623a'), h('#e59a68'), h('#6b3219')
BUTTON, BUTTON_TOP = h('#7b828a'), h('#5d636a')     # lighter than the first drawing: hopper, compass and coal stay readable
POCKET, POCKET_TOP = h('#666c74'), h('#4b5057')     # the player's own inventory
AREAS = {'trade': '#d0751c', 'travel': '#1f8f96', 'gems': '#7a3fa3', 'capital': '#2f5fa8', 'town': '#3f8a35'}


class Canvas:
    def __init__(self):
        self.im = Image.new('RGBA', (CW, CH))
        self.r = random.Random(7)

    def px(self, x, y, c):
        if 0 <= x + OX < CW and 0 <= y + OY < CH:
            self.im.putpixel((int(x) + OX, int(y) + OY), c)

    def box(self, x, y, w, hh, c):
        for j in range(hh):
            for i in range(w):
                self.px(x + i, y + j, c)

    def grain(self, x, y, w, hh, a, b, k, blk):
        for j in range(0, hh, blk):
            for i in range(0, w, blk):
                self.box(x + i, y + j, min(blk, w - i), min(blk, hh - j), mix(a, b, self.r.random() * k))

    def rivet(self, x, y):
        self.box(x, y, 3, 3, BRASS)
        for i, j in ((0, 0), (1, 0), (0, 1)):
            self.px(x + i, y + j, BRASS_L)
        for i, j in ((2, 2), (1, 2), (2, 1)):
            self.px(x + i, y + j, BRASS_D)

    def cog(self, cx, cy, r, teeth, hole):
        for y in range(-r - 4, r + 5):
            for x in range(-r - 4, r + 5):
                q, a = math.hypot(x, y), math.atan2(y, x)
                edge = r + (3 if math.cos(a * teeth) > .15 else 0)
                if q > edge:
                    continue
                if r * .38 < q < r * .68 and abs(math.sin(a * 2.5)) > .45:
                    continue
                c = BRASS_D if q > edge - 1.2 else BRASS_L if x + y < -r * .35 else BRASS
                if r * .68 <= q < r * .68 + 1 or r * .38 - 1 < q <= r * .38 or q < hole:
                    c = BRASS_D
                self.px(cx + x, cy + y, c)

    def cut(self):
        """(picture, left, top) in window pixels."""
        b = self.im.getbbox()
        return self.im.crop(b), b[0] - OX, b[1] - OY


def background(rows):
    c, H = Canvas(), 114 + 18 * rows
    line, pocket = H - 97, H - 82
    c.cog(-8, 12, 13, 10, 3)
    c.cog(186, 20, 9, 8, 3)
    c.cog(184, H - 16, 14, 11, 3)
    c.box(-6, -6, 188, H + 12, IRON_D); c.box(-5, -5, 186, H + 10, BRASS)
    c.box(-5, -5, 186, 1, BRASS_L); c.box(-5, -5, 1, H + 10, BRASS_L)
    c.box(-3, -3, 182, H + 6, BRASS_D); c.box(-2, -2, 180, H + 4, IRON_D)
    c.grain(-1, -1, 178, H + 2, IRON, IRON_L, .35, 2)
    for y in (-1, line + 1):
        c.box(-1, y, 178, 1, IRON_L)
    c.box(-1, line, 178, 2, IRON_D)
    length = H - 54
    clamps = (26, 74, 122, H - 32) if rows == 6 else (26, 26 + length // 2, H - 32)
    for x in (-5, 178):
        c.box(x, 26, 5, length, COPPER_D); c.box(x + 1, 26, 3, length, COPPER); c.box(x + 1, 26, 1, length, COPPER_L)
        for y in clamps:
            c.box(x - 1, y, 7, 5, COPPER_D); c.box(x, y + 1, 5, 3, COPPER); c.box(x, y + 1, 5, 1, COPPER_L)
    for r in range(4):
        for col in range(9):
            x, y = 8 + col * 18, pocket + r * 18 + (4 if r == 3 else 0)
            c.box(x - 1, y - 1, 18, 18, IRON_D); c.box(x, y, 16, 16, POCKET); c.box(x, y, 16, 1, POCKET_TOP); c.box(x - 1, y + 16, 18, 1, IRON_L)
    for x in (1, 172):
        for y in {1, line - 7, H - 6} | ({60} if rows == 6 else set()):
            c.rivet(x, y)
    c.box(4, line + 2, 58, 11, IRON_D); c.box(5, line + 3, 56, 9, BRASS); c.box(5, line + 3, 56, 1, BRASS_L); c.box(5, line + 11, 56, 1, BRASS_D)
    return c.cut()


def name_plate(width):
    c = Canvas()
    c.box(5, 2, width + 2, 14, IRON_D); c.box(6, 3, width, 12, BRASS); c.box(6, 3, width, 1, BRASS_L); c.box(6, 14, width, 1, BRASS_D)
    c.box(8, 5, width - 4, 8, mix(BRASS, BRASS_L, .25))
    return c.cut()


def gauge(colour):
    c = Canvas()
    for y in range(-13, 14):
        for x in range(-13, 14):
            q = math.hypot(x, y)
            if q < 12.5:
                c.px(150 + x, 3 + y, BRASS_D if q > 11.4 else BRASS_L if q > 10.2 and x + y < 0 else BRASS if q > 9 else h('#efe3c4'))
    for a in range(-210, 31, 24):
        c.px(150 + round(7.4 * math.cos(math.radians(a))), 3 + round(7.4 * math.sin(math.radians(a))), h('#3a2c18'))
    for t in range(7):
        for w in (0, 1):
            c.px(150 + round(t * .8) + w, 3 - round(t * .75), h(colour))
    c.box(149, 2, 3, 3, IRON_D)
    return c.cut()


def button_plate(row):
    """The 20 x 20 plate of a button in the first column; GrindCore moves it 18 pixels per column."""
    c, x, y = Canvas(), 8, 18 + 18 * row
    c.box(x - 2, y - 2, 20, 20, IRON_D); c.box(x - 1, y - 1, 18, 18, BRASS); c.box(x - 1, y - 1, 18, 1, BRASS_L)
    c.box(x - 1, y + 16, 18, 1, BRASS_D); c.box(x + 16, y - 1, 1, 18, BRASS_D); c.box(x, y, 16, 16, BUTTON); c.box(x, y, 16, 1, BUTTON_TOP)
    return c.cut()


def close_icon():
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            q = math.hypot(x - 7.5, y - 7.5)
            if q < 7.6:
                im.putpixel((x, y), BRASS_D if q > 6.9 else BRASS_L if q > 5.9 else h('#8f2f22'))
    for i in range(6):
        for x in (5 + i, 10 - i):
            for w in (0, 1):
                im.putpixel((min(10, x + w), 5 + i), h('#ffe7b0'))
    return im


def main():
    glyphs = {}
    for rows in range(1, 7):
        glyphs[0xE820 + rows] = (f'engine_{rows}', background(rows))
    glyphs[0xE830], glyphs[0xE831] = ('plate', name_plate(116)), ('plate_wide', name_plate(163))
    for i, (area, colour) in enumerate(AREAS.items()):
        glyphs[0xE834 + i] = ('gauge_' + area, gauge(colour))
    for row in range(6):
        glyphs[0xE840 + row] = ('button', button_plate(row))
    folder = ASSETS / 'nexum/textures/font/menu'
    folder.mkdir(parents=True, exist_ok=True)
    spaces = {chr(0xE800 + n): -2 ** n for n in range(9)} | {chr(0xE810 + n): 2 ** n for n in range(9)}
    providers = [{'type': 'space', 'advances': spaces}]
    for code, (name, (im, left, top)) in glyphs.items():
        im.save(folder / f'{name}.png', optimize=True)
        assert max(im.size) <= 256 and BASELINE - top <= im.height
        providers.append({'type': 'bitmap', 'file': f'nexum:font/menu/{name}.png', 'height': im.height, 'ascent': BASELINE - top, 'chars': [chr(code)]})
        print(f'U+{code:04X} {name}: left {left}, advance {im.width + 1}, top {top}, height {im.height}')
    font = ASSETS / 'nexum/font/menu_engine.json'
    font.parent.mkdir(parents=True, exist_ok=True)
    font.write_text(json.dumps({'providers': providers}, indent=1, ensure_ascii=True) + '\n')
    # the letters must be in the default font: the title of an open window can only be changed as plain section-sign text
    default = ASSETS / 'minecraft/font/default.json'
    default.parent.mkdir(parents=True, exist_ok=True)
    default.write_text(json.dumps({'providers': [{'type': 'reference', 'id': i} for i in ('nexum:rank_badges', 'nexum:menu_engine')]}, indent=2) + '\n')
    (ASSETS / 'nexum/textures/item/menu_close.png').parent.mkdir(parents=True, exist_ok=True)
    close_icon().save(ASSETS / 'nexum/textures/item/menu_close.png', optimize=True)
    (ASSETS / 'nexum/models/item/menu_close.json').write_text(json.dumps({'parent': 'minecraft:item/generated', 'textures': {'layer0': 'nexum:item/menu_close'}}, indent=1) + '\n')
    (ASSETS / 'nexum/items/menu_close.json').write_text(json.dumps({'model': {'type': 'minecraft:model', 'model': 'nexum:item/menu_close'}}, indent=1) + '\n')


if __name__ == '__main__':
    main()

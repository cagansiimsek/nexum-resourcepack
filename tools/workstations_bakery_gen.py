#!/usr/bin/env python3
"""Generate Phase 1 Bakery 3D workstation models (soup_kettle, feast_hearth)
in exact Nexum / GrindCore Minecraft Java 1.21.4-1.21.11 JSON format
(100% Bedrock-compatible: single 256x256 texture atlas, unrotated UVs, world-proportional texel density).
"""
import json
import math
import random
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(parents=True, exist_ok=True)

DISPLAY_WORKSTATION = {
    "gui": {"rotation": [25, 205, 0], "translation": [0, 1.0, 0], "scale": [0.72, 0.72, 0.72]},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [0.3, 0.3, 0.3]},
    "fixed": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]},
    "head": {"rotation": [0, 180, 0], "translation": [0, 13, 0], "scale": [0.6, 0.6, 0.6]},
    "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.28, 0.28, 0.28]},
    "thirdperson_lefthand": {"rotation": [75, 225, 0], "translation": [0, 2.5, 0], "scale": [0.28, 0.28, 0.28]},
    "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 1, 0], "scale": [0.32, 0.32, 0.32]},
    "firstperson_lefthand": {"rotation": [0, 225, 0], "translation": [0, 1, 0], "scale": [0.32, 0.32, 0.32]},
}


def clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(round(v))))


def shade_rgb(rgb, delta):
    return (clamp(rgb[0] + delta), clamp(rgb[1] + delta), clamp(rgb[2] + delta), 255)


class Atlas:
    """256x256 pixel-art atlas: 2x2 UV-unit (32x32 px) repeating-safe tiles for uniform Minecraft texel density."""

    def __init__(self, seed=42):
        self.img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        self.px = self.img.load()
        self.rng = random.Random(seed)
        self.tiles = {}  # name -> (u1, v1, u2, v2, stretch_mode)
        self.grid = [[False] * 16 for _ in range(16)]

    def alloc(self, name, wu=2, hu=2, stretch=False):
        for r in range(0, 16 - hu + 1):
            for c in range(0, 16 - wu + 1):
                if all(not self.grid[r + dr][c + dc] for dr in range(hu) for dc in range(wu)):
                    for dr in range(hu):
                        for dc in range(wu):
                            self.grid[r + dr][c + dc] = True
                    uv = (c, r, c + wu, r + hu, stretch)
                    self.tiles[name] = uv
                    return uv
        raise RuntimeError(f"Atlas full placing {name}")

    def fill_tile(self, name, fn, wu=2, hu=2, stretch=False):
        u1, v1, u2, v2, _ = self.alloc(name, wu, hu, stretch)
        x0, y0 = u1 * 16, v1 * 16
        w, h = wu * 16, hu * 16
        for y in range(h):
            for x in range(w):
                self.px[x0 + x, y0 + y] = fn(x, y, w, h, self.rng)

    def face_uv(self, name, face_w, face_h):
        """Return world-proportional UV slice inside the tile (16 MC units -> 2 UV units = 32 px,
        matching crisp 16-32px Minecraft block pixel density) unless stretch=True."""
        u1, v1, u2, v2, stretch = self.tiles[name]
        pad = 0.04
        if stretch:
            return [round(u1 + pad, 4), round(v1 + pad, 4), round(u2 - pad, 4), round(v2 - pad, 4)]
        max_u = (u2 - u1) - 2 * pad
        max_v = (v2 - v1) - 2 * pad
        # 14 MC units = full tile span; small parts crop proportionally so bricks/planks never distort!
        du = max(0.08, min(max_u, (face_w / 14.0) * max_u))
        dv = max(0.08, min(max_v, (face_h / 14.0) * max_v))
        return [round(u1 + pad, 4), round(v1 + pad, 4), round(u1 + pad + du, 4), round(v1 + pad + dv, 4)]


def make_common_tiles(atlas):
    # 32x32 repeating-style tiles (2x2 UV units) for crisp world-scaled textures
    def stone_fn(x, y, w, h, rng):
        base = (124, 120, 114)
        mortar = (y % 8 == 0) or ((y // 8) % 2 == 0 and x % 12 == 0) or ((y // 8) % 2 == 1 and (x + 6) % 12 == 0)
        if mortar:
            return shade_rgb((84, 80, 76), rng.randint(-5, 5))
        hi = 8 if (y % 8 == 1) else (-6 if y % 8 == 7 else 0)
        return shade_rgb(base, hi + rng.randint(-7, 7))

    def dark_stone_fn(x, y, w, h, rng):
        base = (78, 76, 80)
        if y % 8 == 0 or x % 16 == 0:
            return shade_rgb((56, 54, 58), rng.randint(-4, 4))
        return shade_rgb(base, rng.randint(-6, 7))

    def brick_fn(x, y, w, h, rng):
        # Classic clean 8x4 bricks inside 32x32 tile -> never stretched!
        if y % 4 == 0:
            return shade_rgb((176, 164, 146), rng.randint(-6, 5))
        row = y // 4
        off = 4 if (row % 2 == 1) else 0
        if (x + off) % 8 == 0:
            return shade_rgb((170, 158, 140), rng.randint(-6, 5))
        tones = [(164, 84, 62), (152, 76, 56), (174, 94, 68), (144, 72, 54), (160, 82, 60)]
        base = tones[(row * 5 + ((x + off) // 8) * 3) % len(tones)]
        hi = 9 if (y % 4 == 1) else (-7 if y % 4 == 3 else 0)
        return shade_rgb(base, hi + rng.randint(-5, 5))

    def iron_fn(x, y, w, h, rng):
        base = (48, 51, 58)
        sheen = int(5 * math.sin((x + y * 0.5) * 0.35))
        return shade_rgb(base, sheen + rng.randint(-5, 5))

    def iron_band_fn(x, y, w, h, rng):
        base = (66, 70, 78)
        if y in (14, 15, 16, 17) and x % 8 in (3, 4):
            return shade_rgb((124, 128, 136), rng.randint(-5, 8))
        return shade_rgb(base, rng.randint(-4, 5))

    def brass_fn(x, y, w, h, rng):
        base = (208, 164, 68)
        band = int(12 * math.sin((x + y) * 0.25))
        return shade_rgb(base, band + rng.randint(-6, 6))

    def oak_fn(x, y, w, h, rng):
        # Warm honey oak matching bakers_table!
        base = (176, 134, 82)
        if y % 8 == 0:
            return shade_rgb((126, 90, 50), rng.randint(-5, 5))
        grain = int(6 * math.sin(x * 0.4 + (y // 8) * 2.1))
        return shade_rgb(base, grain + rng.randint(-6, 6))

    def spruce_fn(x, y, w, h, rng):
        base = (114, 78, 46)
        if x % 8 == 0:
            return shade_rgb((82, 54, 30), rng.randint(-4, 4))
        grain = int(5 * math.sin(y * 0.45 + x * 0.3))
        return shade_rgb(base, grain + rng.randint(-5, 5))

    def soot_fn(x, y, w, h, rng):
        base = (40, 34, 34)
        if y % 4 == 0:
            return shade_rgb((28, 24, 24), rng.randint(-3, 3))
        return shade_rgb(base, rng.randint(-5, 6))

    def log_fn(x, y, w, h, rng):
        if x < 5 or x > w - 6:
            return shade_rgb((44, 32, 26), rng.randint(-6, 6))
        return shade_rgb((96, 64, 38), rng.randint(-7, 7))

    # Stretch-fit 2x2 hero textures (soup surface, embers, flames, roast, spice jars, ceramic, herb)
    def embers_fn(x, y, w, h, rng):
        r = math.hypot(x - w * 0.5, y - h * 0.5) / (w * 0.5)
        if r < 0.38:
            return shade_rgb((255, 228, 98), rng.randint(-10, 10))
        if r < 0.68:
            return shade_rgb((244, 132, 30), rng.randint(-14, 14))
        if rng.random() < 0.48:
            return shade_rgb((198, 64, 20), rng.randint(-12, 12))
        return shade_rgb((46, 34, 32), rng.randint(-6, 6))

    def flame_fn(x, y, w, h, rng):
        t = y / float(h)
        if t > 0.65:
            return shade_rgb((255, 236, 124), rng.randint(-8, 8))
        if t > 0.32:
            return shade_rgb((252, 154, 34), rng.randint(-10, 10))
        return shade_rgb((222, 82, 22), rng.randint(-8, 8))

    def soup_fn(x, y, w, h, rng):
        # Rich bubbling golden-orange harvest stew with visible carrot, potato, herb chunks & foam!
        r = math.hypot(x - 15.5, y - 15.5)
        if r > 14.2:
            return (78, 52, 24, 255)
        # Chunky ingredients (2x2 or 3x2 pixels so they read super clearly!)
        chunks = [
            ((7, 8, 10, 11), (236, 112, 30)),    # carrot slice
            ((20, 19, 23, 22), (236, 112, 30)),  # carrot slice
            ((10, 21, 13, 24), (242, 218, 158)), # potato chunk
            ((19, 8, 22, 11), (242, 218, 158)),  # potato chunk
            ((14, 13, 17, 15), (76, 166, 64)),   # herb leaf
            ((22, 14, 24, 16), (76, 166, 64)),   # herb leaf
            ((9, 15, 11, 17), (76, 166, 64)),    # herb leaf
            ((15, 7, 17, 9), (254, 238, 184)),   # hot simmer bubble
            ((17, 22, 19, 24), (254, 238, 184)), # hot simmer bubble
        ]
        for (x1, y1, x2, y2), col in chunks:
            if x1 <= x < x2 and y1 <= y < y2:
                return shade_rgb(col, rng.randint(-6, 8))
        base = (218, 152, 46)
        swirl = int(9 * math.sin(r * 0.65))
        return shade_rgb(base, swirl + rng.randint(-6, 6))

    def roast_fn(x, y, w, h, rng):
        base = (188, 98, 42)
        if y < 9:
            base = (224, 144, 66)  # bright honey-glazed top
        if (x + y) % 8 in (0, 1):
            return shade_rgb((124, 58, 22), rng.randint(-5, 5))  # crisp grill marks
        return shade_rgb(base, rng.randint(-8, 8))

    def herb_fn(x, y, w, h, rng):
        return shade_rgb((74, 148, 62), rng.randint(-14, 16))

    def make_jar_fn(col, shine):
        def fn(x, y, w, h, rng):
            if y < 7:
                return shade_rgb((152, 112, 70), rng.randint(-6, 6))  # cork
            if y == 7:
                return (98, 72, 46, 255)
            if x in (3, 4, 5):
                return shine
            return shade_rgb(col, rng.randint(-8, 8))
        return fn

    def ceramic_fn(x, y, w, h, rng):
        base = (228, 216, 194)
        if y in (10, 11, 12):
            return shade_rgb((172, 92, 56), rng.randint(-5, 5))
        return shade_rgb(base, rng.randint(-5, 5))

    for name, fn, stretch in [
        ("stone", stone_fn, False),
        ("dark_stone", dark_stone_fn, False),
        ("brick", brick_fn, False),
        ("iron", iron_fn, False),
        ("iron_band", iron_band_fn, False),
        ("brass", brass_fn, False),
        ("oak", oak_fn, False),
        ("spruce", spruce_fn, False),
        ("soot", soot_fn, False),
        ("log", log_fn, False),
        ("embers", embers_fn, True),
        ("flame", flame_fn, True),
        ("soup", soup_fn, True),
        ("roast", roast_fn, True),
        ("herb", herb_fn, True),
        ("spice_gold", make_jar_fn((234, 180, 36), (254, 240, 186, 255)), True),
        ("spice_red", make_jar_fn((198, 56, 46), (250, 210, 206, 255)), True),
        ("spice_green", make_jar_fn((72, 168, 86), (214, 248, 216, 255)), True),
        ("ceramic", ceramic_fn, True),
    ]:
        atlas.fill_tile(name, fn, wu=2, hu=2, stretch=stretch)


def box(atlas, f, t, mat, top=None, bottom=None, sides=None, rot=None):
    dx = max(0.2, t[0] - f[0])
    dy = max(0.2, t[1] - f[1])
    dz = max(0.2, t[2] - f[2])
    dims = {
        "north": (dx, dy),
        "south": (dx, dy),
        "east": (dz, dy),
        "west": (dz, dy),
        "up": (dx, dz),
        "down": (dx, dz),
    }
    faces = {}
    for fname, (fw, fh) in dims.items():
        m = mat
        if fname == "up" and top:
            m = top
        elif fname == "down" and bottom:
            m = bottom
        elif fname in ("north", "south", "east", "west") and sides:
            m = sides
        faces[fname] = {"texture": "#0", "uv": atlas.face_uv(m, fw, fh)}
    el = {"from": [round(v, 3) for v in f], "to": [round(v, 3) for v in t], "faces": faces}
    if rot:
        el["rotation"] = rot
    return el


def build_soup_kettle():
    atlas = Atlas(seed=101)
    make_common_tiles(atlas)
    els = []

    # 1. Warm cobblestone & brick hearth ring (x=1.2..12.4, z=2.0..13.2)
    els.append(box(atlas, [1.2, 0.0, 2.0], [12.4, 1.1, 13.2], "dark_stone", top="stone"))
    els.append(box(atlas, [1.8, 1.1, 2.5], [11.8, 2.5, 4.0], "brick"))
    els.append(box(atlas, [1.8, 1.1, 11.2], [11.8, 2.5, 12.7], "brick"))
    els.append(box(atlas, [1.8, 1.1, 4.0], [3.3, 2.5, 11.2], "brick"))
    els.append(box(atlas, [10.3, 1.1, 4.0], [11.8, 2.5, 11.2], "brick"))
    for cx in (1.6, 10.2):
        for cz in (2.3, 11.0):
            els.append(box(atlas, [cx, 2.5, cz], [cx + 1.8, 3.0, cz + 1.8], "stone"))

    # 2. Glowing firepit underneath
    els.append(box(atlas, [3.3, 1.1, 4.0], [10.3, 2.1, 11.2], "embers"))
    els.append(box(atlas, [4.0, 2.0, 6.9], [9.6, 3.0, 8.3], "log",
                   rot={"origin": [6.8, 2.5, 7.6], "axis": "y", "angle": 22.5}))
    els.append(box(atlas, [4.0, 2.1, 6.9], [9.6, 3.1, 8.3], "log",
                   rot={"origin": [6.8, 2.6, 7.6], "axis": "y", "angle": -22.5}))
    els.append(box(atlas, [5.9, 2.3, 6.8], [7.7, 4.5, 8.4], "flame"))
    els.append(box(atlas, [4.7, 2.2, 7.3], [5.9, 3.8, 8.5], "flame"))
    els.append(box(atlas, [7.8, 2.2, 6.5], [8.9, 4.0, 7.7], "flame"))

    # 3. Wrought-iron suspension frame (posts + crossbar + brass finials + chain)
    els.append(box(atlas, [1.4, 1.1, 7.0], [2.5, 16.0, 8.2], "iron"))
    els.append(box(atlas, [11.1, 1.1, 7.0], [12.2, 16.0, 8.2], "iron"))
    els.append(box(atlas, [1.1, 1.1, 6.6], [2.8, 2.3, 8.6], "iron_band"))
    els.append(box(atlas, [10.8, 1.1, 6.6], [12.5, 2.3, 8.6], "iron_band"))
    els.append(box(atlas, [1.0, 15.4, 6.9], [12.6, 16.6, 8.3], "iron_band"))
    els.append(box(atlas, [1.3, 16.6, 7.1], [2.3, 17.5, 8.1], "brass"))
    els.append(box(atlas, [11.3, 16.6, 7.1], [12.3, 17.5, 8.1], "brass"))
    # Hanging chain
    els.append(box(atlas, [6.4, 12.0, 7.2], [7.2, 15.4, 8.0], "iron"))
    els.append(box(atlas, [6.1, 14.2, 7.0], [7.5, 15.1, 8.2], "brass"))

    # 4. Wide, lush Cast-Iron Cauldron (wider belly + open simmering top!)
    # Rounded underside
    els.append(box(atlas, [4.2, 4.4, 5.0], [9.4, 5.4, 10.2], "iron"))
    # Wide cauldron belly (squat & round, unmistakable cauldron silhouette!)
    els.append(box(atlas, [3.0, 5.4, 3.8], [10.6, 9.6, 11.4], "iron"))
    # Subtle hammered rivet band
    els.append(box(atlas, [2.9, 7.2, 3.7], [10.7, 8.1, 11.5], "iron_band"))
    # Slightly tucked collar
    els.append(box(atlas, [3.4, 9.6, 4.2], [10.2, 10.5, 11.0], "iron"))
    # Wide open flared rim (4 thin walls -> big bright view of bubbling stew!)
    els.append(box(atlas, [3.0, 10.5, 3.8], [10.6, 11.6, 4.6], "iron_band"))
    els.append(box(atlas, [3.0, 10.5, 10.6], [10.6, 11.6, 11.4], "iron_band"))
    els.append(box(atlas, [3.0, 10.5, 4.6], [3.8, 11.6, 10.6], "iron_band"))
    els.append(box(atlas, [9.8, 10.5, 4.6], [10.6, 11.6, 10.6], "iron_band"))
    # Bubbling golden-herb soup surface right near the rim!
    els.append(box(atlas, [3.7, 10.4, 4.5], [9.9, 11.35, 10.7], "soup"))
    # Brass ears + arched iron bail handle
    els.append(box(atlas, [2.4, 10.2, 7.1], [3.2, 11.2, 8.1], "brass"))
    els.append(box(atlas, [10.4, 10.2, 7.1], [11.2, 11.2, 8.1], "brass"))
    els.append(box(atlas, [2.7, 11.0, 7.3], [3.3, 12.6, 7.9], "iron"))
    els.append(box(atlas, [10.3, 11.0, 7.3], [10.9, 12.6, 7.9], "iron"))
    els.append(box(atlas, [2.9, 12.2, 7.3], [10.7, 12.8, 7.9], "iron"))

    # 5. Wooden Ladle leaning out of the simmering pot
    els.append(box(atlas, [7.7, 10.8, 6.2], [8.5, 15.2, 7.0], "spruce",
                   rot={"origin": [8.1, 11.3, 6.6], "axis": "z", "angle": -22.5}))
    els.append(box(atlas, [7.4, 10.8, 6.0], [8.8, 11.6, 7.2], "oak"))

    # 6. Warm honey-oak side prep table (matches Baker's Oven wood tone!)
    els.append(box(atlas, [12.4, 0.0, 3.2], [13.3, 7.5, 4.1], "oak"))
    els.append(box(atlas, [14.5, 0.0, 3.2], [15.4, 7.5, 4.1], "oak"))
    els.append(box(atlas, [12.4, 0.0, 11.1], [13.3, 7.5, 12.0], "oak"))
    els.append(box(atlas, [14.5, 0.0, 11.1], [15.4, 7.5, 12.0], "oak"))
    els.append(box(atlas, [12.1, 7.5, 2.8], [15.7, 8.6, 12.4], "oak"))
    els.append(box(atlas, [12.5, 2.5, 3.6], [15.3, 3.2, 11.6], "oak"))
    # Stacked bowls on lower shelf
    els.append(box(atlas, [13.0, 3.2, 5.2], [14.8, 4.4, 7.0], "ceramic"))
    els.append(box(atlas, [13.0, 4.4, 5.2], [14.8, 5.4, 7.0], "ceramic"))
    # Filled soup bowl + herbs + spice jar on tabletop
    els.append(box(atlas, [12.8, 8.6, 4.0], [15.0, 9.8, 6.2], "ceramic", top="soup"))
    els.append(box(atlas, [12.7, 8.6, 7.4], [15.1, 9.1, 11.2], "spruce"))
    els.append(box(atlas, [13.2, 9.1, 8.0], [14.6, 9.9, 9.3], "herb"))
    els.append(box(atlas, [13.3, 9.1, 9.7], [14.5, 10.6, 10.9], "spice_red"))

    model = {
        "credit": "Nexum Multi-Station Phase 1 — Soup Kettle (Bakery L5)",
        "ambientocclusion": False,
        "gui_light": "front",
        "textures": {
            "0": "grindcore:item/workstations/soup_kettle",
            "particle": "grindcore:item/workstations/soup_kettle",
        },
        "elements": els,
        "display": DISPLAY_WORKSTATION,
    }
    atlas.img.save(OUT / "soup_kettle.png")
    (OUT / "soup_kettle.json").write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")
    return model


def build_feast_hearth():
    atlas = Atlas(seed=202)
    make_common_tiles(atlas)
    els = []

    # 1. Grand stepped stone hearth base
    els.append(box(atlas, [0.5, 0.0, 1.6], [15.5, 1.3, 15.0], "dark_stone", top="stone"))
    els.append(box(atlas, [1.0, 1.3, 2.2], [15.0, 2.5, 14.5], "stone"))

    # 2. Main Brick Hearth Body with deep open firebox
    els.append(box(atlas, [1.2, 2.5, 11.6], [14.8, 12.2, 14.4], "brick"))
    els.append(box(atlas, [3.2, 2.5, 10.8], [12.8, 10.0, 11.6], "soot"))
    els.append(box(atlas, [1.2, 2.5, 3.0], [3.5, 12.2, 11.6], "brick"))
    els.append(box(atlas, [12.5, 2.5, 3.0], [14.8, 12.2, 11.6], "brick"))
    # Clean corner stone quoins
    els.append(box(atlas, [1.0, 2.5, 2.8], [2.3, 12.2, 4.1], "stone"))
    els.append(box(atlas, [13.7, 2.5, 2.8], [15.0, 12.2, 4.1], "stone"))
    # Front lintel & arch bevels
    els.append(box(atlas, [3.5, 9.9, 3.0], [12.5, 12.2, 11.6], "brick"))
    els.append(box(atlas, [3.5, 8.7, 3.0], [4.5, 9.9, 4.8], "stone"))
    els.append(box(atlas, [11.5, 8.7, 3.0], [12.5, 9.9, 4.8], "stone"))
    els.append(box(atlas, [3.3, 9.8, 2.7], [12.7, 10.4, 3.2], "brass"))

    # 3. Blazing Firebox + Prominent Rotating Roast Spit pulled slightly forward!
    els.append(box(atlas, [3.5, 2.5, 4.0], [12.5, 3.3, 10.8], "embers"))
    els.append(box(atlas, [4.5, 3.2, 6.8], [11.5, 4.2, 8.1], "log"))
    els.append(box(atlas, [5.3, 3.4, 5.4], [10.7, 4.3, 6.6], "log"))
    els.append(box(atlas, [5.0, 3.5, 6.2], [6.6, 5.5, 7.6], "flame"))
    els.append(box(atlas, [7.2, 3.5, 5.8], [9.0, 6.0, 7.4], "flame"))
    els.append(box(atlas, [9.4, 3.5, 6.4], [10.8, 5.4, 7.7], "flame"))
    # Spit rod + crank handle
    els.append(box(atlas, [3.2, 6.5, 5.9], [15.4, 7.1, 6.5], "iron"))
    els.append(box(atlas, [15.0, 5.5, 5.9], [15.7, 7.2, 6.5], "brass"))
    els.append(box(atlas, [15.3, 5.2, 5.8], [16.0, 5.8, 6.6], "oak"))
    # Chunky Honey-Glazed Roast on Spit + Herb Crust + Brass Forks
    els.append(box(atlas, [5.4, 5.4, 4.7], [10.6, 8.4, 7.7], "roast"))
    els.append(box(atlas, [6.0, 8.2, 5.3], [10.0, 8.7, 7.1], "herb"))
    els.append(box(atlas, [4.7, 5.9, 5.4], [5.4, 7.9, 7.0], "brass"))
    els.append(box(atlas, [10.6, 5.9, 5.4], [11.3, 7.9, 7.0], "brass"))

    # 4. Warm Honey-Oak & Brass Banquet Mantle Shelf
    els.append(box(atlas, [0.7, 12.2, 1.8], [15.3, 13.3, 14.6], "oak"))
    els.append(box(atlas, [0.6, 12.4, 1.6], [15.4, 13.1, 2.0], "brass"))

    # 5. Stepped Brick Chimney Hood + Royal Brass Crest
    els.append(box(atlas, [2.4, 13.3, 7.4], [13.6, 16.4, 14.2], "brick"))
    els.append(box(atlas, [3.8, 16.4, 8.6], [12.2, 19.2, 13.8], "brick"))
    els.append(box(atlas, [5.0, 19.2, 9.6], [11.0, 21.6, 13.4], "brick"))
    els.append(box(atlas, [4.5, 21.4, 9.1], [11.5, 22.3, 13.9], "dark_stone", top="soot"))
    els.append(box(atlas, [6.6, 15.0, 7.0], [9.4, 17.4, 7.6], "brass"))
    els.append(box(atlas, [7.2, 15.6, 6.8], [8.8, 16.8, 7.2], "spice_red"))

    # 6. Mantle Props: 3 Coloured Spice Jars (left) + Covered Brass Royal Cloche (right)
    els.append(box(atlas, [1.5, 13.3, 2.8], [2.9, 15.7, 4.2], "spice_gold"))
    els.append(box(atlas, [3.3, 13.3, 2.6], [4.7, 15.5, 4.0], "spice_red"))
    els.append(box(atlas, [5.1, 13.3, 2.9], [6.5, 15.4, 4.3], "spice_green"))
    els.append(box(atlas, [9.2, 13.3, 2.5], [14.4, 13.8, 6.7], "brass"))
    els.append(box(atlas, [9.8, 13.8, 3.0], [13.8, 15.3, 6.2], "brass"))
    els.append(box(atlas, [10.5, 15.3, 3.6], [13.1, 16.2, 5.6], "brass"))
    els.append(box(atlas, [11.4, 16.2, 4.2], [12.2, 16.9, 5.0], "spice_gold"))

    model = {
        "credit": "Nexum Multi-Station Phase 1 — Royal Feast Hearth (Bakery L10)",
        "ambientocclusion": False,
        "gui_light": "front",
        "textures": {
            "0": "grindcore:item/workstations/feast_hearth",
            "particle": "grindcore:item/workstations/feast_hearth",
        },
        "elements": els,
        "display": DISPLAY_WORKSTATION,
    }
    atlas.img.save(OUT / "feast_hearth.png")
    (OUT / "feast_hearth.json").write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")
    return model


def validate(name, model):
    els = model["elements"]
    xs = [v for e in els for v in (e["from"][0], e["to"][0])]
    ys = [v for e in els for v in (e["from"][1], e["to"][1])]
    zs = [v for e in els for v in (e["from"][2], e["to"][2])]
    for i, e in enumerate(els):
        for a in range(3):
            assert -16 <= e["from"][a] <= 32 and -16 <= e["to"][a] <= 32, (name, i, e)
            assert e["from"][a] <= e["to"][a], (name, i, e)
        for fn, fd in e["faces"].items():
            assert fd.get("rotation", 0) == 0, f"Bedrock dislikes UV rotation: {name} {i} {fn}"
            u1, v1, u2, v2 = fd["uv"]
            assert 0 <= u1 <= 16 and 0 <= u2 <= 16 and 0 <= v1 <= 16 and 0 <= v2 <= 16
    print(f"{name}: OK ({len(els)} elements, x=[{min(xs):.1f},{max(xs):.1f}] y=[{min(ys):.1f},{max(ys):.1f}] z=[{min(zs):.1f},{max(zs):.1f}])")


if __name__ == "__main__":
    validate("soup_kettle", build_soup_kettle())
    validate("feast_hearth", build_feast_hearth())

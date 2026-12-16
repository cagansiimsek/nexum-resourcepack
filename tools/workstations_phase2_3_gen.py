#!/usr/bin/env python3
"""Generate Phase 2 & Phase 3 Town 3D workstation models (8 models total):
Phase 2:
  - Smeltery:  tinkers_foundry (L5), arcane_crucible (L10)
  - Carpentry: woodturners_lathe (L5), master_joiners_table (L10)
Phase 3:
  - Masonry:   sculptors_pedestal (L5), runesmiths_altar (L10)
  - Loom:      tannery_tailors_table (L5), silk_dyeing_vat (L10)

All models use Minecraft Java 1.21.4-1.21.11 JSON format with 256x256 pixel-art atlases,
world-proportional texel density, unrotated UVs (100% Bedrock build_bedrock.py compatible),
and GrindCore workstation display transforms.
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


def shade(rgb, delta):
    return (clamp(rgb[0] + delta), clamp(rgb[1] + delta), clamp(rgb[2] + delta), 255)


class Atlas:
    def __init__(self, seed=1):
        self.img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        self.px = self.img.load()
        self.rng = random.Random(seed)
        self.tiles = {}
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

    def add(self, name, fn, wu=2, hu=2, stretch=False):
        u1, v1, u2, v2, _ = self.alloc(name, wu, hu, stretch)
        x0, y0 = u1 * 16, v1 * 16
        w, h = wu * 16, hu * 16
        for y in range(h):
            for x in range(w):
                self.px[x0 + x, y0 + y] = fn(x, y, w, h, self.rng)

    def face_uv(self, name, fw, fh):
        u1, v1, u2, v2, stretch = self.tiles[name]
        pad = 0.04
        if stretch:
            return [round(u1 + pad, 4), round(v1 + pad, 4), round(u2 - pad, 4), round(v2 - pad, 4)]
        max_u = (u2 - u1) - 2 * pad
        max_v = (v2 - v1) - 2 * pad
        du = max(0.08, min(max_u, (fw / 14.0) * max_u))
        dv = max(0.08, min(max_v, (fh / 14.0) * max_v))
        return [round(u1 + pad, 4), round(v1 + pad, 4), round(u1 + pad + du, 4), round(v1 + pad + dv, 4)]


def box(atlas, f, t, mat, top=None, bottom=None, sides=None, front=None, rot=None):
    dx = max(0.2, t[0] - f[0])
    dy = max(0.2, t[1] - f[1])
    dz = max(0.2, t[2] - f[2])
    dims = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}
    faces = {}
    for fn, (fw, fh) in dims.items():
        m = mat
        if fn == "up" and top:
            m = top
        elif fn == "down" and bottom:
            m = bottom
        elif fn == "north" and front:
            m = front
        elif fn in ("north", "south", "east", "west") and sides:
            m = sides
        faces[fn] = {"texture": "#0", "uv": atlas.face_uv(m, fw, fh)}
    el = {"from": [round(v, 3) for v in f], "to": [round(v, 3) for v in t], "faces": faces}
    if rot:
        el["rotation"] = rot
    return el


# ----- Shared procedural material generators -----
def fn_stone(x, y, w, h, rng):
    if y % 8 == 0 or ((y // 8) % 2 == 0 and x % 12 == 0) or ((y // 8) % 2 == 1 and (x + 6) % 12 == 0):
        return shade((84, 82, 80), rng.randint(-5, 5))
    hi = 7 if y % 8 == 1 else (-6 if y % 8 == 7 else 0)
    return shade((128, 126, 122), hi + rng.randint(-7, 7))


def fn_deepslate(x, y, w, h, rng):
    if y % 6 == 0 or ((y // 6) % 2 == 0 and x % 10 == 0) or ((y // 6) % 2 == 1 and (x + 5) % 10 == 0):
        return shade((46, 48, 54), rng.randint(-4, 4))
    return shade((74, 77, 86), rng.randint(-6, 7))


def fn_obsidian(x, y, w, h, rng):
    if (x * 7 + y * 13) % 29 == 0:
        return shade((74, 48, 118), rng.randint(-8, 12))
    if (x + y) % 9 == 0:
        return shade((42, 30, 62), rng.randint(-5, 6))
    return shade((28, 22, 38), rng.randint(-5, 6))


def fn_marble(x, y, w, h, rng):
    vein = math.sin(x * 0.22 + y * 0.30 + math.sin(y * 0.18) * 1.2)
    if abs(vein) < 0.11:
        return shade((196, 198, 206), rng.randint(-3, 3))
    return shade((234, 232, 228), rng.randint(-3, 3))


def fn_iron(x, y, w, h, rng):
    return shade((54, 58, 66), int(5 * math.sin((x + y * 0.5) * 0.3)) + rng.randint(-5, 5))


def fn_steel(x, y, w, h, rng):
    return shade((142, 148, 158), int(10 * math.sin((x + y) * 0.25)) + rng.randint(-6, 6))


def fn_brass(x, y, w, h, rng):
    return shade((208, 164, 66), int(12 * math.sin((x + y) * 0.25)) + rng.randint(-6, 6))


def fn_copper(x, y, w, h, rng):
    return shade((196, 114, 72), int(10 * math.sin((x + y) * 0.28)) + rng.randint(-7, 7))


def fn_oak(x, y, w, h, rng):
    if y % 8 == 0:
        return shade((126, 90, 50), rng.randint(-5, 5))
    return shade((176, 134, 82), int(6 * math.sin(x * 0.4 + (y // 8) * 2.0)) + rng.randint(-6, 6))


def fn_spruce(x, y, w, h, rng):
    if y % 8 == 0:
        return shade((78, 52, 28), rng.randint(-4, 4))
    return shade((114, 78, 46), int(5 * math.sin(x * 0.45 + y * 0.2)) + rng.randint(-5, 5))


def fn_dark_oak(x, y, w, h, rng):
    if y % 8 == 0:
        return shade((46, 30, 18), rng.randint(-4, 4))
    return shade((74, 48, 28), int(5 * math.sin(x * 0.4 + y * 0.2)) + rng.randint(-5, 5))


def fn_pale_oak(x, y, w, h, rng):
    if y % 8 == 0:
        return shade((168, 160, 148), rng.randint(-4, 4))
    return shade((212, 204, 192), int(5 * math.sin(x * 0.35 + y * 0.2)) + rng.randint(-5, 5))


def fn_mangrove(x, y, w, h, rng):
    if y % 6 == 0:
        return shade((96, 38, 34), rng.randint(-5, 5))
    return shade((138, 58, 48), int(6 * math.sin(x * 0.4)) + rng.randint(-6, 6))


def fn_molten(x, y, w, h, rng):
    r = math.hypot(x - w * 0.5, y - h * 0.5) / (w * 0.5)
    if r < 0.45:
        return shade((255, 236, 110), rng.randint(-10, 10))
    if r < 0.78:
        return shade((252, 142, 32), rng.randint(-12, 12))
    return shade((212, 68, 20), rng.randint(-10, 10))


def fn_arcane_cyan(x, y, w, h, rng):
    r = math.hypot(x - w * 0.5, y - h * 0.5) / (w * 0.5)
    if r < 0.38:
        return shade((204, 250, 255), rng.randint(-8, 8))
    if r < 0.72:
        return shade((68, 196, 242), rng.randint(-10, 10))
    return shade((36, 106, 198), rng.randint(-10, 10))


def fn_redstone(x, y, w, h, rng):
    return shade((206, 36, 32), int(16 * math.sin((x + y) * 0.35)) + rng.randint(-8, 8))


def fn_emerald(x, y, w, h, rng):
    return shade((46, 196, 98), int(16 * math.sin((x - y) * 0.3)) + rng.randint(-8, 8))


def fn_leather(x, y, w, h, rng):
    if x in (1, 2, w - 2, w - 3) or y in (1, 2, h - 2, h - 3):
        if (x + y) % 4 < 2:
            return shade((212, 186, 140), rng.randint(-5, 5))  # stitching
    return shade((154, 92, 50), int(7 * math.sin(x * 0.2 + y * 0.25)) + rng.randint(-8, 8))


def fn_cloth_cream(x, y, w, h, rng):
    weave = 6 if (x + y) % 2 == 0 else -6
    return shade((226, 218, 198), weave + rng.randint(-4, 4))


def fn_cloth_crimson(x, y, w, h, rng):
    weave = 6 if (x + y) % 2 == 0 else -6
    if y in (26, 27, 28):
        return shade((216, 174, 68), rng.randint(-5, 5))  # gold hem
    return shade((172, 42, 46), weave + rng.randint(-5, 5))


def fn_cloth_purple(x, y, w, h, rng):
    weave = 6 if (x + y) % 2 == 0 else -6
    if y in (26, 27, 28):
        return shade((220, 178, 72), rng.randint(-5, 5))  # gold hem
    return shade((106, 52, 152), weave + rng.randint(-6, 6))


def fn_dye_purple(x, y, w, h, rng):
    r = math.hypot(x - 15.5, y - 15.5)
    swirl = int(16 * math.sin(r * 0.6))
    if (x, y) in ((11, 10), (12, 10), (20, 18), (21, 18), (15, 22)):
        return (214, 168, 252, 255)  # glossy ripples
    return shade((112, 48, 168), swirl + rng.randint(-8, 8))


def fn_blueprint(x, y, w, h, rng):
    if x in (1, w - 2) or y in (1, h - 2):
        return (226, 236, 250, 255)
    if x in (8, 16, 24) or y in (8, 16, 24):
        return (84, 134, 206, 255)  # grid
    # White schematic lines
    if (6 <= x <= 25 and y in (6, 20)) or (x in (6, 15, 25) and 6 <= y <= 20):
        return (242, 246, 254, 255)
    return shade((42, 86, 156), rng.randint(-5, 5))


def fn_rune_obs(x, y, w, h, rng):
    # Obsidian carved with bright glowing cyan rune border & diamond sigil
    if x in (4, 5, w - 5, w - 6) and 4 <= y <= h - 5:
        return shade((78, 212, 250), rng.randint(-8, 8))
    if y in (4, 5, h - 5, h - 6) and 4 <= x <= w - 5:
        return shade((78, 212, 250), rng.randint(-8, 8))
    dx, dy = abs(x - 15.5), abs(y - 15.5)
    # Diamond ring + central rune spine
    if abs((dx + dy) - 6.0) < 0.9 or (dx < 0.8 and dy < 7.5):
        return shade((148, 238, 255), rng.randint(-8, 8))
    return fn_obsidian(x, y, w, h, rng)


def fn_shavings(x, y, w, h, rng):
    if (x * 5 + y * 7) % 11 < 4:
        return shade((216, 178, 118), rng.randint(-8, 8))
    return fn_oak(x, y, w, h, rng)


def save_model(name, credit, atlas, els):
    model = {
        "credit": credit,
        "ambientocclusion": False,
        "gui_light": "front",
        "textures": {
            "0": f"grindcore:item/workstations/{name}",
            "particle": f"grindcore:item/workstations/{name}",
        },
        "elements": els,
        "display": DISPLAY_WORKSTATION,
    }
    xs = [v for e in els for v in (e["from"][0], e["to"][0])]
    ys = [v for e in els for v in (e["from"][1], e["to"][1])]
    zs = [v for e in els for v in (e["from"][2], e["to"][2])]
    for i, e in enumerate(els):
        for a in range(3):
            assert -16 <= e["from"][a] <= 32 and -16 <= e["to"][a] <= 32, (name, i, e)
            assert e["from"][a] <= e["to"][a], (name, i, e)
        for fn, fd in e["faces"].items():
            assert fd.get("rotation", 0) == 0
            u1, v1, u2, v2 = fd["uv"]
            assert 0 <= u1 <= 16 and 0 <= u2 <= 16 and 0 <= v1 <= 16 and 0 <= v2 <= 16
    atlas.img.save(OUT / f"{name}.png")
    (OUT / f"{name}.json").write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")
    print(f"{name}: OK ({len(els)} els, x=[{min(xs):.1f},{max(xs):.1f}] y=[{min(ys):.1f},{max(ys):.1f}] z=[{min(zs):.1f},{max(zs):.1f}])")


# ==============================================================================
# PHASE 2 — SMELTERY: Tinker's Foundry (L5) & Arcane Crucible (L10)
# ==============================================================================
def build_tinkers_foundry():
    a = Atlas(301)
    for k, fn, st in [
        ("deepslate", fn_deepslate, False), ("stone", fn_stone, False), ("iron", fn_iron, False),
        ("steel", fn_steel, False), ("brass", fn_brass, False), ("copper", fn_copper, False),
        ("oak", fn_oak, False), ("spruce", fn_spruce, False), ("molten", fn_molten, True),
    ]:
        a.add(k, fn, stretch=st)
    els = []
    # Heavy deepslate & iron foundry workbench base (y=0..8.6)
    els.append(box(a, [0.8, 0.0, 1.5], [15.2, 1.4, 14.5], "deepslate", top="stone"))
    # Four sturdy corner legs + lower iron shelf
    for lx in (1.2, 12.6):
        for lz in (2.0, 11.8):
            els.append(box(a, [lx, 1.4, lz], [lx + 2.2, 7.8, lz + 2.2], "deepslate"))
    els.append(box(a, [2.0, 2.6, 2.8], [14.0, 3.6, 13.2], "iron"))
    # Stacked copper ingots & gears on lower shelf
    els.append(box(a, [3.0, 3.6, 4.0], [5.8, 4.7, 6.0], "copper"))
    els.append(box(a, [6.2, 3.6, 4.2], [9.0, 4.7, 6.2], "copper"))
    els.append(box(a, [4.2, 4.7, 4.2], [7.0, 5.8, 6.2], "brass"))
    # Heavy cast-iron workbench top (y=7.8..9.2)
    els.append(box(a, [0.8, 7.8, 1.6], [15.2, 9.2, 14.4], "iron", top="deepslate"))
    els.append(box(a, [0.7, 8.2, 1.4], [15.3, 9.0, 1.8], "brass"))  # brass front trim

    # Left half: Tilted Pouring Crucible suspended on iron A-frame over molten ingot mold!
    els.append(box(a, [1.4, 9.2, 6.8], [2.4, 16.4, 8.2], "iron"))
    els.append(box(a, [7.6, 9.2, 6.8], [8.6, 16.4, 8.2], "iron"))
    els.append(box(a, [1.2, 15.8, 6.9], [8.8, 16.8, 8.1], "brass"))  # top beam
    # Hand crank wheel on left post
    els.append(box(a, [0.5, 12.2, 6.2], [1.4, 15.0, 8.8], "brass"))
    els.append(box(a, [0.3, 13.1, 7.0], [1.5, 14.1, 8.0], "iron"))
    # Glowing crucible pot tilted slightly to pour!
    rot_c = {"origin": [5.0, 13.2, 7.5], "axis": "z", "angle": -22.5}
    els.append(box(a, [2.9, 10.8, 5.2], [7.1, 14.8, 9.8], "iron", top="molten", rot=rot_c))
    els.append(box(a, [2.7, 12.6, 5.0], [7.3, 13.6, 10.0], "brass", rot=rot_c))
    # Bright glowing pour stream falling into mold!
    els.append(box(a, [6.6, 9.4, 6.9], [7.5, 13.0, 7.9], "molten"))
    # Stone ingot mold on tabletop filled with glowing molten gold/copper!
    els.append(box(a, [5.4, 9.2, 4.4], [9.8, 10.3, 10.6], "stone"))
    els.append(box(a, [6.0, 9.8, 5.0], [9.2, 10.5, 9.8], "molten"))

    # Right half: Brass Gear Tinker Station + Hammer & Precision Parts!
    els.append(box(a, [10.4, 9.2, 3.0], [14.6, 9.8, 13.0], "oak"))
    # Big brass clockwork gear lying flat + upright cog
    els.append(box(a, [11.0, 9.8, 3.8], [14.0, 10.5, 6.8], "brass"))
    els.append(box(a, [11.8, 10.5, 4.6], [13.2, 11.1, 6.0], "steel"))
    # Copper coil / fittings tray
    els.append(box(a, [10.8, 9.8, 8.0], [14.2, 11.4, 12.2], "spruce", top="copper"))
    # Smithing hammer resting at angle
    els.append(box(a, [10.2, 9.8, 6.8], [13.4, 10.5, 7.5], "spruce"))
    els.append(box(a, [13.0, 9.8, 6.2], [14.3, 11.1, 8.1], "steel"))
    save_model("tinkers_foundry", "Nexum Phase 2 — Tinker's Foundry (Smeltery L5)", a, els)


def build_arcane_crucible():
    a = Atlas(302)
    for k, fn, st in [
        ("deepslate", fn_deepslate, False), ("obsidian", fn_obsidian, False), ("iron", fn_iron, False),
        ("brass", fn_brass, False), ("copper", fn_copper, False),
        ("cyan", fn_arcane_cyan, True), ("redstone", fn_redstone, True), ("emerald", fn_emerald, True),
    ]:
        a.add(k, fn, stretch=st)
    els = []
    # Stepped octagonal-feel dark deepslate & brass base (y=0..4)
    els.append(box(a, [0.8, 0.0, 0.8], [15.2, 1.5, 15.2], "deepslate"))
    els.append(box(a, [1.8, 1.5, 1.8], [14.2, 3.2, 14.2], "obsidian"))
    els.append(box(a, [1.6, 2.8, 1.6], [14.4, 3.5, 14.4], "brass"))

    # Lower glowing Redstone-powered Furnace Pedestal (y=3.5..9.5)
    els.append(box(a, [3.0, 3.5, 3.0], [13.0, 9.5, 13.0], "deepslate"))
    # Glowing redstone furnace grates on all 4 sides
    els.append(box(a, [5.0, 4.6, 2.7], [11.0, 8.0, 3.4], "redstone"))
    els.append(box(a, [5.0, 4.6, 12.6], [11.0, 8.0, 13.3], "redstone"))
    els.append(box(a, [2.7, 4.6, 5.0], [3.4, 8.0, 11.0], "redstone"))
    els.append(box(a, [12.6, 4.6, 5.0], [13.3, 8.0, 11.0], "redstone"))
    # 4 Brass & Copper Coil Pillars around the core (y=3.5..17.5)
    for px, pz in [(2.2, 2.2), (11.8, 2.2), (2.2, 11.8), (11.8, 11.8)]:
        els.append(box(a, [px, 3.5, pz], [px + 2.0, 16.5, pz + 2.0], "iron"))
        els.append(box(a, [px - 0.2, 9.5, pz - 0.2], [px + 2.2, 10.6, pz + 2.2], "brass"))
        els.append(box(a, [px - 0.2, 13.5, pz - 0.2], [px + 2.2, 14.6, pz + 2.2], "copper"))
        els.append(box(a, [px + 0.3, 16.5, pz + 0.3], [px + 1.7, 18.2, pz + 1.7], "cyan"))  # glowing coil tips!

    # Upper Crucible Bowl + Levitating Arcane Gemmed Core (y=9.5..19.5)
    els.append(box(a, [3.4, 9.5, 3.4], [12.6, 11.2, 12.6], "brass"))
    els.append(box(a, [4.6, 11.2, 4.6], [11.4, 12.0, 11.4], "cyan"))  # glowing energy pool
    # Floating tilted Diamond/Arcane Core + Brass Gyro Rings!
    rot_core = {"origin": [8.0, 15.0, 8.0], "axis": "y", "angle": 45}
    els.append(box(a, [6.2, 13.2, 6.2], [9.8, 16.8, 9.8], "cyan", rot=rot_core))
    els.append(box(a, [7.0, 12.4, 7.0], [9.0, 17.6, 9.0], "emerald", rot=rot_core))
    # Horizontal brass containment ring around core
    els.append(box(a, [4.4, 14.5, 4.4], [11.6, 15.5, 5.4], "brass"))
    els.append(box(a, [4.4, 14.5, 10.6], [11.6, 15.5, 11.6], "brass"))
    els.append(box(a, [4.4, 14.5, 5.4], [5.4, 15.5, 10.6], "brass"))
    els.append(box(a, [10.6, 14.5, 5.4], [11.6, 15.5, 10.6], "brass"))
    # Crown arch tying the pillars together at y=18.2..20.5
    els.append(box(a, [3.0, 18.4, 7.1], [13.0, 19.6, 8.9], "brass"))
    els.append(box(a, [7.1, 18.4, 3.0], [8.9, 19.6, 13.0], "brass"))
    els.append(box(a, [6.8, 19.6, 6.8], [9.2, 21.2, 9.2], "emerald"))
    save_model("arcane_crucible", "Nexum Phase 2 — Arcane Crucible (Smeltery L10)", a, els)


# ==============================================================================
# PHASE 2 — CARPENTRY: Woodturner's Lathe (L5) & Master Joiner's Table (L10)
# ==============================================================================
def build_woodturners_lathe():
    a = Atlas(303)
    for k, fn, st in [
        ("oak", fn_oak, False), ("spruce", fn_spruce, False), ("mangrove", fn_mangrove, False),
        ("iron", fn_iron, False), ("steel", fn_steel, False), ("brass", fn_brass, False),
        ("shavings", fn_shavings, False),
    ]:
        a.add(k, fn, stretch=st)
    els = []
    # Sturdy spruce trestle frame & legs (x=0.8..15.2, z=2.5..13.5, y=0..8.4)
    for lx in (1.2, 13.0):
        for lz in (3.0, 11.2):
            els.append(box(a, [lx, 0.0, lz], [lx + 1.8, 8.2, lz + 1.8], "spruce"))
        els.append(box(a, [lx + 0.2, 2.2, 4.8], [lx + 1.6, 3.4, 11.2], "spruce"))  # side stretchers
    # Lower timber storage shelf with spare mangrove & oak dowels
    els.append(box(a, [2.4, 2.4, 4.2], [13.6, 3.2, 11.8], "oak"))
    els.append(box(a, [3.4, 3.2, 5.2], [12.4, 4.4, 6.5], "mangrove"))
    els.append(box(a, [3.4, 3.2, 7.2], [12.4, 4.4, 8.5], "oak"))
    els.append(box(a, [3.4, 3.2, 9.2], [12.4, 4.4, 10.5], "spruce"))

    # Thick Oak Lathe Bed with wood shavings scattered on top!
    els.append(box(a, [0.8, 8.2, 2.6], [15.2, 9.5, 13.4], "oak", top="shavings"))
    # Iron slide rails running along the bed
    els.append(box(a, [1.2, 9.5, 6.4], [14.8, 10.1, 7.2], "iron"))
    els.append(box(a, [1.2, 9.5, 8.8], [14.8, 10.1, 9.6], "iron"))

    # Headstock (left) & Tailstock (right) holding a turning Mangrove Grip/Float!
    els.append(box(a, [1.4, 10.1, 5.6], [3.6, 14.4, 10.4], "spruce"))
    els.append(box(a, [1.2, 11.6, 5.4], [3.8, 12.8, 10.6], "iron"))
    els.append(box(a, [12.4, 10.1, 6.0], [14.4, 14.0, 10.0], "spruce"))
    els.append(box(a, [12.2, 11.6, 5.8], [14.6, 12.8, 10.2], "iron"))
    # Spinning iron spindle + turned Mangrove-red wooden piece (stepped lathe profile!)
    els.append(box(a, [3.6, 12.0, 7.6], [12.4, 12.8, 8.4], "steel"))
    els.append(box(a, [4.6, 11.4, 7.0], [11.4, 13.4, 9.0], "mangrove"))
    els.append(box(a, [5.8, 11.0, 6.6], [10.2, 13.8, 9.4], "mangrove"))  # bulged center
    els.append(box(a, [7.2, 10.9, 6.5], [8.8, 13.9, 9.5], "brass"))       # brass ferrule band
    # Brass flywheel / hand crank on the right side!
    els.append(box(a, [14.4, 10.8, 6.4], [15.3, 14.0, 9.6], "brass"))
    els.append(box(a, [15.3, 12.0, 7.6], [16.0, 12.8, 8.4], "oak"))

    # Front tool rest bar + Back Chisel Rack with 3 steel gouges!
    els.append(box(a, [4.8, 10.1, 4.4], [11.2, 11.4, 5.2], "iron"))
    els.append(box(a, [2.0, 9.5, 11.8], [14.0, 14.8, 13.0], "spruce"))
    for cx in (4.2, 7.4, 10.6):
        els.append(box(a, [cx, 12.8, 11.3], [cx + 1.0, 15.6, 12.1], "oak"))    # handle
        els.append(box(a, [cx + 0.2, 10.6, 11.4], [cx + 0.8, 12.8, 12.0], "steel"))  # blade
    save_model("woodturners_lathe", "Nexum Phase 2 — Woodturner's Lathe (Carpentry L5)", a, els)


def build_master_joiners_table():
    a = Atlas(304)
    for k, fn, st in [
        ("dark_oak", fn_dark_oak, False), ("pale_oak", fn_pale_oak, False), ("oak", fn_oak, False),
        ("brass", fn_brass, False), ("steel", fn_steel, False), ("blueprint", fn_blueprint, True),
    ]:
        a.add(k, fn, stretch=st)
    els = []
    # Grand inlaid Dark-Oak Artisan Cabinet Base with Brass-handled Drawers (y=0..9.6)
    els.append(box(a, [0.8, 0.0, 1.6], [15.2, 1.2, 14.4], "dark_oak"))
    els.append(box(a, [1.2, 1.2, 2.2], [14.8, 9.2, 13.8], "dark_oak"))
    # Pale-Oak decorative inlaid side panels & front drawer faces!
    for dy in (2.0, 4.4, 6.8):
        els.append(box(a, [2.0, dy, 1.9], [7.6, dy + 1.8, 2.3], "pale_oak"))
        els.append(box(a, [4.2, dy + 0.6, 1.6], [5.4, dy + 1.1, 2.0], "brass"))
        els.append(box(a, [8.4, dy, 1.9], [14.0, dy + 1.8, 2.3], "pale_oak"))
        els.append(box(a, [10.6, dy + 0.6, 1.6], [11.8, dy + 1.1, 2.0], "brass"))
    # Brass corner brackets
    for bx in (1.0, 14.2):
        for bz in (2.0, 13.2):
            els.append(box(a, [bx, 1.2, bz], [bx + 0.8, 9.2, bz + 0.8], "brass"))

    # Thick Polished Dark-Oak Tabletop with Pale-Oak Inlay Border (y=9.2..10.4)
    els.append(box(a, [0.6, 9.2, 1.4], [15.4, 10.4, 14.6], "dark_oak", top="oak"))
    els.append(box(a, [0.5, 9.5, 1.2], [15.5, 10.1, 1.6], "brass"))

    # Unrolled Blue-and-Gold Architectural Blueprint on left-front of tabletop!
    els.append(box(a, [1.6, 10.4, 2.8], [8.8, 10.65, 9.6], "blueprint"))
    els.append(box(a, [1.4, 10.4, 2.4], [9.0, 11.1, 3.0], "pale_oak"))  # scroll roll top
    els.append(box(a, [1.4, 10.4, 9.4], [9.0, 11.1, 10.0], "pale_oak"))  # scroll roll bottom
    # Brass drafting calipers resting beside blueprint
    els.append(box(a, [6.8, 10.65, 5.0], [8.2, 11.0, 8.2], "brass",
                   rot={"origin": [7.5, 10.8, 6.6], "axis": "y", "angle": 22.5}))

    # Carved Dark-Oak & Brass Sovereign Box / Furniture piece in progress on right!
    els.append(box(a, [10.0, 10.4, 3.4], [14.4, 13.4, 7.8], "dark_oak", top="pale_oak"))
    els.append(box(a, [9.9, 11.6, 3.3], [14.5, 12.2, 7.9], "brass"))
    els.append(box(a, [11.6, 11.4, 3.1], [12.8, 12.4, 3.5], "brass"))  # clasp
    # Hand plane & brass mallet
    els.append(box(a, [10.4, 10.4, 8.8], [13.8, 11.5, 10.2], "pale_oak"))
    els.append(box(a, [11.6, 11.5, 9.2], [12.4, 12.6, 9.8], "steel"))

    # Tall Back Joinery Hutch / Tool Cabinet with Brass Finials (y=10.4..18.5)
    els.append(box(a, [1.0, 10.4, 11.4], [15.0, 17.6, 14.4], "dark_oak"))
    els.append(box(a, [1.6, 11.2, 11.1], [14.4, 16.8, 11.6], "pale_oak"))
    els.append(box(a, [0.8, 17.6, 11.0], [15.2, 18.5, 14.6], "dark_oak"))
    els.append(box(a, [6.2, 17.8, 10.7], [9.8, 19.2, 11.4], "brass"))  # master joiner crest!
    # Hanging hand saw & pale-oak inlay strips on hutch board
    els.append(box(a, [2.6, 12.2, 10.7], [6.4, 13.8, 11.1], "steel"))
    els.append(box(a, [6.4, 12.0, 10.6], [7.8, 14.0, 11.2], "oak"))
    els.append(box(a, [9.4, 12.0, 10.7], [13.2, 15.8, 11.2], "brass"))  # brass T-square
    save_model("master_joiners_table", "Nexum Phase 2 — Master Joiner's Table (Carpentry L10)", a, els)


# ==============================================================================
# PHASE 3 — MASONRY: Sculptor's Pedestal (L5) & Runesmith's Altar (L10)
# ==============================================================================
def build_sculptors_pedestal():
    a = Atlas(305)
    for k, fn, st in [
        ("deepslate", fn_deepslate, False), ("stone", fn_stone, False), ("marble", fn_marble, False),
        ("brass", fn_brass, False), ("oak", fn_oak, False), ("spruce", fn_spruce, False), ("steel", fn_steel, False),
    ]:
        a.add(k, fn, stretch=st)
    els = []
    # Stepped Deepslate & Cut-Stone Sculptor's Turntable Plinth (y=0..9.6)
    els.append(box(a, [1.4, 0.0, 1.4], [13.2, 1.6, 13.2], "deepslate", top="stone"))
    els.append(box(a, [2.6, 1.6, 2.6], [12.0, 7.6, 12.0], "stone"))
    # Corner stone pilasters
    for px in (2.3, 10.9):
        for pz in (2.3, 10.9):
            els.append(box(a, [px, 1.6, pz], [px + 1.4, 7.6, pz + 1.4], "deepslate"))
    # Revolving turntable wheel with brass turn handles (y=7.6..9.4)
    els.append(box(a, [1.8, 7.6, 1.8], [12.8, 8.6, 12.8], "deepslate"))
    els.append(box(a, [1.4, 8.6, 1.4], [13.2, 9.5, 13.2], "stone", top="marble"))
    els.append(box(a, [0.4, 8.7, 6.9], [14.2, 9.3, 7.7], "brass"))  # turntable bar

    # Sculpted White Polished Marble Royal Knight Bust standing on top! (y=9.5..21.4)
    els.append(box(a, [4.0, 9.5, 4.0], [10.6, 10.8, 10.6], "deepslate"))     # dark stone statue plinth
    els.append(box(a, [3.0, 10.8, 4.6], [11.6, 14.4, 10.0], "marble"))       # broad sculpted shoulders
    # Sculpted stone-trim shoulder pauldrons & chest sash for silhouette clarity
    els.append(box(a, [2.7, 13.0, 4.4], [4.5, 14.8, 10.2], "stone"))
    els.append(box(a, [10.1, 13.0, 4.4], [11.9, 14.8, 10.2], "stone"))
    els.append(box(a, [6.4, 11.4, 4.3], [8.2, 14.2, 4.8], "brass"))          # royal chest clasp
    els.append(box(a, [5.0, 14.4, 5.4], [9.6, 15.6, 9.2], "stone"))          # shadowed neck collar
    els.append(box(a, [4.6, 15.6, 4.8], [10.0, 19.6, 9.8], "marble"))        # sculpted knight helm
    # Recessed dark knight visor T-slit facing front (-z)!
    els.append(box(a, [5.3, 17.5, 4.55], [9.3, 18.2, 5.0], "deepslate"))     # horizontal eye slit
    els.append(box(a, [6.9, 16.0, 4.55], [7.7, 18.2, 5.0], "deepslate"))     # vertical breath slit
    # Golden brass crown inlaid atop the marble knight helm!
    els.append(box(a, [4.4, 19.4, 4.6], [10.2, 20.4, 10.0], "brass"))
    els.append(box(a, [4.8, 20.4, 5.0], [5.8, 21.3, 6.0], "brass"))
    els.append(box(a, [6.8, 20.4, 5.0], [7.8, 21.7, 6.0], "brass"))
    els.append(box(a, [8.8, 20.4, 5.0], [9.8, 21.3, 6.0], "brass"))
    # Loose marble chiseled chips on the ledge
    els.append(box(a, [2.0, 9.5, 2.2], [3.0, 10.2, 3.2], "marble"))
    els.append(box(a, [11.4, 9.5, 11.2], [12.4, 10.1, 12.2], "marble"))

    # Attached Oak Mallet & Chisel Tool Stand on the right side (x=12.6..15.6)
    els.append(box(a, [12.8, 0.0, 4.0], [13.7, 7.6, 4.9], "spruce"))
    els.append(box(a, [14.5, 0.0, 4.0], [15.4, 7.6, 4.9], "spruce"))
    els.append(box(a, [12.8, 0.0, 10.2], [13.7, 7.6, 11.1], "spruce"))
    els.append(box(a, [14.5, 0.0, 10.2], [15.4, 7.6, 11.1], "spruce"))
    els.append(box(a, [12.5, 7.6, 3.6], [15.7, 8.6, 11.5], "oak"))
    # Wooden Sculptor's Mallet + Steel Chisels!
    els.append(box(a, [13.4, 8.6, 4.8], [14.8, 10.2, 6.6], "oak"))      # mallet head
    els.append(box(a, [13.8, 8.8, 6.6], [14.4, 9.4, 9.0], "spruce"))    # mallet handle
    els.append(box(a, [13.2, 8.6, 9.4], [15.0, 9.2, 10.0], "steel"))    # chisel 1
    els.append(box(a, [13.2, 8.6, 10.3], [15.0, 9.2, 10.9], "steel"))   # chisel 2
    save_model("sculptors_pedestal", "Nexum Phase 3 — Sculptor's Pedestal (Masonry L5)", a, els)


def build_runesmiths_altar():
    a = Atlas(306)
    for k, fn, st in [
        ("obsidian", fn_obsidian, False), ("deepslate", fn_deepslate, False), ("rune_obs", fn_rune_obs, True),
        ("brass", fn_brass, False), ("cyan", fn_arcane_cyan, True), ("emerald", fn_emerald, True),
    ]:
        a.add(k, fn, stretch=st)
    els = []
    # Grand Two-Tier Carved Obsidian & Glowing Lapis Altar Base (y=0..9.8)
    els.append(box(a, [0.5, 0.0, 0.5], [15.5, 1.5, 15.5], "deepslate", top="obsidian"))
    els.append(box(a, [1.6, 1.5, 1.6], [14.4, 3.0, 14.4], "obsidian"))
    # Glowing rune pedestal core
    els.append(box(a, [2.6, 3.0, 2.6], [13.4, 9.4, 13.4], "rune_obs"))
    # Heavy carved altar slab with glowing lapis rune channel inlaid in top!
    els.append(box(a, [1.2, 9.4, 1.2], [14.8, 11.0, 14.8], "obsidian"))
    els.append(box(a, [2.4, 10.8, 2.4], [13.6, 11.2, 13.6], "cyan"))
    els.append(box(a, [3.4, 10.9, 3.4], [12.6, 11.35, 12.6], "obsidian"))
    # Brass corner clasps
    for bx in (1.0, 13.8):
        for bz in (1.0, 13.8):
            els.append(box(a, [bx, 9.2, bz], [bx + 1.2, 11.2, bz + 1.2], "brass"))

    # 4 Tall Obsidian Rune Obelisks rising at the 4 corners (y=11.0..18.5)
    for px, pz in [(1.6, 1.6), (12.4, 1.6), (1.6, 12.4), (12.4, 12.4)]:
        els.append(box(a, [px, 11.0, pz], [px + 2.0, 16.2, pz + 2.0], "rune_obs"))
        els.append(box(a, [px - 0.1, 13.4, pz - 0.1], [px + 2.1, 14.2, pz + 2.1], "brass"))
        els.append(box(a, [px + 0.4, 16.2, pz + 0.4], [px + 1.6, 18.0, pz + 1.6], "cyan"))

    # Center Floating Runed Keystone Block (tilted 45 deg, banded in brass & cyan!)
    rot_k = {"origin": [8.0, 15.6, 8.0], "axis": "y", "angle": 45}
    els.append(box(a, [5.4, 13.0, 5.4], [10.6, 18.2, 10.6], "rune_obs", rot=rot_k))
    els.append(box(a, [5.2, 15.1, 5.2], [10.8, 16.1, 10.8], "brass", rot=rot_k))
    els.append(box(a, [6.6, 18.2, 6.6], [9.4, 20.2, 9.4], "cyan", rot=rot_k))
    els.append(box(a, [7.2, 20.2, 7.2], [8.8, 21.2, 8.8], "emerald", rot=rot_k))
    # Emerald-tipped rune carving stylus on front altar rim
    els.append(box(a, [5.8, 11.0, 1.5], [10.2, 11.6, 2.2], "brass"))
    els.append(box(a, [5.2, 11.0, 1.5], [5.8, 11.6, 2.2], "emerald"))
    save_model("runesmiths_altar", "Nexum Phase 3 — Runesmith's Altar (Masonry L10)", a, els)


# ==============================================================================
# PHASE 3 — LOOM HOUSE: Tannery & Tailor's Table (L5) & Silk Dyeing Vat (L10)
# ==============================================================================
def build_tannery_tailors_table():
    a = Atlas(307)
    for k, fn, st in [
        ("oak", fn_oak, False), ("spruce", fn_spruce, False), ("leather", fn_leather, True),
        ("cloth_cream", fn_cloth_cream, False), ("cloth_crimson", fn_cloth_crimson, False),
        ("steel", fn_steel, False), ("brass", fn_brass, False),
    ]:
        a.add(k, fn, stretch=st)
    els = []
    # Front Tailor's Cutting Table (x=0.8..15.2, z=1.5..9.2, y=0..8.8)
    for lx in (1.2, 13.4):
        for lz in (2.0, 7.6):
            els.append(box(a, [lx, 0.0, lz], [lx + 1.4, 8.0, lz + 1.4], "spruce"))
    els.append(box(a, [1.8, 2.4, 2.6], [14.2, 3.1, 8.4], "oak"))
    # Rolled white linen bandages & leather rolls on bottom shelf
    els.append(box(a, [2.6, 3.1, 3.4], [6.6, 4.7, 5.0], "cloth_cream"))
    els.append(box(a, [2.6, 3.1, 5.6], [6.6, 4.7, 7.2], "cloth_cream"))
    els.append(box(a, [8.4, 3.1, 3.6], [13.2, 5.1, 7.4], "leather"))
    # Polished oak cutting tabletop
    els.append(box(a, [0.8, 8.0, 1.5], [15.2, 9.0, 9.2], "oak"))

    # Tabletop Props: Folded crimson & cream cloth bolts, Iron Tailor's Shears, Pincushion, Leather Belt!
    els.append(box(a, [1.6, 9.0, 2.4], [6.8, 10.3, 6.4], "cloth_crimson"))
    els.append(box(a, [2.2, 10.3, 2.9], [6.2, 11.4, 5.9], "cloth_cream"))
    # Tailor's Shears (crossed steel blades + brass handles)
    els.append(box(a, [8.2, 9.0, 3.0], [11.6, 9.4, 3.7], "steel",
                   rot={"origin": [9.9, 9.2, 3.4], "axis": "y", "angle": 22.5}))
    els.append(box(a, [8.2, 9.0, 3.8], [11.6, 9.4, 4.5], "steel",
                   rot={"origin": [9.9, 9.2, 4.1], "axis": "y", "angle": -22.5}))
    els.append(box(a, [7.6, 9.0, 3.2], [8.6, 9.5, 4.4], "brass"))
    # Red Pincushion + Silver Pins + Rolled Bandage
    els.append(box(a, [12.4, 9.0, 2.6], [14.2, 10.2, 4.4], "cloth_crimson"))
    els.append(box(a, [12.9, 10.2, 3.1], [13.2, 11.1, 3.4], "steel"))
    els.append(box(a, [13.6, 10.2, 3.6], [13.9, 11.0, 3.9], "brass"))
    els.append(box(a, [9.0, 9.0, 6.2], [14.0, 10.4, 8.2], "cloth_cream"))

    # Upright Rustic Wooden Leather-Tanning Frame standing behind the table (z=10.0..14.4, y=0..18.5)!
    els.append(box(a, [1.4, 0.0, 11.4], [2.8, 18.0, 12.8], "spruce"))
    els.append(box(a, [13.2, 0.0, 11.4], [14.6, 18.0, 12.8], "spruce"))
    els.append(box(a, [0.8, 17.0, 11.3], [15.2, 18.4, 12.9], "spruce"))
    els.append(box(a, [1.2, 9.4, 11.5], [14.8, 10.4, 12.7], "spruce"))
    # Diagonal foot braces
    els.append(box(a, [1.5, 0.0, 10.2], [2.7, 1.4, 14.0], "spruce"))
    els.append(box(a, [13.3, 0.0, 10.2], [14.5, 1.4, 14.0], "spruce"))
    # Stretched Tanned Cured Leather Hide lashed to the frame with cream rope ties!
    els.append(box(a, [3.4, 10.8, 11.7], [12.6, 16.6, 12.5], "leather"))
    # Corner rope lashings
    for rx in (2.5, 12.6):
        for ry in (11.2, 15.6):
            els.append(box(a, [rx, ry, 11.8], [rx + 0.9, ry + 0.6, 12.4], "cloth_cream"))
    save_model("tannery_tailors_table", "Nexum Phase 3 — Tannery & Tailor's Table (Loom House L5)", a, els)


def build_silk_dyeing_vat():
    a = Atlas(308)
    for k, fn, st in [
        ("oak", fn_oak, False), ("dark_oak", fn_dark_oak, False), ("brass", fn_brass, False),
        ("copper", fn_copper, False), ("dye_purple", fn_dye_purple, True),
        ("cloth_purple", fn_cloth_purple, True), ("cloth_crimson", fn_cloth_crimson, True),
        ("emerald", fn_emerald, True), ("stone", fn_stone, False),
    ]:
        a.add(k, fn, stretch=st)
    els = []
    # Stone floor pad + Large Brass-Hooped Oak Dyeing Vat (x=1.4..11.4, z=2.0..12.0, y=0..9.8)
    els.append(box(a, [1.0, 0.0, 1.6], [12.0, 1.0, 12.4], "stone"))
    # Vat lower base & wide barrel body
    els.append(box(a, [2.2, 1.0, 2.8], [10.8, 2.2, 11.2], "dark_oak"))
    # Hollow barrel walls (4 walls so you see the deep shimmering purple silk dye!)
    els.append(box(a, [1.8, 2.2, 2.4], [11.2, 9.6, 3.5], "oak"))
    els.append(box(a, [1.8, 2.2, 10.5], [11.2, 9.6, 11.6], "oak"))
    els.append(box(a, [1.8, 2.2, 3.5], [2.9, 9.6, 10.5], "oak"))
    els.append(box(a, [10.1, 2.2, 3.5], [11.2, 9.6, 10.5], "oak"))
    # Two gleaming brass barrel hoops!
    els.append(box(a, [1.6, 3.6, 2.2], [11.4, 4.5, 11.8], "brass"))
    els.append(box(a, [1.6, 7.6, 2.2], [11.4, 8.5, 11.8], "brass"))
    # Shimmering royal-purple silk dye surface inside vat!
    els.append(box(a, [2.8, 8.2, 3.4], [10.2, 9.1, 10.6], "dye_purple"))
    # Long wooden stirring paddle dipping into the dye vat!
    els.append(box(a, [7.6, 8.6, 6.2], [8.5, 14.8, 7.1], "dark_oak",
                   rot={"origin": [8.0, 9.2, 6.6], "axis": "z", "angle": -22.5}))

    # Tall Gilded Silk Banner Drying Rack rising behind the vat (y=1.0..22.0, z=11.4..14.4)
    els.append(box(a, [1.6, 1.0, 12.2], [2.8, 20.6, 13.4], "dark_oak"))
    els.append(box(a, [11.2, 1.0, 12.2], [12.4, 20.6, 13.4], "dark_oak"))
    els.append(box(a, [1.0, 19.6, 12.0], [13.0, 20.8, 13.6], "brass"))  # gilded banner rod
    els.append(box(a, [1.4, 20.8, 12.2], [2.6, 22.0, 13.4], "brass"))   # finial L
    els.append(box(a, [11.4, 20.8, 12.2], [12.6, 22.0, 13.4], "brass")) # finial R
    # Cascading Royal Purple & Imperial Crimson Gold-Hemmed Silk Banners hanging from the rod!
    els.append(box(a, [3.2, 10.6, 12.3], [6.6, 19.8, 13.1], "cloth_purple"))
    els.append(box(a, [7.4, 11.4, 12.3], [10.8, 19.8, 13.1], "cloth_crimson"))

    # Side Pigment Shelf (right side, x=12.0..15.6) with 3 vibrant dye bowls (Gold, Violet, Emerald)!
    els.append(box(a, [12.4, 0.0, 3.0], [13.3, 7.8, 3.9], "dark_oak"))
    els.append(box(a, [14.5, 0.0, 3.0], [15.4, 7.8, 3.9], "dark_oak"))
    els.append(box(a, [12.4, 0.0, 10.5], [13.3, 7.8, 11.4], "dark_oak"))
    els.append(box(a, [14.5, 0.0, 10.5], [15.4, 7.8, 11.4], "dark_oak"))
    els.append(box(a, [12.0, 7.8, 2.6], [15.7, 8.8, 11.8], "oak"))
    els.append(box(a, [12.6, 8.8, 3.2], [15.0, 10.1, 5.4], "copper", top="brass"))
    els.append(box(a, [12.6, 8.8, 6.0], [15.0, 10.1, 8.2], "copper", top="dye_purple"))
    els.append(box(a, [12.6, 8.8, 8.8], [15.0, 10.1, 11.0], "copper", top="emerald"))
    save_model("silk_dyeing_vat", "Nexum Phase 3 — Silk Dyeing Vat (Loom House L10)", a, els)


if __name__ == "__main__":
    build_tinkers_foundry()
    build_arcane_crucible()
    build_woodturners_lathe()
    build_master_joiners_table()
    build_sculptors_pedestal()
    build_runesmiths_altar()
    build_tannery_tailors_table()
    build_silk_dyeing_vat()

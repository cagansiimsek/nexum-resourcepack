#!/usr/bin/env python3
"""Build the Nexum Bedrock pack and the Geyser custom-item mappings from the Java resource pack.

Usage:
  python3 -I tools/build_bedrock.py <java-zip> <Skygrind repo path> [--check]

Reads the Java zip (assets/<ns>/items, models, textures; bettermodel is skipped) and the GrindCore configs
(plugin-configs/GrindCore/*.yml) and writes, under bedrock/ :
  pack/                                  the Bedrock resource pack (manifest.json, pack_icon.png, textures/...)
  nexum-bedrock.mcpack                   zip of pack/
  custom_mappings/nexum_items.json       Geyser custom item mappings (format_version 2)
  README.md                              go-live steps for Ops
  report.json                            what was mapped / not mapped (for the report)
and previews/bedrock-icons.png (a sheet of every icon with its name) and previews/bedrock-3d-check.png (Java render next to
the render of the converted geometry); written next to bedrock/. 3D models become pack/models/entity, attachables, animations
and textures/nexum/3d.
Output is deterministic. --check rebuilds in memory and fails if the files on disk differ.
"""
import io
import json
import math
import re
import sys
import uuid
import zipfile
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

UUID_NS = uuid.UUID("6b0c2a52-7a4e-4b7e-9d52-4e78f3b0c0de")  # fixed: pack identity stays stable over re-runs
SKIP_NAMESPACES = {"bettermodel", "minecraft"}
ICON = 64
SS = 4  # supersampling for the 3D renderer
BASE_ITEM_PAPER = "minecraft:paper"


# ---------------------------------------------------------------- Java pack access
class JavaPack:
    def __init__(self, zpath):
        self.files = {}
        with zipfile.ZipFile(zpath) as z:
            for n in z.namelist():
                if not n.endswith("/"):
                    self.files[n] = z.read(n)
        self.version = self._version(zpath)
        self._tex = {}
        self._models = {}

    @staticmethod
    def _version(zpath):
        m = re.search(r"v(\d+)\.(\d+)\.(\d+)", Path(zpath).name)
        if not m:
            sys.exit("cannot read the pack version from the zip name: " + str(zpath))
        return [int(m.group(1)), int(m.group(2)), int(m.group(3))]

    def item_defs(self):
        out = {}
        for n in sorted(self.files):
            m = re.fullmatch(r"assets/([^/]+)/items/(.+)\.json", n)
            if m and m.group(1) not in SKIP_NAMESPACES:
                out[m.group(1) + ":" + m.group(2)] = json.loads(self.files[n])
        return out

    def model(self, ref):
        ns, path = split_ref(ref)
        key = f"assets/{ns}/models/{path}.json"
        if key not in self._models:
            self._models[key] = json.loads(self.files[key]) if key in self.files else None
        return self._models[key]

    def texture(self, ref):
        ns, path = split_ref(ref)
        key = f"assets/{ns}/textures/{path}.png"
        if key not in self._tex:
            if key in self.files:
                img = Image.open(io.BytesIO(self.files[key])).convert("RGBA")
                w, h = img.size
                if h > w and h % w == 0:  # animated strip: first frame
                    img = img.crop((0, 0, w, w))
                self._tex[key] = img
            else:
                self._tex[key] = None
        return self._tex[key]


def split_ref(ref):
    if ":" in ref:
        ns, p = ref.split(":", 1)
    else:
        ns, p = "minecraft", ref
    return ns, p


def definition_model(node, notes, item_id):
    """The Java model id an item definition shows; for non-plain definitions the fallback or first model."""
    t = node.get("type", "minecraft:model")
    if t in ("minecraft:model", "model"):
        return node["model"]
    notes.append(f"{item_id}: definition type {t}, used the fallback/first model")
    if node.get("fallback"):
        return definition_model(node["fallback"], notes, item_id)
    for key in ("on_false", "on_true"):
        if key in node:
            return definition_model(node[key], notes, item_id)
    for key in ("entries", "cases"):
        if node.get(key):
            first = node[key][0]
            return definition_model(first["model"], notes, item_id)
    if node.get("models"):
        return definition_model(node["models"][0], notes, item_id)
    return None


def resolve_model(pack, ref):
    """Flatten the parent chain: (textures, elements, display, flags)."""
    textures, elements, display = {}, None, {}
    chain = []
    cur = ref
    seen = 0
    handheld = False
    while cur and seen < 12:
        seen += 1
        ns, _ = split_ref(cur)
        if cur.startswith("minecraft:item/handheld") or cur in ("item/handheld",):
            handheld = True
            break
        if cur.startswith("minecraft:"):
            break
        m = pack.model(cur)
        if m is None:
            break
        chain.append(m)
        cur = m.get("parent")
    for m in reversed(chain):  # parent first, child overrides
        textures.update(m.get("textures", {}))
        if "elements" in m:
            elements = m["elements"]
        for k, v in m.get("display", {}).items():
            display[k] = v
    return textures, elements, display, handheld, (cur or "")


def tex_lookup(textures, value, depth=0):
    while isinstance(value, str) and value.startswith("#") and depth < 10:
        value = textures.get(value[1:])
        depth += 1
    return value if isinstance(value, str) and not value.startswith("#") else None


# ---------------------------------------------------------------- icon rendering
def flat_icon(pack, textures):
    layers = []
    for i in range(6):
        v = textures.get(f"layer{i}")
        if v is None:
            break
        img = pack.texture(tex_lookup(textures, v) or "")
        if img is not None:
            layers.append(img)
    if not layers:
        for key in ("cross", "all", "particle", "texture"):
            if key in textures:
                img = pack.texture(tex_lookup(textures, textures[key]) or "")
                if img is not None:
                    layers.append(img)
                    break
    if not layers:
        for v in textures.values():
            img = pack.texture(tex_lookup(textures, v) or "")
            if img is not None:
                layers.append(img)
                break
    if not layers:
        return None
    base = layers[0].copy()
    for extra in layers[1:]:
        if extra.size != base.size:
            extra = extra.resize(base.size, Image.NEAREST)
        base.alpha_composite(extra)
    return base


FACE_NORMAL = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
FACE_LIGHT = {"up": 1.0, "down": 0.5, "north": 0.8, "south": 0.8, "east": 0.6, "west": 0.6}


def face_corners(face, f, t):
    x1, y1, z1 = f
    x2, y2, z2 = t
    return {
        "north": [(x2, y2, z1), (x1, y2, z1), (x1, y1, z1), (x2, y1, z1)],
        "south": [(x1, y2, z2), (x2, y2, z2), (x2, y1, z2), (x1, y1, z2)],
        "east": [(x2, y2, z2), (x2, y2, z1), (x2, y1, z1), (x2, y1, z2)],
        "west": [(x1, y2, z1), (x1, y2, z2), (x1, y1, z2), (x1, y1, z1)],
        "up": [(x1, y2, z1), (x2, y2, z1), (x2, y2, z2), (x1, y2, z2)],
        "down": [(x1, y1, z2), (x2, y1, z2), (x2, y1, z1), (x1, y1, z1)],
    }[face]


def default_uv(face, f, t):
    x1, y1, z1 = f
    x2, y2, z2 = t
    return {
        "north": [16 - x2, 16 - y2, 16 - x1, 16 - y1],
        "south": [x1, 16 - y2, x2, 16 - y1],
        "east": [16 - z2, 16 - y2, 16 - z1, 16 - y1],
        "west": [z1, 16 - y2, z2, 16 - y1],
        "up": [x1, z1, x2, z2],
        "down": [x1, 16 - z2, x2, 16 - z1],
    }[face]


def rot_matrix(rx, ry, rz):
    rx, ry, rz = (math.radians(a) for a in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mx @ my @ mz  # the game's order (ItemTransform, rotationXYZ): the other way round every icon with two angles is drawn crooked


AXIS_VEC = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}


def axis_rot(axis, angle):
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def render_3d(pack, textures, elements, display):
    gui = display.get("gui", {})
    rot = gui.get("rotation")
    if rot is None:
        zspan = max(e["to"][2] for e in elements) - min(e["from"][2] for e in elements)
        rot = [0, 0, 0] if zspan < 2 else [30, 225, 0]  # a flat plane without a gui view is shown from the front
    view = rot_matrix(*rot)
    faces = []  # (face name, 3D corners (view space), uv corners, texture, light)
    for el in elements:
        f = np.array(el["from"], dtype=float)
        t = np.array(el["to"], dtype=float)
        erot = el.get("rotation")
        shade = el.get("shade", True)
        for fname, fdata in el.get("faces", {}).items():
            if fname not in FACE_NORMAL:
                continue
            tex = pack.texture(tex_lookup(textures, fdata.get("texture", "")) or "")
            if tex is None:
                continue
            corners = [np.array(c, dtype=float) for c in face_corners(fname, f, t)]
            normal = np.array(FACE_NORMAL[fname], dtype=float)
            if erot:
                o = np.array(erot.get("origin", [8, 8, 8]), dtype=float)
                r = axis_rot(erot["axis"], erot["angle"])
                corners = [r @ (c - o) + o for c in corners]
                normal = r @ normal
            corners = [view @ (c - 8.0) for c in corners]
            normal = view @ normal
            if normal[2] <= 1e-6:
                continue  # facing away
            u1, v1, u2, v2 = fdata.get("uv") or default_uv(fname, f, t)
            uvc = [(u1, v1), (u2, v1), (u2, v2), (u1, v2)]
            k = (fdata.get("rotation", 0) // 90) % 4
            uvc = uvc[k:] + uvc[:k] if k else uvc
            faces.append((fname, corners, uvc, tex, FACE_LIGHT[fname] if shade else 1.0))
    return raster_faces(faces)


def raster_faces(faces):
    """Rasterise faces already in view space: (name, 4 corners TL TR BR BL, 4 uv corners (0..16), texture, light)."""
    if not faces:
        return Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    allp = np.array([c for fc in faces for c in fc[1]])
    minx, maxx = allp[:, 0].min(), allp[:, 0].max()
    miny, maxy = allp[:, 1].min(), allp[:, 1].max()
    size = 400
    scale = min(24.0, (size - 8) / max(maxx - minx, maxy - miny, 1e-6))
    cx = size / 2 - (minx + maxx) / 2 * scale
    cy = size / 2 + (miny + maxy) / 2 * scale
    color = np.zeros((size, size, 4), dtype=np.float32)
    zbuf = np.full((size, size), -1e9, dtype=np.float32)
    for fname, corners, uvc, tex, light in faces:
        pts = [(cx + c[0] * scale, cy - c[1] * scale, c[2]) for c in corners]
        tl, tr, bl = pts[0], pts[1], pts[3]
        ex = (tr[0] - tl[0], tr[1] - tl[1], tr[2] - tl[2])
        ey = (bl[0] - tl[0], bl[1] - tl[1], bl[2] - tl[2])
        det = ex[0] * ey[1] - ex[1] * ey[0]
        if abs(det) < 1e-6:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, x1 = max(0, int(math.floor(min(xs)))), min(size - 1, int(math.ceil(max(xs))))
        y0, y1 = max(0, int(math.floor(min(ys)))), min(size - 1, int(math.ceil(max(ys))))
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        dx, dy = gx - tl[0], gy - tl[1]
        s = (dx * ey[1] - dy * ey[0]) / det
        tt = (ex[0] * dy - ex[1] * dx) / det
        inside = (s >= 0) & (s < 1) & (tt >= 0) & (tt < 1)
        if not inside.any():
            continue
        tw, th = tex.size
        uu = uvc[0][0] * (1 - s) * (1 - tt) + uvc[1][0] * s * (1 - tt) + uvc[2][0] * s * tt + uvc[3][0] * (1 - s) * tt
        vv = uvc[0][1] * (1 - s) * (1 - tt) + uvc[1][1] * s * (1 - tt) + uvc[2][1] * s * tt + uvc[3][1] * (1 - s) * tt
        px = np.clip((uu / 16.0 * tw).astype(int), 0, tw - 1)
        py = np.clip((vv / 16.0 * th).astype(int), 0, th - 1)
        samp = np.asarray(tex)[py, px].astype(np.float32)
        z = tl[2] + s * ex[2] + tt * ey[2]
        samp[..., :3] *= light
        sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
        sub_c = color[y0:y1 + 1, x0:x1 + 1]
        ok = inside & (samp[..., 3] > 8) & (z > sub_z)
        sub_c[ok] = samp[ok]
        sub_z[ok] = z[ok]
    return Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGBA")


def fit_icon(img, smooth):
    bbox = img.getbbox()
    if bbox is None:
        return None
    img = img.crop(bbox)
    w, h = img.size
    box = ICON - 8
    k = box / max(w, h)
    nw, nh = max(1, round(w * k)), max(1, round(h * k))
    img = img.resize((nw, nh), Image.LANCZOS if smooth else Image.NEAREST)
    out = Image.new("RGBA", (ICON, ICON), (0, 0, 0, 0))
    out.alpha_composite(img, ((ICON - nw) // 2, (ICON - nh) // 2))
    return out


def make_icon(pack, model_ref):
    """Returns (PNG image, handheld flag, kind note) for a Java model id."""
    textures, elements, display, handheld, root = resolve_model(pack, model_ref)
    flat_parent = root.startswith("minecraft:item/generated") or root.startswith("minecraft:item/handheld") or root.startswith("minecraft:block/cross")
    if elements and not (flat_parent and not any(e.get("faces") for e in elements)):
        big = render_3d(pack, textures, elements, display)
        img = fit_icon(big, smooth=True)
        if img is not None:
            # downscale softness: render was 24px/unit, fit_icon already resizes
            return img, handheld, "3d"
    img = flat_icon(pack, textures)
    if img is None:
        return None, handheld, "none"
    w, h = img.size
    if w >= ICON:
        return img, handheld, "flat"
    # keep a flat texture at native resolution (brief: 16x16 or larger, keep)
    return img, handheld, "flat"


# ---------------------------------------------------------------- GrindCore config reading
def strip_mm(text):
    text = re.sub(r"<[^>]*>", "", str(text))
    return text.replace("&", "and").strip()


def load_yaml(path):
    try:
        return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except Exception as e:  # noqa: BLE001
        sys.exit(f"cannot read {path}: {e}")


def pretty(item_id):
    return " ".join(w.capitalize() for w in item_id.split(":", 1)[1].replace("/", " ").split("_"))


def gather_uses(repo, notes):
    """List of (java_base_item, model_ref, display_name, source) from the GrindCore configs."""
    cfg = Path(repo) / "plugin-configs" / "GrindCore"
    uses = []

    def add(material, model, name, source):
        if not material or not model:
            return
        base = "minecraft:" + str(material).lower()
        uses.append((base, str(model), name, source))

    items = load_yaml(cfg / "items.yml").get("items", {})
    base_of = {}
    for iid, d in items.items():
        if isinstance(d, dict) and d.get("model"):
            add(d.get("material"), d["model"], strip_mm(d.get("name", "")) or None, "items.yml:" + iid)
        if isinstance(d, dict):
            base_of[iid] = d.get("material")

    mining = load_yaml(cfg / "mining.yml")
    looks = mining.get("tool-looks", {}) or {}
    hoe_tiers = (load_yaml(cfg / "hoe.yml").get("tiers") or {})
    hoe_mats = [hoe_tiers[k].get("material") for k in sorted(hoe_tiers, key=lambda s: int(s[1:]))]
    for i, model in enumerate(looks.get("hoe", [])):
        if i < len(hoe_mats):
            add(hoe_mats[i], model, f"Harvester Hoe Tier {i + 1}", "mining.yml tool-looks.hoe + hoe.yml tiers")
    for tool, itemid, label in (("axe", "forestry_axe", "Forestry Axe"), ("sickle", "foraging_sickle", "Foraging Sickle")):
        for i, model in enumerate(looks.get(tool, [])):
            add(base_of.get(itemid), model, f"{label} Look {model.split('_t')[-1]}", f"mining.yml tool-looks.{tool} + items.yml:{itemid}")
    pick = (mining.get("pickaxe") or mining.get("mining") or {})
    models = None
    def find_models(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "models" and isinstance(v, list) and v and "pickaxe_t" in str(v[0]):
                    return v
                r = find_models(v)
                if r:
                    return r
        return None
    models = find_models(mining) or []
    for i, model in enumerate(models):
        add(base_of.get("mining_pickaxe"), model, f"Mining Pickaxe Tier {i + 1}", "mining.yml pickaxe.tier.models + items.yml:mining_pickaxe")

    pets = load_yaml(cfg / "pets.yml").get("spirits", {}) or {}
    for sid, d in pets.items():
        if isinstance(d, dict) and d.get("model"):
            add(d.get("icon"), d["model"], strip_mm(d.get("name", "")), "pets.yml:" + sid)

    cos = load_yaml(cfg / "cosmetics.yml").get("items", {}) or {}
    for cid, d in cos.items():
        if isinstance(d, dict) and d.get("hat-model"):
            add("PAPER", d["hat-model"], strip_mm(d.get("name", "")), "cosmetics.yml:" + cid + " (HatDisplays, base PAPER)")
        # Town decorations stage 3 (crate ornaments): the 3D ornament a player sets out in the Town (TrophyDisplays shows it as a PAPER
        # with this item model, FIXED display like the trophies; the /cosmetics icon is the same PAPER). The cap block Bedrock players
        # see in the world is in decorations.yml ornaments.<id>.cap and needs no model.
        if isinstance(d, dict) and d.get("category") == "ornaments" and d.get("model"):
            add("PAPER", d["model"], strip_mm(d.get("name", "")), "cosmetics.yml:" + cid + " (ornament, TrophyDisplays, base PAPER)")

    fx = (load_yaml(cfg / "effects.yml").get("pieces") or {}).get("models", {}) or {}
    for fid, d in fx.items():
        if isinstance(d, dict) and d.get("model"):
            add(d.get("fallback"), d["model"], "Effect piece " + fid.replace("_", " "), "effects.yml pieces.models." + fid + " (DisplayPieces)")

    dec = load_yaml(cfg / "decorations.yml").get("trophies", {}) or {}
    pattern = dec.get("model", "nexum:trophy_<shape>_<metal>")
    for sh in (dec.get("shapes") or {}).values():
        for mid, md in (dec.get("metals") or {}).items():
            add("PAPER", pattern.replace("<shape>", sh["id"]).replace("<metal>", mid), f"{md['name']} {sh['name']} Trophy", "decorations.yml trophies (TrophyDisplays, base PAPER)")

    # Town decorations, 3D shop decor (2026-12-14): decorations.yml shop.<id>.model, shown by TrophyDisplays as PAPER.
    for sid, sd in (load_yaml(cfg / "decorations.yml").get("shop", {}) or {}).items():
        if isinstance(sd, dict) and sd.get("model"):
            add("PAPER", sd["model"], strip_mm(sd.get("name", "")), "decorations.yml shop." + sid + " (TrophyDisplays, base PAPER)")

    towns = load_yaml(cfg / "towns.yml")
    # Town menu (2026-12-27): the grey picture of a kind that is not built yet, on the kind's own icon item.
    for fid, model in ((towns.get("menu") or {}).get("unbuilt-icons") or {}).items():
        family = towns["families"][fid]
        add(family["icon"], model, strip_mm(family.get("name", fid)) + " (not built)", "towns.yml menu.unbuilt-icons." + fid)
    desk = None
    def find_desk(node):
        if isinstance(node, dict):
            if "ledger-desk" in node:
                return node["ledger-desk"]
            for v in node.values():
                r = find_desk(v)
                if r:
                    return r
        return None
    desk = find_desk(towns)
    if desk and desk.get("model"):
        add("PAPER", desk["model"], "Royal Ledger Desk", "towns.yml ledger-desk (HallDeskDisplays, base PAPER)")
    return uses


def bubble_uses(pack_ids):
    out = []
    for iid in sorted(pack_ids):
        m = re.fullmatch(r"nexum:bubble_parchment_(\d+)_(\d+)", iid)
        if m:
            out.append((BASE_ITEM_PAPER, iid, f"Speech bubble {m.group(1)} part {m.group(2)}", "errands.yml bubbles (ErrandBubbles, base PAPER; size from ErrandBubbleShape)"))
    return out


def steward_uses(repo):
    """The gold Steward item (2026-12-31): steward-menu.yml button.material and button.model."""
    button = load_yaml(Path(repo) / "plugin-configs" / "GrindCore" / "steward-menu.yml").get("button") or {}
    if not button.get("model"):
        return []
    return [("minecraft:" + button["material"].lower(), button["model"], "The Steward", "steward-menu.yml:button")]


def emoji_uses(pack_ids):
    """The pictures of the /emojis menu (2026-12-27): nexum:emoji_<code>, set in code by EmojiMenu on PAPER."""
    return [(BASE_ITEM_PAPER, iid, ":" + iid.removeprefix("nexum:emoji_") + ":", "EmojiMenu (/emojis, base PAPER)")
            for iid in sorted(pack_ids) if iid.startswith("nexum:emoji_")]


# ---------------------------------------------------------------- 3D: Java elements -> Bedrock geometry + attachable
# Conventions (after Kas-tle's java2bedrock; the numbers below were NOT verified in a Bedrock client, see README):
#   Bedrock x = 8 - java x (mirrored), y = java y, z = java z - 8; cube origin = [8 - to_x, from_y, from_z - 8].
#   Java face east/west swap names; up/down faces take their uv from the opposite corner (both axes flipped).
#   Element/display rotation [rx, ry, rz] -> Bedrock [-rx, -ry, rz].
BEDROCK_REV = 1  # added to the Java patch number for the Bedrock pack version (clients re-download only on a new version)
FACE_JAVA_TO_BEDROCK = {"north": "north", "south": "south", "east": "west", "west": "east", "up": "up", "down": "down"}
BEDROCK_FACE = {  # normal, u direction, v direction (Bedrock model space), per Bedrock per-face uv
    "north": ((0, 0, -1), (1, 0, 0), (0, -1, 0)),
    "south": ((0, 0, 1), (-1, 0, 0), (0, -1, 0)),
    "east": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
    "west": ((-1, 0, 0), (0, 0, -1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, -1)),
    "down": ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
}
BEDROCK_TO_JAVA_FACE = {v: k for k, v in FACE_JAVA_TO_BEDROCK.items()}
PIVOT = [0, 8, 0]  # model centre in Bedrock space (java 8,8,8)
# where the model centre goes per context (Bedrock pixels). Hands: centre on the hand origin. Head slot: centre of the head.
BASE_POS = {"hand": [0, -8, 0], "head": [0, 20, 0]}
ANIM_CTX = {  # animation name -> (java display key, base position kind)
    "thirdperson_main_hand": ("thirdperson_righthand", "hand"),
    "thirdperson_off_hand": ("thirdperson_lefthand", "hand"),
    "firstperson_main_hand": ("firstperson_righthand", "hand"),
    "firstperson_off_hand": ("firstperson_lefthand", "hand"),
    "thirdperson_head": (None, "head"),
    "firstperson_head": (None, "head"),
}


def r4(v):
    return round(float(v), 4) + 0.0


def head_context(source):
    """The Java display context the plugin renders an item with (decides the transform used in the Bedrock head slot)."""
    if "HatDisplays" in source:
        return "head"
    if source.startswith("pets.yml"):
        return "none"  # SpiritDisplays uses ItemDisplayTransform.NONE
    if "Displays" in source or "DisplayPieces" in source or "ErrandBubbles" in source:
        return "fixed"
    return "head"


def convert_model(pack, textures, elements):
    """Java elements -> (Bedrock geometry body without identifier, atlas image, stats)."""
    order = []
    for el in elements:
        for fname, fd in el.get("faces", {}).items():
            t = tex_lookup(textures, fd.get("texture", ""))
            if t and pack.texture(t) is not None and t not in order:
                order.append(t)
    if not order:
        return None, None, {"error": "no usable texture"}
    imgs = [pack.texture(t) for t in order]
    aw, ah = max(i.size[0] for i in imgs), sum(i.size[1] for i in imgs)
    if len(imgs) == 1:
        atlas, yoff = imgs[0], {order[0]: 0}
    else:
        atlas = Image.new("RGBA", (aw, ah), (0, 0, 0, 0))
        yoff, y = {}, 0
        for t, im in zip(order, imgs):
            atlas.paste(im, (0, y))
            yoff[t] = y
            y += im.size[1]
    stats = {"cubes": 0, "faces": 0, "faces_without_texture": 0, "atlas_textures": len(order)}
    cubes = []
    for el in elements:
        f = [float(v) for v in el["from"]]
        t = [float(v) for v in el["to"]]
        cube_rot = None
        pivot = None
        erot = el.get("rotation")
        if erot and erot.get("angle"):
            ang = float(erot["angle"])
            o = [float(v) for v in erot.get("origin", [8, 8, 8])]
            ax = "xyz".index(erot["axis"])
            if erot.get("rescale"):
                k = 1.0 / math.cos(math.radians(ang))
                for i in range(3):
                    if i != ax:
                        f[i] = o[i] + (f[i] - o[i]) * k
                        t[i] = o[i] + (t[i] - o[i]) * k
                stats["rescaled"] = stats.get("rescaled", 0) + 1
            cube_rot = [0.0, 0.0, 0.0]
            cube_rot[ax] = r4(-ang if ax < 2 else ang)
            pivot = [r4(8 - o[0]), r4(o[1]), r4(o[2] - 8)]
        uv = {}
        for fname, fd in el.get("faces", {}).items():
            if fname not in FACE_JAVA_TO_BEDROCK:
                continue
            tid = tex_lookup(textures, fd.get("texture", ""))
            im = pack.texture(tid) if tid else None
            if im is None:
                stats["faces_without_texture"] += 1
                continue
            u1, v1, u2, v2 = fd.get("uv") or default_uv(fname, f, t)
            tw, th = im.size
            px1, px2 = u1 / 16.0 * tw, u2 / 16.0 * tw
            py1, py2 = v1 / 16.0 * th + yoff[tid], v2 / 16.0 * th + yoff[tid]
            if fd.get("rotation", 0) % 360:
                stats["uv_rotated_faces_unsupported"] = stats.get("uv_rotated_faces_unsupported", 0) + 1
            if fname in ("up", "down"):
                entry = {"uv": [r4(px2), r4(py2)], "uv_size": [r4(px1 - px2), r4(py1 - py2)]}
            else:
                entry = {"uv": [r4(px1), r4(py1)], "uv_size": [r4(px2 - px1), r4(py2 - py1)]}
            uv[FACE_JAVA_TO_BEDROCK[fname]] = entry
            stats["faces"] += 1
        if not uv:
            continue
        cube = {"origin": [r4(8 - t[0]), r4(f[1]), r4(f[2] - 8)], "size": [r4(t[0] - f[0]), r4(t[1] - f[1]), r4(t[2] - f[2])]}
        if cube_rot:
            cube["pivot"] = pivot
            cube["rotation"] = cube_rot
        cube["uv"] = {k: uv[k] for k in sorted(uv)}
        cubes.append(cube)
        stats["cubes"] += 1
    if not cubes:
        return None, None, {"error": "no faces"}
    reach = 0.0
    for c in cubes:
        reach = max(reach, abs(c["origin"][0]), abs(c["origin"][0] + c["size"][0]), abs(c["origin"][2]), abs(c["origin"][2] + c["size"][2]),
                    abs(c["origin"][1] - 8), abs(c["origin"][1] + c["size"][1] - 8))
    vb = int(math.ceil(2 * reach * 1.5 / 16.0)) + 4
    bones = [{"name": "nexum_z", "pivot": PIVOT}, {"name": "nexum_y", "parent": "nexum_z", "pivot": PIVOT},
             {"name": "nexum_x", "parent": "nexum_y", "pivot": PIVOT},
             {"name": "nexum_m", "parent": "nexum_x", "pivot": PIVOT, "cubes": cubes}]
    body = {"texture_width": atlas.size[0], "texture_height": atlas.size[1], "visible_bounds_width": vb, "visible_bounds_height": vb,
            "visible_bounds_offset": [0, 1, 0]}
    stats["atlas_size"] = list(atlas.size)
    return {"body": body, "bones": bones}, atlas, stats


def geometry_json(identifier, conv):
    desc = {"identifier": "geometry." + identifier}
    desc.update(conv["body"])
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": desc, "bones": conv["bones"]}]}


def display_transform(display, ctx):
    d = display.get(ctx) or {}
    rot = d.get("rotation") or [0, 0, 0]
    tr = d.get("translation") or [0, 0, 0]
    sc = d.get("scale") or [1, 1, 1]
    return rot, tr, sc


def animation_json(display, head_ctx):
    anims = {}
    for name, (jctx, kind) in ANIM_CTX.items():
        if kind == "head":
            jctx = None if head_ctx == "none" else head_ctx
        rot, tr, sc = display_transform(display, jctx) if jctx else ([0, 0, 0], [0, 0, 0], [1, 1, 1])
        base = BASE_POS[kind]
        pos = [r4(-tr[0] + base[0]), r4(tr[1] + base[1]), r4(tr[2] + base[2])]
        anims[name] = {"loop": True, "bones": {
            "nexum_z": {"position": pos, "rotation": [0, 0, r4(rot[2])]},
            "nexum_y": {"rotation": [0, r4(-rot[1]), 0]},
            "nexum_x": {"rotation": [r4(-rot[0]), 0, 0]},
            "nexum_m": {"scale": [r4(s) for s in sc]},
        }}
    return anims


def attachable_json(ident, geo_key, anim_prefix):
    names = {n: f"animation.{anim_prefix}.{n}" for n in ANIM_CTX}
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": ident,
        "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest_glint"},
        "textures": {"default": f"textures/nexum/3d/{geo_key}", "enchanted": "textures/misc/enchanted_item_glint"},
        "geometry": {"default": "geometry." + geo_key},
        "animations": names,
        "scripts": {
            "pre_animation": ["v.main_hand = c.item_slot == 'main_hand';", "v.off_hand = c.item_slot == 'off_hand';", "v.head = c.item_slot == 'head';"],
            "animate": [
                {"thirdperson_main_hand": "v.main_hand && !c.is_first_person"},
                {"thirdperson_off_hand": "v.off_hand && !c.is_first_person"},
                {"thirdperson_head": "v.head && !c.is_first_person"},
                {"firstperson_main_hand": "v.main_hand && c.is_first_person"},
                {"firstperson_off_hand": "v.off_hand && c.is_first_person"},
                {"firstperson_head": "c.is_first_person && v.head"},
            ],
        },
        "render_controllers": ["controller.render.item_default"],
    }}}


def render_bedrock(geo, atlas, view):
    """Draw a Bedrock geometry json (cubes with per-face uv) with its own face rules, in the same view as render_3d."""
    desc = geo["minecraft:geometry"][0]["description"]
    tw, th = desc["texture_width"], desc["texture_height"]
    faces = []
    for bone in geo["minecraft:geometry"][0]["bones"]:
        for cube in bone.get("cubes", []):
            o = np.array(cube["origin"], dtype=float)
            s = np.array(cube["size"], dtype=float)
            rot = cube.get("rotation")
            for fname, fd in cube["uv"].items():
                n, ud, vd = (np.array(a, dtype=float) for a in BEDROCK_FACE[fname])
                start = np.zeros(3)
                for i in range(3):
                    if n[i] > 0 or ud[i] < 0 or vd[i] < 0:
                        start[i] = o[i] + s[i]
                    else:
                        start[i] = o[i]
                lu, lv = float(np.abs(ud) @ s), float(np.abs(vd) @ s)
                corners = [start, start + ud * lu, start + ud * lu + vd * lv, start + vd * lv]
                if rot:
                    pv = np.array(cube["pivot"], dtype=float)
                    # Bedrock rotation sense implied by [-rx,-ry,rz]: x and z negative-handed, y positive, in mirrored space
                    r = axis_rot("x", -rot[0]) @ axis_rot("y", rot[1]) @ axis_rot("z", -rot[2])
                    corners = [r @ (c - pv) + pv for c in corners]
                    n = r @ n
                jc = [np.array([8 - c[0], c[1], c[2] + 8]) for c in corners]
                jn = np.array([-n[0], n[1], n[2]])
                vc = [view @ (c - 8.0) for c in jc]
                vn = view @ jn
                if vn[2] <= 1e-6:
                    continue
                (u0, v0), (du, dv) = fd["uv"], fd["uv_size"]
                uvc = [(u0 / tw * 16, v0 / th * 16), ((u0 + du) / tw * 16, v0 / th * 16),
                       ((u0 + du) / tw * 16, (v0 + dv) / th * 16), (u0 / tw * 16, (v0 + dv) / th * 16)]
                jname = BEDROCK_TO_JAVA_FACE[fname]
                faces.append((jname, vc, uvc, atlas, FACE_LIGHT[jname]))
    return raster_faces(faces)


# ---------------------------------------------------------------- build
def ident_for(item_id):
    ns, path = item_id.split(":", 1)
    s = f"{ns}_{path}".replace("/", "_").lower()
    s = re.sub(r"[^a-z0-9_]", "_", s)
    return "nexum:" + s


def build(java_zip, repo):
    pack = JavaPack(java_zip)
    defs = pack.item_defs()
    notes = []
    report = {"notes": notes}
    uses = gather_uses(repo, notes) + bubble_uses(defs.keys()) + emoji_uses(defs.keys()) + steward_uses(repo)

    # model -> (png, handheld)
    icons, kinds, missing_icons = {}, {}, []
    for iid in sorted(defs):
        ref = definition_model(defs[iid]["model"], notes, iid)
        if ref is None:
            missing_icons.append(iid)
            continue
        img, handheld, kind = make_icon(pack, ref)
        if img is None:
            missing_icons.append(iid)
            continue
        icons[iid] = (img, handheld)
        kinds[iid] = kind

    by_model = {}
    seen = set()
    for base, model, name, source in uses:
        key = (base, model)
        if key in seen:
            continue
        seen.add(key)
        by_model.setdefault(model, []).append((base, name, source))

    mapped, unmapped_config, variants = [], [], []
    mapping = {}
    for model in sorted(by_model):
        if model not in icons:
            unmapped_config.append((model, [b for b, _, _ in by_model[model]], "vanilla item model, not part of the Nexum pack (Geyser shows the base item unless mapped by hand)" if model.startswith("minecraft:") else "model not in the Java pack (or no icon)"))
            continue
        bases = sorted(by_model[model], key=lambda x: x[0])
        for base, name, source in bases:
            ident = ident_for(model)
            if len(bases) > 1:
                ident += "_" + base.split(":")[1]
            img, handheld = icons[model]
            entry = {
                "type": "definition",
                "model": model,
                "bedrock_identifier": ident,
                "display_name": name or pretty(model),
                "bedrock_options": {"icon": ident_for(model).split(":")[1], "allow_offhand": True, "display_handheld": bool(handheld)},
            }
            mapping.setdefault(base, []).append(entry)
            mapped.append((model, base, ident))
            variants.append((model, base, ident, source))
    for base in mapping:
        mapping[base].sort(key=lambda e: e["model"])
    idents = [e["bedrock_identifier"] for v in mapping.values() for e in v]
    assert len(idents) == len(set(idents)), "bedrock identifiers are not unique"

    used_models = {m for m, _, _ in mapped}
    java_unmapped = [iid for iid in sorted(defs) if iid not in used_models]

    # files
    out = {}
    version = pack.version
    pack_version = [version[0], version[1], version[2] + BEDROCK_REV]
    hdr, mod = str(uuid.uuid5(UUID_NS, "nexum-bedrock-header")), str(uuid.uuid5(UUID_NS, "nexum-bedrock-resources"))
    manifest = {
        "format_version": 2,
        "header": {
            "name": "Nexum Items",
            "description": "Nexum custom item icons and 3D models for Bedrock (built from the Java pack v%d.%d.%d)" % tuple(version),
            "uuid": hdr,
            "version": pack_version,
            "min_engine_version": [1, 21, 0],
        },
        "modules": [{"type": "resources", "uuid": mod, "version": pack_version, "description": "Nexum item icons and 3D models"}],
    }
    out["pack/manifest.json"] = (json.dumps(manifest, indent=2) + "\n").encode()
    icon_png = io.BytesIO()
    src = pack.files.get("pack.png")
    if src:
        Image.open(io.BytesIO(src)).convert("RGBA").resize((256, 256), Image.NEAREST).save(icon_png, "PNG")
    else:
        Image.new("RGBA", (256, 256), (40, 40, 60, 255)).save(icon_png, "PNG")
    out["pack/pack_icon.png"] = icon_png.getvalue()
    tex_data = {}
    for model in sorted(used_models):
        key = ident_for(model).split(":")[1]
        buf = io.BytesIO()
        icons[model][0].save(buf, "PNG")
        out[f"pack/textures/items/nexum/{key}.png"] = buf.getvalue()
        tex_data[key] = {"textures": f"textures/items/nexum/{key}"}
    out["pack/textures/item_texture.json"] = (json.dumps({"resource_pack_name": "nexum", "texture_name": "atlas.items", "texture_data": tex_data}, indent=2) + "\n").encode()

    # 3D: one geometry + texture per 3D model, one attachable + animation file per Geyser identifier
    convs, conv_fail, geo_stats = {}, [], {}
    for model in sorted(used_models):
        if kinds.get(model) != "3d":
            continue
        textures, elements, display, _, _ = resolve_model(pack, definition_model(defs[model]["model"], [], model))
        conv, atlas, st = convert_model(pack, textures, elements)
        if conv is None:
            conv_fail.append((model, st.get("error")))
            continue
        key = ident_for(model).split(":")[1]
        geo = geometry_json(key, conv)
        out[f"pack/models/entity/{key}.geo.json"] = (json.dumps(geo, indent=1) + "\n").encode()
        buf = io.BytesIO()
        atlas.save(buf, "PNG")
        out[f"pack/textures/nexum/3d/{key}.png"] = buf.getvalue()
        convs[model] = (key, display, geo, atlas, (textures, elements, display))
        geo_stats[model] = st
    attachables = 0
    for model, base, ident, source in sorted(variants, key=lambda v: v[2]):
        if model not in convs:
            continue
        key, display = convs[model][:2]
        akey = ident.split(":", 1)[1]
        prefix = akey
        anims = animation_json(display, head_context(source))
        out[f"pack/animations/{akey}.animation.json"] = (json.dumps({"format_version": "1.8.0", "animations": {f"animation.{prefix}.{n}": a for n, a in anims.items()}}, indent=1) + "\n").encode()
        out[f"pack/attachables/{akey}.attachable.json"] = (json.dumps(attachable_json(ident, key, prefix), indent=1) + "\n").encode()
        attachables += 1

    mappings = {"format_version": 2, "items": {b: mapping[b] for b in sorted(mapping)}}
    out["custom_mappings/nexum_items.json"] = (json.dumps(mappings, indent=2, ensure_ascii=False) + "\n").encode()

    # mcpack (deterministic zip)
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(k for k in out if k.startswith("pack/")):
            zi = zipfile.ZipInfo(n[len("pack/"):], date_time=(2020, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, out[n])
    out["nexum-bedrock.mcpack"] = zbuf.getvalue()

    # preview
    out_preview = {"bedrock-icons.png": preview_sheet(sorted(used_models), icons)}
    check_png, check_stats = check_sheet(pack, convs, variants)
    out_preview["bedrock-3d-check.png"] = check_png

    report.update({
        "java_version": version,
        "java_item_definitions": len(defs),
        "bedrock_entries": len(idents),
        "distinct_icons": len(used_models),
        "base_items": {b: len(v) for b, v in sorted(mapping.items())},
        "java_definitions_without_mapping": java_unmapped,
        "config_models_without_java_definition": unmapped_config,
        "definitions_without_icon": missing_icons,
        "icon_kind_counts": {k: list(kinds.values()).count(k) for k in sorted(set(kinds.values()))},
        "bedrock_pack_version": pack_version,
        "models_3d_converted": len(convs),
        "models_3d_failed": [list(x) for x in conv_fail],
        "attachables": attachables,
        "cubes_total": sum(st["cubes"] for st in geo_stats.values()),
        "faces_total": sum(st["faces"] for st in geo_stats.values()),
        "models_with_atlas": sum(1 for st in geo_stats.values() if st["atlas_textures"] > 1),
        "faces_without_texture": sum(st["faces_without_texture"] for st in geo_stats.values()),
        "uv_rotated_faces_unsupported": sum(st.get("uv_rotated_faces_unsupported", 0) for st in geo_stats.values()),
        "rescaled_elements": sum(st.get("rescaled", 0) for st in geo_stats.values()),
        "largest_models_by_cubes": sorted(([m, st["cubes"]] for m, st in geo_stats.items()), key=lambda x: (-x[1], x[0]))[:5],
        "largest_atlas": max(([m, st["atlas_size"]] for m, st in geo_stats.items()), key=lambda x: (x[1][0] * x[1][1], x[0])),
        "check_preview": check_stats,
    })
    out["report.json"] = (json.dumps(report, indent=2) + "\n").encode()
    out["README.md"] = readme(version, pack_version, len(idents), len(used_models), len(convs), attachables).encode()
    return out, out_preview


CHECK_PICKS = [("trophy", "decorations.yml"), ("ledger desk", "towns.yml"), ("hat", "cosmetics.yml"),
               ("pickaxe", "mining.yml pickaxe"), ("spirit", "pets.yml"), ("fx piece", "effects.yml")]


def gui_view(elements, display):
    rot = display.get("gui", {}).get("rotation")
    if rot is None:
        zspan = max(e["to"][2] for e in elements) - min(e["from"][2] for e in elements)
        rot = [0, 0, 0] if zspan < 2 else [30, 225, 0]
    return rot_matrix(*rot)


def check_sheet(pack, convs, variants):
    """Java render next to the render of the converted Bedrock geometry, for one model per group."""
    picks = []
    for label, prefix in CHECK_PICKS:
        for model, base, ident, source in sorted(variants, key=lambda v: v[0]):
            if source.startswith(prefix) and model in convs and all(model != p[1] for p in picks):
                picks.append((label, model))
                break
    cell = 240
    sheet = Image.new("RGBA", (3 * 2 * cell, 2 * (cell + 22)), (54, 56, 64, 255))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    stats = []
    for i, (label, model) in enumerate(picks):
        textures, elements, display = convs[model][4]
        key, _, geo, atlas = convs[model][:4]
        java_img = render_3d(pack, textures, elements, display)
        bed_img = render_bedrock(geo, atlas, gui_view(elements, display))
        ja = np.asarray(java_img)[..., 3] > 8
        ba = np.asarray(bed_img)[..., 3] > 8
        union = int((ja | ba).sum())
        iou = round(float((ja & ba).sum()) / union, 4) if union else 1.0
        both = ja & ba
        diff = float(np.abs(np.asarray(java_img)[..., :3].astype(float) - np.asarray(bed_img)[..., :3].astype(float))[both].mean()) if both.any() else 0.0
        stats.append({"label": label, "model": model, "silhouette_overlap": iou, "mean_colour_diff_0_255": round(diff, 2)})
        x, y = (i % 3) * 2 * cell, (i // 3) * (cell + 22)
        for j, im in enumerate((java_img, bed_img)):
            bbox = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
            bbox.alpha_composite(im, (0, 0))
            sheet.alpha_composite(bbox.resize((cell, cell), Image.LANCZOS), (x + j * cell, y + 14))
        d.text((x + 4, y + 2), f"{label}: Java (left) | Bedrock geometry (right)  overlap {iou:.3f}", fill=(235, 235, 235, 255), font=font)
        d.text((x + 4, y + cell + 12 - 10), model.split(":", 1)[1][:60], fill=(190, 190, 190, 255), font=font)
    buf = io.BytesIO()
    sheet.convert("RGB").save(buf, "PNG")
    return buf.getvalue(), stats


def preview_sheet(models, icons):
    cols = 14
    cell_w, cell_h = 96, 92
    rows = math.ceil(len(models) / cols)
    sheet = Image.new("RGBA", (cols * cell_w, rows * cell_h + 10), (54, 56, 64, 255))
    d = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for i, model in enumerate(models):
        x, y = (i % cols) * cell_w, (i // cols) * cell_h
        sheet.alpha_composite(icons[model][0].resize((ICON, ICON), Image.NEAREST) if icons[model][0].size != (ICON, ICON) else icons[model][0], (x + 16, y + 4))
        label = model.split(":", 1)[1].replace("bubble_parchment_", "bub_")
        d.text((x + 2, y + 70), label[:16], fill=(235, 235, 235, 255), font=font)
        d.text((x + 2, y + 80), label[16:32], fill=(235, 235, 235, 255), font=font)
    buf = io.BytesIO()
    sheet.convert("RGB").save(buf, "PNG")
    return buf.getvalue()


def readme(version, pack_version, entries, icons, models3d, attachables):
    v = "%d.%d.%d" % tuple(version)
    bv = "%d.%d.%d" % tuple(pack_version)
    return f"""# Nexum Bedrock pack (generated)

Built by `tools/build_bedrock.py` from the Java pack v{v} (Bedrock pack version {bv}). {entries} Geyser item mappings,
{icons} icons, {models3d} 3D models ({attachables} attachables). Do not edit by hand: re-run the tool after each new Java pack.

    python3 -I tools/build_bedrock.py releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v{v}.zip <path to the Skygrind repo>

## Go-live steps (Ops)

1. Copy `nexum-bedrock.mcpack` to `plugins/Geyser-Spigot/packs/` on the server.
2. Copy `custom_mappings/nexum_items.json` to `plugins/Geyser-Spigot/custom_mappings/` (create the folder if missing).
3. `config.yml` of Geyser needs `enable-custom-content: true` (it is already set).
4. Download the extension GeyserDisplayEntity (id `geyserdisplayentity`, version 1.0.14, Geyser API 2.12, AGPL) from the
   GitHub releases page of that project and put the jar in `plugins/Geyser-Spigot/extensions/` (create the folder if missing).
5. Restart the server (Geyser reads packs, mappings and extensions at start only).
6. Check the Geyser log: no "Failed to load custom item" lines and the extension is listed as loaded. Join from Bedrock and
   look at a trophy, the ledger desk, a hat and a held pickaxe (see "Check in game" below).

A new build gets a new Bedrock pack version (Java patch number + {BEDROCK_REV}, same pack identity), so Bedrock clients download
the update. Bump `BEDROCK_REV` in the tool when only the Bedrock side changed.

## What Bedrock players see

- Every custom item keeps its flat icon in inventories, chests and menus (stage 1).
- The {models3d} Java models made of elements also get a real 3D look through an attachable: held in the main or off hand
  (first and third person) and, with the GeyserDisplayEntity extension, as item displays in the world (trophies, ledger desk,
  hats, effect pieces, spirits, speech-bubble parchment items). Display transforms from the Java model are copied into the
  animations; the head-slot animation uses the display context the plugin uses (fixed for displays, head for hats, none for spirits).
- Models with several textures get one stitched texture each (stacked top to bottom).
- Not converted: text displays (the speech-bubble text lines), BetterModel boss models, armour trims or animations of items.
  Light emission (glowing parts) of Java elements is dropped.

## Check in game (not verified without a Bedrock client)

The geometry, uv and rotation conversion follows the java2bedrock rules (mirror x, swap east/west, flip up/down uv). The
numbers that place a model (`BASE_POS` in the tool: head slot centre, hand centre) are best guesses. If a model sits too high
or low in the head slot or in the hand, change `BASE_POS` once, bump `BEDROCK_REV`, rebuild. `previews/bedrock-3d-check.png`
shows the converted geometry drawn back from the Bedrock json next to the Java render.

`report.json` lists what was mapped and converted and what was not.
"""


def write_outputs(root, out, preview):
    root = Path(root)
    for rel, data in out.items():
        p = root / "bedrock" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    for name, data in preview.items():
        pv = root / "previews" / name
        pv.parent.mkdir(parents=True, exist_ok=True)
        pv.write_bytes(data)


def check_outputs(root, out, preview):
    root = Path(root)
    bad = []
    for rel, data in out.items():
        p = root / "bedrock" / rel
        if not p.exists() or p.read_bytes() != data:
            bad.append(str(p))
    for name, data in preview.items():
        pv = root / "previews" / name
        if not pv.exists() or pv.read_bytes() != data:
            bad.append(str(pv))
    return bad


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    check = "--check" in argv
    root = Path(__file__).resolve().parent.parent
    if len(args) != 2:
        sys.exit(__doc__)
    out, preview = build(args[0], args[1])
    if check:
        bad = check_outputs(root, out, preview)
        if bad:
            print("OUT OF DATE:\n  " + "\n  ".join(bad))
            sys.exit(1)
        print("bedrock output is up to date")
        return
    write_outputs(root, out, preview)
    rep = json.loads(out["report.json"])
    print(json.dumps({k: v for k, v in rep.items() if k != "notes"}, indent=2))
    print("notes:", len(rep["notes"]))


if __name__ == "__main__":
    main(sys.argv)

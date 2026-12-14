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
and previews/bedrock-icons.png (a sheet of every icon with its name; written next to bedrock/).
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
    return mz @ my @ mx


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

    fx = (load_yaml(cfg / "effects.yml").get("pieces") or {}).get("models", {}) or {}
    for fid, d in fx.items():
        if isinstance(d, dict) and d.get("model"):
            add(d.get("fallback"), d["model"], "Effect piece " + fid.replace("_", " "), "effects.yml pieces.models." + fid + " (DisplayPieces)")

    dec = load_yaml(cfg / "decorations.yml").get("trophies", {}) or {}
    pattern = dec.get("model", "nexum:trophy_<shape>_<metal>")
    for sh in (dec.get("shapes") or {}).values():
        for mid, md in (dec.get("metals") or {}).items():
            add("PAPER", pattern.replace("<shape>", sh["id"]).replace("<metal>", mid), f"{md['name']} {sh['name']} Trophy", "decorations.yml trophies (TrophyDisplays, base PAPER)")

    towns = load_yaml(cfg / "towns.yml")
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
    uses = gather_uses(repo, notes) + bubble_uses(defs.keys())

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

    mapped, unmapped_config = [], []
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
    for base in mapping:
        mapping[base].sort(key=lambda e: e["model"])
    idents = [e["bedrock_identifier"] for v in mapping.values() for e in v]
    assert len(idents) == len(set(idents)), "bedrock identifiers are not unique"

    used_models = {m for m, _, _ in mapped}
    java_unmapped = [iid for iid in sorted(defs) if iid not in used_models]

    # files
    out = {}
    version = pack.version
    hdr, mod = str(uuid.uuid5(UUID_NS, "nexum-bedrock-header")), str(uuid.uuid5(UUID_NS, "nexum-bedrock-resources"))
    manifest = {
        "format_version": 2,
        "header": {
            "name": "Nexum Items",
            "description": "Nexum custom item icons for Bedrock (built from the Java pack v%d.%d.%d)" % tuple(version),
            "uuid": hdr,
            "version": version,
            "min_engine_version": [1, 21, 0],
        },
        "modules": [{"type": "resources", "uuid": mod, "version": version, "description": "Nexum item icons"}],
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
    out_preview = preview_sheet(sorted(used_models), icons)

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
    })
    out["report.json"] = (json.dumps(report, indent=2) + "\n").encode()
    out["README.md"] = readme(version, len(idents), len(used_models)).encode()
    return out, out_preview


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


def readme(version, entries, icons):
    v = "%d.%d.%d" % tuple(version)
    return f"""# Nexum Bedrock pack (generated)

Built by `tools/build_bedrock.py` from the Java pack v{v}. {entries} Geyser item mappings, {icons} icons.
Do not edit by hand: re-run the tool after each new Java pack.

    python3 -I tools/build_bedrock.py releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v{v}.zip <path to the Skygrind repo>

## Go-live steps (Ops)

1. Copy `nexum-bedrock.mcpack` to `plugins/Geyser-Spigot/packs/` on the server.
2. Copy `custom_mappings/nexum_items.json` to `plugins/Geyser-Spigot/custom_mappings/` (create the folder if missing).
3. `config.yml` of Geyser needs `enable-custom-content: true` (it is already set).
4. Restart the server (Geyser reads packs and mappings at start only).
5. Check the Geyser log: no "Failed to load custom item" lines. Join from Bedrock and look at a custom item.

A new Java pack version gives a new Bedrock pack version (same pack identity), so Bedrock clients download the update.
Stage 1 gives every custom item its own icon and name. It does not add 3D models, armour looks or animations on Bedrock.
`report.json` lists what was mapped and what was not.
"""


def write_outputs(root, out, preview):
    root = Path(root)
    for rel, data in out.items():
        p = root / "bedrock" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    pv = root / "previews" / "bedrock-icons.png"
    pv.parent.mkdir(parents=True, exist_ok=True)
    pv.write_bytes(preview)


def check_outputs(root, out, preview):
    root = Path(root)
    bad = []
    for rel, data in out.items():
        p = root / "bedrock" / rel
        if not p.exists() or p.read_bytes() != data:
            bad.append(str(p))
    pv = root / "previews" / "bedrock-icons.png"
    if not pv.exists() or pv.read_bytes() != preview:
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

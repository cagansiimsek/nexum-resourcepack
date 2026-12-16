"""SkyGrind combined resource pack v2.26.0 (2026-12-16): v2.25.0 plus the 10 multi-station
Town workshop 3D models (Phases 1-3, docs/designs/multi-station-workshops.md).

Item models grindcore:<id> (soup_kettle, feast_hearth, tinkers_foundry, arcane_crucible,
woodturners_lathe, master_joiners_table, sculptors_pedestal, runesmiths_altar,
tannery_tailors_table, silk_dyeing_vat), 3 files each (30 files total):
  assets/grindcore/items/<id>.json
  assets/grindcore/models/item/<id>.json
  assets/grindcore/textures/item/workstations/<id>.png

Usage:
  python3 -I tools/build_v2_26_0.py <staged-out-dir> <previews-dir>
Writes: pack/assets/grindcore/..., pack/pack.mcmeta, releases/...-v2.26.0.zip,
docs/validation-v2.26.0.json, previews/workstations/*.png.
"""
from pathlib import Path
import hashlib
import json
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve()
PREVIEWS = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
BASE = ROOT / "releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.25.0.zip"
NEW = ROOT / "releases/SkyGrind-Combined-Assets-1.21.4-1.21.11-v2.26.0.zip"
STAMP = (2026, 12, 16, 0, 0, 0)

IDS = [
    "soup_kettle",
    "feast_hearth",
    "tinkers_foundry",
    "arcane_crucible",
    "woodturners_lathe",
    "master_joiners_table",
    "sculptors_pedestal",
    "runesmiths_altar",
    "tannery_tailors_table",
    "silk_dyeing_vat",
]

META = {
    "pack": {
        "description": (
            "SkyGrind Combined Assets v2.26.0 | Java 1.21.4–1.21.11 | items, workstations (15 Town stations), "
            "relics, automatons, profession spirits, forage bush, boss and Silk Road models, armour skins, "
            "accessories, 3D tools, NPC speech bubbles, milestone trophies, tag badges, crate ornaments, shop decor"
        ),
        "pack_format": 46,
        "supported_formats": [46, 75],
        "min_format": [46, 0],
        "max_format": [75, 0],
    }
}

files = {}
for wid in IDS:
    model_bytes = (SRC / f"{wid}.json").read_bytes()
    tex_bytes = (SRC / f"{wid}.png").read_bytes()
    item_def = json.dumps({"model": {"type": "minecraft:model", "model": f"grindcore:item/{wid}"}}, indent=2) + "\n"
    files[f"assets/grindcore/items/{wid}.json"] = item_def.encode("utf-8")
    files[f"assets/grindcore/models/item/{wid}.json"] = model_bytes
    files[f"assets/grindcore/textures/item/workstations/{wid}.png"] = tex_bytes

assert len(files) == 30, len(files)
meta = (json.dumps(META, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
sha = lambda b: hashlib.sha256(b).hexdigest()

with zipfile.ZipFile(BASE) as src:
    names = [n for n in src.namelist() if not n.endswith("/")]
    assert not any(n in names for n in files), "workstation files already exist in base pack"
    before = {}
    with zipfile.ZipFile(NEW, "w", zipfile.ZIP_DEFLATED) as out:
        for n in names:
            b = src.read(n)
            if n == "pack.mcmeta":
                out.writestr(zipfile.ZipInfo(n, STAMP), meta, zipfile.ZIP_DEFLATED)
            else:
                before[n] = sha(b)
                out.writestr(src.getinfo(n), b, zipfile.ZIP_DEFLATED)
        for n, b in sorted(files.items()):
            out.writestr(zipfile.ZipInfo(n, STAMP), b, zipfile.ZIP_DEFLATED)

for n, b in files.items():
    p = ROOT / "pack" / n
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b)
(ROOT / "pack/pack.mcmeta").write_bytes(meta)

if PREVIEWS:
    pdir = ROOT / "previews/workstations"
    pdir.mkdir(parents=True, exist_ok=True)
    for fam in ("bakery", "smeltery", "carpentry", "masonry", "loom"):
        src_p = PREVIEWS / f"{fam}_stations_preview.png"
        if src_p.is_file():
            shutil.copyfile(src_p, pdir / f"{fam}.png")

with zipfile.ZipFile(NEW) as z:
    assert z.testzip() is None
    changed = sorted(n for n in before if sha(z.read(n)) != before[n])
    total = len(z.namelist())
assert changed == [], changed

data = NEW.read_bytes()
report = {
    "base": BASE.name,
    "pack": NEW.name,
    "entries": total,
    "added": len(files),
    "changed_from_base": changed,
    "bytes": len(data),
    "sha1": hashlib.sha1(data).hexdigest(),
}
(ROOT / "docs/validation-v2.26.0.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(json.dumps(report))

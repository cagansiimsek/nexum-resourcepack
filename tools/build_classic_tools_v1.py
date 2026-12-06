"""Nexum classic tool looks overlay pack v1.0.0 (2026-12-06, owner: players "were going to use it for going back to the old visuals
for less lag for ALL new tools").

A small pack the server sends only to players who switch the 3D tool looks off (/tool looks). It sits on top of the main pack and
points every 3D tool look (nexum:pickaxe_t1..t8, axe_t1..t4, sickle_t1..t4, hoe_t1..t5) back at the old plain model: the GrindCore
catalog models for the pickaxe, axe and sickle, the vanilla hoe of each Hoe Tier's material (hoe.yml: wooden, stone, iron, diamond,
netherite). No animation frames: a still model ignores the frame number. Nothing else is in the pack.
    python tools/build_classic_tools_v1.py
Writes only inside this folder: releases/Nexum-Classic-Tools-v1.0.0.zip, docs/validation-classic-tools-v1.0.0.json."""
from pathlib import Path
import hashlib, json, zipfile

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'releases/Nexum-Classic-Tools-v1.0.0.zip'
STAMP = (2026, 12, 6, 0, 0, 0)
META = {'pack': {'description': 'Nexum classic tool looks v1.0.0 | the old plain pickaxe, axe, sickle and hoe',
                 'pack_format': 46, 'supported_formats': [46, 75], 'min_format': [46, 0], 'max_format': [75, 0]}}
HOE = ['wooden_hoe', 'stone_hoe', 'iron_hoe', 'diamond_hoe', 'netherite_hoe']


def item(model):
    return {'hand_animation_on_swap': False, 'model': {'type': 'minecraft:model', 'model': model}}


files = {}
for t in range(1, 9):
    files[f'assets/nexum/items/pickaxe_t{t}.json'] = item('grindcore:item/mining_pickaxe')
for t in range(1, 5):
    files[f'assets/nexum/items/axe_t{t}.json'] = item('grindcore:item/forestry_axe')
    files[f'assets/nexum/items/sickle_t{t}.json'] = item('grindcore:item/foraging_sickle')
for t, material in enumerate(HOE, start=1):
    files[f'assets/nexum/items/hoe_t{t}.json'] = item('minecraft:item/' + material)
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as out:
    out.writestr(zipfile.ZipInfo('pack.mcmeta', STAMP), json.dumps(META, indent=2) + '\n', zipfile.ZIP_DEFLATED)
    for name in sorted(files):
        out.writestr(zipfile.ZipInfo(name, STAMP), json.dumps(files[name], indent=1) + '\n', zipfile.ZIP_DEFLATED)
data = OUT.read_bytes()
report = {'pack': OUT.name, 'entries': len(files) + 1, 'bytes': len(data), 'sha1': hashlib.sha1(data).hexdigest()}
(ROOT / 'docs/validation-classic-tools-v1.0.0.json').write_text(json.dumps(report, indent=2) + '\n', 'utf-8')
print(json.dumps(report))

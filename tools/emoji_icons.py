"""Menu icons of the chat emojis for /emojis (owner note 69, 2026-12-27: "/emojis shows paper instead of emojis").
Each chat emoji (12x12, textures/font/rank_badges/emoji-<code>.png) sits in the middle of a 16x16 item picture, so its pixels keep the
size of every other item in the slot. The item model of a code is nexum:emoji_<code> (EmojiMenu in GrindCore, base item PAPER).
    python3 -I tools/emoji_icons.py
Writes pack/assets/nexum/{items,models/item/emoji,textures/item/emoji}/ and previews/emoji-icons.png."""
from pathlib import Path
import json, sys

sys.dont_write_bytecode = True
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / 'pack/assets/nexum'
SIZE = 16


def main():
    art = sorted((BASE / 'textures/font/rank_badges').glob('emoji-*.png'))
    for folder in ('items', 'models/item/emoji', 'textures/item/emoji'):
        (BASE / folder).mkdir(parents=True, exist_ok=True)
    sheet = Image.new('RGBA', (9 * 54 + 6, (len(art) + 8) // 9 * 54 + 6), (198, 198, 198, 255))
    for i, path in enumerate(art):
        code = path.stem.removeprefix('emoji-')
        img = Image.open(path).convert('RGBA')
        icon = Image.new('RGBA', (SIZE, SIZE))
        icon.alpha_composite(img, ((SIZE - img.width) // 2, (SIZE - img.height) // 2))
        icon.save(BASE / f'textures/item/emoji/{code}.png')
        model = {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'nexum:item/emoji/{code}'}}
        (BASE / f'models/item/emoji/{code}.json').write_text(json.dumps(model, indent=2) + '\n')
        item = {'model': {'type': 'minecraft:model', 'model': f'nexum:item/emoji/{code}'}}
        (BASE / f'items/emoji_{code}.json').write_text(json.dumps(item, indent=2) + '\n')
        x, y = 6 + i % 9 * 54, 6 + i // 9 * 54
        sheet.paste((139, 139, 139, 255), (x, y, x + 48, y + 48))
        sheet.alpha_composite(icon.resize((48, 48), Image.NEAREST), (x, y))
    sheet.save(ROOT / 'previews/emoji-icons.png')


if __name__ == '__main__':
    main()

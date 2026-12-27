"""Grey "not built yet" icons of the five Town buildings for the /town menu (owner 2026-12-27: "a grayed out version for unbuilt ones").
Draws each building's own menu icon (towns.yml families.<id>.icon) as the game shows it in a slot, takes the colour out and fades it
like a drawing of something that is not there yet. Flat 64x64 pictures, so Java and Bedrock show the same.
    python3 -I tools/town_grey_icons.py <minecraft client jar>
Writes pack/assets/nexum/{items,models/item/town,textures/item/town}/ and previews/town-grey-icons.png."""
from pathlib import Path
import importlib.util, io, json, sys, zipfile

sys.dont_write_bytecode = True
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('build_bedrock', ROOT / 'tools/build_bedrock.py')
bb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bb)
ICONS = {'bakery': 'item/bread', 'smeltery': 'block/blast_furnace', 'carpentry': 'block/crafting_table', 'masonry': 'block/stonecutter',
         'loom_house': 'block/loom'}
SIZE = 64


class Vanilla:
    def __init__(self, jar):
        self.zip = zipfile.ZipFile(jar)

    def model(self, ref):
        return json.loads(self.zip.read(f"assets/minecraft/models/{ref.split(':')[-1]}.json"))

    def texture(self, ref):
        if not ref:
            return None
        img = Image.open(io.BytesIO(self.zip.read(f"assets/minecraft/textures/{ref.split(':')[-1]}.png"))).convert('RGBA')
        return img.crop((0, 0, img.width, img.width))  # an animated strip: the first frame


def drawn(jar, ref):
    """The icon in full colour, as large in its slot as the game draws it."""
    if ref.startswith('item/'):
        return jar.texture(ref).resize((SIZE, SIZE), Image.NEAREST)
    textures, elements, display, chain = {}, None, {}, []
    while ref:
        chain.append(jar.model(ref))
        ref = chain[-1].get('parent')
    for m in reversed(chain):
        textures.update(m.get('textures', {}))
        elements = m.get('elements', elements)
        display.update(m.get('display', {}))
    big = bb.render_3d(jar, textures, elements, display)
    big = big.crop(big.getbbox())
    # all four stand on a full 16 by 16 foot, turned 45 degrees: 16 * sqrt(2) wide, times the slot scale (0.625)
    k = 16 * 2 ** 0.5 * display['gui']['scale'][0] * SIZE / 16 / big.width
    small, out = big.resize((round(big.width * k), round(big.height * k)), Image.LANCZOS), Image.new('RGBA', (SIZE, SIZE))
    box = small.getbbox()
    # the picture is centred on what it shows; a block lower than a full one (the stonecutter) is nearly centred in the game as well
    out.alpha_composite(small.crop(box), ((SIZE - box[2] + box[0]) // 2, (SIZE - box[3] + box[1]) // 2))
    return out


def grey(img):
    """No colour, little contrast, a little see-through: clearly not the finished building, also for the two that are grey stone already."""
    out = Image.new('RGBA', img.size)
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = img.getpixel((x, y))
            if a:
                light = 0.3 * r + 0.59 * g + 0.11 * b
                v = round(70 + light * 0.55)
                out.putpixel((x, y), (v, v, v, a * 205 // 255))
    return out


def main(jar):
    jar, base = Vanilla(jar), ROOT / 'pack/assets/nexum'
    sheet = Image.new('RGBA', (len(ICONS) * 120 + 20, 260), (139, 139, 139, 255))
    for i, (family, ref) in enumerate(ICONS.items()):
        full = drawn(jar, ref)
        pale = grey(full)
        for folder in ('items', 'models/item/town', 'textures/item/town'):
            (base / folder).mkdir(parents=True, exist_ok=True)
        pale.save(base / f'textures/item/town/{family}_unbuilt.png')
        model = {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'nexum:item/town/{family}_unbuilt'}}
        (base / f'models/item/town/{family}_unbuilt.json').write_text(json.dumps(model, indent=2) + '\n')
        item = {'model': {'type': 'minecraft:model', 'model': f'nexum:item/town/{family}_unbuilt'}}
        (base / f'items/town_{family}_unbuilt.json').write_text(json.dumps(item, indent=2) + '\n')
        for row, img in enumerate((full, pale)):
            sheet.alpha_composite(img.resize((96, 96), Image.NEAREST), (20 + i * 120, 20 + row * 120))
    sheet.save(ROOT / 'previews/town-grey-icons.png')


if __name__ == '__main__':
    main(sys.argv[1])

"""Makes the pictures in textures/ again. They are in the repository, so nobody needs this to run the task.

    python tools/get_textures.py

Downloads five surfaces from Poly Haven (CC0), makes them smaller, and draws the meat itself. Needs pillow and numpy.
"""

import io
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

FOLDER = Path(__file__).resolve().parents[1] / "textures"
SOURCE = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{0}/{0}_{1}_1k.jpg"
SURFACES = {  # our name: the name at Poly Haven, pixels of the color (0: not used), pixels of the relief and of the roughness
    "floor": ("herringbone_parquet", 1024, 512),
    "oak": ("oak_veneer_01", 1024, 512),
    "tiles": ("long_white_tiles", 1024, 512),
    "plaster": ("beige_wall_001", 0, 512),
    "steel": ("blue_metal_plate", 0, 512),
}
MEAT = {  # the color of the meat, of its fat, and of the crust, and how much of it is crust
    "raw": ((128, 34, 34), (222, 176, 160), (100, 20, 24), 0.0),
    "rare": ((150, 74, 58), (206, 160, 128), (92, 46, 28), 0.3),
    "medium": ((122, 76, 46), (176, 128, 84), (66, 36, 20), 0.5),
    "well_done": ((96, 62, 38), (140, 98, 62), (48, 30, 19), 0.55),
    "burnt": ((20, 17, 16), (40, 34, 30), (8, 7, 7), 0.8),
}


def fetch(name, kind, size):
    request = urllib.request.Request(SOURCE.format(name, kind), headers={"User-Agent": "texture-download"})
    with urllib.request.urlopen(request, timeout=60) as page:
        return Image.open(io.BytesIO(page.read())).resize((size, size), Image.Resampling.LANCZOS)


def clouds(draw, size, across, along):
    """Smooth noise from 0 to 1 that repeats at the borders, with this many spots across and along."""
    small = (np.tile(draw.random((along, across)), (3, 3)) * 255).astype(np.uint8)
    wide = Image.fromarray(small).resize((3 * size, 3 * size), Image.Resampling.BICUBIC)
    return np.asarray(wide, float)[size:2 * size, size:2 * size] / 255


def mix(a, b, part):
    return a + (b - a) * part[..., None]


def meat(flesh, fat, crust, browned, size=512):
    """Meat with fibers and veins of fat. All stages have the same veins, so a steak stays the same steak while it cooks."""
    draw = np.random.default_rng(7)
    fiber = 0.6 * clouds(draw, size, 12, 90) + 0.4 * clouds(draw, size, 40, 160)
    bend = 0.6 * clouds(draw, size, 7, 9) + 0.4 * clouds(draw, size, 18, 22)
    veins = np.clip(1 - np.abs(bend - 0.5) / 0.022, 0, 1) * np.clip(3 * clouds(draw, size, 9, 9) - 1.1, 0, 1)
    patches = 0.55 * clouds(draw, size, 8, 8) + 0.45 * clouds(draw, size, 30, 30)
    picture = mix(np.array(flesh, float) * (0.78 + 0.44 * fiber[..., None]), np.array(fat, float), 0.85 * veins)
    if browned:
        picture = mix(picture, np.array(crust, float), np.clip((patches - (1 - browned)) / 0.18, 0, 1) * 0.85)
        stripe = np.abs((np.arange(size) / size * 8) % 1 - 0.5)  # where the ribs of the hob were, 15 mm apart
        picture = mix(picture, np.array(crust, float) * 0.7, np.tile(np.clip((0.17 - stripe) / 0.06, 0, 1), (size, 1)) * (0.55 + 0.35 * patches))
    return Image.fromarray(np.clip(picture, 0, 255).astype(np.uint8))


def main():
    FOLDER.mkdir(exist_ok=True)
    for name, (source, size, fine) in SURFACES.items():
        if size:
            fetch(source, "diff", size).convert("RGB").quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(FOLDER / f"{name}_color.png", optimize=True)
        fetch(source, "nor_gl", fine).convert("RGB").save(FOLDER / f"{name}_normal.png", optimize=True)
        fetch(source, "arm", fine).convert("RGB").quantize(256, dither=Image.Dither.NONE).save(FOLDER / f"{name}_orm.png", optimize=True)  # occlusion, roughness, metal
    for name, colors in MEAT.items():
        meat(*colors).quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(FOLDER / f"{name}_color.png", optimize=True)


if __name__ == "__main__":
    main()

"""Makes the pictures in textures/ again. They are in the repository, so nobody needs this to run the task.

    python tools/get_textures.py

Downloads six surfaces from Poly Haven (CC0), makes them smaller, and draws the two worn paints itself. Needs pillow and numpy.
"""

import io
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

FOLDER = Path(__file__).resolve().parents[1] / "textures"
SOURCE = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{0}/{0}_{1}_1k.jpg"
SURFACES = {  # our name: the name at Poly Haven, pixels of the color (0: not used), pixels of the relief and of the roughness
    "floor": ("concrete_floor_worn_001", 1024, 512),
    "brick": ("factory_brick", 1024, 1024),
    "coping": ("concrete_wall_008", 512, 512),
    "planks": ("hinoki_planks", 1024, 512),
    "board": ("plywood", 512, 512),
    "steel": ("blue_metal_plate", 0, 512),
}
PAINTS = {"yellow": (214, 158, 22), "green": (46, 140, 70)}


def fetch(name, kind, size):
    request = urllib.request.Request(SOURCE.format(name, kind), headers={"User-Agent": "texture-download"})
    with urllib.request.urlopen(request, timeout=60) as page:
        return Image.open(io.BytesIO(page.read())).resize((size, size), Image.Resampling.LANCZOS)


def clouds(draw, size, cells):
    """Smooth noise from 0 to 1 that repeats at the borders."""
    small = draw.random((cells, cells))
    wide = Image.fromarray((np.tile(small, (3, 3)) * 255).astype(np.uint8)).resize((3 * size, 3 * size), Image.Resampling.BICUBIC)
    return np.asarray(wide, float)[size:2 * size, size:2 * size] / 255


def paint(color, seed, size=512):
    """Paint on concrete or steel, chipped where three layers of noise meet."""
    draw = np.random.default_rng(seed)
    chips = 0.45 * clouds(draw, size, 6) + 0.35 * clouds(draw, size, 24) + 0.2 * clouds(draw, size, 96)
    bare = np.clip((chips - 0.71) / 0.03, 0, 1)[..., None]
    dirt = 0.78 + 0.22 * clouds(draw, size, 12) + 0.06 * (draw.random((size, size)) - 0.5)
    return Image.fromarray(np.clip((1 - bare) * np.array(color) * dirt[..., None] + bare * (92, 88, 82), 0, 255).astype(np.uint8))


def main():
    FOLDER.mkdir(exist_ok=True)
    for name, (source, size, fine) in SURFACES.items():
        if size:
            fetch(source, "diff", size).convert("RGB").quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(FOLDER / f"{name}_color.png", optimize=True)
        fetch(source, "nor_gl", fine).convert("RGB").save(FOLDER / f"{name}_normal.png", optimize=True)
        fetch(source, "arm", fine).convert("RGB").quantize(256, dither=Image.Dither.NONE).save(FOLDER / f"{name}_orm.png", optimize=True)  # occlusion, roughness, metal
    for seed, (name, color) in enumerate(PAINTS.items()):
        paint(color, seed).save(FOLDER / f"{name}_color.png", optimize=True)


if __name__ == "__main__":
    main()

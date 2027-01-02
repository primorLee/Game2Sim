"""Makes the pictures in textures/ again. They are in the repository, so nobody needs this to run the task.

    python tools/get_textures.py

Downloads five surfaces from Poly Haven (CC0), makes them smaller, and draws the meat, the skin of the faces, and the hair itself. Needs pillow and numpy.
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
    "raw": ((146, 44, 42), (232, 204, 180), (100, 20, 24), 0.0),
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
    """Meat with fibers, marbling, and a rim of fat along one long side. All stages have the same fat, so a steak stays the same steak while it
    cooks. A steak covers the middle of the picture, 55 x 30 mm to each side of 120 mm, and its rim of fat takes its color from the top."""
    draw = np.random.default_rng(7)
    fiber = 0.6 * clouds(draw, size, 12, 90) + 0.4 * clouds(draw, size, 40, 160)
    bend = 0.5 * clouds(draw, size, 9, 14) + 0.3 * clouds(draw, size, 22, 34) + 0.2 * clouds(draw, size, 60, 80)
    fine = 0.5 * clouds(draw, size, 24, 40) + 0.5 * clouds(draw, size, 50, 90)
    some = clouds(draw, size, 9, 9)
    veins = np.clip(1.25 - np.abs(bend - 0.5) / 0.022, 0, 1) * np.clip(4 * some - 1.1, 0, 1)
    veins = np.maximum(veins, 0.75 * np.clip(1.2 - np.abs(fine - 0.5) / 0.02, 0, 1) * np.clip(3.2 - 5 * some, 0, 1))
    patches = 0.55 * clouds(draw, size, 8, 8) + 0.45 * clouds(draw, size, 30, 30)
    down = np.arange(size)[:, None] / size * 120 - 30  # mm from the side with the rim
    rim = 5.0 + 5.0 * (clouds(draw, size, 7, 3) - 0.5) + 1.2 * (clouds(draw, size, 30, 30) - 0.5)
    part = np.maximum(0.9 * veins, np.clip((rim - down) / 0.9 + 0.5, 0, 1))
    picture = mix(np.array(flesh, float) * (0.78 + 0.44 * fiber[..., None]), np.array(fat, float) * (0.9 + 0.14 * patches[..., None]), part)
    if browned:
        picture = mix(picture, np.array(crust, float), np.clip((patches - (1 - browned)) / 0.18, 0, 1) * 0.85)
        stripe = np.abs((np.arange(size) / size * 8) % 1 - 0.5)  # where the ribs of the hob were, 15 mm apart
        picture = mix(picture, np.array(crust, float) * 0.7, np.tile(np.clip((0.17 - stripe) / 0.06, 0, 1), (size, 1)) * (0.55 + 0.35 * patches))
    return Image.fromarray(np.clip(picture, 0, 255).astype(np.uint8))


def face(size=1024):
    """What makes skin uneven, as a picture around the head that is multiplied with the color of the skin: redder cheeks, nose, and lips, darker
    lids, pores. Left to right once around from the back, top to bottom 214 mm."""
    draw = np.random.default_rng(3)
    turn = (np.arange(size) / size - 0.5)[None] * 2 * np.pi
    z = 107 - np.arange(size)[:, None] / size * 214
    y = np.abs(73 * np.sqrt(np.clip(1 - (z / 107) ** 2, 0, 1)) * np.sin(turn))
    front = np.clip(3 * np.cos(turn), 0, 1)

    def spot(at, wide, height, high):
        return front * np.exp(-((y - at) / wide) ** 2 - ((z - height) / high) ** 2)

    picture = np.ones((size, size, 3)) * (0.93 + 0.1 * clouds(draw, size, 14, 10)[..., None]) * (0.96 + 0.06 * clouds(draw, size, 200, 160)[..., None])
    red = np.array((1.0, 0.72, 0.66))
    for part in (0.35 * spot(42, 15, -24, 14), 0.5 * spot(0, 13, -27, 9), 0.25 * spot(0, 16, -92, 9)):
        picture *= mix(np.ones(3), red, part)
    picture *= mix(np.ones(3), np.array((0.72, 0.6, 0.6)), 0.55 * spot(31, 15, 4, 11))
    across = np.clip(1 - (y / 25) ** 2, 0, 1)
    upper = np.clip((-63 + 9.5e-3 * y ** 2 + 9.0 * across ** 0.6 - 1.6 * np.exp(-(y / 3.5) ** 2) - z) / 1.2 + 0.5, 0, 1)
    lower = np.clip((z + 63 - 8e-3 * y ** 2 + 11.5 * across ** 0.6) / 1.4 + 0.5, 0, 1)
    lips = front * upper * lower * (y < 25)
    picture *= mix(np.ones(3), np.array((0.8, 0.56, 0.55)), 0.7 * lips)
    picture *= mix(np.ones(3), np.array((0.35, 0.2, 0.2)), front * np.exp(-((z + 63.2 - 11e-3 * y ** 2) / 0.8) ** 2) * np.clip((26 - y) / 3, 0, 1))
    picture *= mix(np.ones(3), np.array((0.3, 0.18, 0.15)), 0.8 * spot(6.5, 3, -36, 1.8))  # the nostrils
    return Image.fromarray(np.clip(picture * 255, 0, 255).astype(np.uint8))


def strands(size=512):
    """Strands of hair from top to bottom, in grey. The material gives the color."""
    draw = np.random.default_rng(5)
    light = 0.35 * clouds(draw, size, 24, 2) + 0.35 * clouds(draw, size, 90, 3) + 0.3 * clouds(draw, size, 220, 4)
    return Image.fromarray(np.clip(255 * (0.68 + 1.0 * (light - 0.5)), 60, 255).astype(np.uint8)).convert("RGB")


def main():
    FOLDER.mkdir(exist_ok=True)
    for name, (source, size, fine) in SURFACES.items():
        if size:
            fetch(source, "diff", size).convert("RGB").quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(FOLDER / f"{name}_color.png", optimize=True)
        fetch(source, "nor_gl", fine).convert("RGB").save(FOLDER / f"{name}_normal.png", optimize=True)
        fetch(source, "arm", fine).convert("RGB").quantize(256, dither=Image.Dither.NONE).save(FOLDER / f"{name}_orm.png", optimize=True)  # occlusion, roughness, metal
    for name, colors in MEAT.items():
        meat(*colors).quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(FOLDER / f"{name}_color.png", optimize=True)
    face().quantize(256, dither=Image.Dither.FLOYDSTEINBERG).save(FOLDER / "face_color.png", optimize=True)
    strands().quantize(256).save(FOLDER / "strands_color.png", optimize=True)


if __name__ == "__main__":
    main()

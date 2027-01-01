"""Regenerate the four original surface maps in env/assets/generated.

    python tools/make_textures.py --out env/assets/generated

Uses only NumPy and Pillow. Deterministic: changing the seed changes the
surface statistics but never the benchmark layout or physics.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def noise(rng, size, octaves=(8, 24, 64, 180), weights=(0.45, 0.30, 0.17, 0.08)):
    value = np.zeros((size, size), float)
    for cells, weight in zip(octaves, weights):
        layer = rng.random((cells, cells))
        image = Image.fromarray(np.uint8(layer * 255)).resize((size, size), Image.Resampling.BICUBIC)
        value += np.asarray(image) / 255.0 * weight
    return value


def save(array, path):
    Image.fromarray(np.uint8(np.clip(array, 0, 255))).save(path, optimize=True)


def make(out, seed=42371):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    # Poured terrazzo floor: 1024 px, four panels, restrained aggregate chips and seams.
    size = 1024
    base = np.zeros((size, size, 3)); n = noise(rng, size); fine = rng.normal(0, 4, (size, size))
    for c, value in enumerate((112, 128, 126)):
        base[:, :, c] = value + (n - 0.5) * 26 + fine
    floor = Image.fromarray(np.uint8(np.clip(base, 0, 255))); draw = ImageDraw.Draw(floor, "RGBA")
    for _ in range(1800):
        x, y = rng.integers(0, size, 2); r = int(rng.integers(1, 4))
        col = tuple(int(v) for v in rng.choice([70, 95, 150, 170], 3))
        draw.ellipse((x - r, y - r, x + r, y + r), fill=col + (int(rng.integers(25, 90)),))
    for k in range(5):
        p = k * size // 4
        draw.line((p, 0, p, size), fill=(40, 54, 58, 150), width=4)
        draw.line((0, p, size, p), fill=(40, 54, 58, 150), width=4)
    floor = floor.filter(ImageFilter.GaussianBlur(0.45)); floor.save(out / "floor_tiles.png", optimize=True)

    # Glazed wall tile: 1024 px, eight-by-eight, soft lighting variation and a few foot scuffs.
    base = np.zeros((size, size, 3))
    wave = np.sin(np.linspace(0, 2 * np.pi, size))[None, :] * 10 + np.cos(np.linspace(0, np.pi, size))[:, None] * 8
    n = noise(rng, size) * 12
    for c, value in enumerate((205, 219, 210)):
        base[:, :, c] = value + (wave + n) * 0.55 + rng.normal(0, 1.3, (size, size))
    wall = Image.fromarray(np.uint8(np.clip(base, 0, 255))); draw = ImageDraw.Draw(wall, "RGBA")
    for k in range(9):
        p = k * size // 8
        draw.line((p, 0, p, size), fill=(112, 132, 130, 180), width=5)
        draw.line((0, p, size, p), fill=(112, 132, 130, 180), width=5)
        draw.line((p + 3, 0, p + 3, size), fill=(235, 244, 234, 120), width=2)
        draw.line((0, p + 3, size, p + 3), fill=(235, 244, 234, 120), width=2)
    for _ in range(80):
        x = int(rng.integers(0, size)); y = int(rng.integers(size // 2, size)); ln = int(rng.integers(3, 18))
        draw.line((x, y, x + ln, y + int(rng.integers(-3, 4))), fill=(70, 85, 88, int(rng.integers(15, 45))), width=1)
    wall.filter(ImageFilter.GaussianBlur(0.35)).save(out / "wall_tiles.png", optimize=True)

    # Brushed stainless steel, 512 px.
    size = 512; base = np.zeros((size, size, 3)); streak = rng.normal(0, 1, (size, 1))
    for c, value in enumerate((166, 181, 184)):
        base[:, :, c] = value + streak * 7 + rng.normal(0, 2, (size, size)) + np.sin(np.linspace(0, 28 * np.pi, size))[None, :] * 2.4
    Image.fromarray(np.uint8(np.clip(base, 0, 255))).filter(ImageFilter.GaussianBlur(0.35)).save(out / "brushed_steel.png", optimize=True)

    # Teal powder-coated cabinet paint, 512 px.
    base = np.zeros((size, size, 3)); n = noise(rng, size, (10, 30, 90))
    for c, value in enumerate((26, 102, 106)):
        base[:, :, c] = value + (n - 0.5) * 24 + rng.normal(0, 1.6, (size, size))
    Image.fromarray(np.uint8(np.clip(base, 0, 255))).filter(ImageFilter.GaussianBlur(0.4)).save(out / "teal_paint.png", optimize=True)
    print(f"wrote four original textures to {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="env/assets/generated", type=Path)
    parser.add_argument("--seed", type=int, default=42371)
    args = parser.parse_args()
    make(args.out, args.seed)

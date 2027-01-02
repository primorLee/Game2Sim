"""Textures made by code, so that the task needs no downloaded pictures: concrete, brick, plaster, steel, wood, pegboard, cast iron, cabinet paint.

Written once as PNG files into downloads/generated/, which git ignores. Only the cameras see them.
Needs numpy. Every texture comes from a fixed seed, so it is the same on every machine.
"""

import struct
import zlib
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "downloads" / "generated"
SIZE = 512


def png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\0" + rgb[y].astype(np.uint8).tobytes() for y in range(h))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def noise(rng, scale, size=SIZE):
    """Smooth value noise, summed over octaves, in [0, 1]. It tiles, because it wraps around."""
    out = np.zeros((size, size))
    amp, total = 1.0, 0.0
    cells = scale
    while cells <= size // 2:
        grid = rng.random((cells, cells))
        rep = size // cells
        big = np.kron(grid, np.ones((rep, rep)))
        for axis in (0, 1):  # a cheap blur that wraps
            big = sum(np.roll(big, s, axis=axis) for s in range(-rep // 2, rep // 2 + 1)) / (rep + 1)
        out += amp * big
        total += amp
        amp *= 0.5
        cells *= 2
    out /= total
    return (out - out.min()) / (np.ptp(out) or 1)


def tint(values, dark, light):
    dark, light = np.array(dark, float), np.array(light, float)
    return values[..., None] * (light - dark) + dark


def make_all():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2027)
    made = {}
    # concrete floor: grey, with blotches, fine grit, and saw cuts every 256 px
    c = tint(0.6 * noise(rng, 8) + 0.25 * noise(rng, 64) + 0.15 * rng.random((SIZE, SIZE)), (118, 116, 110), (168, 165, 158))
    cut = (np.arange(SIZE) % 256) < 2
    c[cut, :] *= 0.7
    c[:, cut] *= 0.7
    made["concrete"] = c
    # brick: running bond of 128 x 48 px bricks with mortar of 5 px, each brick its own shade
    b = np.zeros((SIZE, SIZE, 3))
    rows = SIZE // 48 + 1
    shade = rng.random((rows, SIZE // 128 + 2))
    for r in range(rows):
        off = 64 if r % 2 else 0
        for k in range(-1, SIZE // 128 + 1):
            x0 = k * 128 + off
            v = shade[r, k + 1]
            b[r * 48:(r + 1) * 48, max(0, x0):max(0, x0 + 128)] = (140 + 40 * v, 68 + 20 * v, 52 + 14 * v)
    b *= (0.85 + 0.25 * noise(rng, 32))[..., None]
    for r in range(rows):
        b[r * 48:r * 48 + 5, :] = (185, 178, 165)
        off = 64 if r % 2 else 0
        for k in range(-1, SIZE // 128 + 2):
            x0 = k * 128 + off
            if 0 <= x0 < SIZE:
                b[r * 48:(r + 1) * 48, x0:x0 + 5] = (185, 178, 165)
    made["brick"] = b[:SIZE, :SIZE]
    # plaster: off-white with a soft mottle
    made["plaster"] = tint(0.7 + 0.3 * noise(rng, 16), (200, 198, 190), (228, 226, 220))
    # brushed steel: fine streaks along x
    streak = np.repeat(rng.random((SIZE, 1)), SIZE, axis=1)
    made["steel"] = tint(0.5 * streak + 0.5 * noise(rng, 64), (150, 152, 155), (205, 207, 210))
    # wood of a workbench top: beech strips of 64 px with grain along x
    y = np.arange(SIZE)[:, None]
    gr = 0.5 + 0.5 * np.sin(y * 0.35 + 6 * noise(rng, 8))
    w = tint(0.6 * gr + 0.4 * noise(rng, 32), (150, 110, 70), (205, 165, 115))
    strip = rng.random(SIZE // 64)
    for k in range(SIZE // 64):
        w[k * 64:(k + 1) * 64] *= 0.9 + 0.15 * strip[k]
        w[k * 64:k * 64 + 2] *= 0.6
    made["wood"] = w
    # pegboard: brown hardboard with a hole every 32 px
    p = tint(0.7 + 0.3 * noise(rng, 32), (140, 105, 70), (170, 132, 92))
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    holes = ((yy % 32 - 16) ** 2 + (xx % 32 - 16) ** 2) < 16
    p[holes] = (40, 32, 25)
    made["pegboard"] = p
    # cast iron: nearly black, with a fine grain
    made["iron"] = tint(0.6 * noise(rng, 64) + 0.4 * rng.random((SIZE, SIZE)), (24, 24, 26), (58, 57, 56))
    # a painted steel cabinet, green grey, with the gaps of its doors
    k = tint(0.8 + 0.2 * noise(rng, 16), (52, 78, 62), (72, 102, 82))
    k[:, (np.arange(SIZE) % 256) < 4] = (25, 30, 28)
    made["cabinet"] = k
    paths = {}
    for name, img in made.items():
        path = OUT / f"{name}.png"
        png(path, np.clip(img, 0, 255))
        paths[name] = path
    return paths


def ensure():
    names = ("concrete", "brick", "plaster", "steel", "wood", "pegboard", "iron", "cabinet")
    paths = {name: OUT / f"{name}.png" for name in names}
    if not all(p.exists() for p in paths.values()):
        paths = make_all()
    return paths

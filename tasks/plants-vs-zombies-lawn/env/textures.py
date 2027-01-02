"""Textures made by code, so that the task needs no downloaded pictures: mown grass, patio pavers, brick, wood, soil,
terracotta, hedge leaves, and siding.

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
    x = np.arange(SIZE)
    # grass: blades as fine noise over patches; the mowing stripes come from two materials, see env/world.py
    blades = rng.random((SIZE, SIZE))
    made["grass"] = tint(0.45 * noise(rng, 16) + 0.25 * noise(rng, 64) + 0.30 * blades, (46, 92, 30), (112, 168, 64))
    made["grass_dark"] = tint(0.45 * noise(rng, 16) + 0.25 * noise(rng, 64) + 0.30 * blades, (36, 76, 24), (90, 142, 50))
    # patio pavers: 128 x 128 px grey concrete slabs with dark joints
    t = np.zeros((SIZE, SIZE, 3))
    shade = rng.random((SIZE // 128, SIZE // 128))
    for i in range(SIZE // 128):
        for j in range(SIZE // 128):
            k = shade[i, j]
            t[i * 128:(i + 1) * 128, j * 128:(j + 1) * 128] = (150 + 30 * k, 146 + 28 * k, 138 + 24 * k)
    t *= (0.82 + 0.3 * noise(rng, 64))[..., None]
    joint = (x % 128) < 4
    t[joint, :] = (80, 78, 74)
    t[:, joint] = (80, 78, 74)
    made["pavers"] = t
    # brick: 64 x 32 px bricks in running bond, with light mortar
    b = np.zeros((SIZE, SIZE, 3))
    tone = rng.random((SIZE // 32, SIZE // 64 + 1))
    for i in range(SIZE // 32):
        off = 32 * (i % 2)
        for j in range(SIZE // 64 + 1):
            k = tone[i, j]
            x0 = j * 64 - off
            b[i * 32:(i + 1) * 32, max(0, x0):max(0, x0 + 64)] = (140 + 40 * k, 62 + 18 * k, 44 + 12 * k)
    b *= (0.8 + 0.3 * noise(rng, 64))[..., None]
    b[(x % 32) < 4, :] = (185, 178, 165)
    for i in range(SIZE // 32):
        off = 32 * (i % 2)
        cols = ((x + off) % 64) < 4
        b[i * 32:(i + 1) * 32][:, cols] = (185, 178, 165)
    made["brick"] = b
    # weathered cedar boards, grain along x
    y = np.arange(SIZE)[:, None]
    gr = 0.5 + 0.5 * np.sin(y * 0.30 + 7 * noise(rng, 8))
    w = tint(0.6 * gr + 0.4 * noise(rng, 32), (110, 74, 44), (176, 128, 84))
    w[(x % 128) < 3, :] = (60, 40, 26)
    made["wood"] = w
    # garden soil
    made["soil"] = tint(0.5 * noise(rng, 32) + 0.5 * rng.random((SIZE, SIZE)), (40, 28, 18), (92, 66, 42))
    # terracotta
    made["terracotta"] = tint(0.7 * noise(rng, 32) + 0.3 * rng.random((SIZE, SIZE)), (150, 72, 40), (200, 110, 66))
    # hedge leaves
    made["hedge"] = tint(0.5 * noise(rng, 64) + 0.5 * rng.random((SIZE, SIZE)) ** 2, (20, 50, 18), (70, 120, 46))
    # painted siding of the upper floor: horizontal boards of 32 px
    sd = tint(0.85 + 0.15 * noise(rng, 16), (200, 206, 196), (226, 230, 222))
    sd[(x % 32) < 3, :] *= 0.7
    made["siding"] = sd
    paths = {}
    for name, img in made.items():
        path = OUT / f"{name}.png"
        png(path, np.clip(img, 0, 255))
        paths[name] = path
    return paths


NAMES = ("grass", "grass_dark", "pavers", "brick", "wood", "soil", "terracotta", "hedge", "siding")


def ensure():
    paths = {name: OUT / f"{name}.png" for name in NAMES}
    if not all(p.exists() for p in paths.values()):
        paths = make_all()
    return paths

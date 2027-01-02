"""Textures made by code, so that the task needs no downloaded pictures: paving slabs, ashlar stone, dark stone, moss, bronze, dark metal.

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
    # paving: worn sandstone slabs of 128 x 256 px, offset in every row, with dark joints
    t = np.zeros((SIZE, SIZE, 3))
    for i in range(SIZE // 128):
        off = 128 * (i % 2)
        for j in range(-1, SIZE // 256 + 1):
            k = rng.random()
            x0, x1 = max(0, j * 256 + off), min(SIZE, (j + 1) * 256 + off)
            if x0 < x1:
                t[i * 128:(i + 1) * 128, x0:x1] = (168 + 20 * k, 158 + 18 * k, 136 + 14 * k)
    t *= (0.8 + 0.3 * noise(rng, 32))[..., None]
    rows = (np.arange(SIZE) % 128) < 4
    t[rows, :] = (96, 90, 80)
    for i in range(SIZE // 128):
        off = 128 * (i % 2)
        for x in range(off % 256, SIZE, 256):
            t[i * 128:(i + 1) * 128, x:x + 4] = (96, 90, 80)
    made["paving"] = t
    # stone: ashlar blocks of 256 x 128 px in a running bond, pale limestone
    s = tint(0.6 + 0.4 * noise(rng, 16), (170, 160, 140), (206, 196, 176))
    s *= (0.9 + 0.15 * noise(rng, 64))[..., None]
    s[(np.arange(SIZE) % 128) < 5, :] = (120, 112, 98)
    for i in range(SIZE // 128):
        for x in range(128 * (i % 2), SIZE, 256):
            s[i * 128:(i + 1) * 128, x:x + 5] = (120, 112, 98)
    made["stone"] = s
    # dark stone of the ruined block and the pedestals
    made["darkstone"] = tint(0.5 * noise(rng, 16) + 0.5 * noise(rng, 64), (88, 82, 74), (140, 132, 118))
    # moss and grass in the cracks
    made["moss"] = tint(0.6 * noise(rng, 64) + 0.4 * rng.random((SIZE, SIZE)), (52, 70, 34), (104, 124, 60))
    # bronze of the emitter and the receivers: streaks of patina
    made["bronze"] = tint(0.7 * noise(rng, 32) + 0.3 * rng.random((SIZE, SIZE)), (92, 64, 34), (150, 112, 64))
    # brushed dark metal of the connectors
    streak = np.repeat(rng.random((SIZE, 1)), SIZE, axis=1)
    made["metal"] = tint(0.5 * streak + 0.5 * noise(rng, 64), (44, 46, 50), (86, 88, 94))
    paths = {}
    for name, img in made.items():
        path = OUT / f"{name}.png"
        png(path, np.clip(img, 0, 255))
        paths[name] = path
    return paths


def ensure():
    names = ("paving", "stone", "darkstone", "moss", "bronze", "metal")
    paths = {name: OUT / f"{name}.png" for name in names}
    if not all(p.exists() for p in paths.values()):
        paths = make_all()
    return paths

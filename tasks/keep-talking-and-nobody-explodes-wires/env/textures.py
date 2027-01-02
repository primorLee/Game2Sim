"""Textures made by code, so that the task needs no downloaded pictures: concrete floor, painted block wall, bench wood,
steel, the bomb casing, pegboard, cabinet enamel, module panels.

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
    i = np.arange(SIZE)
    # sealed concrete floor: mottled grey with fine speckles and a saw cut joint
    c = tint(0.65 * noise(rng, 8) + 0.35 * noise(rng, 64), (118, 117, 112), (160, 158, 151))
    c += (rng.random((SIZE, SIZE)) - 0.5)[..., None] * 18
    c[(i % 512) < 3, :] = (90, 89, 86)
    made["concrete"] = c
    # painted concrete block wall: blocks of 256 x 128 px, offset every row, mortar joints
    b = tint(0.75 + 0.25 * noise(rng, 32), (196, 198, 190), (226, 228, 220))
    mortar = (176, 176, 170)
    b[(i % 128) < 5, :] = mortar
    for r in range(SIZE // 128):
        off = 0 if r % 2 == 0 else 128
        cols = ((i + off) % 256) < 5
        b[r * 128:(r + 1) * 128][:, cols] = mortar
    made["block"] = b
    # wood of a workbench top: grain along x, with laminated strips
    y = i[:, None]
    gr = 0.5 + 0.5 * np.sin(y * 0.3 + 7 * noise(rng, 8))
    w = tint(0.6 * gr + 0.4 * noise(rng, 32), (128, 92, 56), (190, 148, 98))
    w[(i % 64) < 2, :] *= 0.75
    made["wood"] = w
    # brushed steel
    streak = np.repeat(rng.random((SIZE, 1)), SIZE, axis=1)
    made["steel"] = tint(0.5 * streak + 0.5 * noise(rng, 64), (140, 142, 146), (200, 202, 206))
    # the bomb casing: dark olive grey, textured paint
    made["casing"] = tint(0.5 * noise(rng, 64) + 0.5 * rng.random((SIZE, SIZE)), (38, 41, 36), (66, 70, 62))
    # pegboard: hardboard with a grid of holes
    p = tint(0.7 + 0.3 * noise(rng, 16), (150, 118, 80), (184, 150, 106))
    yy, xx = np.meshgrid(i, i, indexing="ij")
    holes = ((yy % 32 - 16) ** 2 + (xx % 32 - 16) ** 2) < 16
    p[holes] = (40, 32, 24)
    made["pegboard"] = p
    # tool cabinet: red enamel
    made["cabinet"] = tint(0.8 + 0.2 * noise(rng, 16), (140, 20, 14), (178, 32, 22))
    # module panels: bead blasted aluminium
    made["panel"] = tint(0.5 * noise(rng, 64) + 0.5 * rng.random((SIZE, SIZE)), (100, 102, 104), (136, 138, 140))
    paths = {}
    for name, img in made.items():
        path = OUT / f"{name}.png"
        png(path, np.clip(img, 0, 255))
        paths[name] = path
    return paths


NAMES = ("concrete", "block", "wood", "steel", "casing", "pegboard", "cabinet", "panel")


def ensure():
    paths = {name: OUT / f"{name}.png" for name in NAMES}
    if not all(p.exists() for p in paths.values()):
        paths = make_all()
    return paths

"""Textures made by code, so that the task needs no downloaded pictures: parquet, plaster, oak, cork, turf, lettering, town plans, and the view from the windows.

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


# capital letters and digits of 5 by 7 dots, one number of 5 bits per row, drawn for this task
FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17), "B": (30, 17, 17, 30, 17, 17, 30), "C": (14, 17, 16, 16, 16, 17, 14), "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31), "H": (17, 17, 17, 31, 17, 17, 17), "I": (14, 4, 4, 4, 4, 4, 14), "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31), "N": (17, 25, 21, 21, 19, 17, 17), "O": (14, 17, 17, 17, 17, 17, 14), "P": (30, 17, 17, 30, 16, 16, 16),
    "R": (30, 17, 17, 30, 20, 18, 17), "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4), "U": (17, 17, 17, 17, 17, 17, 14),
    "X": (17, 17, 10, 4, 10, 17, 17), "1": (4, 12, 4, 4, 4, 4, 14), "2": (14, 17, 1, 2, 4, 8, 31), "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2), "5": (31, 16, 30, 1, 1, 17, 14), " ": (0,) * 7,
}
FONT.update({"W": (17, 17, 17, 21, 21, 21, 10), "Y": (17, 17, 10, 4, 4, 4, 4), "F": (31, 16, 16, 30, 16, 16, 16), "G": (14, 17, 16, 23, 17, 17, 14), "M": (17, 27, 21, 21, 17, 17, 17)})
SIGNS = {"sign_deal": "DEAL", "sign_start": "START", "sign_supply": "SUPPLY", "sign_1": "1", "sign_2": "2", "sign_3": "3", "sign_4": "4", "sign_5": "5",
         "sign_office": "TOWN PLANNING"}
PLANS = 4          # town plans on paper and as blueprints
VIEWS = 3          # one picture for each window


def lettering(text, fore, back, dot=12):
    """A sign: the text in dots, with a margin of two dots."""
    h, w = 11, 6 * len(text) + 3
    img = np.zeros((h, w), bool)
    for k, ch in enumerate(text):
        for r, bits in enumerate(FONT[ch]):
            for c in range(5):
                img[r + 2, 6 * k + 2 + c] = bool(bits >> (4 - c) & 1)
    big = np.kron(img, np.ones((dot, dot), bool))
    return np.where(big[..., None], np.array(fore, float), np.array(back, float))


def town_plan(rng, blue):
    """An invented town plan: streets, blocks of houses, a river, and a park, as lines on white or blue paper."""
    h, w = 384, 512
    paper, ink = ((34, 78, 142), (225, 235, 250)) if blue else ((240, 234, 218), (70, 72, 80))
    img = np.zeros((h, w, 3))
    img[:] = paper
    yy, xx = np.mgrid[0:h, 0:w]
    xs, ys = [28], [28]
    while xs[-1] < w - 90:
        xs.append(xs[-1] + int(rng.integers(48, 86)))
    while ys[-1] < h - 90:
        ys.append(ys[-1] + int(rng.integers(44, 74)))
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            x, y = x0 + 7, y0 + 7
            if rng.random() < 0.14:         # a park with trees
                if not blue:
                    img[y:y1 - 6, x:x1 - 6] = (190, 212, 160)
                for _ in range(9):
                    cx, cy = rng.integers(x + 5, x1 - 9), rng.integers(y + 5, y1 - 9)
                    img[np.abs(np.hypot(xx - cx, yy - cy) - 4) < 1.0] = ink
                continue
            while x < x1 - 20:
                hw, hh = int(rng.integers(12, 22)), int(rng.integers(12, max(13, y1 - y0 - 18)))
                hw = min(hw, x1 - 8 - x)
                img[y:y + hh, x:x + hw] = ink
                img[y + 2:y + hh - 2, x + 2:x + hw - 2] = (60, 108, 172) if blue else (222, 196, 160)
                x += hw + 5
    river = 0.5 * h + 46 * np.sin(np.arange(w) / 70.0 + rng.random() * 6) + 26 * np.sin(np.arange(w) / 31.0)
    dist = np.abs(yy - river[None, :])
    img[dist < 13] = (22, 56, 112) if blue else (150, 190, 215)
    img[(dist >= 13) & (dist < 15)] = ink
    for m in (10, 14):
        img[m:m + 1, m:-m] = img[-m - 1:-m, m:-m] = ink
        img[m:-m, m:m + 1] = img[m:-m, -m - 1:-m] = ink
    return img


def view(rng):
    """What a window shows: a morning sky with soft clouds, two rows of hills, and the roofs of a small town."""
    h, w = 512, 512
    yy, xx = np.mgrid[0:h, 0:w]
    img = tint(yy / h, (120, 172, 220), (236, 236, 226))
    cloud = np.clip(noise(rng, 4) * 1.9 - 1.0, 0, 1)[..., None] * np.clip(1 - yy / 300, 0, 1)[..., None]
    img = img * (1 - cloud) + 252 * cloud
    for base, amp, dark, light in ((300, 42, (128, 158, 166), (150, 178, 180)), (350, 34, (92, 134, 92), (126, 164, 106)), (420, 16, (92, 142, 66), (136, 178, 88))):
        edge = base + amp * np.sin(np.arange(w) / w * 2 * np.pi * rng.integers(1, 3) + rng.random() * 6) + 0.4 * amp * np.sin(np.arange(w) / w * 2 * np.pi * 5)
        hill = yy > edge[None, :]
        img[hill] = tint(noise(rng, 32), dark, light)[hill]
    for _ in range(26):
        x, y, a = int(rng.integers(0, w - 30)), int(rng.integers(372, 470)), int(rng.integers(12, 24))
        img[y:y + a, x:x + a + 4] = np.array((232, 222, 200)) - rng.integers(0, 30)
        for k in range(a // 2 + 2):
            img[y - k - 1, max(0, x - 2 + k):x + a + 6 - k] = (176, 82, 58)
        img[y + a // 2:y + a // 2 + 4, x + 4:x + 8] = (90, 100, 120)
    return img


def make_all():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2027)
    made = {}
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    # parquet: planks of 64 px, each shifted against the one beside it, with grain along the plank
    plank = xx // 64
    shift = (plank * 167) % SIZE
    part = ((yy + shift) % SIZE) // 256
    shade = rng.random((SIZE // 64, 2))[plank, part]
    grain = np.repeat(rng.random((1, SIZE)), SIZE, axis=0)
    t = tint(0.45 * shade + 0.25 * grain + 0.30 * noise(rng, 16), (122, 84, 50), (192, 146, 98))
    t[(xx % 64 < 2) | (((yy + shift) % 256) < 2)] = (84, 56, 34)
    made["floor"] = t
    made["wall"] = tint(0.6 * noise(rng, 32) + 0.4 * rng.random((SIZE, SIZE)), (212, 208, 194), (232, 229, 218))
    streak = np.repeat(rng.random((SIZE, 1)), SIZE, axis=1)
    made["steel"] = tint(0.5 * streak + 0.5 * noise(rng, 64), (150, 152, 155), (205, 207, 210))
    y = np.arange(SIZE)[:, None]
    gr = 0.5 + 0.5 * np.sin(2 * np.pi * y * 14 / SIZE + 5 * noise(rng, 4))
    made["oak"] = tint(0.45 * gr + 0.55 * noise(rng, 32), (166, 124, 80), (208, 168, 118))
    made["cabinet"] = tint(0.7 * noise(rng, 64) + 0.3 * rng.random((SIZE, SIZE)), (64, 88, 86), (86, 112, 108))
    made["board"] = tint(0.5 * noise(rng, 64) + 0.5 * rng.random((SIZE, SIZE)), (214, 204, 176), (232, 224, 200))
    speck = rng.random((SIZE, SIZE))
    made["grassland"] = tint(0.5 * noise(rng, 16) + 0.5 * speck, (84, 122, 56), (140, 172, 88))
    c = tint(0.5 * noise(rng, 64) + 0.5 * rng.random((SIZE, SIZE)), (146, 104, 66), (194, 148, 100))
    c[speck > 0.97] = (96, 62, 38)
    made["cork"] = c
    for name, text in SIGNS.items():
        made[name] = lettering(text, (52, 58, 66), (238, 234, 222))
    for k in range(PLANS):
        made[f"plan_{k}"] = town_plan(rng, blue=k % 2 == 0)
    for k in range(VIEWS):
        made[f"view_{k}"] = view(rng)
    paths = {}
    for name, img in made.items():
        path = OUT / f"{name}.png"
        png(path, np.clip(img, 0, 255))
        paths[name] = path
    return paths


def ensure():
    names = ["floor", "wall", "steel", "oak", "cabinet", "board", "grassland", "cork", *SIGNS, *(f"plan_{k}" for k in range(PLANS)), *(f"view_{k}" for k in range(VIEWS))]
    paths = {name: OUT / f"{name}.png" for name in names}
    if not all(p.exists() for p in paths.values()):
        paths = make_all()
    return paths

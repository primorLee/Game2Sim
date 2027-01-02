"""Textures made by code, so that the task needs no downloaded pictures: carpet, brick, steel, wood, laminate, lettering, and the screens of the cabinets.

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
SIGNS = {"sign_hold": "HOLD", "sign_start": "START", "sign_next": "NEXT", "sign_title": "BLOCK TABLE", "sign_1": "1", "sign_2": "2", "sign_3": "3",
         "sign_4": "4", "sign_5": "5", "sign_hall": "PIXEL HALL"}
SCREENS = 4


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


def screen(rng):
    """An invented game on a dark screen: stars, rows of small symmetric figures, one figure below, and scan lines."""
    img = np.zeros((192, 256, 3))
    img[:] = (8, 8, 24)
    for _ in range(90):
        img[rng.integers(192), rng.integers(256)] = rng.integers(120, 255)
    for row in range(3):
        half = rng.random((8, 4)) > 0.45
        figure = np.kron(np.hstack([half, half[:, ::-1]]), np.ones((2, 2), bool))
        colour = rng.integers(90, 256, 3)
        for col in range(7):
            y, x = 24 + 30 * row, 16 + 33 * col
            if rng.random() > 0.15:
                img[y:y + 16, x:x + 16][figure] = colour
    x = int(rng.integers(40, 200))
    img[164:172, x:x + 24] = (90, 230, 120)
    img[156:164, x + 8:x + 16] = (90, 230, 120)
    img[120:150, x + 11:x + 13] = (255, 240, 120)
    img[::3] *= 0.7
    return np.kron(img, np.ones((2, 2, 1)))


def make_all():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2027)
    made = {}
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    # carpet: dark blue pile with scattered bright triangles, rings, and bars, as in many arcades
    t = tint(0.5 * noise(rng, 64) + 0.5 * rng.random((SIZE, SIZE)), (20, 18, 44), (40, 36, 74))
    for k in range(34):
        cx, cy, size = rng.integers(SIZE), rng.integers(SIZE), rng.integers(12, 30)
        dx, dy = (xx - cx + SIZE // 2) % SIZE - SIZE // 2, (yy - cy + SIZE // 2) % SIZE - SIZE // 2
        a = rng.random() * 6.3
        u, v = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
        mark = [(np.abs(np.hypot(u, v) - size * 0.7) < 3), (np.abs(v) < 3) & (np.abs(u) < size), (v > -size / 2) & (v < size - 2 * np.abs(u))][k % 3]
        t[mark] = 0.55 * np.array([(230, 60, 130), (40, 190, 210), (240, 190, 50)][(k // 3) % 3]) + 0.45 * t[mark]
    made["carpet"] = t
    # brick, painted dark: courses of 32 px, every other one shifted by half a brick
    shade = rng.random((SIZE // 32, SIZE // 64))
    row, col = yy // 32, ((xx + 32 * ((yy // 32) % 2)) % SIZE) // 64
    w = tint(0.5 * shade[row, col] + 0.5 * noise(rng, 32), (62, 54, 84), (98, 86, 124))
    w[(yy % 32 < 3) | ((xx + 32 * ((yy // 32) % 2)) % 64 < 3)] = (44, 40, 58)
    made["wall"] = w
    streak = np.repeat(rng.random((SIZE, 1)), SIZE, axis=1)
    made["steel"] = tint(0.5 * streak + 0.5 * noise(rng, 64), (150, 152, 155), (205, 207, 210))
    y = np.arange(SIZE)[:, None]
    gr = 0.5 + 0.5 * np.sin(y * 0.35 + 6 * noise(rng, 8))
    made["wood"] = tint(0.6 * gr + 0.4 * noise(rng, 32), (96, 62, 38), (150, 104, 66))
    made["panel"] = tint(0.6 * noise(rng, 64) + 0.4 * rng.random((SIZE, SIZE)), (32, 35, 46), (56, 60, 74))
    made["laminate"] = tint(0.7 * noise(rng, 32) + 0.3 * rng.random((SIZE, SIZE)), (38, 41, 54), (64, 69, 86))
    made["well"] = tint(0.5 * noise(rng, 64) + 0.5 * rng.random((SIZE, SIZE)), (10, 10, 18), (22, 22, 34))
    for name, text in SIGNS.items():
        made[name] = lettering(text, (255, 240, 200), (26, 20, 60) if name in ("sign_title", "sign_hall") else (20, 21, 28))
    for k in range(SCREENS):
        made[f"screen_{k}"] = screen(rng)
    paths = {}
    for name, img in made.items():
        path = OUT / f"{name}.png"
        png(path, np.clip(img, 0, 255))
        paths[name] = path
    return paths


def ensure():
    names = ["carpet", "wall", "steel", "wood", "panel", "laminate", "well", *SIGNS, *(f"screen_{k}" for k in range(SCREENS))]
    paths = {name: OUT / f"{name}.png" for name in names}
    if not all(p.exists() for p in paths.values()):
        paths = make_all()
    return paths

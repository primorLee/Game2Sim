"""Textures made by code, so that the task needs no downloaded pictures: the deck plate of the floor, wall panels,
steel, hazard stripes, machine paint, dark iron, the three signs of the receptacles (letters from a small bitmap font
below), and one texture for each labelled part.

Written once as PNG files into downloads/generated/, which git ignores. Only the cameras see them.
Needs numpy. Every texture comes from a fixed seed, so it is the same on every machine.
"""

import struct
import zlib
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "downloads" / "generated"
SIZE = 512
VERSION = "2"      # change it to make the files again

# a 5 x 7 bitmap font, only the letters that the signs and labels need
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    " ": ["00000"] * 7,
}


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


def text(img, words, y0, x0, cell, color):
    """Writes `words` in the bitmap font into img, each pixel of the font a square of `cell` pixels."""
    x = x0
    for ch in words:
        rows = FONT[ch]
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    img[y0 + r * cell:y0 + (r + 1) * cell, x + c * cell:x + (c + 1) * cell] = color
        x += 6 * cell


def centred(img, words, cell, color, y=None):
    h, w, _ = img.shape
    width = len(words) * 6 * cell - cell
    text(img, words, (h - 7 * cell) // 2 if y is None else y, (w - width) // 2, cell, color)


def make_all():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2027)
    made = {}
    # deck plate: grey steel with the raised diamond pattern of a tread plate, and worn patches
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    d1 = ((xx + yy) % 64 < 6) & ((xx // 32 + yy // 32) % 2 == 0)
    d2 = ((xx - yy) % 64 < 6) & ((xx // 32 + yy // 32) % 2 == 1)
    base = tint(0.6 * noise(rng, 16) + 0.4 * noise(rng, 64), (70, 72, 74), (120, 122, 124))
    base[d1 | d2] *= 1.35
    made["deck"] = base
    # wall panels: painted steel, large panels with seams and rivets
    w = tint(0.7 + 0.3 * noise(rng, 8), (96, 104, 108), (132, 140, 144))
    seam = (np.arange(SIZE) % 256) < 4
    w[seam, :] = (50, 54, 56)
    w[:, seam] = (50, 54, 56)
    rivet = ((xx % 64 - 32) ** 2 + (yy % 256 - 12) ** 2 < 16)
    w[rivet] = (170, 175, 178)
    made["wall"] = w
    # brushed steel: fine streaks along x
    streak = np.repeat(rng.random((SIZE, 1)), SIZE, axis=1)
    made["steel"] = tint(0.5 * streak + 0.5 * noise(rng, 64), (120, 123, 127), (185, 188, 192))
    # hazard stripes: yellow and black at 45 degrees, a little worn
    stripes = ((xx + yy) % 128) < 64
    hz = np.where(stripes[..., None], np.array((220, 175, 20.0)), np.array((25, 25, 25.0)))
    made["hazard"] = hz * (0.8 + 0.2 * noise(rng, 32))[..., None]
    # machine paint: industrial orange, with grime towards the bottom of the picture
    grime = np.linspace(0.0, 1.0, SIZE)[:, None] * noise(rng, 16)
    made["machine"] = tint(0.75 + 0.25 * noise(rng, 32), (150, 70, 20), (200, 105, 35)) * (1 - 0.35 * grime)[..., None]
    # dark iron: nearly black, with a fine grain
    made["iron"] = tint(0.6 * noise(rng, 64) + 0.4 * rng.random((SIZE, SIZE)), (24, 24, 26), (58, 57, 56))
    # the three signs: white letters on a coloured band (own colours, not those of the game)
    for name, words, color in (("furnace", "FURNACE", (170, 60, 20)), ("processor", "PROCESSOR", (30, 70, 150)), ("barge", "BARGE", (30, 120, 50))):
        s = np.zeros((128, 512, 3))
        s[:] = color
        s[:6], s[-6:], s[:, :6], s[:, -6:] = 240, 240, 240, 240
        centred(s, words, 9 if len(words) > 7 else 11, (245, 245, 245))
        made[f"sign_{name}"] = s
    # the parts, each with a label plate (own design): the letters name the material, as the scanner of the game does
    def label(img, words, band=(235, 235, 225), ink=(20, 20, 20)):
        h = img.shape[0]
        img[h // 2 - 40:h // 2 + 40, 40:-40] = band
        centred(img, words, 8 if len(words) <= 7 else 6, ink)
        return img
    hull = tint(0.5 * streak + 0.5 * noise(rng, 32), (95, 98, 102), (140, 143, 147))
    hull[((xx % 96 - 48) ** 2 + (yy % 96 - 20) ** 2) < 36] = (60, 60, 62)
    made["hull_plate"] = label(hull, "STEEL")
    carbon = ((xx // 16 + yy // 16) % 2 == 0)
    weave = np.where(carbon, 30 + 25 * ((xx % 16) / 16.0), 30 + 25 * ((yy % 16) / 16.0))
    made["nanocarbon_panel"] = label(np.repeat(weave[..., None], 3, axis=2), "CARBON")
    made["aluminium_panel"] = label(tint(0.6 * streak + 0.4 * noise(rng, 64), (175, 178, 182), (225, 228, 232)), "ALU")
    pcb = tint(0.5 + 0.5 * noise(rng, 32), (25, 70, 35), (45, 105, 55))
    trace = ((xx % 40) < 3) | ((yy % 56) < 3)
    pcb[trace] = (190, 160, 60)
    made["computer"] = label(pcb, "CPU")
    tank = tint(0.7 + 0.3 * noise(rng, 16), (190, 75, 15), (230, 110, 30))
    tank[:, (np.arange(SIZE) % 128) < 10] = (30, 30, 30)
    made["fuel_tank"] = label(tank, "FUEL", band=(245, 210, 40))
    paths = {}
    for name, img in made.items():
        path = OUT / f"{name}.png"
        png(path, np.clip(img, 0, 255))
        paths[name] = path
    (OUT / "VERSION").write_text(VERSION)
    return paths


NAMES = ("deck", "wall", "steel", "hazard", "machine", "iron", "sign_furnace", "sign_processor", "sign_barge",
         "hull_plate", "nanocarbon_panel", "aluminium_panel", "computer", "fuel_tank")


def ensure():
    paths = {name: OUT / f"{name}.png" for name in NAMES}
    version = OUT / "VERSION"
    if not all(p.exists() for p in paths.values()) or not version.exists() or version.read_text() != VERSION:
        paths = make_all()
    return paths

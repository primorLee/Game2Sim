"""Textures made by code, so that the task needs no downloaded pictures: floor tiles, wall tiles, steel, wood, cabinet
paint, cast iron, concrete, felt, the data page of each passport, and the calendar with the bulletin.

Written once as PNG files into downloads/generated/, which git ignores. Only the cameras see them.
Needs numpy, and Pillow for the pages with text. Every texture comes from a fixed seed, so it is the same on every
machine. Names, countries, and numbers on the pages are invented (env/layout.py).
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
    # floor tiles: 128 px quarry tiles with grout of 5 px and a little variation per tile
    t = np.zeros((SIZE, SIZE, 3))
    shade = rng.random((SIZE // 128, SIZE // 128))
    for i in range(SIZE // 128):
        for j in range(SIZE // 128):
            k = shade[i, j]
            t[i * 128:(i + 1) * 128, j * 128:(j + 1) * 128] = (150 + 25 * k, 88 + 15 * k, 66 + 10 * k)
    t *= (0.85 + 0.25 * noise(rng, 32))[..., None]
    grout = ((np.arange(SIZE) % 128) < 5)
    t[grout, :] = (170, 165, 155)
    t[:, grout] = (170, 165, 155)
    made["tile"] = t
    # wall: white glazed tiles of 64 px with thin grout
    w = tint(0.7 + 0.3 * noise(rng, 16), (212, 210, 202), (236, 235, 230))
    g = ((np.arange(SIZE) % 64) < 3)
    w[g, :] = (160, 158, 150)
    w[:, g] = (160, 158, 150)
    made["wall"] = w
    # brushed steel: fine streaks along x
    streak = np.repeat(rng.random((SIZE, 1)), SIZE, axis=1)
    made["steel"] = tint(0.5 * streak + 0.5 * noise(rng, 64), (150, 152, 155), (205, 207, 210))
    # wood of a butcher block: grain along x
    y = np.arange(SIZE)[:, None]
    gr = 0.5 + 0.5 * np.sin(y * 0.35 + 6 * noise(rng, 8))
    made["wood"] = tint(0.6 * gr + 0.4 * noise(rng, 32), (120, 86, 52), (182, 140, 92))
    # cabinet fronts: painted blue grey, with the gaps of the doors
    c = tint(0.8 + 0.2 * noise(rng, 16), (60, 74, 86), (82, 98, 112))
    c[:, (np.arange(SIZE) % 256) < 4] = (30, 34, 38)
    made["cabinet"] = c
    # cast iron: nearly black, with a fine grain
    made["iron"] = tint(0.6 * noise(rng, 64) + 0.4 * rng.random((SIZE, SIZE)), (24, 24, 26), (58, 57, 56))
    # concrete outside the window: grey, blotchy
    made["concrete"] = tint(0.7 * noise(rng, 8) + 0.3 * rng.random((SIZE, SIZE)), (120, 120, 116), (168, 168, 162))
    # green felt of the inspection pad
    made["felt"] = tint(0.5 * noise(rng, 64) + 0.5 * rng.random((SIZE, SIZE)), (36, 70, 50), (58, 98, 72))
    paths = {}
    for name, img in made.items():
        path = OUT / f"{name}.png"
        png(path, np.clip(img, 0, 255))
        paths[name] = path
    return paths


def ensure():
    names = ("tile", "wall", "steel", "wood", "cabinet", "iron", "concrete", "felt")
    paths = {name: OUT / f"{name}.png" for name in names}
    if not all(p.exists() for p in paths.values()):
        paths = make_all()
    return paths


def _font(size):
    from PIL import ImageFont

    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def passport_page(seed, e):
    """The data page of one passport: cover colour at the edge, the invented country, name, number, and expiry date."""
    from PIL import Image, ImageDraw

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"passport-{seed}-{e['n']}.png"
    if path.exists():
        return path
    img = Image.new("RGB", (512, 300), (232, 224, 200))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 511, 299), outline=(90, 30, 35), width=14)
    d.rectangle((30, 70, 150, 230), fill=(170, 160, 140))            # the photo, a plain silhouette
    d.ellipse((62, 92, 118, 148), fill=(120, 110, 95))
    d.rectangle((52, 150, 128, 230), fill=(120, 110, 95))
    d.text((30, 24), e["country"].upper(), font=_font(34), fill=(90, 30, 35))
    d.text((170, 80), e["name"], font=_font(26), fill=(20, 20, 20))
    d.text((170, 130), f"NO {e['number']}", font=_font(24), fill=(20, 20, 20))
    d.text((170, 180), "EXPIRES", font=_font(20), fill=(80, 80, 80))
    d.text((170, 205), e["expires"], font=_font(32), fill=(20, 20, 20))
    img.save(path)
    return path


def calendar_page(date, banned):
    """The calendar on the wall: today's date, and the bulletin of the day."""
    from PIL import Image, ImageDraw

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"calendar-{date}-{banned}.png"
    if path.exists():
        return path
    img = Image.new("RGB", (512, 400), (240, 236, 224))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 511, 90), fill=(150, 30, 30))
    d.text((24, 22), "TODAY", font=_font(44), fill=(255, 255, 255))
    d.text((24, 110), date, font=_font(72), fill=(20, 20, 20))
    d.line((24, 220, 488, 220), fill=(80, 80, 80), width=3)
    d.text((24, 240), "BULLETIN", font=_font(30), fill=(150, 30, 30))
    d.text((24, 285), f"DENY: {banned.upper()}", font=_font(34), fill=(20, 20, 20))
    d.text((24, 335), "DENY: EXPIRED PASSPORTS", font=_font(28), fill=(20, 20, 20))
    img.save(path)
    return path

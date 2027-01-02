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


def passport_page(seed, e, strips):
    """The data page of one passport: the invented country, name, number, and expiry date. Cut into `strips` pictures, one
    for each strip of the booklet, in the order of x of the passport."""
    from PIL import Image, ImageDraw

    OUT.mkdir(parents=True, exist_ok=True)
    paths = [OUT / f"passport-{seed}-{e['n']}-strip{k}.png" for k in range(strips)]
    if all(p.exists() for p in paths):
        return paths
    w, h = 200 * strips, 700
    img = Image.new("RGB", (w, h), (233, 226, 204))
    d = ImageDraw.Draw(img)
    for y in range(20, h, 18):                                  # the fine lines of security paper
        d.line([(x, y + 6 * np.sin(x / 40.0 + y / 30.0)) for x in range(0, w + 1, 10)], fill=(214, 212, 196), width=2)
    d.rectangle((0, 0, w - 1, h - 1), outline=(96, 30, 38), width=16)
    d.rectangle((16, 16, w - 17, 118), fill=(96, 30, 38))
    d.text((44, 36), e["country"].upper(), font=_font(62), fill=(232, 214, 160))
    d.text((w - 320, 50), "PASSPORT", font=_font(44), fill=(232, 214, 160))
    tone = [(196, 158, 132), (172, 128, 100), (208, 172, 148), (132, 96, 74)][(e["n"] * 3 + seed) % 4]
    coat = [(70, 62, 54), (96, 82, 60), (56, 66, 80), (100, 54, 48), (72, 80, 64), (80, 72, 90)][e["n"] % 6]
    d.rectangle((48, 156, 330, 516), fill=(190, 196, 196), outline=(90, 90, 90), width=3)       # the photo
    d.ellipse((84, 380, 294, 620), fill=coat)
    d.rectangle((40, 517, 340, 640), fill=(233, 226, 204))
    d.rectangle((168, 350, 212, 420), fill=tone)
    d.ellipse((126, 208, 254, 378), fill=tone)
    d.chord((118, 190, 262, 320), 180, 360, fill=(46, 36, 30))
    d.ellipse((158, 280, 172, 292), fill=(30, 26, 24))
    d.ellipse((208, 280, 222, 292), fill=(30, 26, 24))
    for y, label, text, size in ((150, "NAME", e["name"], 46), (262, "PASSPORT NO", e["number"], 46), (374, "EXPIRES", e["expires"], 72)):
        d.text((376, y), label, font=_font(26), fill=(110, 90, 80))
        d.text((376, y + 32), text, font=_font(size), fill=(24, 22, 22))
    line = f"P<{e['country'].upper()[:3]}{e['name'].upper().replace(', ', '<<')}".ljust(30, "<")[:30]
    d.text((44, 560), line, font=_font(50), fill=(40, 38, 38))
    d.text((44, 620), f"{e['number']}<{e['expires'].replace('-', '')}".ljust(30, "<")[:30], font=_font(50), fill=(40, 38, 38))
    for k, path in enumerate(paths):
        img.crop((200 * k, 0, 200 * (k + 1), h)).save(path)
    return paths


def mark(kind):
    """What a stamp leaves on a passport: a frame and a word, in the colour of the stamp."""
    from PIL import Image, ImageDraw

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"mark-{kind}.png"
    if not path.exists():
        ink, word = ((24, 118, 48), "APPROVED") if kind == "approve" else ((176, 24, 22), "DENIED")
        img = Image.new("RGB", (380, 230), (236, 230, 212))
        d = ImageDraw.Draw(img)
        d.rectangle((8, 8, 371, 221), outline=ink, width=14)
        f = _font(66)
        d.text(((380 - d.textlength(word, font=f)) / 2, 74), word, font=f, fill=ink)
        img.save(path)
    return path


def calendar_page(date, banned):
    """The calendar on the desk: today's date, and the bulletin of the day."""
    from PIL import Image, ImageDraw

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"calendar2-{date}-{banned}.png"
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

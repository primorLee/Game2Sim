"""Pictures made by code, so that the task needs no downloaded ones: floor, wall, wood, felt, brass, the faces of the cards, and signs.

Written as PNG files into downloads/generated/, which git ignores. Only the cameras see them. Needs numpy and Pillow.
The faces are our own plain design. Every picture comes from fixed numbers, so it is the same on every machine.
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


INK = {"S": (24, 26, 40), "C": (24, 70, 60), "H": (196, 40, 48), "D": (214, 110, 20)}        # four colours, so that suits are easy to tell
SIGNS = {"sign_jokers": "JOKERS", "sign_play": "CARDS TO PLAY", "sign_button": "PLAY HAND", "sign_hand": "YOUR HAND", "sign_tray": "JOKERS TO PLACE",
         "sign_discard": "DISCARDED", "sign_room": "THE BACK ROOM"}


def font(size):
    from PIL import ImageFont

    return ImageFont.load_default(size=size)      # the font that comes with Pillow, so that the faces are the same everywhere


def centred(draw, x, y, text, size, fill):
    draw.text((x, y), text, font=font(size), fill=fill, anchor="mm")


def pip(draw, suit, x, y, r, fill):
    """A suit sign from simple shapes, about 2 r high, around (x, y)."""
    dot = lambda cx, cy, q: draw.ellipse((x + cx * r - q * r, y + cy * r - q * r, x + cx * r + q * r, y + cy * r + q * r), fill=fill)
    poly = lambda *pts: draw.polygon([(x + a * r, y + b * r) for a, b in pts], fill=fill)
    if suit == "D":
        poly((0, -1), (0.75, 0), (0, 1), (-0.75, 0))
    elif suit == "H":
        dot(-0.42, -0.35, 0.48), dot(0.42, -0.35, 0.48), poly((-0.86, -0.12), (0.86, -0.12), (0, 1))
    elif suit == "S":
        dot(-0.42, 0.25, 0.46), dot(0.42, 0.25, 0.46), poly((-0.84, 0.05), (0.84, 0.05), (0, -1)), poly((0, 0.2), (0.3, 1), (-0.3, 1))
    else:
        dot(0, -0.5, 0.42), dot(-0.46, 0.2, 0.42), dot(0.46, 0.2, 0.42), poly((0, -0.1), (0.3, 1), (-0.3, 1))


def card_face(name):
    from PIL import Image, ImageDraw

    rank, suit = name[:-1], name[-1]
    img = Image.new("RGB", (336, 516), (250, 247, 238))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, 327, 507), outline=INK[suit], width=5)
    centred(d, 168, 165, rank, 230, INK[suit])
    pip(d, suit, 168, 385, 95, INK[suit])
    return np.asarray(img)


def joker_face(name):
    """Our own plain design: what the Joker does, in large letters, over a field of stripes."""
    from PIL import Image, ImageDraw

    from env.rules import JOKERS

    kind, by, needs = JOKERS[name]
    back, band = ((150, 30, 42), (186, 52, 60)) if kind == "times" else ((34, 54, 120), (52, 78, 156))
    img = Image.new("RGB", (336, 516), back)
    d = ImageDraw.Draw(img)
    for k in range(-6, 8):
        d.polygon([(k * 80, 516), (k * 80 + 40, 516), (k * 80 + 300, 0), (k * 80 + 260, 0)], fill=band)
    d.rectangle((8, 8, 327, 507), outline=(240, 205, 110), width=6)
    centred(d, 168, 62, "JOKER", 62, (240, 205, 110))
    d.rounded_rectangle((26, 118, 310, 330), 24, fill=(250, 247, 238))
    centred(d, 168, 190, f"+{by}" if kind == "add" else f"x{by}", 140, back)
    centred(d, 168, 292, "MULT", 62, back)
    for k, line in enumerate({None: ["always"], "pair": ["if the hand", "has a pair"], "three of a kind": ["if the hand has", "3 of a kind"]}[needs]):
        centred(d, 168, 385 + 56 * k, line, 44, (255, 255, 255))
    return np.asarray(img)


def lettering(text, fore=(244, 222, 160), back=(40, 26, 18), height=110):
    from PIL import Image, ImageDraw

    size = int(height * 0.62)
    img = Image.new("RGB", (int(font(size).getlength(text)) + height // 2, height), back)
    centred(ImageDraw.Draw(img), img.width / 2, height / 2, text, size, fore)
    return np.asarray(img)


def blind_board(layout):
    """The board on the wall: which blind it is, and how many chips it asks for."""
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (900, 260), (22, 40, 34))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, 891, 251), outline=(244, 222, 160), width=5)
    centred(d, 450, 68, f"{layout['blind'].upper()} BLIND, ANTE {layout['ante']}:  LAST HAND", 50, (244, 222, 160))
    centred(d, 450, 170, f"SCORE AT LEAST {layout['goal']:,}", 74, (255, 255, 255))
    return np.asarray(img)


def picture(k):
    """An invented picture for the wall: hills under a sun."""
    from PIL import Image, ImageDraw

    rng = np.random.default_rng(70 + k)
    img = Image.new("RGB", (320, 240), [(226, 178, 120), (150, 184, 196), (196, 150, 150)][k % 3])
    d = ImageDraw.Draw(img)
    x = int(rng.integers(60, 260))
    d.ellipse((x - 26, 40, x + 26, 92), fill=(250, 236, 190))
    for layer in range(4):
        pts = [(u, 120 + 26 * layer + 22 * np.sin(u / (38 + 9 * layer) + rng.random() * 6.3) ) for u in range(0, 321, 8)]
        d.polygon([(0, 240), *pts, (320, 240)], fill=tuple(int(v * (0.9 - 0.18 * layer)) for v in (96, 128, 96)))
    return np.asarray(img)


def surfaces():
    """The materials of the room. Every one comes from a fixed seed."""
    rng = np.random.default_rng(4711)
    made = {}
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    grain = lambda period: 0.5 + 0.5 * np.sin(yy * period + 9 * noise(rng, 4))
    # floor: boards of 64 px with grain along them, every board a little lighter or darker, and dark joints
    board = yy // 64
    f = 0.2 * grain(0.4) + 0.4 * noise(rng, 64) + 0.4 * rng.random(SIZE // 64)[board]
    f = tint(f, (74, 44, 26), (140, 90, 54))
    joint = (yy % 64 < 2) | (((xx + 197 * board) % SIZE) < 2)
    f[joint] = (36, 22, 14)
    made["floor"] = f
    # wall: dark green paper with a lighter lattice of leaves
    w = tint(noise(rng, 32), (18, 52, 42), (28, 68, 54))
    u, v = (xx % 64) - 32, (yy % 128) - 64
    u2, v2 = ((xx + 32) % 64) - 32, ((yy + 64) % 128) - 64
    for a, b in ((u, v), (u2, v2)):
        leaf = np.abs(a) < 16 * np.clip(1 - (b / 46.0) ** 2, 0, None)
        w[leaf] = 0.72 * w[leaf] + 0.28 * np.array((120, 150, 96))
        w[leaf & (np.abs(a) < 1.5)] = (26, 62, 48)
    made["wall"] = w
    made["wood"] = tint(0.3 * grain(0.20) + 0.7 * noise(rng, 32), (92, 54, 30), (146, 94, 56))
    made["panel"] = tint(0.3 * grain(0.20) + 0.7 * noise(rng, 32), (50, 26, 16), (88, 50, 30))
    made["felt"] = tint(0.35 * noise(rng, 64) + 0.65 * rng.random((SIZE, SIZE)), (14, 74, 48), (30, 104, 70))
    streak = np.repeat(rng.random((SIZE, 1)), SIZE, axis=1)
    made["steel"] = tint(0.5 * streak + 0.5 * noise(rng, 64), (150, 152, 155), (205, 207, 210))
    made["brass"] = tint(0.5 * streak + 0.5 * noise(rng, 64), (150, 112, 44), (206, 164, 80))
    return made


def ensure(layout):
    """The pictures that one layout needs, as files. Writes those that are missing."""
    OUT.mkdir(parents=True, exist_ok=True)
    makers = {f"face_{n}": (lambda n=n: card_face(n)) for n in layout["hand"] + layout["discarded"]}
    makers.update({f"face_{j}": (lambda j=j: joker_face(j)) for j in layout["tray"]})
    makers.update({n: (lambda t=t: lettering(t)) for n, t in SIGNS.items()})
    makers.update({f"picture_{k}": (lambda k=k: picture(k)) for k in range(3)})
    makers[f"blind_{layout['ante']}_{layout['blind']}"] = lambda: blind_board(layout)
    rooms = ["floor", "wall", "wood", "panel", "felt", "steel", "brass"]
    paths = {name: OUT / f"{name}.png" for name in [*rooms, *makers]}
    if not all(paths[n].exists() for n in rooms):
        for name, img in surfaces().items():
            png(paths[name], np.clip(img, 0, 255))
    for name, make in makers.items():
        if not paths[name].exists():
            png(paths[name], np.asarray(make()))
    return paths

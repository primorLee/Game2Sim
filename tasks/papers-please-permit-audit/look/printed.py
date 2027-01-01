"""Everything that is printed: passports, permits, the calendar, the list of cities, and the ink of the stamps.

Drawn with Pillow and the font that comes with it. Each picture is an array of high x wide x 3 (or 4) bytes, upright for a reader at the desk.
"""

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from env import layout as lay
from env.papers import COUNTRIES

DOT = 12  # pixels per mm
SHADE = {"BELMORA": ((226, 232, 222), (58, 92, 74)), "KESTRIA": ((234, 226, 218), (122, 52, 46)), "VALDEN": ((222, 229, 236), (44, 66, 110))}  # paper and ink of each country
INK = {"green": (20, 112, 58), "red": (176, 26, 30)}


def sheet(wide, high, paper):
    """A sheet of wide x high mm with the grain of paper, and a pen for it."""
    picture = Image.new("RGB", (round(wide * DOT), round(high * DOT)), paper)
    return picture, ImageDraw.Draw(picture)


def write(pen, x, y, text, tall, ink, bold=0.0, middle=False):
    """Writes capital letters that are `tall` mm high, with their upper edge at y mm."""
    font = ImageFont.load_default(tall * DOT / 0.71)
    left, top, right, _ = pen.textbbox((0, 0), text, font=font)
    at = (x * DOT - left - ((right - left) / 2 if middle else 0), y * DOT - top)
    pen.text(at, text, font=font, fill=ink, stroke_width=round(bold * DOT), stroke_fill=ink)
    return (right - left) / DOT


def waves(pen, box, ink, count=26, seed=0):
    """Fine crossing lines, as on the pages of a passport."""
    x0, y0, x1, y1 = box
    dice = random.Random(seed)
    a, b = dice.uniform(2, 4), dice.uniform(0, 6)
    for k in range(count):
        mid = y0 + (y1 - y0) * (k + 0.5) / count
        line = [((x0 + (x1 - x0) * i / 120) * DOT, (mid + 1.6 * math.sin(a * i / 12 + b + k * 0.5)) * DOT) for i in range(121)]
        pen.line(line, fill=ink, width=1)


def blend(a, b, k):
    return tuple(round(p + k * (q - p)) for p, q in zip(a, b))


def portrait(name, wide, high, paper, ink):
    """A bust drawn from a few shapes. It shows nobody."""
    picture, pen = sheet(wide, high, blend(paper, (120, 125, 128), 0.35))
    dice = random.Random(name)
    dark, skin, coat = blend(ink, (40, 38, 36), 0.8), blend((190, 178, 160), (150, 138, 122), dice.random()), blend((70, 72, 78), (110, 98, 84), dice.random())
    at = lambda x, y, rx, ry: [(x - rx) * DOT, (y - ry) * DOT, (x + rx) * DOT, (y + ry) * DOT]
    m, long = wide / 2, dice.random() < 0.5
    if long:
        pen.rounded_rectangle(at(m, high * 0.50, wide * 0.27, high * 0.24), radius=3 * DOT, fill=dark)
    pen.ellipse(at(m, high * 1.02, wide * 0.44, high * 0.30), fill=coat)
    pen.rectangle(at(m, high * 0.68, wide * 0.085, high * 0.10), fill=blend(skin, (60, 50, 44), 0.25))
    pen.ellipse(at(m, high * 0.46, wide * 0.19, high * 0.20), fill=skin)
    pen.pieslice(at(m, high * 0.41, wide * 0.215, high * 0.19), 180, 360, fill=dark)
    if dice.random() < 0.35:
        for s in (-1, 1):
            pen.ellipse(at(m + s * wide * 0.08, high * 0.46, wide * 0.06, high * 0.035), outline=dark, width=3)
    return picture.filter(ImageFilter.GaussianBlur(2))


def grain(picture, seed, strong=5):
    noise = np.random.default_rng(seed).normal(0, strong, (picture.size[1] // 3 + 1, picture.size[0] // 3 + 1))
    noise = np.kron(noise, np.ones((3, 3)))[: picture.size[1], : picture.size[0], None]
    return np.clip(np.asarray(picture, float) + noise, 0, 255).astype(np.uint8)


def passport(paper):
    """Two pages side by side: who the traveller is on the left, and the visa page on the right."""
    wide, high = 2000 * lay.PASSPORT[1], 2000 * lay.PASSPORT[0]
    page, ink = SHADE[paper["country"]]
    picture, pen = sheet(wide, high, page)
    pale, black = blend(page, ink, 0.22), (28, 28, 30)
    waves(pen, (1, 1, wide - 1, high - 1), pale, seed=paper["country"])
    pen.rectangle([0, 0, 59 * DOT, 10.5 * DOT], fill=ink)
    write(pen, 3, 2.6, paper["country"], 5.4, page, bold=0.12)
    write(pen, 39, 3.9, "PASSPORT", 2.6, page)
    picture.paste(portrait(paper["name"], 17, 22, page, ink), (round(40.5 * DOT), round(12.5 * DOT)))
    for label, value, y in (("PASSPORT No.", paper["number"], 12.5), ("ISSUED IN", paper["city"], 24.0), ("NAME", paper["name"], 37.5), ("EXPIRES", paper["expires"], 51.0)):
        write(pen, 3, y, label, 2.1, ink)
        size = 6.6
        while ImageFont.load_default(size * DOT / 0.71).getlength(value) / DOT > (36 if y < 30 else 54):
            size -= 0.1
        write(pen, 3, y + 3.3, value, size, black, bold=0.10)
    # the fold, and the visa page
    for i in range(30):
        k = abs(i - 15) / 15
        pen.line([(60 * DOT - 15 + i, 0), (60 * DOT - 15 + i, high * DOT)], fill=blend(blend(page, (90, 90, 90), 0.5), page, k))
    middle = wide / 2 - 1000 * lay.VISA[0]
    half_w, half_h = 1000 * lay.VISA[1], 1000 * lay.VISA[2]
    pen.rounded_rectangle([(middle - half_w) * DOT, (high / 2 - half_h) * DOT, (middle + half_w) * DOT, (high / 2 + half_h) * DOT], radius=2 * DOT, outline=ink, width=5)
    write(pen, middle, high / 2 - half_h + 1.8, "VISA", 3.2, ink, bold=0.05, middle=True)
    return grain(picture, 1)


def permit(paper):
    wide, high = 2000 * lay.PERMIT[1], 2000 * lay.PERMIT[0]
    page, ink, black = (236, 224, 190), (96, 66, 34), (30, 28, 26)
    picture, pen = sheet(wide, high, page)
    waves(pen, (1, 1, wide - 1, high - 1), blend(page, ink, 0.14), count=18, seed="permit")
    pen.rectangle([2 * DOT, 2 * DOT, (wide - 2) * DOT, (high - 2) * DOT], outline=ink, width=5)
    write(pen, 5, 4.6, "ENTRY PERMIT", 5.0, ink, bold=0.12)
    for label, value, x, y in (("NAME", paper["name"], 5, 13.5), ("PASSPORT No.", paper["number"], 5, 28), ("VALID UNTIL", paper["expires"], 5, 42)):
        write(pen, x, y, label, 2.1, ink)
        write(pen, x, y + 3.3, value, 7.0, black, bold=0.10)
    x, y = wide - 20, high - 20
    for r, width in ((13, 6), (11.6, 2), (7, 3)):
        pen.ellipse([(x - r) * DOT, (y - r) * DOT, (x + r) * DOT, (y + r) * DOT], outline=(150, 40, 44), width=width)
    for i in range(24):  # a seal of our own: a wheel of rays
        a = 2 * math.pi * i / 24
        pen.line([((x + 7.6 * math.cos(a)) * DOT, (y + 7.6 * math.sin(a)) * DOT), ((x + 11 * math.cos(a)) * DOT, (y + 11 * math.sin(a)) * DOT)], fill=(150, 40, 44), width=6)
    write(pen, x, y - 1.8, "ADM", 3.4, (150, 40, 44), middle=True)
    return grain(picture, 2)


def calendar(today, wide=100, high=75):
    picture, pen = sheet(wide, high, (240, 238, 230))
    pen.rectangle([0, 0, wide * DOT, 17 * DOT], fill=(150, 34, 34))
    write(pen, wide / 2, 5, "TODAY", 7, (244, 240, 230), bold=0.15, middle=True)
    write(pen, wide / 2, 33, today, 13.5, (26, 26, 28), bold=0.25, middle=True)
    return grain(picture, 3)


def city_list(wide=180, high=110):
    picture, pen = sheet(wide, high, (232, 228, 212))
    write(pen, wide / 2, 6, "PASSPORTS ARE ISSUED IN", 6.4, (40, 40, 42), bold=0.1, middle=True)
    for i, (country, cities) in enumerate(COUNTRIES.items()):
        x, ink = 6 + 57 * i, SHADE[country][1]
        pen.rectangle([x * DOT, 20 * DOT, (x + 54) * DOT, 33 * DOT], fill=ink)
        write(pen, x + 27, 23.4, country, 6.4, (240, 238, 230), bold=0.1, middle=True)
        for k, city in enumerate(cities):
            write(pen, x + 27, 43 + 19 * k, city, 6.6, (28, 28, 30), bold=0.08, middle=True)
        pen.rectangle([x * DOT, 20 * DOT, (x + 54) * DOT, 102 * DOT], outline=ink, width=4)
    return grain(picture, 4)


def ink(color, today):
    """The mark that a stamp leaves, 40 x 40 mm, with clear paper around the ink."""
    side = 2000 * lay.PAD
    mask = Image.new("L", (round(side * DOT),) * 2, 0)
    pen = ImageDraw.Draw(mask)
    pen.rounded_rectangle([1.5 * DOT, 9 * DOT, (side - 1.5) * DOT, (side - 9) * DOT], radius=2 * DOT, outline=255, width=round(1.1 * DOT))
    word = {"green": "GRANTED", "red": "DENIED"}[color]
    write(pen, side / 2, 11.6, "ENTRY", 4.0, 255, bold=0.12, middle=True)
    write(pen, side / 2, 17.4, word, {"green": 5.0, "red": 6.2}[color], 255, bold=0.25, middle=True)
    write(pen, side / 2, 25.6, today, 3.6, 255, bold=0.06, middle=True)
    worn = np.random.default_rng(len(word)).random((60, 60))
    worn = np.asarray(Image.fromarray((255 * worn).astype(np.uint8)).resize(mask.size, Image.BICUBIC), float) / 255
    alpha = np.asarray(mask, float) * np.clip(0.55 + 0.75 * worn, 0, 0.94)
    return np.dstack([np.full(mask.size[::-1], c, np.uint8) for c in INK[color]] + [alpha.astype(np.uint8)])


def label(text, wide, high, paper=(206, 200, 176), black=(34, 34, 34), tall=5.0):
    picture, pen = sheet(wide, high, paper)
    write(pen, wide / 2, (high - tall) / 2, text, tall, black, bold=0.12, middle=True)
    return grain(picture, 5)

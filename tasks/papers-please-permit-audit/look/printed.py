"""Everything that is printed: passports, permits, ID cards, tickets, the bulletin, the rule book, the forms, the citations, and the ink of the stamps.

Drawn with Pillow and the font that comes with it. Each picture is an array of high x wide x 3 (or 4) bytes, upright for a reader at the desk.
"""

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from env import layout as lay
from env.papers import COUNTRIES, HOME, TODAY

DOT = 12  # pixels per mm
SHADE = {"BELMORA": ((226, 232, 222), (58, 92, 74)), "KESTRIA": ((234, 226, 218), (122, 52, 46)), "VALDEN": ((222, 229, 236), (44, 66, 110))}  # paper and ink of each country
HOMEMADE = ((236, 230, 206), (104, 84, 40))  # a passport of a country that does not exist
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
    page, ink = SHADE.get(paper["country"], HOMEMADE)
    picture, pen = sheet(wide, high, page)
    pale, black = blend(page, ink, 0.22), (28, 28, 30)
    if paper["country"] in SHADE:
        waves(pen, (1, 1, wide - 1, high - 1), pale, seed=paper["country"])
    pen.rectangle([0, 0, 59 * DOT, 8.6 * DOT], fill=ink)
    write(pen, 3, 1.9, paper["country"], 4.8, page, bold=0.12)
    write(pen, 40, 3.2, "PASSPORT", 2.4, page)
    picture.paste(portrait(paper["name"], 13, 17, page, ink), (round(44 * DOT), round(10.5 * DOT)))
    for label, value, y in (("PASSPORT No.", paper["number"], 10.0), ("ISSUED IN", paper["city"], 21.2), ("NAME", paper["name"], 32.4), ("BORN", paper["born"], 43.6), ("EXPIRES", paper["expires"], 54.8)):
        write(pen, 3, y, label, 2.0, ink)
        size = 6.4
        while ImageFont.load_default(size * DOT / 0.71).getlength(value) / DOT > (39 if y < 22 else 54):
            size -= 0.1
        write(pen, 3, y + 3.1, value, size, black, bold=0.10)
    # the fold, and the visa page
    for i in range(30):
        k = abs(i - 15) / 15
        pen.line([(60 * DOT - 15 + i, 0), (60 * DOT - 15 + i, high * DOT)], fill=blend(blend(page, (90, 90, 90), 0.5), page, k))
    middle = wide / 2 - 1000 * lay.VISA[0]
    half_w, half_h = 1000 * lay.VISA[1], 1000 * lay.VISA[2]
    pen.rounded_rectangle([(middle - half_w) * DOT, (high / 2 - half_h) * DOT, (middle + half_w) * DOT, (high / 2 + half_h) * DOT], radius=2 * DOT, outline=ink, width=5)
    write(pen, middle, high / 2 - half_h + 1.8, "VISA", 3.2, ink, bold=0.05, middle=True)
    return grain(picture, 1)


def second_paper(paper):
    """An entry permit, an ID card, or an old entry ticket."""
    return {"permit": permit, "card": card, "ticket": ticket}[paper["kind"]](paper)


def permit(paper):
    wide, high = 2000 * lay.PAPER[1], 2000 * lay.PAPER[0]
    page, ink, black = (236, 224, 190), (96, 66, 34), (30, 28, 26)
    picture, pen = sheet(wide, high, page)
    waves(pen, (1, 1, wide - 1, high - 1), blend(page, ink, 0.14), count=18, seed="permit")
    pen.rectangle([2 * DOT, 2 * DOT, (wide - 2) * DOT, (high - 2) * DOT], outline=ink, width=5)
    write(pen, 5, 4.6, "ENTRY PERMIT", 5.0, ink, bold=0.12)
    for label, value, x, y in (("NAME", paper["name"], 5, 13.5), ("PASSPORT No.", paper["number"], 5, 28), ("VALID UNTIL", paper["expires"], 5, 42)):
        write(pen, x, y, label, 2.1, ink)
        write(pen, x, y + 3.3, value, 7.0, black, bold=0.10)
    seal(pen, wide - 20, high - 20, (150, 40, 44))
    return grain(worn(picture, 2), 2)


def seal(pen, x, y, ink):
    for r, width in ((13, 6), (11.6, 2), (7, 3)):
        pen.ellipse([(x - r) * DOT, (y - r) * DOT, (x + r) * DOT, (y + r) * DOT], outline=ink, width=width)
    for i in range(24):  # a seal of our own: a wheel of rays
        a = 2 * math.pi * i / 24
        pen.line([((x + 7.6 * math.cos(a)) * DOT, (y + 7.6 * math.sin(a)) * DOT), ((x + 11 * math.cos(a)) * DOT, (y + 11 * math.sin(a)) * DOT)], fill=ink, width=6)
    write(pen, x, y - 1.8, "ADM", 3.4, ink, middle=True)


def card(paper):
    """The ID card of a citizen."""
    wide, high = 2000 * lay.PAPER[1], 2000 * lay.PAPER[0]
    page, ink = (206, 220, 208), (44, 84, 66)
    picture, pen = sheet(wide, high, page)
    waves(pen, (1, 1, wide - 1, high - 1), blend(page, ink, 0.16), count=18, seed="card")
    pen.rectangle([0, 0, wide * DOT, 11 * DOT], fill=ink)
    write(pen, 5, 3.2, f"{HOME}  ID CARD", 4.8, page, bold=0.12)
    picture.paste(portrait(paper["name"], 22, 28, page, ink), (round((wide - 27) * DOT), round(24 * DOT)))
    for label, value, y in (("NAME", paper["name"], 15), ("BORN", paper["born"], 34)):
        write(pen, 5, y, label, 2.1, ink)
        write(pen, 5, y + 3.3, value, 7.0, (28, 28, 30), bold=0.10)
    return grain(worn(picture, 3), 3)


def ticket(paper):
    """What was enough until yesterday."""
    wide, high = 2000 * lay.PAPER[1], 2000 * lay.PAPER[0]
    page, ink = (226, 196, 176), (132, 54, 40)
    picture, pen = sheet(wide, high, page)
    pen.rectangle([3 * DOT, 3 * DOT, (wide - 3) * DOT, (high - 3) * DOT], outline=ink, width=9)
    for k in range(12):  # the edge where it was torn off
        y = (2.5 + 4.9 * k) * DOT
        pen.ellipse([(wide - 18) * DOT - 9, y, (wide - 18) * DOT + 9, y + 18], fill=blend(page, ink, 0.7))
    write(pen, 8, 9, "ENTRY TICKET", 7.0, ink, bold=0.2)
    write(pen, 8, 24, paper["name"], 6.4, (40, 30, 28), bold=0.08)
    write(pen, 8, 38, "GOOD FOR ONE ENTRY ON", 2.6, ink)
    write(pen, 8, 43, paper["expires"], 6.4, (40, 30, 28), bold=0.08)
    return grain(worn(picture, 4), 4)


def worn(picture, seed):
    """Folds and dirty edges of a paper that was carried in a pocket."""
    wide, high = picture.size
    dice, shade = np.random.default_rng(seed), np.ones((high, wide), np.float32)
    y, x = np.mgrid[0:high, 0:wide].astype(np.float32)
    for at, line in ((wide * 0.5 + dice.uniform(-20, 20), x), (high * 0.52 + dice.uniform(-15, 15), y)):
        off = line - at
        shade -= 0.16 * np.exp(-(off / 5) ** 2) - 0.07 * np.exp(-((off - 12) / 7) ** 2)
    edge = np.minimum(np.minimum(x, wide - x), np.minimum(y, high - y)) / DOT
    shade -= 0.13 * np.exp(-edge / 1.6)
    return Image.fromarray(np.clip(np.asarray(picture, np.float32) * shade[..., None], 0, 255).astype(np.uint8))


def bulletin(wide=180, high=110):
    """The news of the morning, in our own words."""
    ink, red = (34, 34, 36), (150, 30, 30)
    picture, pen = sheet(wide, high, (234, 229, 212))
    pen.rectangle([0, 0, wide * DOT, 24 * DOT], fill=red)
    write(pen, 8, 7.5, "TODAY", 8, (244, 240, 230), bold=0.15)
    write(pen, 66, 6, TODAY.isoformat(), 12, (244, 240, 230), bold=0.25)
    for k, (line, color) in enumerate((("FROM THIS MORNING", red), ("FOREIGNERS: ENTRY PERMIT", ink), (f"{HOME}: ID CARD", ink), ("ENTRY TICKETS ARE VOID", ink))):
        write(pen, 8, 33 + 18.5 * k, line, 7.6, color, bold=0.12)
    return grain(picture, 3)


def rule_page(wide, high):
    picture, pen = sheet(wide, high, (230, 224, 204))
    write(pen, wide / 2, 6, "RULES", 7, (120, 30, 30), bold=0.15, middle=True)
    lines = ("EVERYBODY:", "  PASSPORT", "FOREIGNERS:", "  ENTRY PERMIT", "CITIZENS:", "  ID CARD", "ALL PAPERS", "MUST BE VALID", "AND AGREE")
    for k, line in enumerate(lines):
        write(pen, 8 + 6 * line.startswith("  "), 20 + 10.2 * k, line.strip(), 5.6, (32, 32, 34), bold=0.06)
    return grain(picture, 6)


def city_page(wide, high):
    picture, pen = sheet(wide, high, (230, 224, 204))
    write(pen, wide / 2, 4, "PASSPORTS ISSUED IN", 4.8, (120, 30, 30), bold=0.08, middle=True)
    step = (high - 13) / 12
    for i, (country, cities) in enumerate(COUNTRIES.items()):
        y, shade = 12 + 4 * step * i, SHADE[country][1]
        pen.rectangle([5 * DOT, y * DOT, (wide - 5) * DOT, (y + step - 1.2) * DOT], fill=shade)
        write(pen, 9, y + 1.2, country, 5.4, (240, 238, 230), bold=0.1)
        for k, city in enumerate(cities):
            write(pen, 14, y + step * (k + 1) + 0.6, city, 5.8, (28, 28, 30), bold=0.07)
    return grain(picture, 4)


def form(wide=210, high=297):
    """The daily report that lies on the pile, with ruled lines and some entries."""
    global DOT
    keep, DOT = DOT, 5
    ink, blue = (70, 74, 80), (38, 52, 120)
    picture, pen = sheet(wide, high, (232, 228, 214))
    write(pen, 18, 16, "DAILY REPORT", 8, ink, bold=0.2)
    write(pen, 140, 18, TODAY.isoformat(), 5.5, blue)
    dice = random.Random(11)
    for k in range(25):
        y = (40 + 9.6 * k) * DOT
        pen.line([18 * DOT, y, (wide - 18) * DOT, y], fill=blend(ink, (232, 228, 214), 0.45), width=2)
        if k < 9:  # handwriting that says nothing
            x = 20.0
            for _ in range(dice.randrange(4, 8)):
                wide_word, line = dice.uniform(9, 22), []
                for i in range(int(wide_word * 3)):
                    line.append(((x + i / 3) * DOT, y - (2.2 + 1.5 * math.sin(i * 1.7 + k) * (0.5 + 0.5 * math.sin(i * 0.6)) + 0.3 * dice.random()) * DOT))
                pen.line(line, fill=blue, width=2)
                x += wide_word + 3
    for x in (18, 60, 150, 192):
        pen.line([x * DOT, 40 * DOT, x * DOT, 270 * DOT], fill=blend(ink, (232, 228, 214), 0.45), width=2)
    out = grain(picture, 7)
    DOT = keep
    return out


def citation(number, cost):
    """A slip of the machine. The first two of a day cost nothing."""
    picture, pen = sheet(70, 46, (232, 170, 172))
    ink = (104, 24, 34)
    write(pen, 35, 4, f"CITATION {number}", 6.6, ink, bold=0.15, middle=True)
    pen.line([5 * DOT, 14 * DOT, 65 * DOT, 14 * DOT], fill=ink, width=5)
    write(pen, 35, 18.5, "WRONG VERDICT", 4.6, ink, middle=True)
    write(pen, 35, 30, "WARNING" if not cost else f"PENALTY {cost}", 7.2, ink, bold=0.18, middle=True)
    for k in range(18):
        pen.ellipse([(1.5 + 3.95 * k) * DOT, 43.2 * DOT, (3.1 + 3.95 * k) * DOT, 44.8 * DOT], fill=(70, 20, 26))
    return grain(picture, 8)


def dial(side=68):
    """The face of the clock on the desk."""
    picture, pen = sheet(side, side, (232, 228, 214))
    m, ink = side / 2, (30, 30, 32)
    for i in range(60):
        a, long = math.pi * i / 30, 4.5 if i % 5 == 0 else 1.8
        pen.line([((m + r * math.sin(a)) * DOT, (m - r * math.cos(a)) * DOT) for r in (m - 2.5, m - 2.5 - long)], fill=ink, width=12 if i % 5 == 0 else 5)
    for hour in (12, 3, 6, 9):
        a = math.pi * hour / 6
        write(pen, m + (m - 12.5) * math.sin(a), m - (m - 12.5) * math.cos(a) - 3.2, str(hour), 6.4, ink, bold=0.12, middle=True)
    return grain(picture, 9)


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

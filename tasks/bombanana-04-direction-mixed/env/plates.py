"""Original printed artwork, generated locally for the model's 2-D textures.

All controls, lamps and timer digits are separate from this static printing.
The private card is the only texture that varies with the reference book.
Coordinates in the metalwork drawings below are in millimetres.
"""

import random
from functools import lru_cache
from io import BytesIO

import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK = "#172e39"
NAVY = "#213c48"
SHADOW = "#0c1a22"
EDGE = "#74868a"
SILK = "#e8e0c6"
AMBER = "#f3aa4c"
PALE = "#b1c3be"
PAPER = "#f3eedc"
COLORS = {"red": "#db4338", "blue": "#287fc9", "green": "#16956a", "yellow": "#f5be2e"}


@lru_cache(maxsize=128)
def _font(size):
    # Pillow ships this font. No platform font paths or network downloads.
    return ImageFont.load_default(size=size)


def _png(img, seed, paper=False):
    """Low-amplitude paper fibre or powder-coat grain, stable across runs."""
    w, h = img.size
    rng = np.random.default_rng(seed)
    fine = rng.standard_normal((h, w), dtype=np.float32)
    coarse = rng.integers(0, 255, (h // 56 + 1, w // 56 + 1), dtype=np.uint8)
    coarse = np.asarray(Image.fromarray(coarse).resize((w, h), Image.Resampling.BICUBIC))
    xx = np.minimum(np.arange(w), np.arange(w)[::-1]) / w
    yy = np.minimum(np.arange(h), np.arange(h)[::-1]) / h
    rim = np.exp(-np.minimum(xx[None, :], yy[:, None]) * 44)
    tone = (2.5 if paper else 3.2) * fine + (coarse.astype(np.float32) - 124) * 0.045
    tone -= rim * (20 if paper else 8)
    if not paper:
        tone += rng.normal(0, 0.9, (h, 1))
    pixels = np.clip(np.asarray(img, dtype=np.float32) + tone[:, :, None], 0, 255)
    out = BytesIO()
    Image.fromarray(pixels.astype(np.uint8)).save(out, format="PNG", compress_level=1)
    return out.getvalue()


def _arrow(draw, center, radius, direction, color):
    """A stepped, unambiguous filled arrow, drawn in image coordinates."""
    i, j = center
    tangent = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
    u, v = tangent[direction]
    shape = [(1, 0), (0, 1), (0, 0.4), (-0.92, 0.4), (-0.92, -0.4), (0, -0.4), (0, -1)]
    draw.polygon(
        [
            (round(i + radius * (u * t - v * s)), round(j + radius * (v * t + u * s)))
            for t, s in shape
        ],
        fill=color,
    )


# Cell centers in the 730 px x 1000 px C-only card. The table reading order
# deliberately stays constant, regardless of the shuffled controls in A's view.
COLUMNS = tuple(COLORS)
COLOR_X = (193, 335, 477, 619)
COLOR_Y = 235
ROW_Y = tuple(390 + i * 62 for i in range(9))


@lru_cache(maxsize=2)
def _manual(directions, sliders):
    img = Image.new("RGB", (730, 1000), PAPER)
    d = ImageDraw.Draw(img)

    def txt(x, y, s, size, color=INK, anchor="mm", bold=False):
        d.text(
            (x, y),
            s,
            font=_font(size),
            fill=color,
            anchor=anchor,
            stroke_width=int(bold),
            stroke_fill=color,
        )

    d.rounded_rectangle((14, 14, 715, 985), 8, outline="#a6977d", width=2)
    d.rectangle((28, 28, 702, 109), INK)
    d.rectangle((28, 28, 106, 109), AMBER)
    txt(67, 69, "04", 45, bold=True)
    txt(124, 66, "FIELD KEY", 44, SILK, "lm", True)
    txt(682, 66, "READER  C", 25, SILK, "rm")
    d.rectangle((30, 127, 701, 166), NAVY)
    txt(47, 146, "01    SLIDER BANK", 23, PAPER, "lm")
    txt(686, 146, "SLOT  1-4", 18, PAPER, "rm")
    txt(76, 201, "HUE", 20)
    txt(76, COLOR_Y, "SET", 20)
    d.rectangle((30, 267, 701, 307), NAVY)
    txt(47, 286, "02    DIRECTION", 23, PAPER, "lm")
    txt(685, 286, "CODE  x  LAMP", 18, PAPER, "rm")
    d.rectangle((30, 314, 120, 356), "#dcd6c2")
    txt(75, 337, "CODE", 22)
    for color, x in zip(COLUMNS, COLOR_X):
        for y in (194, 335):
            d.rounded_rectangle((x - 68, y - 20, x + 68, y + 20), 4, COLORS[color])
            txt(x, y + 1, color.upper(), 20, INK if color == "yellow" else "#ffffff", bold=True)
        _arrow(d, (x, COLOR_Y), 17, sliders[COLUMNS.index(color)], INK)
    for i, y in enumerate(ROW_Y, 1):
        d.rectangle((30, y - 29, 120, y + 29), INK if i % 2 else NAVY)
        txt(75, y + 1, str(i), 38, SILK, bold=True)
        for color, x in zip(COLUMNS, COLOR_X):
            d.rectangle((x - 68, y - 29, x + 68, y + 29), "#f8f4e8" if i % 2 else "#e5e3d7")
            _arrow(d, (x, y), 22, directions[i - 1][COLUMNS.index(color)], INK)
    d.line((30, 934, 700, 934), INK, 3)
    txt(32, 958, "A  /  PANEL FRAME", 18, INK, "lm")
    txt(697, 958, "RETURN TO CENTRE", 18, INK, "rm")
    return _png(img, 11, True)


class Plate:
    def __init__(self, bounds, color, scale=3):
        x0, y0, x1, y1 = bounds
        self.scale = scale
        self.dx = 0
        self.x0, self.y1 = x0, y1
        self.img = Image.new("RGB", (scale * (x1 - x0), scale * (y1 - y0)), color)
        self.d = ImageDraw.Draw(self.img)

    def point(self, x, y):
        return (round((x + self.dx - self.x0) * self.scale), round((self.y1 - y) * self.scale))

    def width(self, mm):
        return max(1, round(mm * self.scale))

    def box(self, x0, y0, x1, y1, fill=None, edge=None, rad=1, wide=0.6):
        self.d.rounded_rectangle(
            (self.point(x0, y1), self.point(x1, y0)), self.width(rad), fill, edge, self.width(wide)
        )

    def circle(self, x, y, r, fill=None, edge=None, wide=0.5):
        self.d.ellipse(
            (self.point(x - r, y + r), self.point(x + r, y - r)), fill, edge, self.width(wide)
        )

    def line(self, coords, color, wide=0.65):
        self.d.line([self.point(x, y) for x, y in coords], color, self.width(wide))

    def txt(self, x, y, s, mm=6, color=SILK, bold=False, anchor="mm"):
        self.d.text(
            self.point(x, y),
            s,
            fill=color,
            anchor=anchor,
            font=_font(self.width(mm)),
            stroke_width=int(bold),
            stroke_fill=color,
        )

    def arrow(self, x, y, r, which, c=SILK):
        _arrow(self.d, self.point(x, y), self.width(r), which, c)

    def inset(self, x0, y0, x1, y1, fill, rad=5):
        self.box(x0, y0 - 1.2, x1, y1 - 1.2, "#788789", rad=rad)
        self.box(x0, y0, x1, y1, fill, SHADOW, rad, 1.2)

    def screw(self, x, y, r=3.2):
        self.circle(x, y - 0.6, r + 0.75, SHADOW)
        self.circle(x, y, r, "#819397", "#18252b")
        self.circle(x - 0.2, y + 0.5, r - 0.62, "#afbab7", "#c4c8c0")
        self.line([(x - 0.48 * r, y + 0.48 * r), (x + 0.48 * r, y - 0.48 * r)], SHADOW, 0.95)

    def worn(self, n, seed):
        rng = random.Random(seed)
        x, y = self.img.size
        for _ in range(n):
            i, j = rng.randrange(x), rng.randrange(y)
            if min(i, j, x - i, y - j) < 18 or rng.random() < 0.1:
                self.d.line(
                    (i, j, i + rng.randrange(1, 16), j + rng.randrange(-2, 3)),
                    rng.choice(("#acada3", "#738289", "#192c36")),
                    1,
                )


@lru_cache(maxsize=2)
def panel(swapped=False):
    p = Plate((-244, -158, 244, 143), "#344c53")
    p.box(-239, -153, 239, 138, None, "#172d34", 9, 0.9)
    p.box(-237, -151, 237, 136, None, "#7a8c8e", 8, 0.55)
    p.dx = 213 if swapped else 0
    p.inset(-228, -128, -159, 122, "#283a42")
    p.dx = -76 if swapped else 0
    p.inset(-152, -112, 54, 122, NAVY)
    p.dx = 0
    p.inset(61, -112, 226, 122, "#263b43")
    for left, right, title, nt in (
        (-222, -165, "LIMIT", "!"),
        (-146, 48, "SLIDER BANK", "01"),
        (67, 220, "DIRECTION", "02"),
    ):
        p.dx = (213 if nt == "!" else (-76 if nt == "01" else 0)) if swapped else 0
        p.box(left, 101, right, 116, AMBER if nt == "!" else INK, rad=1.6)
        p.dx = (213 if nt == "!" else (-76 if nt == "01" else 0)) if swapped else 0
        p.box(left, 101, left + 19, 116, AMBER, rad=1.6)
        p.txt(left + 9.5, 108.4, nt, 8, INK, True)
        if nt != "!":
            p.txt(left + 24, 108.4, title, 7 if nt == "02" else 8, SILK, True, "lm")
            p.line([(right - 32, 108.5), (right - 6, 108.5)], PALE, 0.65)
        else:
            p.txt(left + 36.8, 108.4, title, 8, INK, True)
    p.dx = 213 if swapped else 0
    # Passive vertical regulator, with a millimetre-scale index along its side.
    p.inset(-209, -100, -177, 89, SHADOW, 4)
    p.box(-198, -95, -188, 82, "#050e14", "#646f70", 3)
    for i in range(33):
        y = -88 + i * 5
        c = AMBER if i >= 24 else PALE
        p.line([(-174, y), (-167 if i % 4 else -163, y)], c, 0.85 if i % 4 else 1.3)
    for bottom, top, col in [(-87, -12, "#499980"), (-10, 31, AMBER), (33, 73, "#df5546")]:
        p.box(-221, bottom, -214, top, col, rad=0.6)
    p.arrow(-193, -111, 5.4, "down", AMBER)
    p.txt(-193, -121, "RETURN", 5.9, AMBER, True)
    p.dx = -76 if swapped else 0
    # Four neutral bays. The active colours are on physical moving carriages.
    for n, x in enumerate((-126, -75, -24, 27), 1):
        p.inset(x - 20, -92, x + 20, 91, "#304c54", 3.1)
        p.txt(x, 79.5, "0" + str(n), 10.3, SILK, True)
        p.arrow(x, 61, 5.1, "up")
        p.arrow(x, -58, 5.1, "down")
        p.box(x - 9.5, -48, x + 9.5, 49, SHADOW, EDGE, 6)
        p.box(x - 3, -45, x + 3, 46, "#0b141b", rad=3)
        for t in range(-3, 4):
            for sign in (-1, 1):
                p.line(
                    [
                        (x + sign * 11.6, t * 11),
                        (x + sign * (17 if t in (-3, 0, 3) else 14), t * 11),
                    ],
                    AMBER if t == 0 else PALE,
                    0.75,
                )
        p.circle(x, -74, 7.3, SHADOW, EDGE, 0.75)
    p.txt(-49, -102, "TRAVEL     /     FOUR CHANNELS", 6.4, PALE)
    p.dx = 0
    # Recesses for four cardinal switches and the private tactile cue.
    p.circle(140, 0, 79, INK, "#789096", 0.6)
    p.circle(140, 0, 74, None, "#45616a", 0.6)
    p.circle(140, 0, 50, None, "#5f7b80", 0.45)
    for a, b, d in ((0, 53, "up"), (0, -53, "down"), (-61, 0, "left"), (61, 0, "right")):
        x = 140 + a
        p.inset(x - 21, b - 19, x + 21, b + 19, SHADOW, 5)
        p.arrow(140 + a * 0.50, b * 0.50, 3.6, d, AMBER)
    p.box(120, -22, 160, 22, SHADOW, "#9aabac", 3)
    p.txt(140, 86, "LAMP", 5.2, PALE)
    p.circle(140, 100, 9, SHADOW, EDGE, 0.85)
    p.txt(80, -94, "STEP", 5.2, PALE)
    for n in range(4):
        p.circle(95 + n * 30, -94, 6.8, SHADOW, EDGE, 0.7)
    p.txt(208, -94, "END", 5.2, PALE)
    # Screen-printed asset tag, calibration marks and physical edge wear.
    p.dx = -76 if swapped else 0
    p.box(-151, -144, 54, -121, INK, EDGE, 2)
    p.box(-147, -141, -124, -124, AMBER, rad=1)
    p.txt(-135.5, -132.5, "04", 10, INK, True)
    p.txt(-117, -132.5, "FIELD SERVICE", 9, SILK, True, "lm")
    p.txt(46, -132.5, "CONTROL   /   A", 6.6, PALE, False, "rm")
    p.dx = 0
    p.line([(67, -121), (222, -121)], EDGE, 0.6)
    p.txt(67, -133, "MOBILE BENCH     /     04 - A", 6.4, SILK, False, "lm")
    for i in range(11):
        x = 166 + i * 5
        p.line([(x, -139), (x + 5, -128)], AMBER if i >= 7 else EDGE, 2.4)
    for x in (-231, -18 if swapped else -155.5, 57.5, 231):
        for y in (-144, 129):
            p.screw(x, y, 2.7)
    p.worn(520, 291)
    return _png(p.img, 22)


@lru_cache(maxsize=1)
def lid():
    p = Plate((-245, 0, 245, 300), "#32484e")
    p.box(-239, 6, 239, 294, None, "#172a31", 9, 1)
    p.box(-237, 8, 237, 292, None, EDGE, 8, 0.5)
    p.inset(-230, 17, 230, 283, "#243d44", 7)
    p.inset(-163, 88, 163, 248, "#17272e", 9)
    p.box(-154, 96, 154, 240, "#0c191c", "#5f7271", 5, 0.8)
    p.box(-156, 254, -117, 274, AMBER, rad=1.5)
    p.txt(-136.5, 264, "04", 13, INK, True)
    p.txt(-108, 263.7, "FIELD SERVICE", 12, SILK, True, "lm")
    p.txt(157, 263.7, "TIME   /   FAULTS", 9, PALE, False, "rm")
    for x in (-195, 195):
        p.inset(x - 25, 92, x + 25, 245, NAVY, 5)
        for i in range(17):
            y = 102 + i * 8.3
            p.box(x - 18, y - 2, x + 18, y + 1, "#819799", rad=1)
            p.box(x - 18, y - 1, x + 18, y + 2.6, SHADOW, rad=1.2)
        for y in (38, 261):
            p.screw(x, y, 4)
    p.inset(-163, 29, 163, 75, NAVY, 4)
    for n, (x, label) in enumerate(((-151, "OPERATOR"), (-48, "OBSERVER"), (60, "READER"))):
        p.box(x, 41, x + 21, 63, AMBER if n == 0 else SILK, rad=1)
        p.txt(x + 10.5, 51.5, "ABC"[n], 13, INK, True)
        p.txt(x + 27, 51.5, label, 9.0, SILK, True, "lm")
    for x in (-220, 220):
        for y in (27, 273):
            p.screw(x, y)
    for x in (-156, 156):
        for y in (93, 243):
            p.screw(x, y, 2.4)
    p.worn(560, 281)
    return _png(p.img, 23)


def make(layout):
    """Return the three original RGB textures for MjModel.from_xml_string."""
    directions = tuple(
        tuple(layout["manual_dir"][str(i)][c] for c in COLUMNS) for i in range(1, 10)
    )
    sliders = tuple(layout["manual_color"][c] for c in COLUMNS)
    return {
        "manual.png": _manual(directions, sliders),
        "panel.png": panel(layout.get("bank_right", False)),
        "lid.png": lid(),
    }


@lru_cache(maxsize=1)
def safety_card():
    """Original three role pictograms on the back of the operator reference."""
    img = Image.new("RGB", (660, 900), "#153139")
    p = ImageDraw.Draw(img)
    p.rounded_rectangle((14, 14, 646, 886), radius=22, outline="#e3c585", width=5)
    p.rounded_rectangle((32, 37, 628, 193), radius=15, fill="#eec36e")

    def word(x, y, s, size, col=SILK):
        p.text((x, y), s, font=_font(size), fill=col, anchor="mm", stroke_width=1)

    word(330, 93, "RELAY  /  04", 65, INK)
    word(330, 156, "FIELD   OPERATIONS", 26, INK)
    for i, (title, sub) in enumerate(
        [("OPERATOR", "LOCAL VIEW"), ("OBSERVER", "NO AUDIO"), ("READER", "NO VOICE")]
    ):
        y = 308 + 192 * i
        p.ellipse((62, y - 70, 202, y + 70), fill="#f7e6c2")
        if i == 0:
            p.polygon(
                (
                    (83, y),
                    (107, y - 21),
                    (133, y - 28),
                    (160, y - 20),
                    (182, y),
                    (160, y + 20),
                    (132, y + 27),
                    (106, y + 21),
                ),
                fill=INK,
            )
            p.ellipse((117, y - 16, 147, y + 16), fill=SILK)
        elif i == 1:
            p.arc((94, y - 46, 170, y + 32), 160, 418, fill=INK, width=10)
            p.arc((112, y - 29, 150, y + 8), 180, 459, fill=INK, width=9)
            p.arc((108, y + 5, 151, y + 48), 0, 212, fill=INK, width=9)
        else:
            p.rounded_rectangle((116, y - 51, 148, y + 16), radius=15, fill=INK)
            p.arc((102, y - 28, 162, y + 30), 0, 180, fill=INK, width=8)
            p.line((132, y + 28, 132, y + 43), fill=INK, width=8)
            p.line((108, y + 45, 155, y + 45), fill=INK, width=8)
        p.line((84, y - 46, 180, y + 46), fill="#c53627", width=14)
        word(414, y - 25, title, 47)
        word(414, y + 34, sub, 29, "#f0c575")
        p.line((60, y + 95, 595, y + 95), fill="#5d7978", width=3)
    for x in range(65, 580, 39):
        p.line((x, 840, x + 16, 816), fill="#eec36e", width=12)
    return _png(img, 304)


@lru_cache(maxsize=3)
def badge(role):
    # Original role signage, distinct from the moving clue colors.
    fg, bg = {
        "A": ("#fff6d8", "#99362c"),
        "B": ("#0a2530", "#f7bf56"),
        "C": ("#eef9fb", "#14575a"),
    }[role]
    im = Image.new("RGB", (384, 192), bg)
    p = ImageDraw.Draw(im)
    p.rounded_rectangle((6, 6, 377, 185), 10, outline=fg, width=5)
    p.text((69, 93), role, font=_font(124), fill=fg, anchor="mm", stroke_width=2)
    p.line((136, 22, 136, 171), fill=fg, width=4)
    p.text(
        (252, 147),
        {"A": "NO COLOR", "B": "NO AUDIO", "C": "NO VOICE"}[role],
        font=_font(30),
        anchor="mm",
        fill=fg,
        stroke_width=1,
    )
    x, y = 252, 73
    if role == "A":
        p.polygon(
            [
                (x - 70, y),
                (x - 34, y - 31),
                (x, y - 39),
                (x + 34, y - 31),
                (x + 70, y),
                (x + 34, y + 31),
                (x, y + 39),
                (x - 34, y + 31),
            ],
            fill=fg,
        )
        p.ellipse((x - 21, y - 20, x + 21, y + 20), fill=bg)
    if role == "B":
        p.arc((x - 46, y - 39, x + 46, y + 44), 175, 365, fill=fg, width=12)
        for d in [-46, 46]:
            p.rounded_rectangle((x + d - 10, y - 6, x + d + 10, y + 37), 6, fill=fg)
    if role == "C":
        p.rounded_rectangle((x - 17, y - 46, x + 17, y + 12), 16, fill=fg)
        p.arc((x - 32, y - 30, x + 32, y + 28), 0, 180, fill=fg, width=8)
        p.line((x, y + 27, x, y + 42), fill=fg, width=6)
        p.line((x - 20, y + 42, x + 20, y + 42), fill=fg, width=7)
    p.line((x - 54, y - 43, x + 54, y + 43), fill=bg, width=17)
    p.line((x - 54, y - 43, x + 54, y + 43), fill=fg, width=9)
    return _png(im, 77)

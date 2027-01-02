"""Regenerate the six square carton faces with Pillow 13's built-in font."""

from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S = 4
PAPER, INK, LEAF = "#fff5dc", "#123f38", "#5f9b45"
SUN, GOLD, PLUM = "#ffd267", "#f89f26", "#582c54"
# Labels follow the carton order and the masses in env/layout.py.
PRODUCTS = [
    ("OATS", 70, "#006e69"),
    ("MINT", 90, "#008878"),
    ("PEAR", 110, "#00625e"),
    ("CORN", 75, "#d8551e"),
    ("PLUM", 100, "#cd431d"),
    ("ZEST", 120, "#e96921"),
]


def face(name, grams, band):
    page = Image.new("RGB", (256 * S, 256 * S), PAPER)
    draw = ImageDraw.Draw(page)

    def scale(p):
        return tuple(round(v * S) for v in p)

    def poly(points, color):
        draw.polygon([scale(p) for p in points], fill=color)

    def oval(x, y, rx, ry, color):
        draw.ellipse(scale((x - rx, y - ry, x + rx, y + ry)), fill=color)

    def line(a, b, color, w=2):
        draw.line([scale(a), scale(b)], fill=color, width=round(w * S))

    def label(text, y, size, color, stroke):
        font = ImageFont.load_default(size * S)
        draw.text(scale((128, y)), text, font=font, fill=color, anchor="mm",
                  stroke_width=round(stroke * S), stroke_fill=color)

    def leaf(x, y, dx, dy, width, light, dark):
        # A pointed leaf with one light face and one shaded face.
        r = width / (dx * dx + dy * dy) ** .5
        for side, color in ((1, light), (-1, dark)):
            edge = []
            for j in range(21):
                t = j / 20
                k = side * r * sin(pi * t)
                edge.append((x + t * dx - k * dy, y + t * dy + k * dx))
            poly(edge, color)

    # Broad blocks of colour survive texture minification in the wrist camera.
    draw.rectangle(scale((0, 0, 256, 8)), fill=band)
    oval(128, 353, 302, 235, band)
    for x, y, r in [(23, 168, 7), (51, 191, 4), (209, 163, 6), (229, 190, 3)]:
        poly([(x + cos(j * pi / 4) * (r if j % 2 == 0 else r / 3),
               y + sin(j * pi / 4) * (r if j % 2 == 0 else r / 3)) for j in range(8)], SUN)
    label(name, 48, 73, band, 2.3)

    if name == "OATS":
        for x, y in [(73, 110), (184, 102), (129, 85)]:
            line((128, 211), (x, y), SUN, 4)
            for j in range(4):
                a = x + (128 - x) * (j + 1) / 6
                b = y + (211 - y) * (j + 1) / 6
                for s in (-1, 1):
                    leaf(a, b, (x - 128) / 6 + s * 16, -20, 7, GOLD, SUN)
        line((111, 199), (145, 199), PAPER, 5)
    elif name == "MINT":
        for dx, dy, w in [(6, -117, 29), (-83, -77, 30), (83, -63, 31)]:
            leaf(127, 201, dx, dy, w, "#bade70", "#40974b")
            line((127, 201), (127 + dx * .84, 201 + dy * .84), INK, 2)
            for j in (3, 5):
                x, y = 127 + dx * j / 10, 201 + dy * j / 10
                for s in (-1, 1):
                    line((x, y), (x + .15 * (dx + s * dy), y + .15 * (dy - s * dx)), INK, 1.6)
    elif name == "PEAR":
        line((128, 124), (118, 85), INK, 5)
        leaf(122, 103, 51, -19, 11, LEAF, INK)
        oval(128, 135, 25, 28, "#b1ce48")
        oval(128, 173, 41, 35, "#b1ce48")
        oval(120, 172, 32, 32, "#e1e960")
        for x, y in [(97, 172), (106, 160), (109, 180), (117, 165), (117, 150)]:
            oval(x, y, 2, 2, LEAF)
    elif name == "CORN":
        oval(128, 148, 33, 63, GOLD)
        for i in range(-3, 4):
            for j in range(-2, 3):
                if i * i + j * j < 12:
                    oval(128 + j * 12, 148 + i * 16, 5.5, 7.5, SUN if j >= 0 else "#ffe995")
        leaf(129, 210, -64, -92, 18, INK, LEAF)
        leaf(113, 210, 85, -84, 21, "#95c74e", LEAF)
    elif name == "PLUM":
        line((119, 132), (140, 87), INK, 5)
        leaf(134, 100, -59, -6, 14, INK, LEAF)
        oval(133, 160, 49, 47, PLUM)
        oval(113, 157, 34, 43, "#933e77")
        oval(110, 139, 14, 10, "#d384ab")
        leaf(139, 95, 53, 26, 13, LEAF, INK)
    else:
        leaf(113, 122, -58, -34, 16, INK, LEAF)
        leaf(135, 109, 50, -25, 11, INK, LEAF)
        for r, c in [(56, GOLD), (50, PAPER), (45, "#ffb218")]:
            oval(128, 154, r, r, c)
        for j in range(8):
            angle = pi * j / 4 + .14
            line((128, 154), (128 + 47 * cos(angle), 154 + 47 * sin(angle)), PAPER, 3)
        oval(128, 154, 7, 7, PAPER)

    label(f"NET WT  {grams} g", 232, 16, PAPER, .3)
    line((18, 232), (62, 232), PAPER, 1.5)
    line((194, 232), (238, 232), PAPER, 1.5)
    return page.resize((256, 256), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    for letter, product in zip("abcdef", PRODUCTS):
        face(*product).save(Path(__file__).with_name(letter + ".png"), optimize=True)

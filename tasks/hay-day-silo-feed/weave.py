"""Generate original wraparound jute and two-colour ink maps for the mill."""

from math import cos, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 2048, 768


def lettering(draw, x, y, title, pt, ink):
    for file in ("georgiab.ttf", "DejaVuSerif-Bold.ttf", "arialbd.ttf"):
        try:
            font = ImageFont.truetype(file, pt)
            break
        except OSError:
            pass
    else:
        font = ImageFont.load_default(pt)
    draw.text((x, y), title, font=font, anchor="mm", fill=ink)


def ears(draw, x, y, ink):
    for angle in (-0.53, 0, 0.53):

        def point(a, b, angle=angle):
            b += 0 if angle == 0 else 29
            return x + 125 * sin(angle) + a * cos(angle) - b * sin(angle), y + a * sin(
                angle
            ) + b * cos(angle)

        draw.line(
            [point(0, -87), point(0, 112 if not angle else 96)], fill=ink, width=8
        )
        for h in (-62, -31, 0, 31):
            for sign in (-1, 1):
                draw.polygon(
                    [
                        point(sign * a, b + h)
                        for a, b in [
                            (5, 17),
                            (24, 7),
                            (34, -11),
                            (33, -31),
                            (14, -19),
                            (5, -5),
                        ]
                    ],
                    ink,
                )
                draw.line([point(sign * 30, h - 26), point(sign * 40, h - 51)], ink, 3)
        draw.polygon(
            [point(a, b) for a, b in [(0, -63), (-11, -86), (0, -115), (11, -86)]], ink
        )
        draw.line([point(0, -89), point(0, -128)], ink, 3)


def cob(draw, x, y, ink):
    for i in range(5):
        for j in range(8):
            if j == 0 and i in (0, 4):
                continue
            cx = x + (i - 2) * (22 + j * 0.85)
            cy = y - 98 + j * 24 + (i % 2) * 3
            draw.rounded_rectangle(
                (cx - 10, cy - 10, cx + 10, cy + 10), radius=6, fill=ink
            )
    for s in (-1, 1):
        draw.polygon(
            [
                (x + s * a, y + b)
                for a, b in [
                    (3, 110),
                    (59, 57),
                    (89, -21),
                    (141, -66),
                    (115, 6),
                    (99, 62),
                    (61, 97),
                ]
            ],
            ink,
        )
        draw.polygon(
            [
                (x + s * a, y + b)
                for a, b in [
                    (1, 115),
                    (45, 107),
                    (103, 73),
                    (148, 29),
                    (109, 94),
                    (62, 116),
                    (0, 128),
                ]
            ],
            ink,
        )


def print_design(wheat):
    # One repeat around the whole bag. The two panels face -Y and +Y.
    cloth = (230, 188, 134) if wheat else (255, 213, 93)
    ink = (111, 39, 19) if wheat else (19, 65, 48)
    accent = (177, 67, 31) if wheat else (17, 102, 77)
    label = Image.new("RGB", (WIDTH, HEIGHT), cloth)
    draw = ImageDraw.Draw(label)
    for y, h, c in [
        (3, 43, accent),
        (47, 7, ink),
        (78, 11, accent),
        (102, 4, ink),
        (643, 5, ink),
        (659, 24, accent),
        (697, 7, ink),
    ]:
        draw.rectangle((0, y, WIDTH, y + h), fill=c)
    for cx in [512, 1536]:
        if wheat:
            ears(draw, cx, 316, ink)
        else:
            cob(draw, cx, 316, ink)
        lettering(
            draw, cx, 491, "WHEAT" if wheat else "CORN", 89 if wheat else 105, ink
        )
        draw.line((cx - 174, 558, cx + 174, 558), ink, 5)
        lettering(draw, cx, 593, "2  U N I T S", 39, ink)
    for cx in (0, 1024, 2048):
        for radius, line in [(133, 8), (118, 3)]:
            draw.ellipse(
                (cx - radius, 365 - radius, cx + radius, 365 + radius),
                outline=accent,
                width=line,
            )
        lettering(draw, cx, 363, "W" if wheat else "C", 160, ink)
        for s in (-1, 1):
            x = cx + 199 * s
            draw.line((x, 0, x, HEIGHT), accent, 9)
            draw.line((x + 13 * s, 0, x + 13 * s, HEIGHT), accent, 4)
    # Continuous running stitch along the folded collar.
    for x in range(0, WIDTH, 28):
        draw.line((x, 29, x + 21, 29), fill=(64, 38, 19), width=9)
        draw.line((x, 26, x + 19, 26), fill=(251, 230, 177), width=5)
    return np.asarray(label, dtype=np.float32)


def fabric(wheat):
    rng = np.random.default_rng(412 if wheat else 95)
    design = print_design(wheat)
    y, x = np.mgrid[:HEIGHT, :WIDTH].astype("f4")
    # Three warp threads per mm, with slightly different spacing and dye uptake.
    warp = (
        x + 1.9 * np.sin(0.032 * y + 0.014 * x) + 1.3 * np.sin(0.009 * y - 0.032 * x)
    ) / 6.75
    weft = (
        y + 1.1 * np.cos(0.026 * x - 0.012 * y) + 0.8 * np.sin(0.043 * x + 0.03 * y)
    ) / 6.23
    a, b = np.cos(np.pi * warp), np.cos(np.pi * weft)
    relief = np.where(a * b >= 0, abs(a), abs(b))
    grain = 0.735 + 0.39 * relief + 0.09 * np.sin(5.6 * (warp + weft))
    grain += rng.normal(0, 0.044, (HEIGHT, WIDTH)).astype("f4")
    grain += rng.normal(0, 0.041, 330)[np.floor(warp).astype(int)]
    grain += rng.normal(0, 0.034, 128)[np.floor(weft).astype(int)]
    # Weathering at the gussets and narrow compressed seam.
    grain -= 0.18 * np.exp(-(((y - 60) / 8) ** 2)) + 0.28 * (y / HEIGHT) ** 12
    grain += 0.037 * np.sin(0.16 * x + 0.015 * y) * np.exp(-(((y - 124) / 80) ** 2))
    grain -= 0.11 * np.cos(np.pi * x / 256) ** 14
    faded = rng.random((HEIGHT, WIDTH)) < 0.024
    design[faded] = design[faded] * 0.52 + [105, 85, 60]
    return Image.fromarray(np.clip(design * grain[..., None], 0, 255).astype("uint8"))


if __name__ == "__main__":
    for name in ("wheat", "corn"):
        fabric(name == "wheat").save(Path("surfaces") / (name + ".png"))

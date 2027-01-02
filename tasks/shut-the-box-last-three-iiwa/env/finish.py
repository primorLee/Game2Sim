"""Procedural materials. These only write texture memory, never state or contacts."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def wood(rng, n, colour):
    y, x = np.mgrid[:n, :n] / n
    grain = (
        y * 52
        + 1.2 * np.sin(6.28 * x + 3 * np.cos(12.56 * y))
        + 0.35 * np.sin(x * 18.85 + y * 6.28)
    )
    r = grain + np.sin(6.28 * grain) * 0.12
    tone = (
        1
        + 0.115 * np.sin(6.28 * r)
        + 0.065 * np.sin(18.85 * grain)
        + 0.18 * np.sin(12.56 * y + x * 6.28)
    )
    tone += rng.normal(0, 0.075, (n, n))
    tone += rng.normal(0, 0.045, (n, 1))
    return np.clip(tone[..., None] * colour, 0, 255).astype("uint8")


def make(name, n):
    rng = np.random.default_rng(310 + sum(map(ord, name)))
    if name == "oak":
        return wood(rng, n, [127, 75, 45])
    if name == "walnut":
        return wood(rng, n, [93, 50, 29])
    if name == "shut":
        a = Image.fromarray(wood(rng, n, [38, 73, 66]))
        dr = ImageDraw.Draw(a)
        dr.rounded_rectangle((6, 6, n - 6, n - 6), 20, outline="#dab675", width=5)
        dr.rounded_rectangle((15, 15, n - 15, n - 15), 14, outline="#a38857", width=2)
        dr.line(
            [(59, 133), (110, 175), (197, 86)], fill="#ffe3a1", width=14, joint="curve"
        )
        return np.rot90(np.asarray(a)[::-1])
    if name == "plaque":
        return plaque(n)
    if name == "enamel":
        return enamel(n, rng)
    if name.startswith("ivory"):
        a = Image.fromarray(wood(rng, n, [218, 178, 115]))
        dr = ImageDraw.Draw(a)
        dr.rounded_rectangle(
            (8, 8, n - 8, n - 8), radius=24, outline="#532c19", width=5
        )
        dr.rounded_rectangle(
            (16, 16, n - 16, n - 16), radius=19, outline="#fff1bd", width=2
        )
        dr.text(
            (n // 2, n // 2 - 7),
            name[-1],
            font=ImageFont.load_default(size=172),
            fill="#2e1a12",
            anchor="mm",
            stroke_width=5,
        )
        dr.line((108, 224, 148, 224), fill="#512610", width=5)
        return np.rot90(np.array(a))
    raise ValueError(name)


def paint(m):
    for i in range(m.ntex):
        tex = m.texture(i)
        img = make(tex.name, int(m.tex_width[i]))
        a = m.tex_adr[i]
        m.tex_data[a : a + img.size] = img.ravel()
    return m


def enamel(n, rng):
    # Draw directly in millimetres in the player plane and convert to box UVs.
    xsize = 2184
    ysize = 1520
    # Stained hardwood sealed with a green lacquer.
    panel = wood(rng, 1024, [34, 100, 84])
    a = Image.fromarray(panel).resize((xsize, ysize))
    dr = ImageDraw.Draw(a)
    brass = "#d4b882"

    def label(x, y, msg, size, colour=brass):
        dr.text(
            (x, y),
            msg,
            font=ImageFont.load_default(size=size),
            fill=colour,
            anchor="mm",
        )

    dr.rounded_rectangle((32, 32, xsize - 32, ysize - 32), 24, outline=brass, width=3)
    dr.rounded_rectangle(
        (41, 41, xsize - 41, ysize - 41), 22, outline="#988358", width=2
    )
    for k in range(65, 2115, 17):
        dr.line((k, 22, k + 7, 22), fill="#98aa90", width=2)
        dr.line((k, 1498, k + 7, 1498), fill="#98aa90", width=2)
    for i in range(9):
        x = xsize // 2 + (i - 4) * 224
        dr.rounded_rectangle(
            (x - 100, 204, x + 100, 758), 17, outline="#bcac73", width=3
        )
        dr.rounded_rectangle((x - 93, 211, x + 93, 751), 14, outline="#83a58b", width=2)
        for y in (318, 624):
            dr.polygon(
                [(x, y - 15), (x - 14, y), (x, y + 15), (x + 14, y)], fill="#89ad91"
            )
    label(1092, 115, "S H U T   T H E   B O X", 58)
    for x1, x2 in ((142, 640), (1544, 2042)):
        dr.line((x1, 115, x2, 115), fill=brass, width=4)
        for x in (x1, x2):
            dr.polygon([(x, 103), (x - 12, 115), (x, 127), (x + 12, 115)], fill=brass)
    dr.line((126, 808, 2058, 808), fill="#adac74", width=3)
    for x, msg in [(496, "R O L L"), (1092, "C O N F I R M"), (1688, "D I C E")]:
        dr.rounded_rectangle(
            (x - 273, 864, x + 273, 1400), 29, outline="#88ab90", width=3
        )
        label(x, 1315, msg, 43, "#efcf92")
    for radius in (166, 175):
        dr.ellipse(
            (496 - radius, 1064 - radius, 496 + radius, 1064 + radius),
            outline=brass,
            width=3,
        )
    return np.rot90(np.asarray(a.resize((n, n))))


def plaque(n):
    a = Image.fromarray(wood(np.random.default_rng(743), n, [45, 66, 63]))
    dr = ImageDraw.Draw(a)
    dr.rounded_rectangle((6, 6, 249, 249), 10, outline="#deb478", width=2)
    dr.line((36, 70, 220, 70), fill="#deb478", width=2)
    for j, msg in enumerate(
        (
            "TABLE RULES",
            "Roll two dice",
            "Match the sum",
            "Pull to confirm",
            "Clear all nine",
        )
    ):
        dr.text(
            (128, 44 + j * 41),
            msg,
            font=ImageFont.load_default(size=20 if j else 24),
            fill="#ffedc6" if j else "#ffd381",
            anchor="mm",
        )
    return np.rot90(np.asarray(a))

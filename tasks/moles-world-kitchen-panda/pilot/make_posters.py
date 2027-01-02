"""Draws the printed pictures on the walls: python -m pilot.make_posters
Two views of a country estate, a menu, and the face of the clocks. All are our own. The photos on the menu are pictures
of the pots in this kitchen. Writes <name>_{rgb,normal,orm}.jpg into env/scenery."""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT, N, BIG = Path(__file__).resolve().parent.parent / "env" / "scenery", 1024, 2048
rng = np.random.default_rng(3)
letters = lambda size: ImageFont.load_default(size)


def save(name, img, rough=.55):
    img.convert("RGB").resize((N, N), Image.LANCZOS).save(OUT / f"{name}_rgb.jpg", quality=92)
    Image.new("RGB", (N, N), (128, 128, 255)).save(OUT / f"{name}_normal.jpg", quality=90)
    Image.new("RGB", (N, N), (255, int(255 * rough), 0)).save(OUT / f"{name}_orm.jpg", quality=90)


def grain(img, much=10):
    """Paint and paper: soft blotches and a fine grain."""
    a = np.asarray(img.convert("RGB"), float)
    blot = Image.fromarray((rng.random((64, 64)) * 255).astype(np.uint8)).resize(img.size, Image.BICUBIC)
    a += (np.asarray(blot, float)[..., None] / 255 - .5) * 2.2 * much + rng.normal(0, much * .45, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def shade(size, top, bottom):
    t = np.linspace(0, 1, size[1])[:, None, None]
    return Image.fromarray(np.broadcast_to(np.array(top) * (1 - t) + np.array(bottom) * t, (size[1], size[0], 3)).astype(np.uint8))


def landscape(title, sky, sun, hills, mill):
    """Hills one behind the other, a lake, fields, a farm house, and a wind mill. The wall shows it 3 wide and 4 high."""
    w, h = BIG, BIG
    img = shade((w, h), *sky)
    glow = Image.new("L", (w, h))
    ImageDraw.Draw(glow).ellipse((sun[0] - 420, sun[1] - 320, sun[0] + 420, sun[1] + 320), fill=150)
    img.paste((255, 236, 190), (0, 0), glow.filter(ImageFilter.GaussianBlur(150)))
    d = ImageDraw.Draw(img)
    d.ellipse((sun[0] - 110, sun[1] - 82, sun[0] + 110, sun[1] + 82), fill=(255, 244, 214))
    clouds = Image.new("L", (w, h))
    c = ImageDraw.Draw(clouds)
    for x, y, s in ((380, 330, 1.0), (1500, 240, 1.3), (1050, 520, .7)):
        for _ in range(16):
            a, b, r = x + rng.normal(0, 130 * s), y + rng.normal(0, 18 * s), rng.uniform(40, 85) * s
            c.ellipse((a - r * 1.5, b - r * .6, a + r * 1.5, b + r * .6), fill=190)
    img.paste((255, 250, 240), (0, 0), clouds.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    xs = np.arange(0, w + 8, 8)
    for k, color in enumerate(hills):
        base = 860 + 190 * k
        line = base + (70 + 12 * k) * np.sin(xs / (330 + 60 * k) + 1.7 * k + sun[0]) + 26 * np.sin(xs / 120 + 2.3 * k)
        d.polygon([(0, h), *zip(xs.tolist(), line.tolist()), (w, h)], fill=color)
        if k in (1, 2):  # rows of a field, and trees on the ridge
            for j in range(26):
                x = j * 84 + rng.uniform(-20, 20)
                y = float(np.interp(x, xs, line))
                r = rng.uniform(16, 34) * (1 + .4 * k)
                dark = tuple(int(v * rng.uniform(.55, .72)) for v in color)
                d.ellipse((x - r, y - 1.5 * r, x + r, y + .5 * r), fill=dark)
                d.ellipse((x - .7 * r, y - 1.4 * r, x + .3 * r, y - .3 * r), fill=tuple(int(v * .86) for v in color))
        if k == 3:
            for j in range(-16, 30):
                d.line([(j * 90, h), (900 + (j * 90 - 900) * .22, base + 130)], fill=tuple(int(v * .84) for v in color), width=9)
    d.ellipse((1180, 1390, 1900, 1520), fill=(122, 168, 186)); d.ellipse((1260, 1402, 1780, 1450), fill=(176, 206, 212))
    def house(x, y, s, roof):
        d.rectangle((x, y - 150 * s, x + 260 * s, y), fill=(240, 226, 198)); d.rectangle((x + 190 * s, y - 150 * s, x + 260 * s, y), fill=(214, 196, 164))
        d.polygon([(x - 34 * s, y - 145 * s), (x + 60 * s, y - 275 * s), (x + 225 * s, y - 275 * s), (x + 296 * s, y - 145 * s)], fill=roof)
        d.rectangle((x + 178 * s, y - 318 * s, x + 206 * s, y - 250 * s), fill=(168, 120, 96))
        d.rectangle((x + 105 * s, y - 92 * s, x + 155 * s, y), fill=(112, 74, 48))
        for a in (28, 200):
            d.rectangle((x + a * s, y - 108 * s, x + (a + 42) * s, y - 62 * s), fill=(92, 120, 134), outline=(250, 244, 230), width=max(int(6 * s), 2))
    house(360, 1540, 1.35, (176, 74, 56)); house(820, 1450, .8, (190, 112, 66))
    if mill:
        x, y = 1360, 1330
        d.polygon([(x - 90, y), (x - 55, y - 330), (x + 55, y - 330), (x + 90, y)], fill=(236, 222, 196)); d.polygon([(x - 70, y - 325), (x, y - 420), (x + 70, y - 325)], fill=(150, 62, 50))
        for q in range(4):
            a = .4 + q * math.pi / 2
            e, n = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
            o = np.array((x, y - 335))
            d.line([tuple(o), tuple(o + 265 * e)], fill=(96, 64, 44), width=12)
            d.polygon([tuple(o + 60 * e), tuple(o + 265 * e), tuple(o + 265 * e + 60 * n), tuple(o + 60 * e + 60 * n)], fill=(250, 242, 224), outline=(150, 120, 90))
    d.rectangle((0, 1740, w, h), fill=(243, 234, 212))
    d.text((w / 2, 1862), title, fill=(92, 58, 44), font=letters(150), anchor="mm")
    img = grain(img.filter(ImageFilter.GaussianBlur(1.5)))
    frame = Image.new("RGB", (w, h), (243, 234, 212))
    frame.paste(img.resize((w - 160, h - 120)), (80, 60))
    return frame


def menu(photos):
    img = Image.new("RGB", (BIG, BIG), (240, 230, 206))
    d = ImageDraw.Draw(img)
    d.rectangle((60, 46, BIG - 60, BIG - 46), outline=(126, 62, 44), width=10)
    d.text((BIG / 2, 190), "TODAY'S KITCHEN", fill=(126, 62, 44), font=letters(165), anchor="mm")
    d.line((300, 300, BIG - 300, 300), fill=(126, 62, 44), width=6)
    for k, (dish, text) in enumerate((("bun", "Steamed buns"), ("egg", "Fried eggs"), ("roast", "Roast meat"), ("mushroom", "Cream mushrooms"))):
        x, y = 560 + 930 * (k % 2), 700 + 800 * (k // 2)
        round_ = Image.new("L", (720, 540))
        ImageDraw.Draw(round_).ellipse((0, 0, 719, 539), fill=255)
        d.ellipse((x - 376, y - 286, x + 376, y + 286), fill=(126, 62, 44))
        img.paste(photos[dish].resize((720, 540), Image.LANCZOS), (x - 360, y - 270), round_)
        d.text((x, y + 372), text, fill=(74, 48, 38), font=letters(96), anchor="mm")
    return grain(img, 6)


def dial():
    """The printed face of a stove clock: blue while the dish cooks, green while it stays warm, and numbers for whole cooking times."""
    img = Image.new("RGB", (BIG, BIG), (226, 218, 198))
    d, c = ImageDraw.Draw(img), BIG / 2
    ring = lambda r0, r1, a, b, color: (d.pieslice((c - r1, c - r1, c + r1, c + r1), a - 90, b - 90, fill=color), d.ellipse((c - r0, c - r0, c + r0, c + r0), fill=(226, 218, 198)))
    d.pieslice((c - 790, c - 790, c + 790, c + 790), -90, -30, fill=(70, 98, 134)); d.pieslice((c - 790, c - 790, c + 790, c + 790), -30, 270, fill=(104, 134, 92))
    d.ellipse((c - 640, c - 640, c + 640, c + 640), fill=(226, 218, 198))
    for k in range(60):
        a, r = k * math.pi / 30, 900 if k % 5 else 850
        d.line([(c + r * math.sin(a), c - r * math.cos(a)), (c + 970 * math.sin(a), c - 970 * math.cos(a))], fill=(44, 40, 38), width=10 if k % 5 else 26)
    for k in range(6):
        a = k * math.pi / 3
        d.text((c + 520 * math.sin(a), c - 520 * math.cos(a)), str(k), fill=(44, 40, 38), font=letters(210), anchor="mm")
    d.text((c, c + 270), "COOK  ·  WARM".replace("·", "-"), fill=(90, 82, 74), font=letters(74), anchor="mm")
    return grain(img, 7)


if __name__ == "__main__":
    save("dial_face", dial(), .35)
    save("poster_day", landscape("Life on the Manor", ((118, 168, 200), (236, 222, 190)), (1480, 560), ((146, 172, 168), (122, 154, 110), (104, 140, 78), (150, 156, 84)), True))
    save("poster_dusk", landscape("Harvest at Dusk", ((96, 92, 136), (246, 178, 120)), (620, 700), ((136, 112, 138), (112, 104, 96), (104, 110, 66), (176, 134, 66)), False))
    save("poster_menu", Image.new("RGB", (64, 64), (230, 220, 200)))  # a blank one first, because the photos come out of this kitchen
    import mujoco

    from env import look
    from env.world import World
    photos = {}
    for seed in range(40):
        lay = World.__init__ and __import__("env.layout", fromlist=["layout"]).layout(seed)
        if len(set(lay["dishes"])) == 4:
            break
    world = World(seed, look=look)
    stage = look.Stage(world)
    for i, dish in enumerate(lay["dishes"]):
        if dish in photos or i in lay["in_fridge"]:
            continue
        cam = mujoco.MjvCamera()
        cam.lookat[:], cam.distance, cam.azimuth, cam.elevation = (lay["rack"][i], -.012, .865), .24, 90, -58
        photos[dish] = Image.fromarray(stage.picture(cam, 960, 720, signs=False))
    save("poster_menu", menu(photos))

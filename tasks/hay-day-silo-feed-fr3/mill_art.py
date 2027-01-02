"""Generate original artwork for the drum badges and the chicken-feed order panel."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def pen(size):
    for font in ("DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(font, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def save(name):
    im.resize((256, 256), Image.Resampling.LANCZOS).save(
        Path("surfaces") / (name + ".png")
    )


def oval(x, y, w, h, fill, line=None, width=4):
    d.ellipse((x - w, y - h, x + w, y + h), fill=fill, outline=line, width=width)


def words(x, y, s, size, color):
    d.text((x, y), s, anchor="mm", font=pen(size), fill=color)


cream = "#fff0bb"
dark = "#173430"
gold = "#ffc345"
red = "#bd3724"
for crop in ("wheat", "corn", "hen", "order", "queue", "capacity"):
    im = Image.new("RGB", (512, 512), dark)
    d = ImageDraw.Draw(im)
    if crop in ("wheat", "corn"):
        wheat = crop == "wheat"
        d.rounded_rectangle(
            (5, 5, 506, 506),
            48,
            "#994319" if wheat else "#176041",
            outline=cream,
            width=13,
        )
        if wheat:
            for x in (166, 256, 346):
                d.line((x, 312, x, 105), gold, 11)
                for j in range(4):
                    for side in (-1, 1):
                        y = 286 - 50 * j
                        d.polygon(
                            [
                                (x, y),
                                (x + side * 36, y - 19),
                                (x + side * 42, y - 62),
                                (x + side * 13, y - 46),
                            ],
                            cream if j % 2 else gold,
                        )
                d.polygon([(x, 140), (x - 17, 92), (x, 53), (x + 17, 92)], cream)
        else:
            oval(256, 190, 94, 136, "#e58012", cream, 7)
            for j in range(7):
                for k in range(-2, 3):
                    if abs(k) == 2 and j in (0, 6):
                        continue
                    oval(
                        256 + k * 33,
                        86 + j * 34,
                        15,
                        16,
                        ("#ffd342", "#ffec74")[(j + k) % 2],
                    )
            for side in (-1, 1):
                d.polygon(
                    [
                        (256, 334),
                        (256 + side * 109, 292),
                        (256 + side * 144, 143),
                        (256 + side * 55, 232),
                    ],
                    "#aada4a",
                )
        words(256, 406, crop.upper(), 104 if not wheat else 96, cream)
    if crop == "hen":
        im.paste("#86241b", (0, 0, 512, 512))
        for r, c in [(250, gold), (235, cream), (222, dark), (210, "#256450")]:
            oval(256, 256, r, r, c)
        for x, y, r in [(146, 153, 41), (192, 119, 44), (247, 106, 48), (296, 130, 42)]:
            oval(x, y, r, r, "#ee4123", dark, 6)
        oval(263, 264, 111, 118, "#f7bf41", dark, 10)
        oval(296, 294, 32, 56, "#d7331a", dark, 7)
        d.polygon([(158, 252), (197, 179), (301, 200), (248, 329), (140, 319)], cream)
        oval(235, 217, 91, 88, "#fff6d5")
        d.polygon([(298, 198), (381, 232), (304, 253)], "#ffae1c", dark, 6)
        oval(269, 200, 15, 18, dark)
        oval(273, 194, 5, 6, "white")
        d.rounded_rectangle((84, 321, 428, 422), 20, red, cream, width=6)
        words(256, 368, "FEED", 83, cream)
    if crop == "order":
        d.rounded_rectangle((11, 9, 502, 503), 74, cream, outline=gold, width=17)
        d.polygon(
            [
                (182, 108),
                (141, 48),
                (373, 48),
                (325, 108),
                (432, 414),
                (373, 450),
                (129, 450),
                (80, 404),
            ],
            "#bd7e41",
        )
        d.rounded_rectangle((106, 159, 406, 429), 75, "#fff1bd")
        d.rectangle((164, 97, 348, 139), red)
        oval(256, 283, 95, 97, "#3d602e")
        oval(241, 272, 54, 53, "white")
        oval(238, 226, 32, 19, red)
        d.polygon([(281, 262), (332, 280), (281, 300)], gold)
        oval(259, 260, 8, 8, dark)
    if crop in ("queue", "capacity"):
        im = Image.new("RGB", (640, 128), dark)
        d = ImageDraw.Draw(im)
        words(
            320,
            60,
            "SILO   /   4" if crop == "capacity" else "2 WHEAT  +  1 CORN",
            98 if crop == "capacity" else 59,
            cream,
        )
    save(
        {"wheat": "wmark", "corn": "cmark", "capacity": "horizon"}.get(
            crop, crop + "_plate"
        )
    )

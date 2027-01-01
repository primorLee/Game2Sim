"""Print artwork on the original grain packets and enamel faceplates."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

out = Path("surfaces")


def letters(text, y, size, ink):
    for family in ("DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try:
            font = ImageFont.truetype(family, size)
            break
        except OSError:
            font = ImageFont.load_default(size)
    draw.text((256, y), text, anchor="mm", fill=ink, font=font)


for name, line in [("weigh", "INTAKE"), ("feed", "MILL"), ("horizon", "SILO   /   04")]:
    im = Image.new("RGB", (512, 512), "#182d33")
    draw = ImageDraw.Draw(im)
    draw.rectangle((7, 9, 505, 500), outline="#d3ad6b", width=6)
    letters(line, 245, 80 if name == "horizon" else 106, "#ffda92")
    im.crop((0, 178, 512, 315)).resize((512, 512)).save(out / (name + ".png"))

for crop in ("wheat", "corn"):
    wheat = crop == "wheat"
    bg = "#ad5524" if wheat else "#f6bc25"
    fg = "#fff2c6" if wheat else "#234339"
    for mark in (True, False):
        im = Image.new("RGB", (512, 512), bg)
        draw = ImageDraw.Draw(im)
        draw.rounded_rectangle((12, 12, 499, 499), radius=30, outline=fg, width=8)
        if mark:
            letters(crop[0].upper(), 240, 340, fg)
            letters("02", 435, 64, fg)
        else:
            letters(crop.upper(), 356, 100, fg)
            letters("LOT   /   02", 444, 44, fg)
            if wheat:
                for j in range(4):
                    y = 88 + j * 47
                    draw.polygon(
                        [(249, y + 50), (203, y + 25), (196, y - 6), (235, y + 8)],
                        fill=fg,
                    )
                    draw.polygon(
                        [(263, y + 50), (309, y + 25), (316, y - 6), (277, y + 8)],
                        fill=fg,
                    )
                draw.ellipse((240, 34, 272, 99), fill=fg)
                draw.rectangle((251, 82, 261, 280), fill=fg)
            else:
                for i in range(4):
                    for j in range(7):
                        x = 194 + i * 32
                        y = 52 + j * 29
                        draw.rounded_rectangle(
                            (x, y, x + 26, y + 24), radius=8, fill=fg
                        )
                for sign in (-1, 1):
                    draw.polygon(
                        [
                            (256, 287),
                            (256 + sign * 65, 257),
                            (256 + sign * 110, 135),
                            (256 + sign * 100, 242),
                        ],
                        fill=fg,
                    )
        im.save(out / ((crop[0] + "mark" if mark else crop) + ".png"))

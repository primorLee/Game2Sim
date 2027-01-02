"""Print artwork on the original silo drums and enamel faceplates."""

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


for name, line in [("weigh", "INTAKE"), ("feed", "MILL")]:
    im = Image.new("RGB", (512, 512), "#182d33")
    draw = ImageDraw.Draw(im)
    draw.rectangle((7, 9, 505, 500), outline="#d3ad6b", width=6)
    letters(line, 245, 106, "#ffda92")
    im.crop((0, 178, 512, 315)).resize((512, 512)).save(out / (name + ".png"))

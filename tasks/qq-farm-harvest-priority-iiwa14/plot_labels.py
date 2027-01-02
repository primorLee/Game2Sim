"""Generate the five enamel field markers from vector primitives."""

from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def typeface(pt):
    for f in ("DejaVuSans-Bold.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(f, pt)
        except OSError:
            pass
    return ImageFont.load_default(pt)


for i in range(5):
    im = Image.new("RGB", (512, 224), "#10382f")
    d = ImageDraw.Draw(im)
    points = []
    for k in range(10):
        a = pi * k / 5 - pi / 2
        r = 96 if k % 2 == 0 else 49
        points.append((107 + r * cos(a), 116 + r * sin(a)))
    d.polygon(points, "#ffb717", outline="#ffe689", width=7)
    d.ellipse((79, 86, 135, 144), fill="#fff3b0")
    d.text((347, 115), f"{i + 1:02}", fill="#fff5ce", anchor="mm", font=typeface(196))
    im.resize((256, 256), Image.Resampling.LANCZOS).save(
        Path("surfaces") / f"plot{i}.png"
    )

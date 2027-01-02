from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

im = Image.new("RGB", (1024, 1024), "#237d80")
p = ImageDraw.Draw(im)
for i in range(-1024, 2048, 85):
    for j in [0, 1]:
        for r, col in [(0, "#226d72"), (2, "#358d8e")]:
            p.line((i + r, 0, i + r + (-1) ** j * 1024, 1024), col, width=2)
for k, w, c in [
    (0, 18, "#144953"),
    (18, 6, "#e6b468"),
    (27, 3, "#e9ce99"),
    (43, 2, "#e9ce99"),
]:
    p.rectangle((k, k, 1023 - k, 1023 - k), outline=c, width=w)
for x in [68, 956]:
    for y in range(68, 970, 74):
        p.polygon([(x, y - 9), (x + 7, y), (x, y + 9), (x - 7, y)], fill="#ffd995")
rng = np.random.default_rng(73)
Image.fromarray(
    np.uint8(
        np.clip(np.array(im).astype(float) + rng.normal(0, 4, (1024, 1024, 1)), 0, 255)
    )
).save(Path(__file__).parent / "assets" / "quilt.png")

# python3 small.py FROM TO WIDTH [TO WIDTH]    makes copies of a picture, each at most WIDTH pixels wide and high, and saves them as WebP
import sys
from PIL import Image, ImageOps

with Image.open(sys.argv[1], formats=["PNG", "JPEG", "WEBP", "GIF"]) as picture:
    picture = ImageOps.exif_transpose(picture).convert("RGBA")
    flat = Image.new("RGB", picture.size, "white")
    flat.paste(picture, mask=picture.getchannel("A"))
for to, width in zip(sys.argv[2::2], map(int, sys.argv[3::2])):
    copy = flat.copy()
    copy.thumbnail((width, width), Image.LANCZOS)
    copy.save(to, quality=75, method=6)

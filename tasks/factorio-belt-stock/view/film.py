"""Side-by-side evidence from a single simulation clock, including a live wrist camera."""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont


@lru_cache(maxsize=12)
def font(size):
    return ImageFont.load_default(size=size)


def compose(main, inset, title, plan, seed, speed, score, clock, action, end=""):
    page = Image.fromarray(main).convert("RGB")
    brush = ImageDraw.Draw(page, "RGBA")
    dark = (12, 28, 34, 245)
    mint = "#8ae5c5"
    white = "#f6f6ef"
    brush.rectangle((0, 0, 1280, 53), fill=dark)
    brush.rectangle((0, 51, 1280, 53), fill=mint)
    brush.text((20, 25), title, font=font(24), fill=white, anchor="lm")
    brush.text(
        (375, 25),
        f"{plan}    /    seed {seed}    /    {speed:g}x",
        font=font(20),
        fill="#cbdbe0",
        anchor="lm",
    )
    brush.text((972, 25), score, font=font(21), fill=mint, anchor="lm")
    brush.text((1261, 25), clock, font=font(20), fill=white, anchor="rm")
    brush.rounded_rectangle((971, 509, 1266, 707), radius=5, fill=dark)
    brush.text((983, 524), "ROBOT CAMERA", fill=mint, font=font(14), anchor="lm")
    page.paste(Image.fromarray(inset).convert("RGB"), (975, 541))
    label = end if end else action.replace("_", " ").capitalize()
    right = min(948, 54 + int(brush.textlength(label, font=font(22))))
    brush.rounded_rectangle((16, 656, right, 704), radius=6, fill=dark)
    brush.rectangle((16, 660, 20, 700), fill=mint if end in ("", "Complete") else "#ffb782")
    brush.text((35, 679), label, font=font(22), anchor="lm", fill=white)
    return page.tobytes()

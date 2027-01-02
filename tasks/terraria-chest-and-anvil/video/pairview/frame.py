"""Place the two simulator RGB frames on a canvas with no cropping or stretching."""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from .timing import check_row, need

INK = "#0c1526"
WHITE = "#fffbeb"
PALE = "#b7c7d8"
ACCENT = "#f8c876"
MINT = "#74e1be"
BAD = "#ff927c"


@lru_cache(maxsize=64)
def font(size, style="bold"):
    files = {
        "bold": "DejaVuSans-Bold.ttf",
        "regular": "DejaVuSans.ttf",
        "mono": "DejaVuSansMono-Bold.ttf",
        "title": "DejaVuSerif-Bold.ttf",
    }
    return ImageFont.truetype(files[style], size)


def write(d, x, y, value, size=22, color=WHITE, style="bold", anchor="lm", limit=None):
    value = str(value)
    face = font(size, style)
    if limit:
        while d.textlength(value, font=face) > limit and size > 12:
            size -= 1
            face = font(size, style)
        need(d.textlength(value, font=face) <= limit, "Caption too long for available space")
    d.text((x, y), value, font=face, fill=color, anchor=anchor)


def panel(d, xy, color=(9, 17, 30, 229), edge="#997649", width=2, r=9):
    x, y, a, b = xy
    pts = [
        (x + r, y),
        (a - r, y),
        (a, y + r),
        (a, b - r),
        (a - r, b),
        (x + r, b),
        (x, b - r),
        (x, y + r),
    ]
    d.polygon(pts, fill=color)
    if width:
        d.line(pts + [pts[0]], fill=edge, width=width, joint="curve")


def pair(m, cut, player, robot, p_row, r_row):
    """Consume the actual frames. Metadata bounds must agree with decoded pixels."""
    canvas = tuple(m["canvas"])
    for role, row, frame in (("player", p_row, player), ("robot", r_row, robot)):
        check_row(m, role, row, cut, canvas)
        need(
            frame.size == (row["width"], row["height"]),
            f"{role} pixels disagree with the declared size",
        )
        need(frame.mode == "RGB", f"{role} must contain RGB pixels")
    main = (
        player.resize(canvas, Image.Resampling.LANCZOS)
        if player.size != canvas
        else player.copy()
    )
    x, y, w, h = r_row["rect"]
    pen = ImageDraw.Draw(main, "RGBA")
    pen.rectangle((x - 4, y - 4, x + w + 3, y + h + 3), fill=INK, outline=ACCENT, width=2)
    main.paste(robot.resize((w, h), Image.Resampling.LANCZOS), (x, y))
    return main, pen


def generic(m, cut, player, robot, p_row, r_row):
    """An optional minimal HUD for timestamped streams from other simulators."""
    main, d = pair(m, cut, player, robot, p_row, r_row)
    w, h = main.size
    x, y, rw, rh = r_row["rect"]
    need(
        y > 108 and (x > w * 0.42 or y + rh < h - 112),
        "Reserve the top and lower left for labels",
    )
    panel(d, (18, 18, w - 18, 98))
    write(d, 40, 44, m["goal"], 24, limit=w - 435)
    write(
        d,
        40,
        75,
        f"{m['plan']}    /    Seed {m['seed']}    /    {m['robot']}",
        19,
        PALE,
        limit=w - 435,
    )
    left = (m.get("limit", m["end"]) - cut.tick) / m["hz"]
    speed = f"{cut.speed}×" if cut.speed else "END"
    need("score" in p_row, "No displayed score")
    write(d, w - 43, 43, f"Score  {p_row['score']}", 23, ACCENT, "bold", "rm", 320)
    write(
        d,
        w - 43,
        74,
        f"{speed}   {cut.tick / m['hz']:.2f} s   {left:.2f} s left",
        18,
        WHITE,
        "mono",
        "rm",
        365,
    )
    return main


def image_from_row(root, row):
    path = (root / row["image"]).resolve()
    need(root.resolve() in path.parents, "Frame outside the track directory")
    with Image.open(path) as file:
        return file.convert("RGB")

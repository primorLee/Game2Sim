"""Legible, state-driven captions. No replacement scene art or synthetic camera feed."""

from functools import lru_cache

from pairview.frame import ACCENT, BAD, MINT, PALE, WHITE, pair, panel, write
from pairview.timing import need
from PIL import Image

SIZE = (1600, 900)
INSET = (1220, 678, 352, 198)
NAME = {"stretch": "Stretch 3", "panda": "Franka Panda", "xarm": "xArm 7"}
LINE = "#c89b5f"
COPPER = "#a18967"
COOL = "#75d7ce"


@lru_cache(maxsize=60)
def token(story, key, lit, broken):
    rows = story.ICONS[key]
    w = max(len(s) for s in rows)
    h = len(rows)
    art = Image.new("RGBA", (w, h))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                art.putpixel(
                    (x, y),
                    tuple(bytes.fromhex(story.PALETTE[c][1:]))
                    + (255 if lit or broken else 128,),
                )
    k = min(48 // w, 45 // h)
    return art.resize((k * w, k * h), Image.Resampling.NEAREST)


def stamp_time(seconds):
    whole = round(100 * seconds)
    m, r = divmod(whole, 6000)
    s, ms = divmod(r, 100)
    return f"{m:02}:{s:02}.{ms:02}"


def compose(m, cut, a, b, p, r, story):
    picture, d = pair(m, cut, a, b, p, r)
    h = p["hud"]
    need(m["canvas"] == list(SIZE) and tuple(r["rect"]) == INSET, "Unexpected layout")
    need(h["score"] == p["score"] and h["benchmark"] == p["points"], "HUD disagrees with track")
    need(round(h["clock"] * m["hz"]) == cut.tick, "Timer disagrees with source")
    need(
        round(h["remaining"] * m["hz"]) == m["limit"] - cut.tick,
        "Countdown disagrees with source",
    )
    good = h["reason"] == "complete"
    bad = bool(h["reason"]) and not good
    tone = BAD if bad else MINT if good else story.TONE
    # The item strip and its numeric inventory come from the same policy HUD.
    panel(d, (24, 24, 398, 192), edge=LINE)
    write(d, 45, 55, m["goal"], 27, WHITE, "title", limit=305)
    d.polygon([(363, 44), (372, 53), (363, 62), (354, 53)], fill=ACCENT)
    d.polygon([(363, 49), (367, 53), (363, 57), (359, 53)], fill="#8c5929")
    for i, (key, on, broken, foot) in enumerate(story.icons(h)):
        x = 46 + 67 * i
        edge = BAD if broken else story.TONE if on else "#58667b"
        fill = "#4d2930" if broken else "#254751" if on else "#1c2b42"
        panel(d, (x, 82, x + 59, 141), fill, edge, r=6)
        d.line((x + 7, 87, x + 52, 87), fill="#415776", width=1)
        art = token(story, key, on, broken)
        picture.paste(
            art, (x + (59 - art.width) // 2, 111 - art.height // 2 - (6 if foot else 0)), art
        )
        if on and not foot:
            d.line((x + 40, 132, x + 45, 136, x + 55, 126), fill=story.TONE, width=3)
        if foot:
            write(d, x + 30, 131, foot, 14, WHITE, "mono", "mm", 54)
    write(d, 47, 166, story.inventory(h), 18, PALE, "bold", "lm", 330)

    panel(d, (1260, 24, 1576, 152), edge=LINE)
    write(d, 1281, 55, story.UNIT, 22, WHITE, limit=132)
    write(d, 1553, 55, f"{h['score']} / 5", 26, tone, "mono", "rm", 138)
    write(d, 1281, 92, "Benchmark", 20, PALE)
    write(d, 1553, 92, f"{h['benchmark']} / 100", 21, ACCENT, "mono", "rm", 160)
    d.line((1282, 111, 1554, 111), fill="#445065", width=1)
    write(d, 1281, 129, "Time left", 18, PALE)
    write(d, 1553, 129, stamp_time(h["remaining"]), 19, WHITE, "mono", "rm")

    # Expose the same measured recipe or temperature panel as the player API.
    story.counter(d, h)

    # The whole inset is untouched. Its label is outside the picture.
    x, y, w, _ = INSET
    panel(d, (x - 4, y - 41, x + w + 3, y - 4), (10, 21, 34, 245), LINE, 2, 6)
    d.ellipse((x + 13, y - 28, x + 23, y - 18), fill=story.TONE)
    write(d, x + 35, y - 22, "WRIST RGB", 16, WHITE)
    write(d, x + w - 14, y - 22, stamp_time(h["clock"]), 17, WHITE, "mono", "rm")

    title, text = story.captions(h, p["phase"])
    panel(d, (24, 700, 603, 876), edge=LINE)
    write(d, 46, 731, title, 28, tone, "title", limit=530)
    write(d, 47, 766, text, 20, WHITE, limit=529)
    write(d, 47, 802, story.action(p["phase"]), 20, PALE, "regular", limit=530)
    d.line((46, 824, 580, 824), fill="#536175", width=1)
    write(d, 46, 849, NAME[m["model"]], 18, WHITE, limit=148)
    write(d, 214, 849, f"Plan {m['plan']}", 18, WHITE, limit=143)
    write(d, 385, 849, f"Seed {m['seed']:02}", 18, WHITE, limit=91)
    speed = f"{cut.speed}×" if cut.speed else "END"
    panel(
        d,
        (506, 832, 580, 866),
        "#573821" if cut.speed > 1 else "#1a4150",
        ACCENT if cut.speed > 1 else "#457c90",
        1,
        5,
    )
    write(d, 543, 849, speed, 20, ACCENT if cut.speed > 1 else WHITE, "mono", "mm")
    return picture

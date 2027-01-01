"""Review overlays. The underlying observation cameras never see this graphics layer."""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from env.stuff import ROOT

PANEL = (10, 21, 28, 237)
LINE = (235, 239, 236, 66)
WHITE = "#FFFDF7"
LIGHT = "#BECFD4"
MINT = "#78E6C4"
GOLD = "#FFCA79"
RED = "#FF786B"
TRACK = "#48585E"


@lru_cache(maxsize=16)
def font(size, weight):
    return ImageFont.truetype(str(ROOT / "fonts" / f"Roboto-{weight}.ttf"), size)


def text(d, x, y, label, size=14, colour=LIGHT, weight="Medium", align="l"):
    d.text((x, y), label, font=font(size, weight), anchor=align + "m", fill=colour)


def timecode(t):
    tenths = max(0, int(t * 10 + 1e-7))
    return f"{tenths // 600:02d}:{tenths // 10 % 60:02d}.{tenths % 10}"


def scoreboard(d, h):
    """All measurements come from this frame's clock and public score state."""
    d.rounded_rectangle((18, 14, 1262, 82), 10, fill=PANEL, outline=LINE)
    for x in (208, 525, 686, 925, 1076):
        d.line((x, 26, x, 70), fill=LINE)
    text(d, 40, 33, "TIME LEFT" if h["deadline"] is not None else "ELAPSED")
    clock = h["clock"]
    t = h["deadline"] - clock if h["deadline"] is not None else clock
    text(d, 39, 59, timecode(t), 29, WHITE, "Bold")
    level = h["detection"]
    colour = RED if level > 0.62 else GOLD if level else MINT
    text(d, 232, 33, "DETECTION")
    text(d, 500, 35, f"{100 * level:.0f}%", 20, colour, "Bold", "r")
    d.rounded_rectangle((233, 54, 500, 64), 4, fill=TRACK)
    if level:
        d.rounded_rectangle((233, 54, max(234, 233 + round(267 * level)), 64), 4, fill=colour)
    for i in range(1, 10):
        d.line((233 + i * 26.7, 54, 233 + i * 26.7, 64), fill=PANEL)
    text(d, 550, 33, "VAULT")
    text(d, 549, 59, "Open" if h["opened"] else "Locked", 25, MINT if h["opened"] else GOLD, "Bold")
    text(d, 711, 33, "BAGS IN VAN")
    text(d, 900, 35, f"{h['bags']} / 5", 20, WHITE, "Bold", "r")
    for i in range(5):
        x = 712 + 39 * i
        d.rounded_rectangle((x, 54, x + 32, 64), 3, fill=MINT if i < h["bags"] else TRACK)
    for x, label, measure, total in ((950, "SCORE", h["score"], 6), (1101, "BENCHMARK", h["benchmark"], 100)):
        text(d, x, 33, label)
        value = f"{measure:g}"
        text(d, x - 1, 59, value, 27, MINT if measure == total else WHITE, "Bold")
        text(d, x + 8 + font(27, "Bold").getlength(value), 60, f"/ {total}", 18)


def status(track, h):
    if h["ended"]:
        if track.report["completed"]:
            return "Escaped with five bags", MINT
        last = track.events[-1]
        if last["event"] == "alarm_triggered":
            source = " + ".join(label for key, label in (("guard", "guard"), ("cctv", "CCTV")) if last[key])
            return "Alarm triggered by " + source, RED
        return last["event"].replace("_", " ").capitalize(), RED
    event = next(
        (
            e
            for e in reversed(track.events)
            if e["t"] <= h["clock"] and e["event"] in {"skill", "vault_opened", "bag_secured", "lifted"}
        ),
        None,
    )
    if not event:
        return "Enter the lobby", WHITE
    if event["event"] == "lifted":
        return "Carrying bag " + event["bag"][-1], MINT
    if event["event"] == "bag_secured":
        return "Bag " + event["bag"][-1] + " secured", MINT
    if event["event"] == "vault_opened":
        return "Vault released", MINT
    action = event["action"]
    if action == "wait_in_cover":
        return "Waiting in cover", GOLD
    if action.startswith("place "):
        return "Placing bag " + action[-1], WHITE
    if action.startswith("grasp "):
        return "Grasping bag " + action[-1], WHITE
    if action == "pull vault_lever":
        return "Vault override", GOLD
    if action == "door_clearance":
        return "Door opening", MINT
    if h["bags"] == 5:
        return "Return to the exit", WHITE
    if not h["opened"]:
        return "Crossing the lobby", WHITE
    lifted = sum(e["event"] == "lifted" and e["t"] <= h["clock"] for e in track.events)
    return ("Deliver bag " if lifted > h["bags"] else "Collect bag ") + str(h["bags"] + 1), WHITE


def composite(views, h, track, eye, rate):
    image = Image.fromarray(views["overview"])
    d = ImageDraw.Draw(image, "RGBA")
    scoreboard(d, h)
    label, colour = status(track, h)
    d.rounded_rectangle((18, 625, 453, 702), 10, fill=PANEL, outline=LINE)
    text(d, 38, 650, label, 23, colour, "Bold")
    text(d, 39, 680, track.plan, 16, WHITE)
    text(d, 272, 680, f"SEED  {track.seed}", 15)
    d.line((359, 638, 359, 690), fill=LINE)
    text(d, 405, 663, f"{rate:g}×", 24, GOLD if rate > 1 else WHITE, "Bold", "m")
    w, h = 288, 162
    x, y = 1260 - w, 700 - h
    d.rounded_rectangle((x - 3, y - 27, x + w + 2, y + h + 2), 8, fill=PANEL, outline=LINE)
    text(d, x + 9, y - 13, "ROBOT   /   " + eye.upper(), 13, WHITE, "Bold")
    inset = Image.fromarray(views["robot_" + eye])
    image.paste(inset.resize((w, h), Image.Resampling.LANCZOS), (x, y))
    return image

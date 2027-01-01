"""Broadcast graphics computed from recorded states, never a policy input."""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from env.get_assets import ROOT
from env.minimap import ALERT, CCTV, GUARD, LASER, LOOT, ROBOT, BankMap

WIDTH, HEIGHT = 1280, 720
MAIN = 896
TOP, BOTTOM = 84, 644
FEED = (368, 207)
LEFT = MAIN + 8
HEAD, WRIST, MAP = 29, 265, 505
COLUMNS = (0, 158, 344, 469, 632, 748, MAIN)
PANEL = "#0B161F"
RAIL = "#101E28"
LINE = "#334650"
WHITE = "#F8FAF7"
LIGHT = "#B8CBD5"
MINT = "#78E6C4"
GOLD = "#FFCA79"
RED = "#FF786B"
TRACK = "#364C59"


@lru_cache(maxsize=32)
def font(size, weight):
    # Use the same glyph positions with or without a system shaping library.
    return ImageFont.truetype(
        str(ROOT / "fonts" / f"Roboto-{weight}.ttf"), size, layout_engine=ImageFont.Layout.BASIC
    )


def text(d, x, y, label, size=14, colour=LIGHT, weight="Medium", align="l"):
    d.text((x, y), label, font=font(size, weight), anchor=align + "m", fill=colour)


def timecode(t):
    tenths = max(0, int(t * 10 + 1e-7))
    return f"{tenths // 600:02d}:{tenths // 10 % 60:02d}.{tenths % 10}"


def scoreboard(d, h):
    """Public quantities only. Each field has a separate region in the media audit."""
    d.rectangle((0, 0, MAIN - 1, TOP - 1), fill=PANEL)
    d.line((0, TOP - 1, MAIN - 1, TOP - 1), fill=LINE)
    for x in COLUMNS[1:-1]:
        d.line((x, 17, x, 66), fill=LINE)
    left = h["deadline"] is not None
    for x, name in zip(
        COLUMNS, ("TIME LEFT" if left else "ELAPSED", "DETECTION", "VAULT", "BAGS IN VAN", "SCORE", "BENCHMARK")
    ):
        text(d, x + 19, 24, name, 14, LIGHT, "Bold")
    t = h["deadline"] - h["clock"] if left else h["clock"]
    text(d, 18, 55, timecode(t), 30, WHITE, "Bold")
    level = h["detection"]
    colour = RED if level > 0.62 else GOLD if level else MINT
    text(d, 177, 55, f"{100 * level:.0f}%", 25, colour, "Bold")
    d.rounded_rectangle((247, 49, 325, 59), 2, fill=TRACK)
    if level:
        d.rectangle((247, 49, 247 + round(78 * level), 59), fill=colour)
    for i in range(1, 5):
        x = 247 + round(79 * i / 5)
        d.line((x, 49, x, 59), fill=PANEL, width=2)
    text(d, 362, 55, "Open" if h["opened"] else "Locked", 25, MINT if h["opened"] else GOLD, "Bold")
    text(d, 487, 55, f"{h['bags']}/5", 25, WHITE, "Bold")
    for i in range(5):
        x = 542 + 15 * i
        d.rounded_rectangle((x, 47, x + 10, 61), 2, fill=MINT if i < h["bags"] else TRACK)
    for x, value, total in ((650, h["score"], 6), (766, h["benchmark"], 100)):
        text(d, x, 55, f"{value:g}", 28, MINT if value == total else WHITE, "Bold")
        text(d, x + 6 + font(28, "Bold").getlength(f"{value:g}"), 57, f"/ {total}", 18)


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


def banner(d, track, h, rate):
    label, colour = status(track, h)
    d.rectangle((0, BOTTOM, MAIN - 1, HEIGHT - 1), fill=PANEL)
    d.rectangle((0, BOTTOM, MAIN - 1, BOTTOM + 2), fill=TRACK)
    d.rectangle((0, BOTTOM, round((MAIN - 1) * h["clock"] / track.end), BOTTOM + 2), fill=MINT)
    text(d, 20, 670, label, 24, colour, "Bold")
    text(d, 21, 699, f"SEED  {track.seed}    /    {track.plan}", 15, LIGHT)
    text(d, 601, 670, "SIM TIME", 13, LIGHT, "Bold")
    text(d, 600, 696, timecode(h["clock"]), 22, WHITE, "Bold")
    d.line((725, 662, 725, 705), fill=LINE)
    text(d, 748, 683, f"{rate:g}×", 26, GOLD if rate > 1 else WHITE, "Bold")
    text(d, 792, 683, "FORWARD" if rate > 1 else "REAL TIME", 14, GOLD if rate > 1 else LIGHT, "Bold")


@lru_cache(maxsize=2)
def chart(track):
    return BankMap(track, font)


def telemetry(page, d, track, frame):
    """Header and legend belong only to the review feed."""
    d.rectangle((MAIN, 0, WIDTH - 1, HEIGHT - 1), fill=RAIL)
    for i, (y, name) in enumerate(((HEAD, "HEAD"), (WRIST, "WRIST")), 1):
        d.rectangle((LEFT + 3, y - 19, LEFT + 5, y - 10), MINT)
        text(d, LEFT + 14, y - 14, "ROBOT  /  " + name, 14, WHITE, "Bold")
        text(d, WIDTH - 11, y - 14, f"CAM  0{i}     640 × 360", 12, LIGHT, "Medium", "r")
    text(d, LEFT + 3, MAP - 16, "MAP", 15, WHITE, "Bold")
    for i, (x, label, colour) in enumerate(((1101, "GUARD", GUARD), (1199, "CCTV", CCTV))):
        if frame["vision"][i]:
            colour = ALERT
        y = MAP - 16
        if i:
            d.rectangle((x, y - 4, x + 8, y + 4), colour)
        else:
            d.ellipse((x, y - 5, x + 10, y + 5), colour)
        text(d, x + 16, y, label, 13, colour, "Bold")
    page.paste(chart(track).draw(frame), (LEFT, MAP))
    for x, label, colour in (
        (908, "Robot", ROBOT),
        (994, "Bag", LOOT),
        (1063, "Laser", LASER),
        (1149, "Shutter", ROBOT if frame["hud"]["opened"] else LOOT),
    ):
        if label == "Robot":
            d.polygon([(x, 695), (x + 12, 701), (x, 707), (x + 3, 701)], fill=colour)
        elif label == "Bag":
            d.rounded_rectangle((x, 697, x + 10, 704), 1, fill=colour)
        else:
            d.rectangle((x + 4, 694, x + (5 if label == "Laser" else 8), 707), fill=colour)
        text(d, x + 19, 701, label, 14)


def composite(views, frame, track, rate):
    page = Image.new("RGB", (WIDTH, HEIGHT), PANEL)
    d = ImageDraw.Draw(page)
    scoreboard(d, frame["hud"])
    banner(d, track, frame["hud"], rate)
    telemetry(page, d, track, frame)
    main = Image.fromarray(views["overview"])
    page.paste(main.resize((MAIN, BOTTOM - TOP), Image.Resampling.LANCZOS), (0, TOP))
    for y, key in ((HEAD, "robot_head"), (WRIST, "robot_wrist")):
        image = Image.fromarray(views[key])
        page.paste(image.resize(FEED, Image.Resampling.LANCZOS), (LEFT, y))
    return page

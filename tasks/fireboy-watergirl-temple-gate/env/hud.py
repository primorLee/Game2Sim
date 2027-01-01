"""Film-only overlay. Encoded scores, clock and raw onboard imagery are the policy observations."""

from functools import lru_cache
from math import ceil

from PIL import Image, ImageDraw, ImageFont

from env.rules import GEMS, value
from env.stuff import ROOT

WHITE = "#f6f3eb"
LIGHT = "#c7cfd1"
BLUE = "#8ed7f7"
WARM = "#ffb76e"
GREEN = "#94e0ba"
RED = "#ffa289"
PANEL = (9, 18, 23, 223)
EDGE = (218, 241, 248, 53)
MUTED = "#47565d"


@lru_cache(maxsize=24)
def font(size, weight):
    return ImageFont.truetype(str(ROOT / "fonts" / f"Roboto-{weight}.ttf"), size)


def text(d, x, y, label, size=14, colour=LIGHT, weight="Medium", align="l"):
    d.text((x, y), label, fill=colour, font=font(size, weight), anchor=align + "m")


def timecode(t):
    tenths = max(0, ceil(10 * t - 1.0e-7))
    return f"{tenths // 600:02d}:{tenths // 10 % 60:02d}.{tenths % 10}"


def scorebar(d, h, track, speed):
    d.rounded_rectangle((17, 15, 1263, 74), 8, fill=PANEL, outline=EDGE)
    for x in (251, 428, 670, 872, 1025, 1161):
        d.line((x, 27, x, 62), fill=EDGE)
    d.rounded_rectangle((34, 28, 38, 60), 2, fill=WARM)
    text(d, 51, 34, f"TEMPLE GATE  ·  SEED {track.seed:02d}", 16, WHITE, "Bold")
    text(d, 51, 56, track.plan, 15)
    left = h["deadline"] is not None
    remaining = h["deadline"] - h["clock"] if left else h["clock"]
    text(d, 274, 32, "TIME LEFT" if left else "ELAPSED", 13)
    text(
        d,
        273,
        54,
        timecode(remaining),
        25,
        RED if left and remaining < 15 else WHITE,
        "Bold",
    )
    text(d, 449, 32, "CRYSTALS", 13)
    text(d, 449, 55, f"{len(h['gems'])} / 4", 21, WHITE, "Bold")
    for j, gem in enumerate(GEMS):
        x = 531 + 34 * j
        filled = gem in h["gems"]
        tint = WARM if j % 2 == 0 else BLUE
        outline = [(x - 11, 42), (x - 6, 35), (x + 6, 35), (x + 11, 42), (x, 55)]
        d.polygon(outline, fill=tint if filled else None, outline=tint, width=2)
        if filled:
            d.polygon(
                [outline[0], outline[3], outline[4]],
                fill=("#d86b39" if j % 2 == 0 else "#4384b6"),
            )
            d.line((x - 6, 36, x + 5, 36), fill=WHITE)
    text(d, 691, 32, "MILESTONES", 13)
    text(d, 849, 32, f"{h['milestones']} / 8", 15, WHITE, "Bold", "r")
    for j in range(8):
        x = 691 + 20 * j
        d.rounded_rectangle(
            (x, 49, x + 16, 56), 1, fill=GREEN if j < h["milestones"] else MUTED
        )
    text(d, 893, 32, "TASK SCORE", 13)
    text(
        d,
        893,
        54,
        f"{value('milestone_points') * h['milestones']:g} / 100",
        21,
        WHITE,
        "Bold",
    )
    text(d, 1047, 32, "SOURCE", 13)
    text(d, 1047, 54, f"{h['score']} / 6", 21, WHITE, "Bold")
    text(d, 1212, 32, "PLAYBACK", 13, LIGHT, "Medium", "m")
    text(d, 1212, 54, f"{speed:g}×", 21, WHITE, "Bold", "m")


def inset(image, d, views, i, lens):
    robot, tint = (("fire", WARM), ("water", BLUE))[i]
    camera = {"h": "head", "w": "wrist"}[lens]
    w, h = 224, 126
    x = 19 if not i else 1280 - w - 19
    y = 720 - h - 19
    d.rounded_rectangle(
        (x - 2, y - 28, x + w + 1, y + h + 1), 5, fill=PANEL, outline=EDGE
    )
    d.rectangle((x + 9, y - 19, x + 12, y - 8), fill=tint)
    text(d, x + 20, y - 13, ("A   FIRE", "B   WATER")[i], 14, tint, "Bold")
    text(d, x + w - 10, y - 13, camera.upper(), 13, WHITE, "Medium", "r")
    photo = Image.fromarray(views[robot + "_" + camera])
    image.paste(photo.resize((w, h), Image.Resampling.LANCZOS), (x, y))


def caption(track, h):
    if h["ended"]:
        if h["result"] == "completed":
            return "Both exits held for 0.50 s", GREEN
        if h["result"] == "timed_out":
            return "Time expired", RED
        return h["result"].replace("_", " ").capitalize(), RED
    events = [e for e in track.events if e["t"] <= h["clock"]]
    latest = None
    for e in events:
        name = e["event"]
        if name == "pool_entered":
            latest = "Cross the protected lanes"
        if name == "gem_collected":
            latest = f"{len(h['gems'])} of 4 specimens verified"
        if name == "button_pressed":
            latest = {
                "hold_button_a": "Outer plate down",
                "hold_button_b": "Inner plate down",
                "plate_b": "Ballast on the scale",
            }[e["plate"]]
        if name == "button_released" and e["plate"] == "hold_button_a":
            latest = "Outer plate released"
        if name == "gate_open":
            latest = {
                "gate_a": "Gate A open",
                "lever_gate": "Lever gate open",
                "gate_b": "Gate B open",
            }[e["gate"]]
        if name == "gate_a_crossed":
            latest = "Gate A cleared by " + ("A" if e["robot"] == "panda_fire" else "B")
        if name == "plate_latched":
            latest = "Ballast secured"
        if name == "exit_entered":
            latest = "Hold both exits"
        if name == "gate_closed" and e["gate"] == "gate_a" and h["milestones"] < 4:
            latest = "Gate A closed"
        if name == "skill":
            action = e["action"].split()[0]
            latest = {
                "pull": "Rotate the gate lever",
                "push": "Push the ballast crate",
                "grasp": "Lift and hold for 0.30 s",
            }.get(action, latest)
            if e["action"] == "drive blocked":
                latest = "Gate A closed   /   Route blocked"
    return latest or "Match each robot to its lane", WHITE


def composite(views, hud, track, eyes, rate):
    """Keep the full-width main lens. Each inset is a downsampled, unmodified robot feed."""
    image = Image.fromarray(views["overview"]).copy()
    draw = ImageDraw.Draw(image, "RGBA")
    scorebar(draw, hud, track, rate)
    for i, lens in enumerate(eyes):
        inset(image, draw, views, i, lens)
    label, tint = caption(track, hud)
    width = round(draw.textlength(label, font=font(19, "Medium")) / 2) + 22
    draw.rounded_rectangle(
        (640 - width, 652, 640 + width, 697), 7, fill=PANEL, outline=EDGE
    )
    text(draw, 640, 674, label, 19, tint, "Medium", "m")
    return image

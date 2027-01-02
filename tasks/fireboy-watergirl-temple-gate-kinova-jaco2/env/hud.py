"""Film-only graphics. Neither the overhead camera nor the floor plan is a policy input."""

from math import ceil

from PIL import Image, ImageDraw, ImageOps

from env.floorplan import GOLD, PAPER, font
from env.rules import GEMS, MILESTONES, value

WHITE = "#f6f5ef"
LIGHT = "#acbec3"
BLUE = "#81d7ff"
WARM = "#ff995e"
GREEN = "#80e8bf"
RED = "#ff9986"
PANEL = (8, 17, 22, 233)
EDGE = "#304650"
MUTED = "#43565c"


def text(d, x, y, label, size=14, colour=LIGHT, weight="Medium", align="l"):
    d.text((x, y), label, fill=colour, font=font(size, weight), anchor=align + "m")


def timecode(t):
    tenths = max(0, ceil(10 * t - 1.0e-7))
    return f"{tenths // 600:02d}:{tenths // 10 % 60:02d}.{tenths % 10}"


def scorebar(d, h, track, speed):
    d.rectangle((0, 0, 1279, 71), PAPER)
    d.line((0, 70, 1279, 70), fill=EDGE, width=2)
    for x in (247, 394, 637, 891, 1034, 1164):
        d.line((x, 13, x, 55), fill=EDGE)
    d.rectangle((18, 15, 21, 33), fill=WARM)
    d.rectangle((18, 36, 21, 54), fill=BLUE)
    text(d, 34, 23, f"TEMPLE GATE  ·  SEED {track.seed:02d}", 17, WHITE, "Bold")
    text(d, 34, 47, track.plan, 15, GOLD)
    left = h["deadline"] is not None
    remaining = h["deadline"] - h["clock"] if left else h["clock"]
    text(d, 268, 19, "TIME LEFT" if left else "ELAPSED", 13)
    text(
        d,
        267,
        45,
        timecode(remaining),
        25,
        RED if left and remaining < 15 else WHITE,
        "Bold",
    )
    text(d, 414, 19, "CRYSTALS", 13)
    text(d, 413, 45, f"{len(h['gems'])} / {len(GEMS)}", 22, WHITE, "Bold")
    for j, gem in enumerate(GEMS):
        x = 485 + 23 * j + 6 * (j // 2)
        filled = gem in h["gems"]
        tint = WARM if j % 2 == 0 else BLUE
        outline = [(x - 9, 42), (x - 5, 36), (x + 5, 36), (x + 9, 42), (x, 54)]
        d.polygon(outline, fill=tint if filled else None, outline=tint, width=2)
        if filled:
            d.polygon(
                [outline[0], outline[3], outline[4]],
                fill=("#da6038" if j % 2 == 0 else "#3d81b1"),
            )
            d.line((x - 4, 37, x + 4, 37), fill=WHITE)
    text(d, 659, 19, "MILESTONES", 13)
    text(d, 869, 19, f"{h['milestones']} / {MILESTONES}", 17, WHITE, "Bold", "r")
    for j in range(MILESTONES):
        x = 659 + 16 * j
        d.rounded_rectangle(
            (x, 40, x + 12, 50), 1, fill=GREEN if j < h["milestones"] else MUTED
        )
    text(d, 911, 19, "TASK SCORE", 13)
    points = value("milestone_points") * h["milestones"]
    label = f"{points:.2f}".rstrip("0").rstrip(".")
    text(d, 911, 45, label + " / 100", 20, WHITE, "Bold")
    text(d, 1051, 19, "SOURCE SCORE", 13)
    total = value("gem_points") * len(GEMS) + value("exit_points")
    text(d, 1051, 45, f"{h['score']} / {total}", 21, WHITE, "Bold")
    text(d, 1221, 19, "PLAYBACK", 13, LIGHT, "Medium", "m")
    text(d, 1221, 45, f"{speed:g}×", 22, GOLD if speed > 1 else WHITE, "Bold", "m")


def inset(image, d, views, i, lens):
    robot, tint = (("fire", WARM), ("water", BLUE))[i]
    camera = {"h": "head", "w": "wrist"}[lens]
    y = 72 + i * 212
    photo = Image.fromarray(views[robot + "_" + camera])
    image.paste(ImageOps.fit(photo, (380, 208), Image.Resampling.LANCZOS), (900, y))
    d.rectangle((900, y, 1037, y + 27), fill=PANEL)
    d.rectangle((900, y, 903, y + 27), fill=tint)
    text(d, 913, y + 14, robot.upper(), 14, tint, "Bold")
    text(d, 978, y + 14, camera.upper(), 14, WHITE, "Bold")


def caption(track, h):
    """Report edges at the instant they occur. A lift never counts as a deposit."""
    if h["ended"]:
        if h["result"] == "completed":
            return (
                "COMPLETE",
                "Six crystals settled   /   Twin airlocks held for 0.50 s",
                GREEN,
            )
        if h["result"] == "timed_out":
            return (
                "TIMEOUT",
                "Time expired   /   The team did not reach the airlocks",
                RED,
            )
        return "STOP", h["result"].replace("_", " ").capitalize(), RED
    latest = ("01   ENTRY", "Carry each crystal to its matching basin", GOLD)
    held = set()
    for e in track.events:
        if e["t"] > h["clock"]:
            break
        name = e["event"]
        if name == "pool_entered":
            if e["t"] < 4:
                latest = (
                    "01   ENTRY",
                    "Fire crosses lava   /   Water crosses the flooded grate",
                    GOLD,
                )
            else:
                latest = (
                    "04   WINGS",
                    "Cross the elemental grates to reach the gallery or alcoves",
                    GOLD,
                )
        elif name == "gem_lifted":
            gem = e["gem"]
            held.add(gem)
            kind, tint = ("Ruby", WARM) if gem.startswith("red") else ("Sapphire", BLUE)
            latest = (
                "GRIP",
                f"{kind} {gem[-1]} lifted   /   All three tips in contact",
                tint,
            )
        elif name == "gem_released":
            held.discard(e["gem"])
            latest = (
                "RELEASE",
                "Fingers open   /   Checking for 0.25 s of stable support",
                GOLD,
            )
        elif name == "gem_deposited":
            latest = (
                "DEPOSIT",
                f"{len(h['gems'])} of {len(GEMS)} crystals settled in matching basins",
                GREEN,
            )
        elif name == "button_pressed":
            latest = {
                "hold_button_a": (
                    "02   RELAY",
                    "Outer plate down   /   Keep the spring compressed",
                    WARM,
                ),
                "hold_button_b": (
                    "02   RELAY",
                    "Inner plate down   /   The outer plate can be released",
                    GREEN,
                ),
                "plate_c": (
                    "05   VAULT",
                    "Scale under load   /   Centre the crate and let it settle",
                    GOLD,
                ),
            }[e["plate"]]
        elif name == "button_released" and e["plate"] == "hold_button_a":
            latest = "02   RELAY", "Outer plate released", GOLD
        elif (
            name == "gate_command"
            and e["gate"] == "gate_a"
            and e["direction"] == "lower"
        ):
            latest = "GATE A", "Both plates unloaded   /   Gate closing", RED
        elif name == "gate_open":
            latest = {
                "gate_a": (
                    "GATE A",
                    "Gate raised   /   Keep one plate loaded during the crossing",
                    GREEN,
                ),
                "gate_b": (
                    "GATE B",
                    "Lever latched   /   Elemental wings accessible",
                    GREEN,
                ),
                "gate_c": (
                    "GATE C",
                    "Ballast secured   /   Passage to the sanctuary open",
                    GREEN,
                ),
            }[e["gate"]]
        elif name == "gate_a_crossed":
            role, tint = (
                ("Fire", WARM) if e["robot"] == "jaco_fire" else ("Water", BLUE)
            )
            latest = "GATE A", f"{role} cleared the doorway with a crystal", tint
        elif name == "gate_closed" and e["gate"] == "gate_a":
            latest = "GATE A", "Gate closed   /   Both springs released", GOLD
        elif name == "lever_flipped":
            latest = "04   LEVER", "Detent passed   /   Gate B rising", GREEN
        elif name == "plate_latched":
            latest = "05   VAULT", "Crate centred   /   Stable load for 0.25 s", GREEN
        elif name == "exit_entered":
            latest = "06   EXITS", "Hold both airlocks together for 0.50 s", GOLD
        elif name == "skill":
            action = e["action"].split()[0]
            latest = {
                "pull": ("04   LEVER", "Rotate the hinged lever past 45°", GOLD),
                "push": (
                    "05   VAULT",
                    "Push the 7 kg ballast crate onto the scale",
                    WARM,
                ),
                "grasp": (
                    "GRIP",
                    "Close all three fingers and lift clear of the plinth",
                    GOLD,
                ),
                "deposit": ("BASIN", "Lower the crystal inside the brass rim", GOLD),
                "hold": (
                    "02   RELAY",
                    "Keep the plate loaded while the partner crosses",
                    GOLD,
                )
                if "button" in e["action"]
                else latest,
            }.get(action, latest)
            if e["action"] == "drive":
                if len(held) == 2 and len(h["gems"]) == 4:
                    latest = (
                        "GATE C",
                        "Carry the final pair through the ballast vault to the sanctuary",
                        GOLD,
                    )
                elif len(h["gems"]) == 6:
                    latest = (
                        "06   EXITS",
                        "All six seated   /   Park inside the two matching airlocks",
                        GREEN,
                    )
                elif len(h["gems"]) == 4 and not held and h["milestones"] == 9:
                    latest = (
                        "05   VAULT",
                        "Split up for the ballast and the last two crystals",
                        GOLD,
                    )
                elif len(held) == 2 and e["t"] < 11:
                    latest = "02   RELAY", "Carry the crystals to the spring gate", GOLD
            if e["action"] == "drive blocked":
                latest = "BLOCKED", "Gate A shut before the partner could cross", RED
    return latest


def ticker(d, track, hud):
    key, label, tint = caption(track, hud)
    d.rounded_rectangle((18, 654, 878, 704), 5, fill=PANEL, outline=EDGE)
    d.rectangle((19, 661, 22, 697), fill=tint)
    text(d, 37, 680, key, 15, tint, "Bold")
    d.line((137, 667, 137, 690), fill=EDGE, width=2)
    text(d, 156, 680, label, 18, WHITE)
    text(d, 858, 680, timecode(hud["clock"]), 17, LIGHT, "Medium", "r")


def composite(views, frame, floorplan, eyes, rate):
    """An undistorted main lens, two native robot feeds and synchronized state graphics."""
    image = Image.new("RGB", (1280, 720), "#070f14")
    draw = ImageDraw.Draw(image, "RGBA")
    overview = Image.fromarray(views["overview"]).resize(
        (896, 648), Image.Resampling.LANCZOS
    )
    image.paste(overview, (0, 72))
    for i, lens in enumerate(eyes):
        inset(image, draw, views, i, lens)
    image.paste(floorplan.show(frame), (900, 496))
    scorebar(draw, frame["hud"], floorplan.track, rate)
    ticker(draw, floorplan.track, frame["hud"])
    return image

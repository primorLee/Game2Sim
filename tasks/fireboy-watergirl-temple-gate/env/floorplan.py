"""Film-only survey plan. The policy never receives this layer or its inputs."""

from bisect import bisect_right
from functools import lru_cache
from math import cos, sin

from PIL import Image, ImageDraw, ImageFont

from env.fixtures import INDEX
from env.get_assets import ROOT
from env.layout import HALF, LENGTH, PLATE, SHELF, wall_segments, yard
from env.rules import BASINS, EXITS, GATES, GEMS, PLATES, value

# Draw at three times the delivery resolution so thin walls survive 4:2:0 encoding.
W, H, S = 380, 224, 3
SCALE = (W - 20) / LENGTH
PAPER = "#101d25"
SLATE = "#213540"
WALL = "#9dabad"
TEXT = "#e4eeee"
FIRE, WATER = "#ff934b", "#57ccff"
COLORS = (FIRE, WATER)
OPEN, MOVING, CLOSED = "#74e6b0", "#fac965", "#ff7164"
MUTED, GOLD = "#a2b9bd", "#edc67d"


@lru_cache(maxsize=32)
def font(size, weight="Medium"):
    # Basic shaping keeps the same glyph positions with and without libraqm.
    return ImageFont.truetype(
        str(ROOT / "fonts" / f"Roboto-{weight}.ttf"),
        size,
        layout_engine=ImageFont.Layout.BASIC,
    )


def xy(x, y):
    return (round(S * (10 + x * SCALE)), round(S * (112 - y * SCALE)))


def rect(box):
    a, b, c, d = box
    return (*xy(a, d), *xy(b, c))


def tile(x, y, r):
    return (x - r, y - r, x + r, y + r)


def label(d, x, y, word, colour=TEXT, size=10, anchor="mm"):
    d.text(
        (x * S, y * S), word, font=font(size * S, "Bold"), fill=colour, anchor=anchor
    )


def indicator(height):
    if height <= 0.005:
        return "SHUT", CLOSED
    if height >= value("gate_travel") - 0.005:
        return "OPEN", OPEN
    return "MOVE", MOVING


def background(layout):
    canvas = Image.new("RGB", (W * S, H * S), PAPER)
    d = ImageDraw.Draw(canvas)
    d.rectangle(rect((0, LENGTH, -HALF, HALF)), fill=SLATE)
    for step in range(1, int(LENGTH) + 1):
        d.line((xy(step, -SHELF), xy(step, SHELF)), fill="#2d424d", width=1)
    for step in range(-4, 5):
        d.line((xy(0, step), xy(LENGTH, step)), fill="#2d424d", width=1)
    for name, box in layout["pools"].items():
        colour, accent = {
            "lava": ("#9a4329", "#ff945b"),
            "water": ("#186492", "#63bde8"),
            "goo": ("#47782e", "#aede63"),
        }[name.split("_")[0]]
        region = rect(box)
        d.rectangle(region, fill=colour, outline=accent, width=S)
        l, t, r, b = region
        for k in range(t + 4 * S, b - 1 * S, 5 * S):
            d.line((l + 1 * S, k, r - 1 * S, k), fill=accent, width=2)
    for wall in wall_segments(layout):
        d.rectangle(rect(wall), fill=WALL)
    doors = layout["doors"]
    for edge in (-1, 1):
        top, bottom = sorted((edge * SHELF, edge * HALF))
        d.rectangle(rect((0, LENGTH, top, bottom)), fill="#182931")
    d.rectangle(rect((0, LENGTH, -HALF, HALF)), outline="#57727c", width=S)
    for edge in (-1, 1):
        d.line((xy(0, edge * SHELF), xy(LENGTH, edge * SHELF)), fill=WALL, width=S)
    for name in ("entry", "gate_b", "vault", "gate_c"):
        x = doors[name][0]
        for side in (-1, 1):
            d.line((xy(x, side * SHELF), xy(x, side * HALF)), fill="#57727c", width=S)
    e, b, v, c = (doors[n][0] for n in ("entry", "gate_b", "vault", "gate_c"))
    # The bypass occupies the opposite side to the relay. The other labels
    # stay on the outer galleries so no annotation can cover a moving robot.
    for l, r, sign, name in [
        (0, e, 1, "1 ENTRY"),
        (e, b, layout["side"], "2 VESTIBULE"),
        (e, b, -layout["side"], "3 SUMP"),
        (b, v, 1, "4 GALLERY"),
        (v, c, 1, "5 VAULT"),
        (c, LENGTH, 1, "6 EXITS"),
    ]:
        x, y = xy((l + r) / 2, sign * (SHELF + HALF) / 2)
        label(d, x / S, y / S, name, TEXT if name != "3 SUMP" else "#bfde84")
    stations = layout["stations"]
    for i, name in enumerate(EXITS):
        x, y = xy(*stations[name])
        d.rectangle(tile(x, y, 6 * S), outline=COLORS[i], width=S)
        d.line((x - 3 * S, y, x + 3 * S, y), fill=COLORS[i], width=S)
        d.line((x, y - 3 * S, x + 3 * S, y, x, y + 3 * S), fill=COLORS[i], width=S)
    for i, name in enumerate(BASINS):
        x, y = xy(*stations[name])
        d.rectangle(tile(x, y, 5 * S), outline=COLORS[i % 2], width=S + 1)
    for name in GEMS:
        d.ellipse(tile(*xy(*stations[name]), 3 * S), outline="#a1afb5", width=S)
    label(d, 10, 14, "MAP", GOLD, 13, "lm")
    return canvas


class Floorplan:
    def __init__(self, track):
        self.track = track
        self.base = background(track.layout)

    def show(self, frame):
        canvas = self.base.copy()
        d = ImageDraw.Draw(canvas)
        plan = self.track.layout
        poses = frame["bodies"]
        for j, gate in enumerate(GATES):
            x, y, span = plan["doors"][gate]
            height = poses[INDEX[gate]][2] - 0.003
            word, colour = indicator(height)
            a, b = xy(x, y - span / 2), xy(x, y + span / 2)
            d.line((a, b), fill=colour, width=S if word == "OPEN" else 3 * S)
            for end in (a, b):
                d.ellipse(tile(*end, 2 * S), fill=colour)
            left = 84 + 96 * j
            d.rounded_rectangle(
                ((left - 4) * S, 6 * S, (left + 10) * S, 21 * S),
                radius=2 * S,
                fill=colour,
            )
            label(d, left + 3, 14, gate[-1].upper(), PAPER, 11)
            label(d, left + 15, 14, word, colour, 11, "lm")
        for i, name in enumerate(PLATES):
            k = INDEX[name]
            down = max(0.0, -poses[k][2])
            force = down * value("plate_k" if i < 2 else "scale_k")
            on = force >= value("plate_force" if i < 2 else "crate_contact")
            colour = GOLD if on else MUTED
            x, y = xy(*plan["stations"][name])
            d.rectangle(
                rect(yard(plan["stations"][name], PLATE)),
                fill="#263134",
                outline=colour,
                width=S,
            )
            d.ellipse(
                tile(x, y, 4 * S), fill=colour if on else PAPER, outline=colour, width=S
            )
            left = 11 + 119 * i
            label(d, left, 211, ("OUT", "IN", "SCALE")[i], MUTED, 11, "lm")
            label(d, left + 78, 211, f"{force:.0f} N", colour, 11, "rm")
            d.rectangle(
                ((left + 83) * S, 209 * S, (left + 107) * S, 213 * S), fill="#3a515b"
            )
            if down > 0.0001:
                d.rectangle(
                    (
                        (left + 83) * S,
                        209 * S,
                        (left + 83 + 24 * min(1, down / value("button_travel"))) * S,
                        213 * S,
                    ),
                    fill=colour,
                )
        # Side elevation of the hinged arm beside its plan location.
        x, y = xy(*plan["stations"]["temple_lever"])
        z = frame["lever"]
        tip = (x - 8 * S, y + (5 * S * z / 56))
        d.line(((x, y), tip), fill=GOLD, width=S + 2)
        d.ellipse(tile(*tip, 2 * S), fill=OPEN if z >= value("lever_angle") else GOLD)
        x, y = xy(*poses[INDEX["stone_crate"]][:2])
        d.rectangle(tile(x, y, 4 * S), fill="#97613b", outline=GOLD, width=S)
        d.line((x - 3 * S, y - 3 * S, x + 3 * S, y + 3 * S), fill=GOLD, width=S)
        for i, gem in enumerate(GEMS):
            x, y = xy(*poses[INDEX[gem]][:2])
            if gem in frame["hud"]["gems"]:
                d.line(
                    (x - 3 * S, y, x - S, y + 2 * S, x + 3 * S, y - 2 * S),
                    fill=OPEN,
                    width=S + 2,
                )
            else:
                r = S * 4
                d.polygon(
                    [(x - r, y), (x, y - r), (x + r, y), (x, y + r)],
                    fill=COLORS[i % 2],
                    outline="#fff8dc",
                    width=2,
                )
        now = bisect_right(self.track.times, frame["t"])
        for i, q in enumerate(frame["q"]):
            x, y = xy(*q[:2])
            trail = [
                xy(*f["q"][i][:2])
                for f in self.track.frames[max(0, now - 141) : now : 4]
            ]
            if trail:
                d.line([*trail, (x, y)], fill=COLORS[i], width=S + 1)
            r = 5 * S
            d.ellipse(tile(x, y, r + S), fill=PAPER)
            d.ellipse(tile(x, y, r), fill=COLORS[i], outline=TEXT, width=S)
            dx, dy = cos(q[2]), -sin(q[2])
            d.polygon(
                [
                    (x + S * (a * dx - b * dy), y + S * (b * dx + a * dy))
                    for a, b in ((1, -3), (6, 0), (1, 3))
                ],
                fill=TEXT,
            )
            d.ellipse(tile(x, y, S + 2), fill=PAPER)
        return canvas.resize((W, H), Image.Resampling.LANCZOS)

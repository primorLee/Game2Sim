"""Hearth camera plan. All counters come from public observations."""

from env.detect import Hearth
from env.layout import KINDS
from env.pipeline.camera import look
from env.rules import RECIPES

Scene = Hearth
GOAL = "Iron cooking station"
TONE = "#86e0c1"
UNIT = "Served"


def wide(s):
    if s.key == "stretch":
        return look((1.088, 1.35, 1.452), (0.015, -0.335, 0.717), 50)
    return look((1.045, 1.14, 1.508), (0.017, -0.349, 0.819), 46)


def angle(s, hud, pos):
    t = hud["clock"]
    if t < (4.4 if s.key == "stretch" else 1.1):
        return wide(s)
    x, y, z = pos
    if s._phase.startswith("Watch") or s._phase.endswith("to platter • approach"):
        # During a wait let the viewer compare the hot bays.
        return look((0.238, -0.073, 1.176), (0.074, -0.56, 0.772), 37)
    if hud["reason"]:
        return finish_view(s)
    if s.key != "stretch":
        x *= 0.89
        y = -0.50 + 0.67 * (y + 0.50)
        z = 0.78 + 0.58 * (z - 0.78)
        if s.key == "panda":
            eye = (x + 0.386, min(y + 0.353, -0.151), z + 0.257)
        else:
            eye = (x - 0.409, min(y + 0.368, -0.171), z + 0.269)
        return look(eye, (x, y, z + 0.016), 39.1)
    x *= 0.74
    y = -0.504 + 0.53 * (y + 0.50)
    z = 0.782 + 0.42 * (z - 0.80)
    return look((x + 0.524, y + 0.525, z + 0.592), (x, y, z), 33.8)


def finish_view(s):
    if s.key == "stretch":
        return look((0.094, -0.037, 1.377), (0.089, -0.504, 0.752), 34)
    return look((0.091, -0.229, 1.218), (0.089, -0.516, 0.741), 43)


def stills(s, t):
    def find(label, progress):
        ids = [i for i in range(len(t.ticks)) if t.phase(i) == label]
        if not ids:
            raise ValueError(f"Use a complete win for stills. Missing {label}")
        return ids[round((len(ids) - 1) * progress)]

    i = find("L1 to rack • carry", 0.5)
    j = find("B2 to platter • lift", 0.66)
    k = find("L3 to rack • grip", 0.92)
    close = look((-0.49, 0.165, 1.294), (0.021, -0.525, 0.819), 34.4)
    if s.key == "panda":
        close = look((0.498, -0.095, 1.289), (0.003, -0.511, 0.785), 35)
    return {
        "scene": (0, wide(s)),
        "stock": (0, look((0.20, -0.092, 1.269), (0.11, -0.472, 0.735), 35.5)),
        "work": (i, close),
        "delivery": (i, "wrist"),
        "wrist": (k, "wrist"),
        "cook": (j, look((0.625, -0.172, 1.196), (0.136, -0.52, 0.809), 34.3)),
        "finished": (len(t.ticks) - 1, finish_view(s)),
    }


def name(item):
    return "Split log" if item == "wood" else f"{KINDS[item[0]]} {item[1]}"


def action(phase):
    if " • " not in phase:
        if phase.startswith("Watch "):
            return "Wait for " + name(phase.split()[-1])
        return {
            "Press": "Press the bellows",
            "Approach the press": "Approach the bellows",
            "Release the press": "Release the bellows",
            "Start": "Start with a cold hearth",
        }.get(phase, phase)
    obj, verb = phase.split(" • ")
    item, dest = obj.split(" to ")
    return f"{verb.title()}   /   {name(item)}  →  {dest}"


def captions(h, phase):
    if h["reason"] == "complete":
        return "All five served", "Two boar and three lox portions are edible"
    if h["reason"] == "coal":
        return "One portion lost", "Boar 1 became coal after 50 seconds on heat"
    if h["reason"] == "shortcut":
        return "Raw batch rejected", "Only cooked portions count towards the order"
    if not h["drawer"]:
        return "Open the log drawer", "Start the fire below the iron rack"
    if not h["fuel"]:
        return "Feed the firebox", "Move the log to the mouth and push it in"
    if not h["fire"]:
        return "Light the hearth", "Press the spring-loaded bellows"
    hot = [n for n in h["bays"] if h["state"][n] == "cooked"]
    if hot:
        n = min(hot, key=lambda n: RECIPES[n[0]][1] / 100 - h["heat"][n])
        return name(n) + " is ready", f"Lift before {RECIPES[n[0]][1] / 100:g} seconds of heat"
    if "coal" in h["state"].values() and h["score"] == 0:
        return "Boar 1 burned", "The lox needs longer than the boar can stand"
    if "platter" in phase:
        return "Serve the batch", "Set cooked meat on the green platter"
    if h["bays"]:
        return "Watch the rack", "Boar cooks at 25 s   /   Lox cooks at 60 s"
    return "Cook five portions", "Boar burns at 50 s   /   Lox burns at 120 s"

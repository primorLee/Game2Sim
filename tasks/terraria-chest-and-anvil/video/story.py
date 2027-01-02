"""Observer, icons and recipe captions for the workshop."""

from env.detect import Forge
from env.pipeline.camera import look

Scene = Forge
GOAL = "Chest & anvil"
UNIT = "Crafts"
TONE = "#70dfd2"
PALETTE = dict(
    a="#1f313f",
    b="#5b7791",
    c="#8dacca",
    d="#bfd7e7",
    e="#f4fae8",
    f="#7c4326",
    g="#c36f32",
    h="#ec9f38",
    i="#ffda67",
    j="#ffeeba",
)
ICONS = [
    (
        ".............",
        ".....aaaaaaa.",
        "....aeeddddaa",
        "...aeeedddcba",
        "..aeeedddccba",
        ".aaaadddcccba",
        "aebbaaaaabbba",
        "acccaabcbbbaa",
        "abbbbbbbaaa..",
        ".aaaaaaa.....",
    ),
    (
        "..aaaaaaaaa..",
        ".aihhhhhhhia.",
        "aigifggggigja",
        "ahfifggggifia",
        "ahfifggggifia",
        "aiiiiiiiiiiia",
        "afafajijafafa",
        "ahfgaiiiafgia",
        "ahfggaagggfia",
        "aigggggggggia",
        ".aaaaaaaaaaa.",
    ),
    (
        "aaa....aaaaaa",
        "adedaaaeeddda",
        ".addddcccccca",
        "..acccbbbbbba",
        "...aaaabcaaa.",
        ".....aaba....",
        ".....aca.....",
        "....adbba....",
        "...adcccba...",
        "...abbbbbaa..",
        "...aaaaaaa...",
    ),
]
ORDER = [0, 0, 0, 1, 2]


def wide(s):
    if s.key == "stretch":
        return look((1.06, 1.52, 1.389), (0.02, -0.255, 0.673), 50)
    return look((1.051, 1.1, 1.475), (0.012, -0.285, 0.822), 46)


def angle(s, hud, pos):
    t = hud["clock"]
    if t < (4.4 if s.key == "stretch" else 1.1):
        return wide(s)
    x, y, z = pos
    if s.key != "stretch":
        x *= 0.9
        y = -0.50 + 0.68 * (y + 0.50)
        z = 0.77 + 0.55 * (z - 0.77)
        if s.key == "panda":
            eye = (x + 0.371, min(y + 0.351, -0.151), z + 0.192)
        else:
            eye = (x - 0.388, min(y + 0.36, -0.184), z + 0.238)
        return look(eye, (x, y, z + 0.014), 40.5)
    x *= 0.76
    y = -0.504 + 0.50 * (y + 0.50)
    z = 0.79 + 0.38 * (z - 0.8)
    return look((x + 0.532, y + 0.586, z + 0.679), (x, y, z), 32.7)


def stills(s, t):
    grab = next(
        i
        for i in range(len(t.ticks) - 1)
        if t.phase(i).endswith("• grip") and t.phase(i + 1) != t.phase(i)
    )
    shots = {
        "scene": (0, wide(s)),
        "stock": (0, look((0.013, -0.175, 1.38), (0.268, -0.549, 0.745), 28)),
        "work": (grab + 10, look((-0.64, 0.408, 1.678), (0.06, -0.571, 0.807), 32)),
        "wrist": (grab, "wrist"),
        "finished": (len(t.ticks) - 1, look((0.52, 0.173, 1.464), (0.082, -0.56, 0.791), 32)),
    }
    if s.key == "stretch":
        # The mast hides the drawer from the fixed-arm angle. Look across the
        # bench during the actual stroke. Keep a matching policy view.
        carry = [i for i in range(len(t.ticks)) if t.phase(i) == "ore1 to feed • carry"]
        delivery = [i for i in range(len(t.ticks)) if t.phase(i) == "chest to output • lower"]
        if len(carry) >= 4:
            shots["ore"] = (carry[-4], look((-0.673, 0.185, 1.165), (0.035, -0.544, 0.863), 34))
        if len(delivery) >= 12:
            shots["work"] = (
                delivery[-12],
                look((-0.716, 0.295, 1.525), (0.003, -0.552, 0.829), 33),
            )
            shots["delivery"] = (delivery[-12], "wrist")
    return shots


def captions(h, phase):
    if h["reason"] == "complete":
        return "Order delivered", "Chest and anvil on the teal strip"
    if h["reason"] == "mixed_metals":
        iron = h["anvil"].count("Fe")
        lead = h["anvil"].count("Pb")
        return "Anvil rejected", f"{iron} iron + {lead} lead   /   all five must match"
    if h["reason"] == "four_distinct":
        return "Anvil rejected", "Only four distinct bars on the bench"
    if h["score"] < 3:
        goal = "Smelt iron" if h["drawer"] else "Open the ore drawer"
        recipe = "3 ore per bar   /   push each tray into the furnace"
    elif h["score"] == 3:
        goal = "Craft the chest"
        recipe = "8 wood + 2 bars   /   iron or lead"
    elif h["score"] == 4 and "chest" not in h["delivered"]:
        goal = "Deliver the chest"
        recipe = "Chest used " + " + ".join(h["chest"])
    elif h["score"] == 4:
        goal = "Forge the anvil"
        recipe = "5 bars of one metal   /   no mixing"
    else:
        goal = "Deliver the anvil"
        recipe = "Place both items on the teal strip"
    return goal, recipe


def inventory(h):
    a, b = h["stock"]
    return f"Iron {a}     Lead {b}     Delivered {len(h['delivered'])}/2"


def icons(h):
    return [(icon, i < h["score"], False, "") for i, icon in enumerate(ORDER)]


def action(phase):
    if " • " not in phase:
        return phase
    line, verb = phase.split(" • ")
    item, dest = line.split(" to ")
    kind = item.rstrip("0123456789")
    name = dict(
        Fe="Iron", Pb="Lead", ore="Ore tray", wood="Wood bundle", chest="Chest", anvil="Anvil"
    )[kind]
    number = item[len(kind) :]
    label = {"feed": "feed", "output": "teal strip", "stock": "stock", "bench": "bench"}[dest]
    item = f"{name} {number}".strip()
    return f"{verb.title()}   /   {item}  →  {label}"


def counter(d, h):
    """Physical stock in the press, keyed by material rather than simulator ID."""
    from pairview.frame import ACCENT, BAD, WHITE, panel, write

    n = h["score"]
    if n < 3:
        return
    count = h["workbench"]
    fe, lead = count["Fe"], count["Pb"]
    if n == 3:
        header = "ON THE BENCH"
        values = f"Wood {count['wood']}/8    Fe {fe}    Pb {lead}"
        warning = False
    elif n == 4 and "chest" in h["delivered"]:
        header = "ANVIL  /  ONE METAL"
        values = f"Fe {fe}     Pb {lead}     {fe + lead}/5"
        warning = fe > 0 and lead > 0
    else:
        header = "CHEST  /  BARS USED" if n == 4 else "ANVIL  /  BARS USED"
        items = h["chest"] if n == 4 else h["anvil"]
        values = "    ".join(
            kind + " × " + str(items.count(kind)) for kind in ("Fe", "Pb") if kind in items
        )
        warning = False
    edge = BAD if warning else "#91764f"
    panel(d, (1260, 165, 1576, 238), edge=edge)
    write(d, 1281, 186, header, 15, BAD if warning else ACCENT, limit=270)
    write(d, 1281, 215, values, 20, WHITE if not warning else BAD, "mono", limit=270)

"""Seeded pickup positions and planner targets in metres. No simulation imports."""

from math import hypot
from random import Random

DT = 0.002
H = 0.535
Z = 0.715
START = -2.68
GOAL = 3.17
X = 0.76
GRIP = 0.26
ITEMS = ("cabinet", "L1", "R1", "L2", "R2")
# centre X,Y and full deck width/length. The shelf only fits a single row.
DECKS = {
    "source": (0.0, START - 0.42, 0.838, 2.18),
    "target": (0.0, GOAL, 0.836, 0.54),
    "shelf": (0.0, 2.108, 0.336, 1.222),
}


# A real loading lip leads into the marked scoring zone on the same deck.
STANDS = {**DECKS, "target": (0.0, 3.085, 0.836, 0.710)}
LIP = 2.950


def layout(seed):
    u = Random(seed).uniform
    row = START + u(-0.325, 0.325)
    src = [[u(-0.009, 0.009), row + u(-0.075, 0.075), H + 0.09]]
    dst = [[u(-0.009, 0.009), GOAL + u(-0.036, 0.036), H + 0.09]]
    for j in range(4):
        side = (j % 2) * 2 - 1
        src.append(
            [
                side * u(0.147, 0.212),
                row - 0.46 - 0.39 * (j // 2) + u(-0.077, 0.077),
                H + 0.081,
            ]
        )
        dst.append(
            [side * u(0.006, 0.030), 2.485 - j * 0.288 + u(-0.015, 0.015), H + 0.081]
        )
    return src, dst


def describe(seed):
    src, dst = layout(seed)
    errors = []
    reach = []
    gap = []
    for side in (-1, 1):
        reach.append(X - GRIP + side * src[0][0])
    for group, pts in enumerate((src, dst)):
        for j, (x, y, z) in enumerate(pts):
            w, h = (0.108, 0.081) if j else (0.386, 0.141)
            deck = ("shelf" if j else "target") if group else "source"
            _, cy, width, length = DECKS[deck]
            if abs(x) + w > width / 2 or abs(y - cy) + h > length / 2:
                errors.append("deck " + ITEMS[j])
            for i, (xx, yy, _) in enumerate(pts[:j]):
                if abs(x - xx) < w + (0.108 if i else 0.386) and abs(y - yy) < h + (
                    0.081 if i else 0.161
                ):
                    errors.append("overlap")
            if j and not group:
                r = X - abs(x)
                reach.append(r)
                dest = r + abs(dst[j][0])
                gap.extend((dest - 0.27 - 0.168, GOAL - 0.27 - dst[j][1] - 0.358))
    gap.extend((X - 0.27 - 0.419, 1.13 - X - 0.27, 3.79 - dst[0][1] - 0.358))
    if min(gap) < 0.015 or max(reach) > 0.62:
        errors.append("approach or aisle")
    return {
        "objects": 5,
        "reach_m": max(reach),
        "clearance_m": min(gap),
        "drive_out_m": sum(
            hypot(x - a, y - b) for (x, y, _), (a, b, _) in zip(src, dst)
        ),
        "problems": errors,
        "layout": [src, dst],
    }

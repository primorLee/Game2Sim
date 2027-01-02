"""What is only drawn: windows with a view, a model landscape around the board, drawing desks, books, plans, plants, lamps. No contact, no effect on a trial."""

import math
import random

from env import layout as L
from env.rules import COLS, ROWS

SEEN = 'contype="0" conaffinity="0" group="1"'
WHITE, DARK = 'rgba="0.93 0.93 0.91 1"', 'rgba="0.14 0.15 0.17 1"'


def _f(*v):
    return " ".join(f"{x:.4f}" for x in v)


def box(x, y, z, hx, hy, hz, look, more=""):
    return f'<geom type="box" pos="{_f(x, y, z)}" size="{_f(hx, hy, hz)}" {look} {more} {SEEN}/>'


def cyl(x, y, z, r, h, look, more=""):
    return f'<geom type="cylinder" pos="{_f(x, y, z)}" size="{_f(r, h)}" {look} {more} {SEEN}/>'


def egg(x, y, z, rx, ry, rz, look):
    return f'<geom type="ellipsoid" pos="{_f(x, y, z)}" size="{_f(rx, ry, rz)}" {look} {SEEN}/>'


def rgba(c):
    return f'rgba="{c}"'


def mat(m):
    return f'material="m_{m}"'


def sign(name, x, y, z, w, h, axes):
    """A flat panel with a picture. `axes` are its right and its up."""
    return f'<geom type="box" pos="{_f(x, y, z)}" xyaxes="{axes}" size="{_f(w / 2, h / 2, 0.002)}" {mat(name)} {SEEN}/>'


NORTH, SOUTH, EAST, WEST = "1 0 0 0 0 1", "-1 0 0 0 0 1", "0 -1 0 0 0 1", "0 1 0 0 0 1"      # the right and the up of what hangs on a wall
FLAT = "1 0 0 0 1 0"


def window(k, x):
    """A window of 1.5 m by 1.5 m in the north wall: the view, a frame with a cross, and a sill."""
    y, z, w = L.ROOM[3] - 0.012, 1.72, 0.72
    out = [sign(f"view_{k}", x, y, z, 2 * w, 2 * w, NORTH)]
    for dx, dz, hx, hz in ((-w, 0, 0.04, w + 0.04), (w, 0, 0.04, w + 0.04), (0, -w, w, 0.04), (0, w, w, 0.04), (0, 0, 0.018, w), (0, 0.25, w, 0.018)):
        out.append(box(x + dx, y - 0.02, z + dz, hx, 0.025, hz, WHITE))
    out.append(box(x, y - 0.07, z - w - 0.05, w + 0.08, 0.08, 0.015, WHITE))
    return out


def plant(x, y, z, size, rng):
    out = [cyl(x, y, z + 0.55 * size, 0.42 * size, 0.55 * size, rgba("0.80 0.80 0.76 1")), cyl(x, y, z + 1.1 * size, 0.36 * size, 0.02, rgba("0.20 0.13 0.08 1"))]
    for k in range(11):
        a, lean = 2 * math.pi * k / 11 + rng.uniform(-0.2, 0.2), rng.uniform(0.3, 0.9)
        r, up = size * math.sin(lean), size * (1.15 + 1.1 * math.cos(lean))
        tone = rng.choice(["0.14 0.38 0.18 1", "0.20 0.48 0.22 1", "0.10 0.32 0.16 1"])
        out.append(f'<geom type="ellipsoid" pos="{_f(x + r * math.cos(a), y + r * math.sin(a), z + up)}" euler="0 {lean:.3f} 0" size="{_f(0.14 * size, 0.24 * size, 0.85 * size)}" rgba="{tone}" {SEEN}/>'
                   if k % 2 == 0 else egg(x + 0.8 * r * math.cos(a), y + 0.8 * r * math.sin(a), z + up, 0.34 * size, 0.34 * size, 0.42 * size, rgba(tone)))
    return out


def bookcase(rng):
    """A low bookcase along the north wall with books in two rows and rolled plans on top."""
    x0, x1, y0, y1 = L.BOOKS
    out = [box((x0 + x1) / 2, (y0 + y1) / 2, 0.70, (x1 - x0) / 2, (y1 - y0) / 2, 0.02, mat("oak")), box((x0 + x1) / 2, y1 - 0.01, 0.35, (x1 - x0) / 2, 0.01, 0.35, mat("oak")),
           box((x0 + x1) / 2, (y0 + y1) / 2, 0.36, (x1 - x0) / 2, (y1 - y0) / 2, 0.012, mat("oak")), box((x0 + x1) / 2, (y0 + y1) / 2, 0.04, (x1 - x0) / 2, (y1 - y0) / 2, 0.04, mat("oak"))]
    n = 6
    for k in range(n + 1):
        out.append(box(x0 + 0.015 + k * (x1 - x0 - 0.03) / n, (y0 + y1) / 2, 0.35, 0.015, (y1 - y0) / 2, 0.35, mat("oak")))
    paints = ["0.55 0.18 0.15 1", "0.16 0.28 0.45 1", "0.80 0.72 0.52 1", "0.20 0.38 0.28 1", "0.35 0.33 0.34 1", "0.78 0.45 0.18 1", "0.88 0.87 0.82 1"]
    for shelf in (0.08, 0.372):
        x = x0 + 0.05
        while x < x1 - 0.10:
            w, h = rng.uniform(0.014, 0.034), rng.uniform(0.17, 0.27)
            if rng.random() > 0.08:
                out.append(box(x + w, y0 + 0.13, shelf + h / 2, 0.94 * w, 0.10, h / 2, rgba(rng.choice(paints))))
            x += 2 * w if rng.random() > 0.06 else 0.16
    return out


def desk(x, k):
    """A drawing desk with a tilted board, a plan on it, a lamp, and a stool."""
    y = (L.DESKS[2] + L.DESKS[3]) / 2
    out = [box(x, y, 0.74, 0.62, 0.34, 0.02, mat("oak"))]
    out += [box(x + sx * 0.57, y + sy * 0.29, 0.36, 0.025, 0.025, 0.36, mat("steel")) for sx in (-1, 1) for sy in (-1, 1)]
    out.append(f'<body pos="{_f(x, y - 0.02, 0.90)}" euler="-0.42 0 0">' + box(0, 0, 0, 0.50, 0.30, 0.012, WHITE)
               + sign(f"plan_{k}", 0, 0, 0.014, 0.80, 0.50, "-1 0 0 0 -1 0") + box(0.10, 0.10, 0.022, 0.30, 0.012, 0.004, mat("steel")) + "</body>")
    lx = x + 0.54
    out += [cyl(lx, y - 0.24, 0.775, 0.06, 0.012, DARK), cyl(lx, y - 0.24, 1.02, 0.008, 0.25, mat("steel")), box(lx - 0.13, y - 0.18, 1.27, 0.14, 0.008, 0.008, mat("steel")),
            cyl(lx - 0.26, y - 0.18, 1.24, 0.055, 0.03, rgba("0.75 0.24 0.15 1")), cyl(lx - 0.26, y - 0.18, 1.208, 0.045, 0.003, mat("lamp"))]
    return out


def stool(x, y):
    return [cyl(x, y, 0.56, 0.17, 0.025, mat("oak")), cyl(x, y, 0.28, 0.022, 0.27, mat("steel")), cyl(x, y, 0.012, 0.18, 0.012, mat("steel"))]


def small_house(x, y, z, a, size, rng):
    wall_, roof = rng.choice(["0.93 0.90 0.82 1", "0.86 0.80 0.68 1", "0.90 0.90 0.90 1"]), rng.choice(["0.70 0.30 0.20 1", "0.45 0.30 0.24 1", "0.38 0.42 0.48 1"])
    return (f'<body pos="{_f(x, y, z)}" euler="0 0 {a:.3f}"><geom type="box" pos="0 0 {0.45 * size:.4f}" size="{_f(0.8 * size, 0.6 * size, 0.45 * size)}" rgba="{wall_}" {SEEN}/>'
            f'<geom type="box" pos="0 0 {0.95 * size:.4f}" euler="0.785 0 0" size="{_f(0.84 * size, 0.47 * size, 0.47 * size)}" rgba="{roof}" {SEEN}/></body>')


def landscape(rng):
    """The model around the board: turf, a river, hills, roads, small houses, and trees. It stays out of the board and lower than the hand."""
    x0, x1, y0, y1 = L.TABLE
    bx0, by0 = L.BOARD_X0 - 0.03, L.BOARD_Y0 - 0.03
    bx1, by1 = L.BOARD_X0 + COLS * L.CELL + 0.03, L.BOARD_Y0 + ROWS * L.CELL + 0.03
    z = L.COUNTER_Z
    out = [box((x0 + x1) / 2, (by1 + y1) / 2 - 0.01, z + 0.002, (x1 - x0) / 2 - 0.03, (y1 - by1) / 2 - 0.02, 0.002, mat("grassland")),
           box((x0 + bx0) / 2 + 0.01, (y0 + by1) / 2 + 0.01, z + 0.002, (bx0 - x0) / 2 - 0.02, (by1 - y0) / 2 - 0.02, 0.002, mat("grassland")),
           box(3.805, 3.865, z + 0.002, 0.165, 0.235, 0.002, mat("grassland"))]
    at = lambda t: (x0 + 0.06 + t * (x1 - x0 - 0.12), 4.19 + 0.05 * math.sin(7 * t + 0.6))       # the river, west to east
    n = 44
    for k in range(n):
        (ax, ay), (cx, cy) = at(k / n), at((k + 1) / n)
        out.append(box((ax + cx) / 2, (ay + cy) / 2, z + 0.0048, math.hypot(cx - ax, cy - ay) / 2 + 0.006, 0.030, 0.0008, rgba("0.32 0.56 0.72 1"), f'euler="0 0 {math.atan2(cy - ay, cx - ax):.3f}"'))
    for x, y, rx, ry, rz in ((2.28, 4.44, 0.22, 0.12, 0.085), (2.62, 4.49, 0.18, 0.08, 0.060), (3.72, 4.46, 0.22, 0.11, 0.095), (3.36, 4.50, 0.17, 0.07, 0.050), (2.20, 3.86, 0.13, 0.10, 0.035)):
        out.append(egg(x, y, z, rx, ry, rz, mat("grassland")))
    road = rgba("0.80 0.76 0.68 1")
    out += [box(3.0, 4.085, z + 0.0046, 0.93, 0.011, 0.0008, road), box(3.06, 4.24, z + 0.0062, 0.011, 0.16, 0.0008, road), box(2.45, 3.86, z + 0.0046, 0.011, 0.23, 0.0008, road)]
    for k in range(7):
        out.append(small_house(2.58 + 0.17 * k + rng.uniform(-0.02, 0.02), 4.325 + rng.uniform(-0.02, 0.02), z + 0.004, rng.uniform(-0.3, 0.3), 0.024, rng))
    for y in (3.68, 3.77, 3.98):
        out.append(small_house(2.53 + rng.uniform(-0.01, 0.01), y, z + 0.004, 1.57 + rng.uniform(-0.2, 0.2), 0.020, rng))
    for k in range(54):
        x, y = rng.uniform(x0 + 0.07, x1 - 0.07), rng.uniform(4.37, 4.56) if k < 30 else rng.uniform(3.66, 4.05)
        if k >= 30:
            x = rng.uniform(x0 + 0.06, 2.41) if k < 46 else rng.uniform(3.68, 3.94)
        r = rng.uniform(0.010, 0.016)
        lift = max([0.0] + [hz * math.sqrt(max(0.0, 1 - ((x - hx) / rx) ** 2 - ((y - hy) / ry) ** 2)) for hx, hy, rx, ry, hz in
                            ((2.28, 4.44, 0.22, 0.12, 0.085), (2.62, 4.49, 0.18, 0.08, 0.060), (3.72, 4.46, 0.22, 0.11, 0.095), (3.36, 4.50, 0.17, 0.07, 0.050), (2.20, 3.86, 0.13, 0.10, 0.035))])
        out += [cyl(x, y, z + lift + 0.006, 0.0025, 0.008, rgba("0.35 0.24 0.15 1")), egg(x, y, z + lift + 0.014 + r, r, r, 1.25 * r, rgba(rng.choice(["0.16 0.40 0.20 1", "0.24 0.50 0.22 1", "0.40 0.56 0.22 1"])))]
    return out


def board_lines():
    x0, y0, z = L.BOARD_X0, L.BOARD_Y0, L.BOARD_Z
    x1, y1 = x0 + COLS * L.CELL, y0 + ROWS * L.CELL
    line = rgba("0.36 0.32 0.26 1")
    out = [box(x0 + c * L.CELL, (y0 + y1) / 2, z + 0.0003, 0.0012, (y1 - y0) / 2 + 0.001, 0.0003, line) for c in range(COLS + 1)]
    return out + [box((x0 + x1) / 2, y0 + r * L.CELL, z + 0.0003, (x1 - x0) / 2 + 0.001, 0.0012, 0.0003, line) for r in range(ROWS + 1)]


def build(layout):
    rng = random.Random(7)          # the same furniture for every seed
    x0, x1, y0, y1 = L.ROOM
    h, z = L.WALL_H, L.COUNTER_Z
    out = [box((x0 + x1) / 2, (y0 + y1) / 2, h + 0.02, (x1 - x0) / 2, (y1 - y0) / 2, 0.02, WHITE)]
    for k, x in enumerate((1.05, 3.0, 4.95)):
        out += window(k, x)
    out += bookcase(rng) + landscape(rng) + board_lines()
    for k, x in enumerate((1.75, 3.25)):
        out += desk(x, 2 * k)
    out += [box(4.55, 0.35, 0.39, 0.40, 0.33, 0.39, mat("cabinet"))] + [box(4.55, 0.685, 0.13 + 0.16 * k, 0.36, 0.006, 0.065, rgba("0.40 0.50 0.48 1")) for k in range(5)]
    out += [box(4.55, 0.694, 0.15 + 0.16 * k, 0.06, 0.006, 0.006, mat("steel")) for k in range(5)]
    out += plant(4.72, 0.35, 0.78, 0.20, rng) + plant(0.38, 4.75, 0.0, 0.42, rng) + plant(5.55, 4.60, 0.0, 0.46, rng) + stool(0.55, 0.62) + stool(5.45, 0.50)
    # what hangs on the walls: plans, a pinboard, and the name of the office
    out += [box(x0 + 0.012, 2.20, 1.75, 0.012, 0.95, 0.42, mat("cork")), sign("plan_1", x0 + 0.027, 1.75, 1.76, 0.86, 0.64, WEST), sign("plan_2", x0 + 0.027, 2.68, 1.76, 0.80, 0.60, WEST)]
    out += [box(x1 - 0.012, 2.20, 1.75, 0.012, 1.00, 0.42, mat("cork")), sign("plan_3", x1 - 0.027, 2.70, 1.76, 0.86, 0.64, EAST), sign("plan_0", x1 - 0.027, 1.75, 1.76, 0.80, 0.60, EAST)]
    out.append(sign("sign_office", 3.0, y0 + 0.006, 2.10, 2.2, 0.26, SOUTH))
    # the tray of the deal and the supply shelf: a mat under each piece, numbers, and words
    felt = rgba("0.22 0.30 0.34 1")
    for k, y in enumerate(L.TRAY_SLOTS):
        out.append(box(L.TRAY_X, y, z + 0.0001, 0.07, 0.09, 0.0001, felt))
        out.append(sign(f"sign_{k + 1}", L.TRAY_X + 0.13, y, z + 0.001, 0.06, 0.07, "0 -1 0 1 0 0"))
    out.append(sign("sign_deal", L.TRAY_X + 0.34, 2.20, z + 0.001, 0.40, 0.14, "0 -1 0 1 0 0"))
    for y in L.SUPPLY_SLOTS:
        out.append(box(L.SUPPLY_X, y, z + 0.0001, 0.07, 0.09, 0.0001, rgba("0.45 0.20 0.16 1")))
    out.append(sign("sign_supply", L.SUPPLY_X - 0.22, 2.20, z + 0.001, 0.50, 0.14, "0 1 0 -1 0 0"))
    out.append(sign("sign_start", L.START_BUTTON[0], L.START_BUTTON[1] + 0.075, z + 0.001, 0.14, 0.05, FLAT))
    # doors of the three counters
    for (a0, a1), x, side in ((L.TRAY[2:], L.TRAY[0], -1), (L.SUPPLY[2:], L.SUPPLY[1], 1)):
        n = 4
        for k in range(n):
            y = a0 + (k + 0.5) * (a1 - a0) / n
            out += [box(x + side * 0.006, y, 0.44, 0.006, (a1 - a0) / n / 2 - 0.012, 0.38, rgba("0.36 0.46 0.44 1")), box(x + side * 0.018, y + 0.20, 0.62, 0.006, 0.006, 0.05, mat("steel"))]
    tx0, tx1, ty0, _ = L.TABLE
    for k in range(4):
        x = tx0 + (k + 0.5) * (tx1 - tx0) / 4
        out += [box(x, ty0 - 0.006, 0.44, (tx1 - tx0) / 8 - 0.012, 0.006, 0.38, rgba("0.36 0.46 0.44 1")), box(x, ty0 - 0.018, 0.74, 0.07, 0.006, 0.006, mat("steel"))]
    for x, y in ((2.5, 4.35), (3.5, 4.35), (3.2, 1.6)):          # pendant lamps
        out += [cyl(x, y, h - 0.30, 0.004, 0.30, DARK), cyl(x, y, h - 0.64, 0.16, 0.05, rgba("0.24 0.36 0.36 1")), cyl(x, y, h - 0.692, 0.14, 0.004, mat("lamp"))]
    return "\n".join(out)


def materials():
    return ""

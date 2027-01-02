"""What is only drawn: the bar with its bottles, bookshelves, lamps, pictures, chairs, signs, chips. No contact, no effect on a trial."""

import random

from env import layout as L

SEEN = 'contype="0" conaffinity="0" group="1"'


def _f(*v):
    return " ".join(f"{x:.4f}" for x in v)


def box(x, y, z, hx, hy, hz, look, more=""):
    return f'<geom type="box" pos="{_f(x, y, z)}" size="{_f(hx, hy, hz)}" {look} {more} {SEEN}/>'


def cyl(x, y, z, r, h, look):
    return f'<geom type="cylinder" pos="{_f(x, y, z)}" size="{_f(r, h)}" {look} {SEEN}/>'


def rgba(c):
    return f'rgba="{c}"'


def mat(m):
    return f'material="m_{m}"'


def sign(name, x, y, z, w, h, axes):
    """A flat panel with a picture. `axes` are its right and its up."""
    return f'<geom type="box" pos="{_f(x, y, z)}" xyaxes="{axes}" size="{_f(w / 2, h / 2, 0.002)}" {mat(name)} {SEEN}/>'


def ball(x, y, z, r, look):
    return f'<geom type="sphere" pos="{_f(x, y, z)}" size="{r:.4f}" {look} {SEEN}/>'


def bar(rng):
    """A counter along the south wall, and two shelves of bottles and glasses behind it."""
    x0, x1, y0, y1 = L.BAR
    cx, hx = (x0 + x1) / 2, (x1 - x0) / 2
    out = [box(cx, 0.45, 0.50, hx - 0.02, 0.27, 0.50, mat("panel")), box(cx, 0.44, 1.03, hx, 0.31, 0.025, mat("wood")),
           box(cx, y1 - 0.01, 0.16, hx - 0.05, 0.012, 0.012, mat("brass"))]
    for k in range(7):                       # raised panels on the front
        out.append(box(x0 + (k + 0.5) * (x1 - x0) / 7, 0.724, 0.58, 0.24, 0.008, 0.28, mat("wood")))
    glass = ["0.15 0.35 0.15 0.9", "0.45 0.22 0.06 0.9", "0.75 0.72 0.60 0.8", "0.30 0.10 0.10 0.9", "0.12 0.22 0.38 0.9"]
    for z in (1.42, 1.85):
        out.append(box(cx, 0.11, z, hx - 0.3, 0.10, 0.015, mat("wood")))
        x = x0 + 0.42
        while x < x1 - 0.42:
            look, r, h = rgba(rng.choice(glass)), rng.uniform(0.030, 0.042), rng.uniform(0.09, 0.13)
            out += [cyl(x, 0.11, z + 0.015 + h, r, h, look), cyl(x, 0.11, z + 0.015 + 2 * h + 0.035, r * 0.38, 0.035, look),
                    box(x, 0.11 + r, z + 0.015 + h * 0.9, r * 0.6, 0.002, h * 0.4, rgba("0.90 0.86 0.74 1"))]
            x += rng.uniform(0.11, 0.19)
    for k in range(5):
        out.append(cyl(x0 + 0.6 + 0.12 * k, 0.52, 1.105, 0.032, 0.05, rgba("0.85 0.90 0.92 0.45")))
    return out


def books(rng):
    """Bookshelves along the east wall."""
    x0, x1, y0, y1 = L.SHELVES
    cy, hy, cx = (y0 + y1) / 2, (y1 - y0) / 2, (x0 + x1) / 2
    hx = (x1 - x0) / 2
    out = [box(x1 - 0.015, cy, 1.05, 0.015, hy, 1.05, mat("panel"))]
    for y in (y0, cy, y1):
        out.append(box(cx, y, 1.05, hx, 0.02, 1.05, mat("panel")))
    paint = ["0.42 0.10 0.10 1", "0.10 0.20 0.34 1", "0.16 0.30 0.18 1", "0.50 0.36 0.16 1", "0.30 0.18 0.30 1", "0.62 0.56 0.44 1"]
    for k in range(6):
        z = 0.06 + 0.40 * k
        out.append(box(cx, cy, z, hx, hy, 0.015, mat("wood")))
        if k == 5:
            break
        y = y0 + 0.06
        while y < y1 - 0.08:
            t, h = rng.uniform(0.014, 0.030), rng.uniform(0.11, 0.165)
            if abs(y + t - cy) > 0.06 and rng.random() > 0.06:
                out.append(box(x0 + 0.16, y + t, z + 0.015 + h, 0.11, t - 0.001, h, rgba(rng.choice(paint))))
            y += 2 * t
    return out


def chair(x, y):
    out = [cyl(x, y, 0.60, 0.19, 0.035, rgba("0.42 0.08 0.10 1")), cyl(x, y, 0.555, 0.195, 0.012, mat("brass"))]
    for dx, dy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        out.append(cyl(x + 0.13 * dx, y + 0.13 * dy, 0.27, 0.016, 0.27, mat("panel")))
    return out


def lamp(x, y):
    """A hanging lamp with a green shade."""
    z = L.WALL_H
    out = [cyl(x, y, z - 0.13, 0.006, 0.13, mat("brass"))]
    for k in range(5):
        out.append(cyl(x, y, z - 0.27 - 0.018 * k, 0.05 + 0.030 * k, 0.009, rgba("0.05 0.34 0.20 1")))
    return out + [cyl(x, y, z - 0.354, 0.15, 0.004, 'material="m_lamp"')]


def chips(rng, x, y):
    out = []
    for dx, dy, colour in ((0, 0, "0.75 0.12 0.14 1"), (0.05, 0.015, "0.12 0.28 0.66 1"), (0.02, 0.052, "0.10 0.10 0.12 1"), (-0.045, 0.03, "0.88 0.86 0.80 1")):
        for k in range(rng.randrange(4, 12)):
            out.append(cyl(x + dx + rng.uniform(-0.001, 0.001), y + dy, L.COUNTER_Z + 0.002 + 0.004 * k, 0.020, 0.0017, rgba(colour)))
    return out


def framed(name, x, y, z, w, h, axes, out_of_wall):
    dx, dy = out_of_wall
    frame = (w / 2 + 0.03, 0.012) if dy else (0.012, w / 2 + 0.03)
    return [box(x, y, z, *frame, h / 2 + 0.03, mat("brass")), sign(name, x + dx * 0.013, y + dy * 0.013, z, w, h, axes)]


def build(layout):
    rng = random.Random(5)
    x0, x1, y0, y1 = L.ROOM
    h, z = L.WALL_H, L.COUNTER_Z
    out = [box((x0 + x1) / 2, (y0 + y1) / 2, h + 0.02, (x1 - x0) / 2, (y1 - y0) / 2, 0.02, rgba("0.50 0.44 0.36 1"))]
    for k in range(5):                       # beams of the ceiling
        out.append(box(0.6 + 1.2 * k, (y0 + y1) / 2, h - 0.05, 0.06, (y1 - y0) / 2, 0.06, mat("panel")))
    # wood to the height of 1.0 m on the walls, with a rail
    for cx, cy, hx, hy in ((3.0, y1 - 0.01, 3.0, 0.01), (x0 + 0.01, 2.5, 0.01, 2.5), (3.0, y0 + 0.01, 3.0, 0.01), (x1 - 0.01, 2.5, 0.01, 2.5)):
        out += [box(cx, cy, 0.5, hx, hy, 0.5, mat("panel")), box(cx, cy, 1.01, hx + 0.01, hy + 0.01, 0.02, mat("wood"))]
    out += bar(rng) + books(rng)
    north, west = "1 0 0 0 0 1", "0 1 0 0 0 1"
    out += framed(f"blind_{layout['ante']}_{layout['blind']}", 3.0, y1 - 0.03, 1.50, 1.35, 0.39, north, (0, -1))
    out += framed("picture_0", 1.1, y1 - 0.02, 1.70, 0.64, 0.48, north, (0, -1)) + framed("picture_1", 4.95, y1 - 0.02, 1.70, 0.64, 0.48, north, (0, -1))
    out += framed("picture_2", x0 + 0.02, 1.3, 1.75, 0.64, 0.48, west, (1, 0)) + framed("sign_room", x0 + 0.02, 2.75, 1.75, 1.5, 0.22, west, (1, 0))
    # rugs, flat on the floor
    out += [box(3.0, 2.45, 0.001, 1.35, 0.95, 0.001, rgba("0.34 0.08 0.10 1")), box(3.0, 2.45, 0.0015, 1.25, 0.85, 0.001, rgba("0.50 0.38 0.20 1")),
            box(3.0, 2.45, 0.002, 1.20, 0.80, 0.001, rgba("0.38 0.10 0.12 1"))]
    # a wooden rim around the felt, behind and beside the places
    tx0, tx1, ty0, ty1 = L.TABLE
    out += [box((tx0 + tx1) / 2, ty0 - 0.004, z - 0.02, (tx1 - tx0) / 2, 0.006, 0.022, mat("wood")), box((tx0 + tx1) / 2, ty1 - 0.03, z + 0.01, (tx1 - tx0) / 2, 0.03, 0.01, mat("wood")),
            box(tx0 + 0.02, (ty0 + ty1) / 2, z + 0.006, 0.02, (ty1 - ty0) / 2, 0.006, mat("wood")), box(tx1 - 0.02, (ty0 + ty1) / 2, z + 0.006, 0.02, (ty1 - ty0) / 2, 0.006, mat("wood"))]
    flat, side = "1 0 0 0 1 0", "0 1 0 -1 0 0"
    jy, py = L.ROWS["jokers"][1], L.ROWS["play"][1]
    out += [sign("sign_jokers", 3.0, jy + 0.085, z + 0.001, 0.26, 0.055, flat), sign("sign_play", 2.56, py, z + 0.001, 0.20, 0.036, flat),
            sign("sign_button", L.PLAY_BUTTON[0], L.PLAY_BUTTON[1] + 0.075, z + 0.001, 0.20, 0.045, flat)]
    sx = L.SIDE_X - 0.14
    out += [sign("sign_hand", sx, sum(L.HAND_Y) / 8, z + 0.001, 0.34, 0.06, side), sign("sign_tray", sx, L.TRAY_Y[1], z + 0.001, 0.36, 0.05, side),
            sign("sign_discard", sx, L.DISCARD_Y, z + 0.001, 0.22, 0.045, side)]
    for y, half, colour in ((sum(L.HAND_Y) / 8, 0.64, "0.06 0.30 0.20 1"), (L.TRAY_Y[1], 0.24, "0.16 0.14 0.34 1"), (L.DISCARD_Y, 0.08, "0.34 0.10 0.10 1")):
        out.append(box(L.SIDE_X, y, z + 0.0005, 0.075, half, 0.0005, rgba(colour)))      # a mat under each group
    out += chips(rng, 2.28, 4.78) + chips(rng, 2.45, 4.82) + chips(rng, 3.72, 4.80)
    out += chair(1.35, 1.10) + chair(4.60, 1.15) + chair(4.95, 2.1)
    for x, y in ((3.0, 4.35), (0.75, 2.4), (4.2, 1.9)):
        out += lamp(x, y)
    return "\n".join(out)

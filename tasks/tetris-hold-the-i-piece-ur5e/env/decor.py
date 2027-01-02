"""What is only drawn: arcade cabinets, neon strips, signs, the grid of the well, a ceiling, stools. No contact, no effect on a trial."""

import math

from env import layout as L
from env.rules import COLS, ROWS
from env.textures import SCREENS

SEEN = 'contype="0" conaffinity="0" group="1"'
NEON = {"pink": "1 0.25 0.6 1", "cyan": "0.2 0.9 1 1", "amber": "1 0.75 0.25 1"}
PAINT = ["0.55 0.08 0.14 1", "0.08 0.22 0.50 1", "0.10 0.38 0.26 1", "0.42 0.16 0.48 1", "0.66 0.38 0.07 1", "0.10 0.34 0.42 1"]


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


def cabinet(k, x, y, yaw):
    """An upright cabinet 0.62 m wide, 0.72 m deep, and 1.80 m high, its front at +y of its own frame."""
    paint, glow = rgba(PAINT[k % len(PAINT)]), list(NEON)[k % 3]
    out = [
        box(0, 0, 0.45, 0.28, 0.34, 0.40, mat("panel")),
        box(0, -0.16, 1.30, 0.28, 0.18, 0.47, mat("panel")),
        box(0, 0, 0.03, 0.27, 0.32, 0.03, rgba("0.03 0.03 0.03 1")),
        box(0, 0.345, 0.45, 0.10, 0.004, 0.13, rgba("0.35 0.36 0.38 1")),           # the coin door
        box(-0.03, 0.350, 0.50, 0.012, 0.002, 0.02, mat(glow)), box(0.03, 0.350, 0.50, 0.012, 0.002, 0.02, mat(glow)),
        box(0, 0.19, 0.90, 0.28, 0.17, 0.035, mat("laminate"), 'euler="-0.12 0 0"'),
        cyl(-0.13, 0.20, 0.97, 0.008, 0.05, rgba("0.6 0.6 0.6 1")),
        f'<geom type="sphere" pos="{_f(-0.13, 0.20, 1.03)}" size="0.022" rgba="0.85 0.1 0.1 1" {SEEN}/>',
        box(0, 0.02, 1.64, 0.28, 0.20, 0.10, mat("panel")),
        box(0, 0.223, 1.64, 0.27, 0.004, 0.085, mat(glow)),                          # the lit marquee
        box(0, 0.229, 1.64, 0.20, 0.003, 0.045, paint),
        sign(f"screen_{k % SCREENS}", 0, 0.075, 1.24, 0.46, 0.40, "-1 0 0 0 -0.28 0.96"),
    ]
    for side in (-1, 1):
        out += [box(side * 0.295, 0, 0.46, 0.015, 0.36, 0.46, paint), box(side * 0.295, -0.10, 1.35, 0.015, 0.26, 0.45, paint),
                box(side * 0.295, 0.364, 0.46, 0.012, 0.003, 0.44, mat(glow))]
    for b in range(4):
        out.append(cyl(0.02 + 0.055 * b, 0.20 + 0.015 * (b % 2), 0.938, 0.014, 0.008, rgba(("0.9 0.8 0.1 1", "0.1 0.5 0.9 1", "0.9 0.2 0.2 1", "0.9 0.9 0.9 1")[b])))
    return f'<body pos="{_f(x, y, 0)}" euler="0 0 {yaw:.4f}">' + "\n".join(out) + "</body>"


def stool(x, y):
    return "\n".join([cyl(x, y, 0.62, 0.17, 0.03, rgba("0.5 0.08 0.12 1")), cyl(x, y, 0.58, 0.175, 0.012, mat("steel")), cyl(x, y, 0.30, 0.025, 0.29, mat("steel")), cyl(x, y, 0.012, 0.19, 0.012, mat("steel"))])


def well_grid():
    """Thin lines between the cells, the lit edge of the well, and the labels on the table."""
    x0, y0, z = L.WELL_X0, L.WELL_Y0, L.WELL_Z
    x1, y1 = x0 + COLS * L.CELL, y0 + ROWS * L.CELL
    line = rgba("0.25 0.27 0.38 1")
    out = [box(x0 + c * L.CELL, (y0 + y1) / 2, z + 0.0004, 0.0006, (y1 - y0) / 2, 0.0004, line) for c in range(1, COLS)]
    out += [box((x0 + x1) / 2, y0 + r * L.CELL, z + 0.0004, (x1 - x0) / 2, 0.0006, 0.0004, line) for r in range(1, ROWS)]
    for x in (x0 - 0.018, x1 + 0.018):
        out.append(box(x, (y0 + y1) / 2, L.COUNTER_Z + 0.002, 0.004, (y1 - y0) / 2 + 0.012, 0.002, mat("cyan")))
    hx, hy, hh = L.HOLD
    for dx, dy, sx, sy in ((0, hh + 0.005, hh + 0.01, 0.004), (0, -hh - 0.005, hh + 0.01, 0.004), (hh + 0.005, 0, 0.004, hh), (-hh - 0.005, 0, 0.004, hh)):
        out.append(box(hx + dx, hy + dy, L.COUNTER_Z + 0.002, sx, sy, 0.002, mat("amber")))
    flat = "1 0 0 0 1 0"
    out.append(sign("sign_hold", hx, hy + hh + 0.05, L.COUNTER_Z + 0.001, 0.15, 0.06, flat))
    out.append(sign("sign_start", L.START_BUTTON[0], L.START_BUTTON[1] + 0.08, L.COUNTER_Z + 0.001, 0.14, 0.05, flat))
    return out


def build(layout):
    x0, x1, y0, y1 = L.ROOM
    h = L.WALL_H
    out = [f'<geom type="box" pos="{_f((x0 + x1) / 2, (y0 + y1) / 2, h + 0.02)}" size="{_f((x1 - x0) / 2, (y1 - y0) / 2, 0.02)}" rgba="0.05 0.05 0.08 1" {SEEN}/>']
    n = 6
    for k in range(n):
        out.append(cabinet(k, L.CABINETS_S[0] + (k + 0.5) * (L.CABINETS_S[1] - L.CABINETS_S[0]) / n, 0.37, 0.0))
    for k in range(4):
        out.append(cabinet(k + 2, x1 - 0.37, L.CABINETS_E[2] + (k + 0.5) * (L.CABINETS_E[3] - L.CABINETS_E[2]) / 4, math.pi / 2))
    # neon strips high on the walls, and along the front of the table and of the rack
    out += [box((x0 + x1) / 2, y1 - 0.03, 2.55, 2.8, 0.012, 0.012, mat("pink")), box(x0 + 0.03, (y0 + y1) / 2, 2.55, 0.012, 2.3, 0.012, mat("cyan")),
            box(x1 - 0.03, (y0 + y1) / 2, 2.55, 0.012, 2.3, 0.012, mat("pink")), box((x0 + x1) / 2, y0 + 0.03, 2.55, 2.8, 0.012, 0.012, mat("cyan"))]
    mx0, mx1, my0, _ = L.MACHINE
    out.append(box((mx0 + mx1) / 2, my0 - 0.004, L.COUNTER_Z - 0.055, (mx1 - mx0) / 2, 0.004, 0.008, mat("cyan")))
    rx1, ry0, ry1 = L.RACK[1:]
    out.append(box(rx1 + 0.004, (ry0 + ry1) / 2, L.COUNTER_Z - 0.055, 0.004, (ry1 - ry0) / 2, 0.008, mat("pink")))
    # the lit back box of the table, with its title, and a sign of the hall
    out += [box(3.0, y1 - 0.06, 1.45, 0.80, 0.055, 0.22, mat("laminate")), sign("sign_title", 3.0, y1 - 0.118, 1.45, 1.45, 0.30, "1 0 0 0 0 1"),
            box(3.0 - 0.6, y1 - 0.06, 1.07, 0.03, 0.03, 0.17, mat("steel")), box(3.0 + 0.6, y1 - 0.06, 1.07, 0.03, 0.03, 0.17, mat("steel"))]
    for side in (-1, 1):
        out.append(box(3.0 + side * 0.80, y1 - 0.118, 1.45, 0.008, 0.004, 0.22, mat("amber")))
    out.append(sign("sign_hall", x0 + 0.006, 2.5, 2.05, 2.0, 0.40, "0 1 0 0 0 1"))
    # the rack: a mat under each piece, its number, and the word NEXT
    for k, y in enumerate(L.RACK_SLOTS):
        out.append(box(L.RACK_X, y, L.COUNTER_Z + 0.0001, 0.10, 0.11, 0.0001, rgba("0.10 0.10 0.14 1")))
        out.append(sign(f"sign_{k + 1}", L.RACK_X - 0.16, y, L.COUNTER_Z + 0.001, 0.05, 0.06, "0 1 0 -1 0 0"))
    out.append(sign("sign_next", L.RACK_X, 1.18, L.COUNTER_Z + 0.001, 0.18, 0.07, "0 1 0 -1 0 0"))
    out += well_grid()
    out += [stool(1.45, 1.05), stool(4.55, 1.10), stool(4.85, 2.3)]
    for x, y in ((3.0, 4.2), (0.9, 2.5), (4.0, 1.8)):          # the shades of the lamps
        out.append(cyl(x, y, h - 0.06, 0.14, 0.05, rgba("0.12 0.12 0.14 1")))
        out.append(cyl(x, y, h - 0.115, 0.12, 0.006, 'material="m_lamp"'))
    return "\n".join(out)


def materials():
    return "\n".join(f'<material name="m_{n}" rgba="{c}" emission="1"/>' for n, c in NEON.items())

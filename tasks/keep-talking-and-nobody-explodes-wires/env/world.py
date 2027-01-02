"""The MuJoCo model of one layout: the workshop, the workbench, the bomb with its modules and leads, and the robot.

Every body that can be touched has a contact shape. What is only drawn has contype 0 and conaffinity 0, so the look
can change without changing a trial: the trials of the table run with plain colours, the videos with textures made
by env/textures.py. The leads touch only the fingers of the robot (conaffinity 2, see env/sim.py), so that they slide
in their sockets without rubbing on the casing. The lights of the modules and the digits of the timer are drawn as
small geoms whose colour tools/render.py sets from the recording. The serial number is drawn as a dot matrix.
"""

import math
from pathlib import Path

from env import layout as L
from env import robot as R

HERE = Path(__file__).resolve().parent
MENAGERIE = HERE.parent / "downloads" / "mujoco_menagerie"
ARM = MENAGERIE / R.ARM_FILE[0] / R.ARM_FILE[1]      # the arm of env/robot.py

BASE = (0.48, 0.395, 0.148)     # half sizes of the Clearpath Ridgeback body, 0.96 x 0.79 x 0.296 m (data sheet)
BASE_Z = 0.15
PEDESTAL = R.COLUMN              # a column on the base carries the arm: how high, env/robot.py says
ARM_MOUNT = (R.MOUNT_X, 0.0, 0.30 + PEDESTAL)   # where the root of the arm sits on the base: how far forward, env/robot.py says

VIS = 'contype="0" conaffinity="0" group="1"'


def _f(v):
    return " ".join(f"{x:.4f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in v)


PLAIN = {
    "concrete": "0.55 0.55 0.53 1", "block": "0.80 0.80 0.76 1", "wood": "0.62 0.48 0.32 1", "steel": "0.62 0.63 0.65 1",
    "casing": "0.20 0.21 0.20 1", "pegboard": "0.70 0.58 0.42 1", "cabinet": "0.62 0.10 0.08 1", "panel": "0.42 0.43 0.44 1",
}
REPEAT = {"concrete": "1 1", "block": "1 1", "wood": "2 2", "steel": "4 4", "casing": "6 6", "pegboard": "2 2", "cabinet": "1 1", "panel": "8 8"}


def materials(look):
    if not look:
        return "\n".join(f'<material name="m_{n}" rgba="{c}" specular="0.2" shininess="0.2"/>' for n, c in PLAIN.items())
    from env.textures import ensure

    out = []
    for name, path in ensure().items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        shiny = "0.5" if name in ("steel", "panel") else "0.15"
        out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="{REPEAT[name]}" texuniform="true" specular="{shiny}" shininess="{shiny}"/>')
    return "\n".join(out)


def box(name, x0, x1, y0, y1, z0, z1, material, touch=True, extra=""):
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    s = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    n = f'name="{name}" ' if name else ""
    contact = 'contype="1" conaffinity="1"' if touch else VIS
    mat = f'material="m_{material}"' if not material.startswith("rgba=") else material
    return f'<geom {n}type="box" pos="{_f(c)}" size="{_f(s)}" {mat} {contact} {extra}/>'


def wall(name, x0, x1, y0, y1, z0, z1, material="block"):
    """A wall box turned so that its own z axis points out of the wall, so that a 2d texture stands upright."""
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    if hx >= hy:
        quat, size = "0.7071068 0.7071068 0 0", (hx, hz, hy)
    else:
        quat, size = "0.5 0.5 0.5 0.5", (hy, hz, hx)
    n = f'name="{name}" ' if name else ""
    return f'<geom {n}type="box" pos="{_f(c)}" quat="{quat}" size="{_f(size)}" material="m_{material}" contype="1" conaffinity="1"/>'


def room():
    x0, x1, y0, y1 = L.ROOM
    t, h = L.WALL_T, L.WALL_H
    out = [
        box("floor", x0 - t, x1 + t, y0 - t, y1 + t, -0.05, 0.0, "concrete"),
        wall("west_wall", x0 - t, x0, y0 - t, y1 + t, 0, h),
        wall("north_wall", x0, x1, y1, y1 + t, 0, h),
        wall("south_wall_w", x0, 2.2, y0 - t, y0, 0, h),
        wall("south_wall_e", 3.8, x1, y0 - t, y0, 0, h),
        wall("south_wall_low", 2.2, 3.8, y0 - t, y0, 0, 1.0),
        wall("south_wall_high", 2.2, 3.8, y0 - t, y0, 2.2, h),
        wall("east_wall", x1, x1 + t, y0 - t, y1 + t, 0, h),
        box(None, x0 - t, x1 + t, y0 - t, y1 + t, h, h + 0.05, "block", touch=False),        # the ceiling
    ]
    # the window in the south wall: frame, a cross bar, and a grey sky behind it
    out.append(box(None, 2.2, 3.8, y0 - t - 0.5, y0 - t - 0.49, 0.5, 2.6, 'rgba="0.72 0.78 0.84 1"', touch=False))
    for a, b, c, d in ((2.2, 3.8, 0.98, 1.04), (2.2, 3.8, 2.16, 2.22), (2.2, 2.26, 1.0, 2.2), (3.74, 3.8, 1.0, 2.2), (2.97, 3.03, 1.0, 2.2)):
        out.append(box(None, a, b, y0 - t, y0 - t + 0.04, c, d, "steel", touch=False))
    # a fluorescent lamp over the bench and one over the cabinet
    out.append('<geom type="box" pos="3.0 2.4 2.70" size="0.65 0.07 0.02" material="m_lamp" contype="0" conaffinity="0" group="1"/>')
    out.append('<geom type="box" pos="1.0 3.8 2.70" size="0.5 0.07 0.02" material="m_lamp" contype="0" conaffinity="0" group="1"/>')
    out.append(dressing())
    return "\n".join(out)


def dressing():
    """What stands around and is never touched by the plans: tool cabinet, pegboard with tools, shelf, desk, a stool."""
    out = []
    cx0, cx1, cy0, cy1 = L.TOOL_CABINET
    out.append(box("tool_cabinet", cx0, cx1, cy0, cy1, 0.0, 1.05, "cabinet"))
    for k in range(6):       # drawers and their handles
        z = 0.12 + 0.15 * k
        out.append(box(None, cx1, cx1 + 0.004, cy0 + 0.04, cy1 - 0.04, z, z + 0.002, 'rgba="0.15 0.03 0.02 1"', touch=False))
        out.append(box(None, cx1, cx1 + 0.02, cy0 + 0.5, cy1 - 0.5, z + 0.05, z + 0.065, "steel", touch=False))
    out.append(box(None, cx0, cx1, cy0, cy1, 1.05, 1.08, "steel", touch=False))
    # pegboard on the north wall with tools
    out.append(box(None, 1.0, 3.6, 4.98, 5.0, 1.1, 2.1, "pegboard", touch=False))
    tools = [((1.3, 1.75), "0.15 0.15 0.15 1", (0.015, 0.12)), ((1.6, 1.7), "0.8 0.1 0.05 1", (0.012, 0.15)),
             ((1.9, 1.78), "0.9 0.75 0.05 1", (0.02, 0.10)), ((2.3, 1.65), "0.2 0.25 0.7 1", (0.012, 0.18)),
             ((2.7, 1.72), "0.15 0.15 0.15 1", (0.01, 0.13)), ((3.1, 1.7), "0.55 0.55 0.58 1", (0.018, 0.16))]
    for (x, z), rgba, (r, hl) in tools:
        out.append(f'<geom type="capsule" fromto="{_f((x, 4.965, z - hl))} {_f((x, 4.965, z + hl))}" size="{r}" rgba="{rgba}" {VIS}/>')
    out.append(f'<geom type="cylinder" pos="3.4 4.95 1.5" quat="0.7071 0.7071 0 0" size="0.09 0.03" rgba="0.9 0.6 0.1 1" {VIS}/>')   # tape reel
    # shelf in the north-east with boxes
    sx0, sx1, sy0, sy1 = L.SHELF
    for z in (0.02, 0.6, 1.2, 1.8):
        out.append(box(None if z > 0.1 else "shelf", sx0, sx1, sy0, sy1, z, z + 0.03, "steel", touch=z < 0.1))
    for x in (sx0, sx1 - 0.04):
        out.append(box(None, x, x + 0.04, sy0, sy1, 0.0, 1.85, "steel", touch=False))
    colors = ["0.55 0.42 0.28 1", "0.2 0.3 0.6 1", "0.6 0.55 0.5 1", "0.3 0.5 0.3 1"]
    for k in range(8):
        x = sx0 + 0.15 + 0.2 * k
        z = (0.63, 1.23)[k % 2]
        out.append(box(None, x, x + 0.16, sy0 + 0.05, sy1 - 0.05, z, z + 0.12 + 0.04 * (k % 3), f'rgba="{colors[k % 4]}"', touch=False))
    # desk in the south-east with a monitor and a lamp
    dx0, dx1, dy0, dy1 = L.DESK
    out.append(box("desk", dx0, dx1, dy0, dy1, 0.72, 0.75, "wood"))
    for x, y in ((dx0 + 0.05, dy0 + 0.05), (dx1 - 0.05, dy0 + 0.05), (dx0 + 0.05, dy1 - 0.05), (dx1 - 0.05, dy1 - 0.05)):
        out.append(box(None, x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.0, 0.72, "steel", touch=False))
    out.append(box(None, 5.1, 5.6, 0.25, 0.28, 0.85, 1.15, 'rgba="0.05 0.05 0.06 1"', touch=False))
    out.append(box(None, 5.33, 5.37, 0.25, 0.3, 0.75, 0.85, "steel", touch=False))
    # a stool by the bench
    out.append(f'<geom type="cylinder" pos="4.3 2.4 0.62" size="0.17 0.02" rgba="0.1 0.1 0.1 1" {VIS}/>')
    out.append(f'<geom type="cylinder" pos="4.3 2.4 0.31" size="0.025 0.31" material="m_steel" {VIS}/>')
    return "\n".join(out)


def bench():
    x0, x1, y0, y1 = L.BENCH
    z = L.BENCH_Z
    out = [box("bench_top", x0, x1, y0, y1, z - 0.05, z, "wood")]
    for x in (x0 + 0.05, x1 - 0.05):
        for y in (y0 + 0.05, y1 - 0.05):
            out.append(box(None, x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0.0, z - 0.05, "steel", touch=False))
    out.append(box(None, x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, 0.15, 0.18, "wood", touch=False))   # lower shelf
    out.append(box("bench_body", x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, 0.0, z - 0.05, 'rgba="0 0 0 0"'))   # for contacts
    # a vice and a small toolbox at the ends of the bench, out of the way of the bomb
    out.append(box(None, x0 + 0.04, x0 + 0.16, y1 - 0.2, y1 - 0.05, z, z + 0.12, 'rgba="0.15 0.3 0.55 1"', touch=False))
    out.append(box(None, x1 - 0.2, x1 - 0.04, y0 + 0.08, y0 + 0.3, z, z + 0.1, 'rgba="0.75 0.12 0.08 1"', touch=False))
    return "\n".join(out)


# 5 x 7 dot matrix glyphs, own drawing, one string of 5 characters per row
GLYPHS = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"], "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"], "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"], "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"], "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"], "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"], "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"], "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"], "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"], "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"], "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"], "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "10001", "11001", "10101", "10011", "10001", "10001"], "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"], "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"], "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"], "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"], "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
}


def serial_plate(serial):
    """A white label on the rear face of the casing with the serial number in black dots, read from the north."""
    x, y, z, hw, hh = L.SERIAL_PLATE
    out = [box("serial_plate", x - hw, x + hw, y, y + 0.002, z - hh, z + hh, 'rgba="0.95 0.95 0.92 1"', touch=False)]
    out.append(box(None, x - hw + 0.004, x + hw - 0.004, y + 0.002, y + 0.0025, z + hh - 0.007, z + hh - 0.005, 'rgba="0.7 0.1 0.1 1"', touch=False))
    dot = 0.0017                       # half size of one dot, 3.4 mm pitch... 5 dots make a glyph 17 mm wide
    pitch = 2 * dot
    width = len(serial) * 6 * pitch
    for i, ch in enumerate(serial):
        for r, row in enumerate(GLYPHS[ch]):
            for c, bit in enumerate(row):
                if bit != "1":
                    continue
                # seen from the north, the reading direction (left to right) is west, that is, towards -x
                gx = x + width / 2 - (i * 6 + c + 0.5) * pitch
                gz = z + 3.5 * pitch - (r + 0.5) * pitch - 0.003
                out.append(f'<geom type="box" pos="{_f((gx, y + 0.0025, gz))}" size="{_f((dot * 0.9, 0.0005, dot * 0.9))}" rgba="0.05 0.05 0.05 1" {VIS}/>')
    return "\n".join(out)


SEGMENTS = {   # seven segments: centre (x, z) in units of the digit width and height, and horizontal or not
    "a": (0.0, 1.0, True), "b": (0.5, 0.5, False), "c": (0.5, -0.5, False), "d": (0.0, -1.0, True),
    "e": (-0.5, -0.5, False), "f": (-0.5, 0.5, False), "g": (0.0, 0.0, True),
}
DIGIT_SEGS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcfgd"}


def timer():
    """The countdown module: a black display with three digits, M:SS, seen from the rear side. Segments are named
    seg<digit><letter>, and the two strike lamps strike1 and strike2, so that tools/render.py can light them."""
    row, col = L.TIMER_SLOT
    cx, cy = L.BOMB[0] + L.COLS[col], L.BOMB[1] + L.ROWS[row]
    z = L.FACE_Z
    out = [box(None, cx - 0.07, cx + 0.07, cy - 0.07, cy + 0.07, z, z + 0.004, "panel", touch=False)]
    out.append(box(None, cx - 0.06, cx + 0.06, cy - 0.01, cy + 0.045, z + 0.004, z + 0.006, 'rgba="0.02 0.02 0.02 1"', touch=False))
    w, h = 0.020, 0.018                 # digit half width and half height on the face
    for d, dx in enumerate((0.035, -0.002, -0.034)):   # seen from the north, the first digit is to the east
        for s, (sx, sz, flat) in SEGMENTS.items():
            px = cx + dx - sx * w           # mirrored: the reader faces south
            py = cy + 0.0175 - sz * h
            size = (w * 0.42, 0.0018) if flat else (0.0018, h * 0.42)
            out.append(f'<geom name="seg{d}{s}" type="box" pos="{_f((px, py, z + 0.0065))}" size="{_f((size[0], size[1], 0.0005))}" rgba="0.25 0.02 0.02 1" {VIS}/>')
    for k, dy in enumerate((-0.004, 0.004)):
        out.append(f'<geom name="colon{k}" type="box" pos="{_f((cx + 0.016, cy + 0.0175 + dy, z + 0.0065))}" size="0.0018 0.0018 0.0005" rgba="0.9 0.08 0.05 1" {VIS}/>')
    for k, dx in enumerate((0.012, -0.012)):
        out.append(f'<geom name="strike{k + 1}" type="cylinder" pos="{_f((cx + dx, cy - 0.04, z + 0.006))}" size="0.007 0.002" rgba="0.2 0.05 0.05 1" {VIS}/>')
    return "\n".join(out)


def bomb(layout):
    bx, by, hx, hy, hz = L.BOMB
    z0 = L.BENCH_Z
    out = [box("casing", bx - hx, bx + hx, by - hy, by + hy, z0, z0 + hz - 0.004, "casing")]
    out.append(box(None, bx - hx - 0.006, bx + hx + 0.006, by - hy - 0.006, by + hy + 0.006, z0 + hz - 0.014, z0 + hz - 0.004, "steel", touch=False))  # rim
    for sx in (-1, 1):                  # carrying handles on the short sides
        out.append(box(None, bx + sx * (hx + 0.006), bx + sx * (hx + 0.02), by - 0.06, by + 0.06, z0 + 0.03, z0 + 0.045, "steel", touch=False))
    for sx in (-1, 1):
        for sy in (-1, 1):              # feet and screws
            out.append(f'<geom type="cylinder" pos="{_f((bx + sx * (hx - 0.02), by + sy * (hy - 0.02), z0 + hz - 0.002))}" size="0.005 0.002" material="m_steel" {VIS}/>')
    out.append(serial_plate(layout["serial"]))
    out.append(timer())
    for k, m in enumerate(layout["modules"]):
        out.append(module(k, m))
    return "\n".join(out)


def module(k, m):
    cx, cy = L.module_centre(k)
    z = L.FACE_Z
    top = 1 if L.side_of(k) == "front" else -1          # +y is the top of a front module
    out = [box(None, cx - 0.075, cx + 0.075, cy - 0.075, cy + 0.075, z - 0.004, z + 0.002, "panel", touch=False)]
    # the status light in the top corner of the module, lit by tools/render.py when the module is disarmed
    out.append(f'<geom name="led{k + 1}" type="cylinder" pos="{_f((cx + 0.06 * top, cy + 0.062 * top, z + 0.004))}" size="0.006 0.003" rgba="0.15 0.15 0.15 1" {VIS}/>')
    # the module number, as small bars next to the light (own marking, so that a reader can name the module)
    for i in range(k + 1):
        out.append(box(None, cx - 0.066 * top + i * 0.006 * top - 0.0015, cx - 0.066 * top + i * 0.006 * top + 0.0015,
                       cy + 0.062 * top - 0.005, cy + 0.062 * top + 0.005, z + 0.002, z + 0.0028, 'rgba="0.9 0.9 0.85 1"', touch=False))
    for p in range(L.POSITIONS):        # two sockets for every position, also the empty ones
        _, y, _ = L.position_xy(k, p)
        for sx in (-1, 1):
            out.append(box(None, cx + sx * L.LEAD_HALF - 0.007, cx + sx * L.LEAD_HALF + 0.007, y - 0.006, y + 0.006, z + 0.002, z + 0.008,
                           'rgba="0.12 0.12 0.12 1"', touch=False))
    for color, p in zip(m["colors"], m["positions"]):
        out.append(lead(k, p, color))
    return "\n".join(out)


def lead(k, p, color):
    """A pull-out lead: a wire between two plugs that sit in their sockets, with a tab that the fingers grip."""
    cx, y, tab_x = L.position_xy(k, p)
    rgba = L.COLOR_RGBA[color]
    tx, ty, tz = L.TAB
    h = L.LEAD_HALF
    return f'''<body name="lead{k + 1}_{p + 1}" pos="{_f((cx, y, L.LEAD_Z))}">
  <joint name="lead{k + 1}_{p + 1}" type="slide" axis="0 0 1" range="0 {L.LEAD_TRAVEL}" frictionloss="1.5" damping="3"/>
  <geom type="capsule" fromto="{_f((-h, 0.0, 0.0))} {_f((h, 0.0, 0.0))}" size="{L.LEAD_R}" rgba="{rgba}" mass="0.01" {VIS}/>
  <geom type="box" pos="{_f((-h, 0.0, 0.002))}" size="0.006 0.005 0.005" rgba="0.75 0.72 0.6 1" mass="0.003" {VIS}/>
  <geom type="box" pos="{_f((h, 0.0, 0.002))}" size="0.006 0.005 0.005" rgba="0.75 0.72 0.6 1" mass="0.003" {VIS}/>
  <geom name="tab{k + 1}_{p + 1}" type="box" pos="{_f((tab_x - cx, 0.0, tz))}" size="{_f((tx, ty, tz))}" rgba="{rgba}" mass="0.01"
        contype="0" conaffinity="2" friction="1.2 0.02 0.001" condim="4" solref="0.004 1"/>
</body>'''


def robot_body():
    bx, by, bz = BASE
    mx, my, mz = ARM_MOUNT
    return f'''<body name="chassis" pos="0 0 0">
  <joint name="base_x" type="slide" axis="1 0 0" damping="10"/>
  <joint name="base_y" type="slide" axis="0 1 0" damping="10"/>
  <joint name="base_yaw" type="hinge" axis="0 0 1" damping="10"/>
  <inertial pos="0 0 {BASE_Z}" mass="135" diaginertia="8 12 15"/>
  <geom name="chassis" type="box" pos="0 0 {BASE_Z}" size="{_f((bx, by, bz))}" rgba="0.95 0.75 0.05 1" contype="1" conaffinity="1"/>
  <geom type="box" pos="0 0 {BASE_Z + bz + 0.005}" size="{_f((bx - 0.03, by - 0.03, 0.005))}" rgba="0.12 0.12 0.12 1" {VIS}/>
  <geom name="pedestal" type="box" pos="{_f((mx, my, 0.30 + PEDESTAL / 2))}" size="0.11 0.11 {PEDESTAL / 2}" rgba="0.2 0.2 0.22 1" contype="1" conaffinity="1"/>
  <geom type="cylinder" pos="{_f((-0.33, 0.28, 1.05))}" size="0.025 0.75" rgba="0.15 0.15 0.15 1" {VIS}/>
  <geom type="box" pos="{_f((-0.31, 0.28, 1.82))}" size="0.03 0.06 0.025" rgba="0.1 0.1 0.1 1" {VIS}/>
  <camera name="robot_head" pos="{_f((-0.28, 0.28, 1.82))}" xyaxes="-0.27 -0.96 0 0.74 -0.21 0.64" fovy="50"/>
  <frame name="arm_mount" pos="{_f((mx, my, mz))}" quat="{R.MOUNT_QUAT}"/>
</body>'''


def build(layout, look=False):
    if not ARM.exists():
        raise FileNotFoundError(f"the model of the {R.SHORT} is missing. Run python env/fetch_assets.py in the task folder first")
    return f'''<mujoco model="keep-talking-and-nobody-explodes-wires">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.28 0.28 0.28" diffuse="0.3 0.3 0.3"/></visual>
<asset>
  {materials(look)}
  <material name="m_lamp" rgba="1 0.97 0.9 1" emission="2"/>
</asset>
<worldbody>
  <light name="over_bench" pos="3.0 2.4 2.65" dir="0 0 -1" diffuse="0.6 0.6 0.57" attenuation="1 0.03 0.02" cutoff="75" castshadow="true"/>
  <light name="over_cabinet" pos="1.0 3.8 2.65" dir="0 0 -1" diffuse="0.35 0.35 0.33" attenuation="1 0.05 0.02" cutoff="80"/>
  <light name="window" pos="3.0 -1.0 2.0" dir="0 1 -0.5" diffuse="0.35 0.37 0.42" cutoff="60"/>
  {room()}
  {bench()}
  {bomb(layout)}
  <camera name="player" pos="3.0 1.55 1.75" xyaxes="1 0 0 0 0.55 0.835" fovy="55"/>
  <camera name="overview" pos="0.6 0.6 2.5" xyaxes="0.62 -0.78 0 0.45 0.36 0.82" fovy="75"/>
  {robot_body()}
</worldbody>
<actuator>
  <velocity name="drive_x" joint="base_x" kv="4000" forcerange="-600 600"/>
  <velocity name="drive_y" joint="base_y" kv="4000" forcerange="-600 600"/>
  <velocity name="drive_yaw" joint="base_yaw" kv="1500" forcerange="-300 300"/>
</actuator>
</mujoco>'''


def model(layout, look=False):
    """The compiled MuJoCo model of one layout: the scene of build(), the arm of env/robot.py on its column, and what env/robot.py adds to it."""
    import mujoco

    spec = mujoco.MjSpec.from_string(build(layout, look=look))
    attach(spec, spec.frame("arm_mount"), ARM, R.ARM_ROOT, "arm/")
    R.attach(spec)
    return spec.compile()


def attach(spec, where, path, root, prefix):
    """Attaches a body of a Menagerie file at a frame or a site. The scene keeps its own options of the simulation."""
    import mujoco

    child = mujoco.MjSpec.from_file(str(path))
    for key in ("timestep", "integrator", "cone", "impratio"):
        setattr(child.option, key, getattr(spec.option, key))
    where.attach_body(child.body(root), prefix, "")

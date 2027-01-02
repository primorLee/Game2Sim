"""The MuJoCo model of one shift: the booth, the robot, six passports, two rubber stamps.

Everything that can be seen has a contact shape: what is drawn without one lies within 1 cm on a shape that has one.
The trials of the table run with plain colours, the videos and the pictures for a model with textures made by code
(env/textures.py), which also print the invented data page of each passport. The shapes are the same in both.
Each passport carries two stamp marks, which env/trial.py shows from the moment in which the stamp was pressed.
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
ARM_MOUNT = (R.MOUNT_X, R.MOUNT_Y, 0.30 + PEDESTAL)   # where the root of the arm sits on the base: how far forward and to the left, env/robot.py says
HEAD = (-0.33, 0.30, 1.60)      # the camera on the mast at the left rear corner of the base, which looks past the arm at what the hand takes
STAMP_RGBA = {"approve": "0.15 0.55 0.2 1", "deny": "0.75 0.12 0.1 1"}


def aim(eye, at):
    """The two axes of a camera at `eye` that looks at `at`, level."""
    f = [b - a for a, b in zip(eye, at)]
    n = math.hypot(f[0], f[1])
    right = (f[1] / n, -f[0] / n, 0.0)
    d = math.sqrt(sum(v * v for v in f))
    f = [v / d for v in f]
    up = (right[1] * f[2] - 0.0, -right[0] * f[2], right[0] * f[1] - right[1] * f[0])
    return right + up


LEAN = math.radians(20)          # how far the calendar leans back
CALENDAR_NORMAL = (-math.cos(LEAN), math.sin(LEAN))       # x and z of the direction in which it faces, towards the robot


def _quat(rows):
    """The quaternion of a rotation whose columns are the axes of the thing in the world."""
    (a, b, c), (d, e, f), (g, h, i) = rows
    w = math.sqrt(max(0.0, 1 + a + e + i)) / 2
    return (w, (h - f) / (4 * w), (c - g) / (4 * w), (d - b) / (4 * w))


# x of the plate to the right as the robot sees it (-y of the booth), y up along the plate, z towards the robot
CALENDAR_QUAT = _quat(((0.0, math.sin(LEAN), -math.cos(LEAN)), (-1.0, 0.0, 0.0), (0.0, math.cos(LEAN), math.sin(LEAN))))


def _f(v):
    return " ".join(f"{x:.4f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in v)


PLAIN = {
    "tile": "0.55 0.55 0.52 1", "wall": "0.62 0.64 0.58 1", "steel": "0.55 0.57 0.58 1",
    "wood": "0.50 0.38 0.26 1", "cabinet": "0.32 0.38 0.33 1", "iron": "0.13 0.13 0.14 1",
    "concrete": "0.60 0.60 0.58 1", "felt": "0.20 0.32 0.24 1", "calendar": "0.92 0.90 0.84 1",
}
REPEAT = {"tile": "0.9 0.9", "wall": "1 1", "steel": "2 2", "wood": "2 2", "cabinet": "1 1", "iron": "2 2",
          "concrete": "1 1", "felt": "4 4"}


def materials(look, lay):
    if not look:
        out = [f'<material name="m_{n}" rgba="{c}" specular="0.2" shininess="0.2"/>' for n, c in PLAIN.items()]
        out += [f'<material name="m_passport{e["n"]}_{k}" rgba="0.90 0.87 0.78 1"/>' for e in lay["entrants"] for k in range(L.PASSPORT_STRIPS)]
        out += [f'<material name="m_mark_{k}" rgba="{c}"/>' for k, c in STAMP_RGBA.items()]
        return "\n".join(out)
    from env.textures import calendar_page, ensure, mark, passport_page

    out = []
    for name, path in ensure().items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        shiny = "0.5" if name in ("steel", "iron") else "0.1"
        out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="{REPEAT[name]}" texuniform="true" specular="{shiny}" shininess="{shiny}"/>')
    for e in lay["entrants"]:
        for k, path in enumerate(passport_page(lay["seed"], e, L.PASSPORT_STRIPS)):
            out.append(f'<texture name="t_passport{e["n"]}_{k}" type="2d" file="{path}"/>')
            out.append(f'<material name="m_passport{e["n"]}_{k}" texture="t_passport{e["n"]}_{k}" specular="0.1"/>')
    for k in STAMP_RGBA:
        out.append(f'<texture name="t_mark_{k}" type="2d" file="{mark(k)}"/>')
        out.append(f'<material name="m_mark_{k}" texture="t_mark_{k}" specular="0.05"/>')
    out.append(f'<texture name="t_calendar" type="2d" file="{calendar_page(lay["date"], lay["banned"])}"/>')
    out.append('<material name="m_calendar" texture="t_calendar" specular="0.05"/>')
    return "\n".join(out)


def box(name, x0, x1, y0, y1, z0, z1, material, touch=True, extra=""):
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    s = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    n = f'name="{name}" ' if name else ""
    contact = 'contype="1" conaffinity="1"' if touch else 'contype="0" conaffinity="0" group="1"'
    return f'<geom {n}type="box" pos="{_f(c)}" size="{_f(s)}" material="m_{material}" {contact} {extra}/>'


def vbox(c, s, rgba=None, material=None, extra=""):
    look = f'material="m_{material}"' if material else f'rgba="{rgba}"'
    return f'<geom type="box" pos="{_f(c)}" size="{_f(s)}" {look} contype="0" conaffinity="0" group="1" {extra}/>'


def room():
    x0, x1, y0, y1 = L.ROOM
    t, h = L.WALL_T, L.WALL_H
    z = L.COUNTER_Z
    wz0, wz1 = 1.05, 2.05           # the window over the desk, from 1.05 m to 2.05 m, from y -0.9 to 0.9
    out = [
        box("floor", x0 - t, x1 + 4, y0 - 4, y1 + 4, -0.05, 0.0, "tile"),
        box("back_wall", x0 - t, x0, y0 - t, y1 + t, 0, h, "wall"),
        box("south_wall", x0 - t, x1 + t, y0 - t, y0, 0, h, "wall"),
        box("north_wall", x0 - t, x1 + t, y1, y1 + t, 0, h, "wall"),
        box("window_low", x1, x1 + t, y0 - t, y1 + t, 0, wz0, "concrete"),
        box("window_high", x1, x1 + t, y0 - t, y1 + t, wz1, h, "concrete"),
        box("window_s", x1, x1 + t, y0 - t, -0.9, wz0, wz1, "concrete"),
        box("window_n", x1, x1 + t, 0.9, y1 + t, wz0, wz1, "concrete"),
        box("roof", x0 - t, x1 + t, y0 - t, y1 + t, h, h + 0.08, "concrete"),
        f'<geom name="glass" type="box" pos="{_f((x1 + t / 2, 0.0, (wz0 + wz1) / 2))}" size="{_f((0.004, 0.9, (wz1 - wz0) / 2))}" rgba="0.7 0.8 0.85 0.12" contype="1" conaffinity="1"/>',
    ]
    for yb in (-0.45, 0.0, 0.45):
        out.append(box(None, x1 + t / 2 - 0.01, x1 + t / 2 + 0.01, yb - 0.012, yb + 0.012, wz0, wz1, "iron"))
    # the slot of the counter tray through the window wall, and the entrant's ledge outside
    out.append(vbox((x1 + t / 2, L.IN_TRAY[1], z + 0.01), (t / 2 + 0.001, 0.09, 0.012), rgba="0.05 0.05 0.05 1"))
    out.append(box("ledge", x1 + t, x1 + t + 0.3, -1.0, 1.0, wz0 - 0.05, wz0, "steel"))
    for yb in (-0.8, 0.8):          # the two brackets that carry it
        out.append(box(None, x1 + t, x1 + t + 0.24, yb - 0.02, yb + 0.02, wz0 - 0.2, wz0 - 0.05, "iron"))
    # outside: the road, a fence on posts, a barrier on two posts, and the wall of the yard behind it
    out.append(box("road", x1 + t, x1 + 12, -8, 8, -0.049, 0.001, "concrete"))
    for k in range(-8, 9):
        out.append(f'<geom type="cylinder" pos="{_f((x1 + 6.0, 0.9 * k, 1.0))}" size="0.03 1.0" material="m_iron" contype="1" conaffinity="1"/>')
    for zb in (1.9, 1.25, 0.6):
        out.append(box(None, x1 + 5.99, x1 + 6.01, -7.2, 7.2, zb - 0.015, zb + 0.015, "iron"))
    out.append(box("yard_wall", x1 + 9.0, x1 + 9.2, -8, 8, 0.0, 3.2, "wall"))
    for yb in (1.2, 4.4):
        out.append(box(None, x1 + 4.94, x1 + 5.06, yb - 0.06, yb + 0.06, 0.0, 1.0, "iron"))
    for k in range(8):              # the bar of the barrier, yellow and black
        out.append(f'<geom type="box" pos="{_f((x1 + 5.0, 1.4 + 0.4 * k, 0.9))}" size="0.03 0.2 0.05" rgba="{("0.85 0.68 0.08 1", "0.08 0.08 0.08 1")[k % 2]}" contype="1" conaffinity="1"/>')
    # inside: a filing cabinet with handles, a shelf with binders on two brackets
    cx0, cx1, cy0, cy1 = L.CABINET
    out.append(box("cabinet", cx0, cx1, cy0, cy1, 0, 1.3, "cabinet"))
    for k in range(4):
        out.append(vbox((cx1 + 0.003, (cy0 + cy1) / 2, 0.2 + 0.3 * k), (0.004, 0.06, 0.012), material="steel"))
        out.append(vbox((cx1 + 0.001, (cy0 + cy1) / 2, 0.325 + 0.3 * k), (0.0015, 0.17, 0.003), material="iron"))
    out.append(box("shelf", x0, x0 + 0.3, -1.2, -0.3, 1.7, 1.73, "wood"))
    for yb in (-1.0, -0.5):
        out.append(box(None, x0, x0 + 0.24, yb - 0.01, yb + 0.01, 1.58, 1.7, "iron"))
    binders = ["0.45 0.10 0.10 1", "0.12 0.20 0.38 1", "0.16 0.30 0.17 1", "0.42 0.38 0.16 1"]
    for k in range(10):
        out.append(f'<geom name="binder{k}" type="box" pos="{_f((x0 + 0.14, -1.13 + 0.072 * k, 1.875))}" size="0.12 0.033 0.145" rgba="{binders[k % 4]}" contype="1" conaffinity="1"/>')
        out.append(vbox((x0 + 0.2605, -1.13 + 0.072 * k, 1.90), (0.0008, 0.022, 0.05), material="calendar_back"))
    return "\n".join(out)


def desk():
    x0, x1, y0, y1 = L.DESK
    z = L.COUNTER_Z
    out = [
        box("desk", x0, x1, y0, y1, 0.0, z - 0.04, "cabinet"),
        box("desk_top", x0, x1, y0, y1, z - 0.04, z, "wood"),
        vbox(((x0 + x1) / 2, (y0 + y1) / 2, 0.05), ((x1 - x0) / 2 - 0.02, (y1 - y0) / 2 - 0.02, 0.05), material="iron"),
    ]
    px, py, hx, hy = L.PAD
    out.append(vbox((px, py, z + 0.0005), (hx, hy, 0.0005), material="felt"))
    rw, rh = L.TRAY_RIM
    for name, (tx, ty, hx, hy) in (("in_tray", L.IN_TRAY), ("out_tray", L.OUT_TRAY)):
        out.append(box(name, tx - hx, tx + hx, ty - hy, ty + hy, z, z + L.TRAY_T, "steel"))
        top = z + L.TRAY_T + rh
        for x0_, x1_, y0_, y1_ in ((tx - hx, tx + hx, ty - hy, ty - hy + 2 * rw), (tx - hx, tx + hx, ty + hy - 2 * rw, ty + hy),
                                   (tx - hx, tx - hx + 2 * rw, ty - hy, ty + hy), (tx + hx - 2 * rw, tx + hx, ty - hy, ty + hy)):
            out.append(box(None, x0_, x1_, y0_, y1_, z + L.TRAY_T, top, "steel"))
    # the hood over the closed stamp bar: two sides, a back, and a top of sheet steel. It is open towards the robot
    hx0, hx1, hy0, hy1, hz1 = L.HOOD
    out += [
        box("hood_top", hx0, hx1, hy0, hy1, hz1 - 0.006, hz1, "steel"),
        box("hood_back", hx1 - 0.006, hx1, hy0, hy1, z, hz1 - 0.006, "steel"),
        box("hood_south", hx0, hx1, hy0, hy0 + 0.006, z, hz1 - 0.006, "steel"),
        box("hood_north", hx0, hx1, hy1 - 0.006, hy1, z, hz1 - 0.006, "steel"),
    ]
    # the calendar: a printed metal plate on a steel stand that is screwed to the desk, behind the pad
    kx, ky = 0.47, 0.20
    out.append(f'<geom name="calendar" type="box" pos="{_f((kx, ky, z + 0.135))}" size="0.15 0.117 0.002" material="m_calendar_back" quat="{_f(CALENDAR_QUAT)}" contype="1" conaffinity="1"/>')
    nx, nz = CALENDAR_NORMAL
    out.append(f'<geom type="box" pos="{_f((kx + 0.0025 * nx, ky, z + 0.135 + 0.0025 * nz))}" size="0.145 0.112 0.0006" material="m_calendar" quat="{_f(CALENDAR_QUAT)}" contype="0" conaffinity="0" group="1"/>')
    out.append(box(None, kx - 0.05, kx + 0.07, ky - 0.08, ky + 0.08, z, z + 0.006, "iron"))
    out.append(box(None, kx + 0.03, kx + 0.042, ky - 0.03, ky + 0.03, z + 0.006, z + 0.15, "iron"))
    # a desk lamp, screwed to the desk: foot, arm, shade, and bulb
    lx, ly = x1 - 0.08, y1 - 0.08
    out.append(f'<geom type="cylinder" pos="{_f((lx, ly, z + 0.01))}" size="0.06 0.01" material="m_iron" contype="1" conaffinity="1"/>')
    out.append(f'<geom type="capsule" fromto="{_f((lx, ly, z + 0.01))} {_f((lx - 0.02, ly - 0.02, z + 0.38))}" size="0.008" material="m_iron" contype="1" conaffinity="1"/>')
    out.append(f'<geom type="capsule" fromto="{_f((lx - 0.02, ly - 0.02, z + 0.38))} {_f((lx - 0.10, ly - 0.14, z + 0.40))}" size="0.008" material="m_iron" contype="1" conaffinity="1"/>')
    out.append(f'<geom type="cylinder" pos="{_f((lx - 0.10, ly - 0.14, z + 0.375))}" size="0.075 0.022" rgba="0.13 0.27 0.16 1" contype="1" conaffinity="1"/>')
    out.append(f'<geom type="cylinder" pos="{_f((lx - 0.10, ly - 0.14, z + 0.352))}" size="0.055 0.002" material="m_lamp" contype="0" conaffinity="0" group="1"/>')
    # the stamp bar on its rail, closed at the start, and its tab
    bx, by = L.TARGET_X + L.BAR_TRAVEL, L.BAR_Y
    bz = L.COUNTER_Z + L.BAR_GAP + L.BAR_T / 2
    tx, ty, tz = L.BAR_TAB
    spots = "".join(f'<geom type="cylinder" pos="{_f((0.0, sy - by, L.BAR_T / 2 + 0.0002))}" size="0.036 0.0004" rgba="{STAMP_RGBA[k]}" contype="0" conaffinity="0" group="1"/>'
                    for k, (_, sy) in L.STAMP_SPOT.items())
    out.append(f'''<body name="stamp_bar" pos="{_f((bx, by, bz))}">
  <joint name="stamp_bar" type="slide" axis="-1 0 0" range="0 {L.BAR_TRAVEL}" frictionloss="2.5" damping="6" solreflimit="0.01 1"/>
  <geom name="stamp_bar" type="box" size="{_f((L.BAR_HALF[0], L.BAR_HALF[1], L.BAR_T / 2))}" material="m_steel" mass="0.95" friction="1.0 0.02 0.001" condim="4"/>
  <geom name="stamp_bar_neck" type="box" pos="{_f((-L.BAR_HALF[0] + (L.BAR_HALF[0] + L.BAR_TAB_DX) / 2, 0.0, 0.0))}" size="{_f(((-L.BAR_TAB_DX - L.BAR_HALF[0]) / 2 + 0.01, 0.03, L.BAR_T / 2))}" material="m_steel" mass="0.15"/>
  <geom name="stamp_bar_tab" type="box" pos="{_f((L.BAR_TAB_DX, 0.0, L.BAR_T / 2 + tz))}" size="{_f((tx, ty, tz))}" rgba="0.12 0.12 0.12 1" mass="0.08" friction="1.0 0.02 0.001" condim="4"/>
  {spots}
</body>''')
    # a hardcover rulebook, which lies loose on the desk
    out.append(f'''<body name="rulebook" pos="{_f((0.46, -0.80, z + 0.0205))}" quat="0.995 0 0 0.0998">
  <freejoint name="rulebook"/>
  <geom name="rulebook" type="box" size="0.085 0.115 0.020" rgba="0.90 0.87 0.78 1" mass="0.9" friction="0.6 0.01 0.001"/>
  <geom type="box" pos="0 0 0.0185" size="0.088 0.118 0.002" rgba="0.33 0.10 0.10 1" contype="0" conaffinity="0" group="1" mass="0"/>
  <geom type="box" pos="0 0 -0.0182" size="0.088 0.118 0.002" rgba="0.33 0.10 0.10 1" contype="0" conaffinity="0" group="1" mass="0"/>
  <geom type="box" pos="0 0.1165 0" size="0.088 0.002 0.020" rgba="0.28 0.08 0.08 1" contype="0" conaffinity="0" group="1" mass="0"/>
  <geom type="box" pos="0 0 0.0207" size="0.05 0.06 0.0004" rgba="0.75 0.62 0.25 1" contype="0" conaffinity="0" group="1" mass="0"/>
</body>''')
    return "\n".join(out)


def passports(lay):
    """One booklet for each entrant, parked far away until the entrant slides it in: five strips with hinges that bend."""
    hx, hy, hz = L.PASSPORT
    strips = L.PASSPORT_STRIPS
    half, m = hx / strips, L.PASSPORT_MASS / strips
    middle = strips // 2

    def strip(n, k):
        name = f"passport{n}" if k == middle else f"passport{n}_strip{k}"
        return (f'<geom name="{name}" type="box" size="{_f((half, hy, hz))}" mass="{m:.5f}" material="m_paper" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>'
                f'<geom type="box" pos="{_f((0.0, 0.0, hz - 0.0003))}" size="{half:.5f} {hy - 0.0008:.5f} 0.0005" material="m_passport{n}_{k}" contype="0" conaffinity="0" group="1" mass="0"/>'
                f'<geom type="box" pos="{_f((0.0, 0.0, -hz + 0.0009))}" size="{half:.5f} {hy + 0.0005:.5f} 0.0008" rgba="0.33 0.09 0.12 1" contype="0" conaffinity="0" group="1" mass="0"/>')

    def side(n, k, step):
        """The strips from k outwards, each hinged to the one before it."""
        if not 0 <= k < strips:
            return ""
        return (f'<body name="passport{n}_strip{k}" pos="{_f((2 * half * step, 0.0, 0.0))}">'
                f'<joint name="passport{n}_bend{k}" type="hinge" axis="0 1 0" pos="{_f((-half * step, 0.0, 0.0))}" stiffness="{L.PASSPORT_BEND}" damping="0.0006" armature="0.000002" range="-1.2 1.2"/>'
                f'{strip(n, k)}{side(n, k + step, step)}</body>')

    out = []
    for e in lay["entrants"]:
        n = e["n"]
        x, y, _ = L.park_pose(n)
        marks = "".join(f'<geom name="mark{n}_{k}" type="box" pos="{_f((dx, dy, hz + 0.0006))}" size="0.019 0.0115 0.0004" {look} contype="0" conaffinity="0" group="2" mass="0"/>'
                        for k, dx, dy, look in (("approve", 0.004, 0.006, 'material="m_mark_approve" rgba="1 1 1 0"'), ("deny", -0.004, -0.006, 'material="m_mark_deny" rgba="1 1 1 0"')))
        out.append(f'''<body name="passport{n}" pos="{_f((x, y, hz + 0.001))}">
  <freejoint name="passport{n}"/>
  {strip(n, middle)}{marks}
  {side(n, middle + 1, 1)}
  {side(n, middle - 1, -1)}
</body>''')
    return "\n".join(out)


COATS = ["0.23 0.20 0.17 1", "0.33 0.28 0.20 1", "0.18 0.22 0.27 1", "0.34 0.17 0.15 1", "0.24 0.27 0.21 1", "0.27 0.24 0.30 1"]
TROUSERS = ["0.12 0.12 0.14 1", "0.20 0.17 0.14 1", "0.15 0.16 0.20 1"]
SKIN = ["0.80 0.62 0.50 1", "0.72 0.53 0.41 1", "0.84 0.68 0.57 1", "0.55 0.39 0.29 1"]
HAIR = ["0.16 0.11 0.08 1", "0.35 0.24 0.13 1", "0.45 0.43 0.41 1", "0.08 0.07 0.07 1"]


def people(lay):
    """The six entrants: bodies of 75 kg on two slides, which motors of limited force walk along the queue (env/sim.py).
    They can be blocked and pushed. They face the window. Their clothes are stiff."""
    out = []
    for e in lay["entrants"]:
        n = e["n"]
        x, y = L.person_goal(n, 0, {})
        coat, legs, skin, hair = COATS[n % 6], TROUSERS[n % 3], SKIN[(n * 3 + lay["seed"]) % 4], HAIR[(n + lay["seed"]) % 4]
        g = lambda kind, pos, size, rgba, more="": f'<geom type="{kind}" pos="{_f(pos)}" size="{_f(size)}" rgba="{rgba}" contype="1" conaffinity="1" mass="0" {more}/>'
        c = lambda a, b, r, rgba: f'<geom type="capsule" fromto="{_f(a)} {_f(b)}" size="{r}" rgba="{rgba}" contype="1" conaffinity="1" mass="0"/>'
        parts = []
        for s in (-1, 1):
            parts += [g("box", (-0.03, 0.09 * s, 0.045), (0.13, 0.045, 0.035), "0.06 0.05 0.05 1"),
                      c((0.0, 0.09 * s, 0.14), (0.0, 0.10 * s, 0.80), 0.065, legs),
                      c((0.0, 0.235 * s, 1.38), (-0.03, 0.275 * s, 1.10), 0.052, coat),
                      c((-0.03, 0.275 * s, 1.10), (-0.16, 0.20 * s, 0.99), 0.045, coat),
                      g("sphere", (-0.20, 0.175 * s, 0.98), (0.042,), skin),
                      g("sphere", (-0.098, 0.034 * s, 1.655), (0.011,), "0.08 0.06 0.05 1")]
        parts += [g("ellipsoid", (0.0, 0.0, 1.20), (0.135, 0.215, 0.30), coat), g("ellipsoid", (0.0, 0.0, 0.88), (0.15, 0.205, 0.24), coat),
                  c((0.0, -0.15, 1.40), (0.0, 0.15, 1.40), 0.075, coat), c((0.0, 0.0, 1.42), (0.0, 0.0, 1.54), 0.05, skin),
                  g("ellipsoid", (-0.01, 0.0, 1.64), (0.098, 0.078, 0.118), skin), g("ellipsoid", (-0.108, 0.0, 1.63), (0.016, 0.013, 0.022), skin),
                  c((-0.095, -0.02, 1.583), (-0.095, 0.02, 1.583), 0.007, "0.55 0.28 0.25 1"),
                  g("ellipsoid", (0.014, 0.0, 1.675), (0.096, 0.084, 0.105), hair)]
        if n % 2 == 0:              # a flat cap, or a scarf
            parts += [g("cylinder", (-0.005, 0.0, 1.745), (0.108, 0.022), COATS[(n + 3) % 6]), g("box", (-0.11, 0.0, 1.732), (0.04, 0.06, 0.006), COATS[(n + 3) % 6])]
        else:
            parts += [c((-0.045, -0.055, 1.47), (-0.045, 0.055, 1.47), 0.04, ("0.50 0.16 0.13 1", "0.20 0.32 0.42 1", "0.55 0.47 0.25 1")[n // 2])]
        out.append(f'''<body name="person{n}" pos="{_f((x, y, 0.0))}">
  <joint name="person{n}_x" type="slide" axis="1 0 0" damping="5"/>
  <joint name="person{n}_y" type="slide" axis="0 1 0" damping="5"/>
  <inertial pos="0 0 1.0" mass="{L.PERSON_MASS}" diaginertia="12 12 2"/>
  {"".join(parts)}
</body>''')
    return "\n".join(out)


def stamps(lay):
    r, h = L.STAMP_BLOCK
    rh, hh = L.STAMP_HANDLE
    z = L.BAR_TOP
    out = []
    for k, s in lay["stamps"].items():
        out.append(f'''<body name="stamp_{k}" pos="{_f((s["x"] + L.BAR_TRAVEL, s["y"], z + 0.0005))}">
  <freejoint name="stamp_{k}"/>
  <geom name="stamp_{k}_face" type="cylinder" pos="0 0 {_f((h,))}" size="{_f((r, h))}" mass="{L.STAMP_MASS * 0.5}" rgba="{STAMP_RGBA[k]}" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  <geom name="stamp_{k}_handle" type="cylinder" pos="0 0 {_f((2 * h + hh,))}" size="{_f((rh, hh))}" mass="{L.STAMP_MASS * 0.5}" material="m_wood" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  <geom type="cylinder" pos="0 0 {_f((2 * h + 2 * hh + 0.002,))}" size="{_f((rh + 0.002, 0.002))}" rgba="{STAMP_RGBA[k]}" contype="0" conaffinity="0" group="1"/>
</body>''')
    return "\n".join(out)


def walkers(lay):
    return "\n  ".join(f'<velocity name="person{e["n"]}_{a}" joint="person{e["n"]}_{a}" kv="300" forcerange="-250 250"/>' for e in lay["entrants"] for a in "xy")


def robot_body():
    bx, by, bz = BASE
    mx, my, mz = ARM_MOUNT
    return f'''<body name="chassis" pos="0 0 0">
  <joint name="base_x" type="slide" axis="1 0 0" damping="10"/>
  <joint name="base_y" type="slide" axis="0 1 0" damping="10"/>
  <joint name="base_yaw" type="hinge" axis="0 0 1" damping="10"/>
  <inertial pos="0 0 {BASE_Z}" mass="135" diaginertia="8 12 15"/>
  <geom name="chassis" type="box" pos="0 0 {BASE_Z}" size="{_f((bx, by, bz))}" rgba="0.95 0.75 0.05 1" contype="1" conaffinity="1"/>
  <geom type="box" pos="0 0 {BASE_Z + bz + 0.005}" size="{_f((bx - 0.03, by - 0.03, 0.005))}" rgba="0.12 0.12 0.12 1" contype="0" conaffinity="0" group="1"/>
  <geom name="pedestal" type="box" pos="{_f((mx, my, 0.30 + PEDESTAL / 2))}" size="0.11 0.11 {PEDESTAL / 2}" rgba="0.2 0.2 0.22 1" contype="1" conaffinity="1"/>
  <geom name="mast" type="cylinder" pos="{_f((-0.40, 0.30, 0.94))}" size="0.025 0.64" rgba="0.15 0.15 0.15 1" contype="1" conaffinity="1"/>
  <geom name="head" type="box" pos="{_f((-0.385, 0.315, 1.605))}" size="0.035 0.05 0.03" rgba="0.1 0.1 0.1 1" contype="1" conaffinity="1"/>
  <camera name="robot_head" pos="{_f(HEAD)}" xyaxes="{_f(aim(HEAD, (L.REACH, 0.0, 0.93)))}" fovy="56"/>
  <frame name="arm_mount" pos="{_f((mx, my, mz))}" quat="{R.MOUNT_QUAT}"/>
</body>'''


PLAYER = aim((-1.28, 0.62, 2.15), (0.45, -0.10, 1.05))
OVERVIEW = aim((-1.02, -1.2, 2.35), (0.35, 0.15, 0.95))


def build(layout, look=False):
    if not ARM.exists():
        raise FileNotFoundError(f"the model of the {R.SHORT} is missing. Run python env/fetch_assets.py in the task folder first")
    return f'''<mujoco model="papers-please-checkpoint">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"><flag sleep="enable"/></option>
<size memory="64M"/>
<statistic extent="6" center="0 0 1"/>
<visual><map znear="0.003" zfar="20"/><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.34 0.34 0.34" diffuse="0.34 0.34 0.33"/></visual>
<asset>
  {materials(look, layout)}
  <material name="m_paper" rgba="0.90 0.87 0.78 1" specular="0.1"/>
  <material name="m_calendar_back" rgba="0.80 0.78 0.72 1" specular="0.1"/>
  <material name="m_lamp" rgba="1 0.95 0.8 1" emission="2"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.62 0.66 0.7" rgb2="0.4 0.42 0.45" width="256" height="256"/>
</asset>
<worldbody>
  <light name="ceiling" pos="-0.4 0 2.4" dir="0 0 -1" diffuse="0.55 0.53 0.45" attenuation="1 0.05 0.02" cutoff="80" castshadow="true"/>
  <light name="desk_lamp" pos="0.4 0.7 1.3" dir="0 -0.3 -1" diffuse="0.35 0.32 0.22" attenuation="1 0.2 0.1" cutoff="60"/>
  <light name="sun" pos="6 -3 6" dir="-0.6 0.3 -0.7" diffuse="0.5 0.5 0.5" directional="true" castshadow="false"/>
  <geom type="box" pos="-0.4 0 2.475" size="0.5 0.08 0.025" material="m_lamp" contype="1" conaffinity="1"/>
  {room()}
  {desk()}
  <geom name="park" type="box" pos="-19 0 -0.05" size="3 2 0.05" rgba="0 0 0 0" contype="1" conaffinity="1"/>
  <camera name="player" pos="-1.28 0.62 2.15" xyaxes="{_f(PLAYER)}" fovy="62"/>
  <camera name="overview" pos="-1.02 -1.2 2.35" xyaxes="{_f(OVERVIEW)}" fovy="72"/>
  <camera name="desk_top" pos="0.15 0.0 1.9" xyaxes="0 1 0 -1 0 0" fovy="60"/>
  {robot_body()}
  {passports(layout)}
  {stamps(layout)}
  {people(layout)}
</worldbody>
<actuator>
  <velocity name="drive_x" joint="base_x" kv="4000" forcerange="-600 600"/>
  <velocity name="drive_y" joint="base_y" kv="4000" forcerange="-600 600"/>
  <velocity name="drive_yaw" joint="base_yaw" kv="1500" forcerange="-300 300"/>
  {walkers(layout)}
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

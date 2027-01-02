"""The MuJoCo model of one shift: the booth, the robot, six passports, two rubber stamps.

Every body that can be touched has a contact shape. What is only drawn has contype 0 and conaffinity 0, so the
look can change without changing a trial: the trials of the table run with plain colours, the videos with
textures made by code (env/textures.py), which also print the invented data page of each passport.
Each passport carries two stamp marks that are drawn only, invisible until a video shows them from the recording.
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
STAMP_RGBA = {"approve": "0.15 0.55 0.2 1", "deny": "0.75 0.12 0.1 1"}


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
        out += [f'<material name="m_passport{e["n"]}" rgba="0.35 0.12 0.15 1"/>' for e in lay["entrants"]]
        return "\n".join(out)
    from env.textures import ensure, passport_page, calendar_page

    out = []
    for name, path in ensure().items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        shiny = "0.5" if name in ("steel", "iron") else "0.1"
        out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="{REPEAT[name]}" texuniform="true" specular="{shiny}" shininess="{shiny}"/>')
    for e in lay["entrants"]:
        out.append(f'<texture name="t_passport{e["n"]}" type="2d" file="{passport_page(lay["seed"], e)}"/>')
        out.append(f'<material name="m_passport{e["n"]}" texture="t_passport{e["n"]}" specular="0.1"/>')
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
        box(None, x0 - t, x1 + t, y0 - t, y1 + t, h, h + 0.08, "concrete", touch=False),     # the roof
        # the glass and its bars, drawn only
        vbox((x1 + t / 2, 0, (wz0 + wz1) / 2), (0.004, 0.9, (wz1 - wz0) / 2), rgba="0.7 0.8 0.85 0.12"),
    ]
    for yb in (-0.45, 0.0, 0.45):
        out.append(vbox((x1 + t / 2, yb, (wz0 + wz1) / 2), (0.01, 0.012, (wz1 - wz0) / 2), material="iron"))
    # the slot of the counter tray through the window wall, and the entrant's ledge outside
    out.append(vbox((x1 + t / 2, L.IN_TRAY[1], z + 0.01), (t / 2 + 0.001, 0.09, 0.012), rgba="0.05 0.05 0.05 1"))
    out.append(box(None, x1 + t, x1 + t + 0.35, -1.0, 1.0, wz0 - 0.05, wz0, "steel", touch=False))
    # outside: the checkpoint road, a fence, a barrier and the queue of waiting people, all drawn only
    out.append(box(None, x1 + 0.5, x1 + 12, -8, 8, -0.049, 0.001, "concrete", touch=False))
    for k in range(-8, 9):
        out.append(f'<geom type="cylinder" pos="{_f((x1 + 6.0, 0.8 * k, 1.0))}" size="0.03 1.0" material="m_iron" contype="0" conaffinity="0" group="1"/>')
    out.append(vbox((x1 + 6.0, 0, 1.9), (0.01, 6.4, 0.015), material="iron"))
    out.append(vbox((x1 + 6.0, 0, 0.6), (0.01, 6.4, 0.015), material="iron"))
    out.append(vbox((x1 + 2.2, 2.2, 0.9), (0.03, 1.6, 0.04), rgba="0.85 0.75 0.1 1"))
    coats = ["0.25 0.22 0.2 1", "0.35 0.3 0.22 1", "0.2 0.25 0.3 1", "0.4 0.2 0.18 1", "0.28 0.3 0.25 1", "0.3 0.28 0.35 1"]
    for k in range(6):
        px, py = x1 + 1.0 + 0.9 * k, -0.2 - 0.25 * (k % 2)
        out.append(f'<geom type="capsule" fromto="{_f((px, py, 0.25))} {_f((px, py, 1.35))}" size="0.2" rgba="{coats[k]}" contype="0" conaffinity="0" group="1"/>')
        out.append(f'<geom type="sphere" pos="{_f((px, py, 1.68))}" size="0.12" rgba="0.78 0.62 0.5 1" contype="0" conaffinity="0" group="1"/>')
        out.append(f'<geom type="cylinder" pos="{_f((px, py, 1.79))}" size="0.13 0.025" rgba="0.2 0.2 0.22 1" contype="0" conaffinity="0" group="1"/>')
    # inside: a filing cabinet, a shelf with binders, a lamp, a heater, the calendar with the date and bulletin
    cx0, cx1, cy0, cy1 = L.CABINET
    out.append(box("cabinet", cx0, cx1, cy0, cy1, 0, 1.3, "cabinet"))
    for k in range(4):
        out.append(vbox((cx1 + 0.003, (cy0 + cy1) / 2, 0.2 + 0.3 * k), (0.004, 0.06, 0.012), material="steel"))
    out.append(box(None, x0, x0 + 0.3, -1.2, -0.3, 1.7, 1.73, "wood", touch=False))
    binders = ["0.6 0.1 0.1 1", "0.1 0.2 0.5 1", "0.15 0.35 0.15 1", "0.5 0.45 0.1 1"]
    for k in range(10):
        out.append(vbox((x0 + 0.14, -1.15 + 0.08 * k, 1.87), (0.12, 0.03, 0.14), rgba=binders[k % 4]))
    out.append(vbox((x1 - 0.05, -0.92 + 0.0, 1.5), (0.03, 0.18, 0.02), material="iron"))
    # the calendar with the date and the bulletin on the north wall, facing south, beside the window
    out.append(vbox((0.15, y1 - 0.006, 1.55), (0.26, 0.005, 0.2), material="calendar",
                    extra='quat="0.7071068 0.7071068 0 0"'))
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
    for name, (tx, ty, hx, hy) in (("in_tray", L.IN_TRAY), ("out_tray", L.OUT_TRAY)):
        out.append(box(name, tx - hx, tx + hx, ty - hy, ty + hy, z, z + L.TRAY_T, "steel"))
        for sx, sy, cx, cy in ((hx, 0.004, tx, ty - hy), (hx, 0.004, tx, ty + hy), (0.004, hy, tx - hx, ty), (0.004, hy, tx + hx, ty)):
            out.append(vbox((cx, cy, z + L.TRAY_T + 0.004), (sx, sy, 0.004), material="steel"))
    for k, s in L.STAMP_SPOT.items():
        out.append(f'<geom type="cylinder" pos="{_f((s[0], s[1], z + 0.0008))}" size="0.036 0.0008" rgba="{STAMP_RGBA[k][:-2]} 0.6" contype="0" conaffinity="0" group="1"/>')
    # a lamp and papers on the desk, out of the way
    out.append(f'<geom type="cylinder" pos="{_f((x1 - 0.08, y1 - 0.08, z + 0.01))}" size="0.06 0.01" material="m_iron" contype="0" conaffinity="0" group="1"/>')
    out.append(f'<geom type="capsule" fromto="{_f((x1 - 0.08, y1 - 0.08, z))} {_f((x1 - 0.12, y1 - 0.2, z + 0.4))}" size="0.008" material="m_iron" contype="0" conaffinity="0" group="1"/>')
    out.append(vbox((x1 - 0.18, y1 - 0.08, z + 0.35), (0.07, 0.07, 0.04), rgba="0.2 0.3 0.2 1"))
    out.append(vbox((x1 - 0.15, y0 + 0.15, z + 0.004), (0.1, 0.14, 0.004), rgba="0.9 0.88 0.8 1", extra='euler="0 0 0.2"'))
    return "\n".join(out)


def passports(lay):
    """One body for each entrant's passport, parked far away until the entrant slides it in."""
    hx, hy, hz = L.PASSPORT
    out = []
    for e in lay["entrants"]:
        x, y, _ = L.park_pose(e["n"])
        n = e["n"]
        out.append(f'''<body name="passport{n}" pos="{_f((x, y, hz + 0.001))}">
  <freejoint name="passport{n}"/>
  <geom name="passport{n}" type="box" size="{_f((hx, hy, hz))}" mass="{L.PASSPORT_MASS}" material="m_passport{n}" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  <geom name="mark{n}_approve" type="box" pos="{_f((0.025, 0, hz + 0.0006))}" size="0.02 0.014 0.0005" rgba="0.1 0.6 0.15 0" contype="0" conaffinity="0" group="2"/>
  <geom name="mark{n}_deny" type="box" pos="{_f((-0.025, 0, hz + 0.0006))}" size="0.02 0.014 0.0005" rgba="0.8 0.1 0.1 0" contype="0" conaffinity="0" group="2"/>
</body>''')
    return "\n".join(out)


def stamps(lay):
    r, h = L.STAMP_BLOCK
    rh, hh = L.STAMP_HANDLE
    z = L.COUNTER_Z
    out = []
    for k, s in lay["stamps"].items():
        out.append(f'''<body name="stamp_{k}" pos="{_f((s["x"], s["y"], z + 0.0005))}">
  <freejoint name="stamp_{k}"/>
  <geom name="stamp_{k}_face" type="cylinder" pos="0 0 {_f((h,))}" size="{_f((r, h))}" mass="{L.STAMP_MASS * 0.5}" rgba="{STAMP_RGBA[k]}" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  <geom name="stamp_{k}_handle" type="cylinder" pos="0 0 {_f((2 * h + hh,))}" size="{_f((rh, hh))}" mass="{L.STAMP_MASS * 0.5}" material="m_wood" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  <geom type="cylinder" pos="0 0 {_f((2 * h + 2 * hh + 0.002,))}" size="{_f((rh + 0.002, 0.002))}" rgba="{STAMP_RGBA[k]}" contype="0" conaffinity="0" group="1"/>
</body>''')
    return "\n".join(out)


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
  <geom type="cylinder" pos="{_f((-0.33, 0.0, 0.85))}" size="0.025 0.55" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="1"/>
  <geom type="box" pos="{_f((-0.31, 0.0, 1.42))}" size="0.03 0.06 0.025" rgba="0.1 0.1 0.1 1" contype="0" conaffinity="0" group="1"/>
  <camera name="robot_head" pos="{_f((-0.28, 0.0, 1.42))}" xyaxes="0 -1 0 0.6 0 0.8" fovy="75"/>
  <frame name="arm_mount" pos="{_f((mx, my, mz))}" quat="{R.MOUNT_QUAT}"/>
</body>'''


def build(layout, look=False):
    if not ARM.exists():
        raise FileNotFoundError(f"the model of the {R.SHORT} is missing. Run python env/fetch_assets.py in the task folder first")
    return f'''<mujoco model="papers-please-checkpoint">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.28 0.28 0.28" diffuse="0.3 0.3 0.3"/></visual>
<asset>
  {materials(look, layout)}
  <material name="m_lamp" rgba="1 0.95 0.8 1" emission="2"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.62 0.66 0.7" rgb2="0.4 0.42 0.45" width="256" height="256"/>
</asset>
<worldbody>
  <light name="ceiling" pos="-0.4 0 2.4" dir="0 0 -1" diffuse="0.55 0.53 0.45" attenuation="1 0.05 0.02" cutoff="80" castshadow="true"/>
  <light name="desk_lamp" pos="0.4 0.7 1.3" dir="0 -0.3 -1" diffuse="0.35 0.32 0.22" attenuation="1 0.2 0.1" cutoff="60"/>
  <light name="sun" pos="6 -3 6" dir="-0.6 0.3 -0.7" diffuse="0.5 0.5 0.5" directional="true" castshadow="false"/>
  <geom type="box" pos="-0.4 0 2.47" size="0.5 0.08 0.02" material="m_lamp" contype="0" conaffinity="0" group="1"/>
  {room()}
  {desk()}
  <geom name="park" type="box" pos="-19 0 -0.05" size="3 2 0.05" rgba="0 0 0 0" contype="1" conaffinity="1"/>
  <camera name="player" pos="1.9 0.0 1.95" xyaxes="0 1 0 -0.55 0 0.83" fovy="70"/>
  <camera name="overview" pos="-1.3 -1.2 2.35" xyaxes="0.69 -0.72 0 0.45 0.43 0.78" fovy="80"/>
  <camera name="desk_top" pos="0.15 0.0 1.9" xyaxes="0 1 0 -1 0 0" fovy="60"/>
  {robot_body()}
  {passports(layout)}
  {stamps(layout)}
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

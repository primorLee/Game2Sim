"""The MuJoCo model of one layout: the salvage bay, the robot, the three receptacles, and the parts of the section.

Every body that can be touched has a contact shape. What is only drawn has contype 0 and conaffinity 0, so the
look can change without changing a trial: the trials of the table run with plain colours, the videos with
textures made by env/textures.py.
"""

import math
from pathlib import Path

from env import layout as L
from env import robot as R

HERE = Path(__file__).resolve().parent
MENAGERIE = HERE.parent / "downloads" / "mujoco_menagerie"
ARM = MENAGERIE / R.ARM_FILE[0] / R.ARM_FILE[1]      # the arm of env/robot.py

BASE = (0.48, 0.395, 0.148)     # half sizes of the Clearpath Ridgeback body, 0.96 x 0.79 x 0.296 m (data sheet)
BASE_Z = 0.15                   # centre height of the body. It floats 2 mm above the floor
PEDESTAL = R.COLUMN              # a column on the base carries the arm: how high, env/robot.py says
ARM_MOUNT = (R.MOUNT_X, R.MOUNT_Y, 0.30 + PEDESTAL)   # where the root of the arm sits on the base: how far forward and to the left, env/robot.py says


def _f(v):
    return " ".join(f"{x:.4f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in v)


PLAIN = {
    "deck": "0.42 0.43 0.44 1", "wall": "0.55 0.57 0.58 1", "steel": "0.62 0.63 0.64 1", "hazard": "0.85 0.70 0.10 1",
    "machine": "0.75 0.42 0.12 1", "iron": "0.16 0.16 0.17 1",
    "sign_furnace": "0.9 0.9 0.9 1", "sign_processor": "0.9 0.9 0.9 1", "sign_barge": "0.9 0.9 0.9 1",
}
REPEAT = {"deck": "1 1", "wall": "0.5 0.5", "steel": "2 2", "hazard": "4 4", "machine": "1 1", "iron": "2 2"}
PART_TEXTURES = ("hull_plate", "nanocarbon_panel", "aluminium_panel", "computer", "fuel_tank")


def materials(look):
    """Plain colours for trials without pictures, and textures made by env/textures.py for the cameras."""
    if not look:
        return "\n".join(f'<material name="m_{n}" rgba="{c}" specular="0.2" shininess="0.2"/>' for n, c in PLAIN.items())
    from env.textures import ensure

    out = []
    for name, path in ensure().items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        shiny = "0.6" if name in ("steel", "aluminium_panel", "hull_plate") else "0.15"
        if name.startswith("sign_") or name in PART_TEXTURES:
            out.append(f'<material name="m_{name}" texture="t_{name}" specular="{shiny}" shininess="{shiny}"/>')
        else:
            out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="{REPEAT[name]}" texuniform="true" specular="{shiny}" shininess="{shiny}"/>')
    return "\n".join(out)


def wall(name, x0, x1, y0, y1, z0, z1, material="wall"):
    """A wall box turned so that its own z axis points out of the wall, so that a 2d texture stands upright on its faces."""
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    if hx >= hy:
        quat, size = "0.7071068 0.7071068 0 0", (hx, hz, hy)
    else:
        quat, size = "0.5 0.5 0.5 0.5", (hy, hz, hx)
    n = f'name="{name}" ' if name else ""
    return f'<geom {n}type="box" pos="{_f(c)}" quat="{quat}" size="{_f(size)}" material="m_{material}" contype="1" conaffinity="1"/>'


def box(name, x0, x1, y0, y1, z0, z1, material, touch=True, extra=""):
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    s = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    n = f'name="{name}" ' if name else ""
    contact = 'contype="1" conaffinity="1"' if touch else 'contype="0" conaffinity="0" group="1"'
    return f'<geom {n}type="box" pos="{_f(c)}" size="{_f(s)}" material="m_{material}" {contact} {extra}/>'


def drawn(kind, pos, size, color=None, material=None, extra=""):
    look = f'material="m_{material}"' if material else f'rgba="{color}"'
    return f'<geom type="{kind}" pos="{_f(pos)}" size="{_f(size)}" {look} contype="0" conaffinity="0" group="1" {extra}/>'


def room():
    x0, x1, y0, y1 = L.ROOM
    t, h = L.WALL_T, L.WALL_H
    out = [
        box("floor", x0 - 3, x1 + 3, y0 - 3, y1 + 3, -0.05, 0.0, "deck"),
        wall("west_wall", x0 - t, x0, y0 - t, y1 + t, 0, h),
        wall("north_wall", x0, x1, y1, y1 + t, 0, h),
        wall("east_wall", x1, x1 + t, y0 - t, y1 + t, 0, h),
        # the south wall has a wide bay door, closed, from x 4.0 to 5.8 (drawn: a roller shutter)
        wall("south_wall", x0, x1, y0 - t, y0, 0, h),
    ]
    # the roof: beams of a steel truss and strip lights, all drawn
    for k in range(5):
        y = 0.5 + 1.0 * k
        out.append(drawn("box", (3.0, y, h - 0.15), (3.1, 0.06, 0.15), material="iron"))
    out.append(drawn("box", (3.0, 2.5, h + 0.01), (3.2, 2.7, 0.01), material="wall"))
    # an overhead crane rail along x, and its hook block parked in the east
    out.append(drawn("box", (3.0, 1.2, h - 0.42), (3.0, 0.08, 0.06), material="hazard"))
    out.append(drawn("box", (3.0, 3.8, h - 0.42), (3.0, 0.08, 0.06), material="hazard"))
    out.append(drawn("box", (5.2, 2.5, h - 0.40), (0.15, 1.35, 0.08), material="hazard"))
    out.append(drawn("capsule", (5.2, 2.5, h - 0.9), (0.01, 0.45), "0.1 0.1 0.1 1"))
    out.append(drawn("box", (5.2, 2.5, h - 1.38), (0.08, 0.05, 0.06), material="hazard"))
    # the bay door in the south wall, a roller shutter, and warning stripes around it
    out.append(drawn("box", (4.9, y0 + 0.005, 1.5), (0.9, 0.005, 1.5), material="steel"))
    out.append(drawn("box", (4.9, y0 + 0.012, 3.05), (0.95, 0.008, 0.06), material="hazard"))
    # a wide window in the north wall, high above the Furnace, with the dark of space and stars behind it
    out.append(drawn("box", (1.0, y1 - 0.005, 2.35), (0.8, 0.004, 0.45), "0.02 0.03 0.06 1"))
    out.append(drawn("box", (5.0, y1 - 0.005, 2.35), (0.8, 0.004, 0.45), "0.02 0.03 0.06 1"))
    for k, (sx, sz) in enumerate([(0.5, 2.1), (1.1, 2.6), (1.5, 2.2), (4.4, 2.5), (5.1, 2.0), (5.6, 2.7), (0.8, 2.45), (4.8, 2.3)]):
        out.append(drawn("sphere", (sx, y1 - 0.012, sz), (0.006 + 0.003 * (k % 2),), material="glow_star"))
    for x in (1.0, 5.0):
        out.append(drawn("box", (x, y1 - 0.01, 2.35), (0.82, 0.006, 0.02), material="iron", extra=""))
        out.append(drawn("box", (x, y1 - 0.01, 2.35 + 0.47), (0.82, 0.006, 0.02), material="iron"))
        out.append(drawn("box", (x, y1 - 0.01, 2.35 - 0.47), (0.82, 0.006, 0.02), material="iron"))
    # hazard stripes on the floor along the front of each machine, and a walkway line
    for rec in L.RECEPTACLES:
        x0_, x1_, y0_, y1_ = L.BOXES[rec]
        if rec == "furnace":
            out.append(drawn("box", ((x0_ + x1_) / 2, y0_ - 0.06, 0.001), ((x1_ - x0_) / 2, 0.05, 0.001), material="hazard"))
        elif rec == "barge":
            out.append(drawn("box", ((x0_ + x1_) / 2, y1_ + 0.06, 0.001), ((x1_ - x0_) / 2, 0.05, 0.001), material="hazard"))
        else:
            out.append(drawn("box", (x0_ - 0.06, (y0_ + y1_) / 2, 0.001), (0.05, (y1_ - y0_) / 2, 0.001), material="hazard"))
    out.append(dressing())
    return "\n".join(out)


def dressing():
    """What is only drawn, or stands where the robot never goes: a tool rack, gas bottles, crates, cables, a panel."""
    out = []
    rx0, rx1, ry0, ry1 = L.RACK
    out.append(box("rack", rx0, rx1, ry0, ry1, 0.0, 0.05, "iron"))
    for k in range(3):
        out.append(drawn("box", ((rx0 + rx1) / 2, (ry0 + ry1) / 2, 0.55 + 0.6 * k), ((rx1 - rx0) / 2, (ry1 - ry0) / 2, 0.015), material="steel"))
    for sx in (rx0 + 0.02, rx1 - 0.02):
        for sy in (ry0 + 0.02, ry1 - 0.02):
            out.append(drawn("box", (sx, sy, 1.0), (0.015, 0.015, 1.0), material="iron"))
    for k, c in enumerate(("0.2 0.35 0.6 1", "0.7 0.1 0.1 1", "0.2 0.5 0.25 1")):   # gas bottles on the rack
        out.append(drawn("cylinder", (0.15 + 0.2 * k, 4.7, 0.5 + 0.35), (0.08, 0.3), c))
    # crates stacked in the south-east corner and the north-east corner, where the robot never drives
    for (cx, cy, cz, s) in [(5.55, 0.45, 0.35, 0.35), (5.55, 0.45, 0.95, 0.25), (4.95, 0.35, 0.3, 0.3), (5.6, 4.55, 0.4, 0.4)]:
        out.append(box(None, cx - s, cx + s, cy - s, cy + s, cz - s, cz + s, "machine" if s > 0.3 else "steel", touch=False))
    # a control panel on the west wall next to the table, with lamps
    out.append(drawn("box", (0.03, 4.45 - 0.05, 1.5), (0.03, 0.001 + 0.25, 0.35), material="steel"))
    for k, c in enumerate(("barge", "furnace", "red")):
        out.append(drawn("sphere", (0.065, 4.25 + 0.1 * k, 1.65), (0.02,), material=f"glow_{c}"))
    # cables along the north wall
    out.append(f'<geom type="capsule" fromto="3.6 4.96 0.05 5.2 4.96 0.05" size="0.03" rgba="0.08 0.08 0.08 1" contype="0" conaffinity="0" group="1"/>')
    return "\n".join(out)


def table():
    x0, x1, y0, y1 = L.TABLE
    z = L.COUNTER_Z
    out = [box("table", x0, x1, y0, y1, z - 0.05, z, "steel")]
    for sx in (x0 + 0.05, x1 - 0.05):
        for sy in (y0 + 0.05, y1 - 0.05, (y0 + y1) / 2):
            out.append(box(None, sx - 0.03, sx + 0.03, sy - 0.03, sy + 0.03, 0.0, z - 0.05, "iron", touch=False))
    out.append(box(None, x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05, 0.25, 0.27, "iron", touch=False))   # a shelf under it
    return "\n".join(out)


def machine(rec):
    """A receptacle: a machine with a top at COUNTER_Z and an intake well in it, 0.10 m deep, whose floor is WELL_FLOOR.

    The body up to the floor of the well, and the frame around the well, are touched. The housing behind the well,
    the lamp, the sign, and what is seen inside the well are only drawn."""
    x0, x1, y0, y1 = L.BOXES[rec]
    z, fz = L.COUNTER_Z, L.WELL_FLOOR
    wx0, wx1, wy0, wy1 = L.well_rect(rec)
    out = [box(f"{rec}_body", x0, x1, y0, y1, 0.0, fz, "machine" if rec != "barge" else "steel"),
           box(f"{rec}_floor", wx0, wx1, wy0, wy1, fz - 0.002, fz, "iron")]
    # the frame around the well: four boxes from the floor of the well to the top
    for (a, b, c, d) in ((x0, wx0, y0, y1), (wx1, x1, y0, y1), (wx0, wx1, y0, wy0), (wx0, wx1, wy1, y1)):
        if b - a > 1e-6 and d - c > 1e-6:
            out.append(box(None, a, b, c, d, fz, z, "hazard" if rec != "processor" else "steel"))
    # the housing against the wall, drawn, up to 2.2 m, and the sign on it
    if rec == "furnace":
        hb = (x0, x1, wy1 + 0.04, y1)
        sign_pos, sign_q = ((x0 + x1) / 2, wy1 + 0.035, 1.75), "0.7071068 0.7071068 0 0"
        lamp = ((x0 + x1) / 2, wy1 + 0.03, 1.35)
    elif rec == "barge":
        hb = (x0, x1, y0, wy0 - 0.04)
        sign_pos, sign_q = ((x0 + x1) / 2, wy0 - 0.035, 1.75), "0 0 0.7071068 0.7071068"
        lamp = ((x0 + x1) / 2, wy0 - 0.03, 1.35)
    else:
        hb = (wx1 + 0.04, x1, y0, y1)
        sign_pos, sign_q = (wx1 + 0.035, (y0 + y1) / 2, 1.75), "0.5 0.5 -0.5 -0.5"
        lamp = (wx1 + 0.03, (y0 + y1) / 2, 1.35)
    out.append(box(None, *hb, z, 2.2, "machine" if rec != "barge" else "steel", touch=False))
    out.append(f'<geom type="box" pos="{_f(sign_pos)}" quat="{sign_q}" size="0.40 0.10 0.004" material="m_sign_{rec}" contype="0" conaffinity="0" group="1"/>')
    out.append(drawn("sphere", lamp, (0.05,), material=f"glow_{rec}"))
    cx, cy = L.well_centre(rec)
    if rec == "furnace":
        # the fire seen through slots in the floor of the well
        for k in range(5):
            off = -0.2 + 0.1 * k
            out.append(drawn("box", (cx + off, cy, fz + 0.0006), (0.025, 0.08, 0.0004), material="glow_fire"))
        out.append(f'<light name="fire" pos="{_f((cx, cy, fz + 0.05))}" dir="0 0 1" diffuse="0.6 0.25 0.05" attenuation="1 1 4" cutoff="90" castshadow="false"/>')
    elif rec == "processor":
        # the shredder rollers, seen through the grate of the floor
        for k in range(3):
            off = -0.06 + 0.06 * k
            out.append(f'<geom type="cylinder" pos="{_f((cx + off, cy, fz + 0.0005))}" quat="0.7071068 0.7071068 0 0" size="0.018 0.25" rgba="0.25 0.25 0.27 1" contype="0" conaffinity="0" group="1"/>')
    else:
        # the chute to the barge: rails along it
        for off in (-0.08, 0.0, 0.08):
            out.append(drawn("box", (cx, cy + off, fz + 0.001), (0.26, 0.006, 0.001), "0.55 0.56 0.58 1"))
    return "\n".join(out)


def part_bodies(parts, look):
    out = []
    for f in parts:
        spec = L.PARTS[f["name"]]
        hz = spec["size"][-1]
        q = (math.cos(f["yaw"] / 2), 0, 0, math.sin(f["yaw"] / 2))
        looks = f'material="m_{f["name"]}"' if look and f["name"] in PART_TEXTURES else f'rgba="{spec["rgba"]}"'
        out.append(f'''<body name="part_{f["name"]}" pos="{_f((f["x"], f["y"], L.COUNTER_Z + hz + 0.001))}" quat="{_f(q)}">
  <freejoint name="part_{f["name"]}"/>
  <geom name="part_{f["name"]}" type="{spec["shape"]}" size="{_f(spec["size"])}" mass="{spec["mass"]}" {looks} friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
</body>''')
    return "\n".join(out)


def robot_body():
    """The base slides along x and y and turns, as a Ridgeback on mecanum wheels does. The pose is set in qpos."""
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
  <camera name="robot_head" pos="{_f((-0.28, 0.0, 1.42))}" xyaxes="0 -1 0 0.5 0 0.866" fovy="75"/>
  <camera name="chase" pos="{_f((-2.0, 0.0, 2.2))}" xyaxes="0 -1 0 0.5 0 0.87" fovy="75"/>
  <frame name="arm_mount" pos="{_f((mx, my, mz))}" quat="{R.MOUNT_QUAT}"/>
</body>'''


def build(layout, look=False):
    """The MJCF text of one layout."""
    if not ARM.exists():
        raise FileNotFoundError(f"the model of the {R.SHORT} is missing. Run python env/fetch_assets.py in the task folder first")
    return f'''<mujoco model="hardspace-shipbreaker-salvage">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.25 0.25 0.27" diffuse="0.3 0.3 0.3"/></visual>
<asset>
  {materials(look)}
  <material name="m_lamp" rgba="0.95 0.97 1 1" emission="2"/>
  <material name="m_glow_star" rgba="1 1 0.95 1" emission="1"/>
  <material name="m_glow_fire" rgba="1 0.35 0.05 1" emission="2"/>
  <material name="m_glow_furnace" rgba="1 0.45 0.1 1" emission="1.5"/>
  <material name="m_glow_processor" rgba="0.2 0.5 1 1" emission="1.5"/>
  <material name="m_glow_barge" rgba="0.2 1 0.3 1" emission="1.5"/>
  <material name="m_glow_red" rgba="0.9 0.1 0.1 1" emission="1"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.05 0.06 0.1" rgb2="0.0 0.0 0.02" width="256" height="256"/>
</asset>
<worldbody>
  <light name="roof_w" pos="1.5 2.5 3.0" dir="0 0 -1" diffuse="0.55 0.57 0.6" attenuation="1 0.04 0.015" cutoff="80" castshadow="true"/>
  <light name="roof_e" pos="4.5 2.5 3.0" dir="0 0 -1" diffuse="0.55 0.57 0.6" attenuation="1 0.04 0.015" cutoff="80"/>
  <light name="table_lamp" pos="1.0 2.5 2.4" dir="-0.5 0 -1" diffuse="0.35 0.35 0.33" attenuation="1 0.1 0.05" cutoff="60"/>
  <geom type="box" pos="1.5 2.5 {L.WALL_H - 0.05}" size="0.7 0.07 0.02" material="m_lamp" contype="0" conaffinity="0" group="1"/>
  <geom type="box" pos="4.5 2.5 {L.WALL_H - 0.05}" size="0.7 0.07 0.02" material="m_lamp" contype="0" conaffinity="0" group="1"/>
  {room()}
  {table()}
  {machine("furnace")}
  {machine("processor")}
  {machine("barge")}
  <geom name="park" type="box" pos="-20 0 -0.05" size="2 2 0.05" rgba="0 0 0 0" contype="1" conaffinity="1"/>
  <camera name="overview" pos="3.0 -1.6 3.8" xyaxes="1 0 0 0 0.75 0.66" fovy="75"/>
  <camera name="player" pos="3.0 0.9 1.9" xyaxes="1 0 0 0 0.45 0.89" fovy="85"/>
  {robot_body()}
  {part_bodies(layout["parts"], look)}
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

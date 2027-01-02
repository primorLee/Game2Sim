"""The MuJoCo model of one layout: the kitchen, the robot, the food, and two push buttons.

Every body that can be touched has a contact shape. What is only drawn has contype 0 and conaffinity 0, so the
look can change without changing a trial: the trials of the table run with plain colours, the videos with
textures. The colour of the patty is set while a video is drawn, from the doneness in the recording.
"""

import math
from pathlib import Path

from env import layout as L
from env import robot as R

HERE = Path(__file__).resolve().parent
MENAGERIE = HERE.parent / "downloads" / "mujoco_menagerie"
ARM = MENAGERIE / R.ARM_FILE[0] / R.ARM_FILE[1]      # the arm of env/robot.py

BASE = (0.48, 0.395, 0.148)     # half sizes of the Clearpath Ridgeback body, 0.96 x 0.79 x 0.296 m (data sheet)
BASE_Z = 0.15                   # centre height of the body. It floats 2 mm above the floor: see NOTES.md
PEDESTAL = R.COLUMN              # a column on the base carries the arm, so that it works at counter height: how high, env/robot.py says
ARM_MOUNT = (R.MOUNT_X, 0.0, 0.30 + PEDESTAL)   # where the root of the arm sits on the base: how far forward, env/robot.py says


def _f(v):
    return " ".join(f"{x:.4f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in v)


PLAIN = {
    "tile": "0.78 0.78 0.76 1", "wall": "0.86 0.85 0.80 1", "steel": "0.70 0.71 0.72 1",
    "wood": "0.58 0.45 0.30 1", "cabinet": "0.30 0.36 0.42 1", "iron": "0.13 0.13 0.14 1",
}
REPEAT = {"tile": "0.9 0.9", "wall": "1 1", "steel": "2 2", "wood": "2 2", "cabinet": "1 1", "iron": "2 2"}


def materials(look):
    """Plain colours for trials without pictures, and textures made by env/textures.py for the cameras."""
    if not look:
        return "\n".join(f'<material name="m_{n}" rgba="{c}" specular="0.2" shininess="0.2"/>' for n, c in PLAIN.items())
    from env.textures import ensure

    out = []
    for name, path in ensure().items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        shiny = "0.5" if name in ("steel", "iron") else "0.1"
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


def room():
    x0, x1, y0, y1 = L.ROOM
    t, h = L.WALL_T, L.WALL_H
    out = [
        box("floor", x0 - t, x1 + t, y0 - t, y1 + t, -0.05, 0.0, "tile"),
        wall("west_wall", x0 - t, x0, y0 - t, y1 + t, 0, h),
        wall("north_wall", x0, x1, y1, y1 + t, 0, h),
        wall("south_wall", x0, x1, y0 - t, y0, 0, h),
        # the east wall has the serving window above the pass, from 1.10 m to 2.05 m high
        wall("east_wall_s", x1, x1 + t, y0 - t, L.PASS[2], 0, h),
        wall("east_wall_n", x1, x1 + t, L.PASS[3], y1 + t, 0, h),
        wall("east_wall_low", x1, x1 + t, L.PASS[2], L.PASS[3], 0, 1.10),
        wall("east_wall_high", x1, x1 + t, L.PASS[2], L.PASS[3], 2.05, h),
        box(None, x1 + t, x1 + 3, y0 - 1, y1 + 1, -0.05, 0.0, "wood", touch=False),   # the dining room, seen through the window
        box(None, x1 + 3, x1 + 3.1, y0 - 1, y1 + 1, 0, h, "wall", touch=False),
    ]
    # a backsplash of steel behind the counters, and a shelf over the pantry: drawn only, out of reach
    out.append(box(None, x0, x0 + 0.01, L.PANTRY[2], L.PANTRY[3], L.COUNTER_Z, 1.5, "steel", touch=False))
    out.append(box(None, x0, x0 + 0.30, L.PANTRY[2], L.PANTRY[3], 1.75, 1.78, "wood", touch=False))
    out.append(box(None, L.STOVE[0] - 0.1, L.STOVE[1] + 0.1, y1 - 0.5, y1, 2.0, 2.5, "steel", touch=False))   # the hood
    out.append(dressing())
    return "\n".join(out)


def dressing():
    """What is only drawn, or stands where the robot never goes: fridge, sink counter, shelves, jars, pots, a clock."""
    z = L.COUNTER_Z
    out = []
    fx0, fx1, fy0, fy1 = L.FRIDGE
    out.append(box("fridge", fx0, fx1, fy0, fy1, 0.0, 1.95, "steel"))
    out.append(box(None, fx1, fx1 + 0.02, fy0 + 0.05, fy0 + 0.08, 0.9, 1.5, "iron", touch=False))     # its handle
    out.append(box(None, fx1, fx1 + 0.005, fy0 + 0.02, fy1 - 0.02, 1.2, 1.205, "iron", touch=False))  # door gap
    out.append(counter("sink", *L.SINK))
    sx = (L.SINK[0] + L.SINK[1]) / 2
    out.append(box(None, sx - 0.3, sx + 0.3, 0.12, 0.48, z - 0.001, z + 0.001, "iron", touch=False))  # the basin
    out.append(f'<geom type="capsule" fromto="{_f((sx, 0.06, z))} {_f((sx, 0.06, z + 0.3))}" size="0.015" material="m_steel" contype="0" conaffinity="0" group="1"/>')
    out.append(f'<geom type="capsule" fromto="{_f((sx, 0.06, z + 0.3))} {_f((sx, 0.22, z + 0.3))}" size="0.015" material="m_steel" contype="0" conaffinity="0" group="1"/>')
    # shelf over the pantry with jars, and pots over the sink
    colors = ["0.8 0.3 0.1 1", "0.9 0.85 0.6 1", "0.3 0.5 0.2 1", "0.6 0.2 0.5 1", "0.2 0.3 0.7 1", "0.9 0.6 0.1 1"]
    for k, y in enumerate([1.0 + 0.5 * i for i in range(7)]):
        out.append(f'<geom type="cylinder" pos="{_f((0.15, y, 1.78 + 0.08))}" size="0.05 0.08" rgba="{colors[k % len(colors)]}" contype="0" conaffinity="0" group="1"/>')
        out.append(f'<geom type="cylinder" pos="{_f((0.15, y, 1.78 + 0.17))}" size="0.052 0.01" material="m_iron" contype="0" conaffinity="0" group="1"/>')
    out.append(box(None, L.SINK[0], L.SINK[1], 0.0, 0.3, 1.7, 1.73, "wood", touch=False))
    for k in range(4):
        x = L.SINK[0] + 0.5 + 0.7 * k
        out.append(f'<geom type="cylinder" pos="{_f((x, 0.15, 1.73 + 0.07))}" size="{0.09 + 0.02 * (k % 2)} 0.07" material="m_steel" contype="0" conaffinity="0" group="1"/>')
    # a stock pot on the back of the stove, a kettle on the pass, a clock on the wall
    out.append(f'<geom type="cylinder" pos="{_f((2.45, 4.88, z + 0.09))}" size="0.09 0.09" material="m_steel" contype="0" conaffinity="0" group="1"/>')
    out.append(f'<geom type="cylinder" pos="{_f((5.75, 3.35, z + 0.08))}" size="0.07 0.08" material="m_steel" contype="0" conaffinity="0" group="1"/>')
    out.append(f'<geom type="cylinder" pos="{_f((4.2, 4.99, 2.1))}" size="0.16 0.01" quat="0.7071 0.7071 0 0" rgba="0.95 0.95 0.92 1" contype="0" conaffinity="0" group="1"/>')
    out.append(f'<geom type="box" pos="{_f((4.2, 4.975, 2.15))}" size="0.006 0.002 0.08" rgba="0.1 0.1 0.1 1" contype="0" conaffinity="0" group="1"/>')
    # the dining room beyond the window: two tables and chairs
    for k, y in enumerate((1.2, 3.6)):
        out.append(f'<geom type="cylinder" pos="{_f((7.6, y, 0.74))}" size="0.45 0.02" material="m_wood" contype="0" conaffinity="0" group="1"/>')
        out.append(f'<geom type="cylinder" pos="{_f((7.6, y, 0.37))}" size="0.04 0.37" material="m_iron" contype="0" conaffinity="0" group="1"/>')
    # a ticket rail over the pass, with the ticket of the order
    out.append(box(None, L.PASS[0] + 0.05, L.PASS[0] + 0.07, 1.9, 2.9, 1.6, 1.62, "steel", touch=False))
    out.append(box(None, L.PASS[0] + 0.045, L.PASS[0] + 0.05, 2.3, 2.42, 1.42, 1.6, "wall", touch=False))
    return "\n".join(out)


def counter(name, x0, x1, y0, y1, top="steel"):
    z = L.COUNTER_Z
    return "\n".join([
        box(name, x0, x1, y0, y1, 0.0, z - 0.04, "cabinet"),
        box(f"{name}_top", x0, x1, y0, y1, z - 0.04, z, top),
        box(None, x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, 0.0, 0.1, "iron", touch=False),   # the plinth, drawn in
    ])


def stove():
    gx, gy, r = L.GRIDDLE
    z = L.COUNTER_Z
    out = [counter("stove", *L.STOVE, top="iron")]
    out.append(f'<geom name="griddle" type="box" pos="{_f((gx, gy, z + L.GRIDDLE_T / 2))}" size="{_f((r + 0.03, r + 0.03, L.GRIDDLE_T / 2))}" material="m_iron" contype="1" conaffinity="1" friction="0.8 0.02 0.001"/>')
    out.append(f'<geom type="cylinder" pos="{_f((gx, gy, z + L.GRIDDLE_T + 0.0005))}" size="{_f((r, 0.0005))}" rgba="0.22 0.2 0.19 1" contype="0" conaffinity="0" group="1"/>')
    return "\n".join(out)


def tray():
    tx, ty, hx, hy, t = L.TRAY
    z = L.COUNTER_Z
    rim, w = L.TRAY_RIM, 0.008
    out = [f'<geom name="tray" type="box" pos="{_f((tx, ty, z + t / 2))}" size="{_f((hx + w, hy + w, t / 2))}" rgba="0.93 0.93 0.9 1" contype="1" conaffinity="1"/>']
    for sx, sy, px, py in ((hx + w, w / 2, tx, ty - hy - w / 2), (hx + w, w / 2, tx, ty + hy + w / 2), (w / 2, hy, tx - hx - w / 2, ty), (w / 2, hy, tx + hx + w / 2, ty)):
        out.append(f'<geom type="box" pos="{_f((px, py, z + t + rim / 2))}" size="{_f((sx, sy, rim / 2))}" rgba="0.93 0.93 0.9 1" contype="1" conaffinity="1"/>')
    return "\n".join(out)


def button(name, x, y, rgba):
    """A push button on a counter: a collar that is fixed, and a cap on a spring that slides down by its travel."""
    r, h, travel = L.BUTTON
    z = L.COUNTER_Z
    return f'''<geom type="cylinder" pos="{_f((x, y, z + (L.BUTTON_TOP - 2 * h - z) / 2))}" size="{_f((r + 0.012, (L.BUTTON_TOP - 2 * h - z) / 2))}" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="1"/>
<body name="{name}" pos="{_f((x, y, L.BUTTON_TOP - h))}">
  <joint name="{name}" type="slide" axis="0 0 1" range="-{travel} 0" stiffness="300" springref="0" damping="3"/>
  <geom name="{name}" type="cylinder" size="{_f((r, h))}" mass="0.02" rgba="{rgba}" contype="1" conaffinity="1"/>
</body>'''


def food_bodies(food):
    out = []
    for i, f in enumerate(food):
        spec = L.FOOD[f["name"]]
        hz = spec["size"][-1]
        q = (math.cos(f["yaw"] / 2), 0, 0, math.sin(f["yaw"] / 2))
        size = spec["size"]
        out.append(f'''<body name="food_{f["name"]}" pos="{_f((f["x"], f["y"], L.COUNTER_Z + hz + 0.001))}" quat="{_f(q)}">
  <freejoint name="food_{f["name"]}"/>
  <geom name="food_{f["name"]}" type="{spec["shape"]}" size="{_f(size)}" mass="{spec["mass"]}" rgba="{spec["rgba"]}" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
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
    x0, x1, y0, y1 = L.ROOM
    return f'''<mujoco model="job-simulator-gourmet-chef">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.3 0.3 0.3" diffuse="0.3 0.3 0.3"/></visual>
<asset>
  {materials(look)}
  <material name="m_lamp" rgba="1 0.95 0.85 1" emission="2"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.75 0.8 0.85" rgb2="0.5 0.52 0.55" width="256" height="256"/>
</asset>
<worldbody>
  <light name="ceiling_w" pos="1.5 2.5 2.6" dir="0 0 -1" diffuse="0.5 0.5 0.47" attenuation="1 0.05 0.02" cutoff="80" castshadow="true"/>
  <light name="ceiling_e" pos="4.5 2.5 2.6" dir="0 0 -1" diffuse="0.5 0.5 0.47" attenuation="1 0.05 0.02" cutoff="80"/>
  <light name="hood" pos="2.8 4.6 1.95" dir="0 0 -1" diffuse="0.4 0.38 0.32" attenuation="1 0.2 0.1" cutoff="60"/>
  <light name="dining" pos="7.5 2.5 2.5" dir="-1 0 -0.5" diffuse="0.4 0.38 0.33" cutoff="70"/>
  <geom type="box" pos="1.5 2.5 2.66" size="0.6 0.08 0.02" material="m_lamp" contype="0" conaffinity="0" group="1"/>
  <geom type="box" pos="4.5 2.5 2.66" size="0.6 0.08 0.02" material="m_lamp" contype="0" conaffinity="0" group="1"/>
  {room()}
  {counter("pantry", *L.PANTRY, top="wood")}
  {counter("pass", *L.PASS)}
  {stove()}
  {tray()}
  {button("stove_button", *L.STOVE_BUTTON, "0.85 0.1 0.1 1")}
  {button("bell", *L.BELL, "0.85 0.7 0.2 1")}
  <geom name="park" type="box" pos="-20 0 -0.05" size="2 2 0.05" rgba="0 0 0 0" contype="1" conaffinity="1"/>
  <camera name="overview" pos="3.0 -2.2 3.6" xyaxes="1 0 0 0 0.72 0.69" fovy="70"/>
  <camera name="player" pos="3.0 0.35 1.75" xyaxes="1 0 0 0 0.45 0.89" fovy="80"/>
  {robot_body()}
  {food_bodies(layout["food"])}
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

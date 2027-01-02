"""The MuJoCo model of one layout: the card room, the two tables with their places, the robot, the cards, and a push button.

Every body that can be touched has a contact shape. What is only drawn has contype 0 and conaffinity 0, so the
look can change without changing a trial: the trials of the table run with plain colours, the videos with
textures and with what env/decor.py adds.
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
    "floor": "0.35 0.22 0.13 1", "wall": "0.10 0.26 0.20 1", "steel": "0.70 0.71 0.72 1", "wood": "0.42 0.26 0.15 1",
    "panel": "0.24 0.13 0.08 1", "felt": "0.06 0.32 0.20 1", "brass": "0.72 0.55 0.22 1",
}
REPEAT = {"floor": "1 1", "wall": "2 2", "steel": "2 2", "wood": "1 1", "panel": "1 1", "felt": "3 3", "brass": "2 2"}


def materials(look, layout):
    """Plain colours for trials without pictures, and textures made by env/textures.py for the cameras."""
    if not look:
        return "\n".join(f'<material name="m_{n}" rgba="{c}" specular="0.2" shininess="0.2"/>' for n, c in PLAIN.items())
    from env.textures import ensure

    out = []
    for name, path in ensure(layout).items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        if name in REPEAT:
            shiny = "0.6" if name in ("steel", "brass") else "0.3" if name in ("wood", "panel", "floor") else "0.05"
            out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="{REPEAT[name]}" texuniform="true" specular="{shiny}" shininess="{shiny}"/>')
        else:            # faces and signs: once over their panel, and bright enough to read
            glow = "0.35" if name.startswith("face_") else "0.7"
            out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="1 1" emission="{glow}" specular="0.1"/>')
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


def room(look):
    hide = 'group="3"' if look else ""      # env/decor.py draws the bar and the shelves in place of these boxes
    x0, x1, y0, y1 = L.ROOM
    t, h = L.WALL_T, L.WALL_H
    return "\n".join([
        box("floor", x0 - t, x1 + t, y0 - t, y1 + t, -0.05, 0.0, "floor"),
        wall("west_wall", x0 - t, x0, y0 - t, y1 + t, 0, h),
        wall("north_wall", x0, x1, y1, y1 + t, 0, h),
        wall("south_wall", x0, x1, y0 - t, y0, 0, h),
        wall("east_wall", x1, x1 + t, y0 - t, y1 + t, 0, h),
        box("bar", *L.BAR, 0, 1.05, "panel", extra=hide),
        box("shelves", *L.SHELVES, 0, 1.0, "panel", extra=hide),
    ])


def table(name, x0, x1, y0, y1, top):
    z = L.COUNTER_Z
    return [box(name, x0, x1, y0, y1, 0.0, z - 0.04, "panel"), box(f"{name}_top", x0, x1, y0, y1, z - 0.04, z, top)]


def stand(name, x, y, along_x):
    """The small stand under a place. A card lies on it with its long sides free for the fingers."""
    w, d, h = L.STAND
    hx, hy = (w / 2, d / 2) if along_x else (d / 2, w / 2)
    return box(name, x - hx, x + hx, y - hy, y + hy, L.COUNTER_Z, L.COUNTER_Z + h, "brass", extra='friction="0.6 0.02 0.001"')


def tables():
    """The side table with the cards and the Jokers, and the card table with a stand for each place."""
    out = table("side_table", *L.SIDE, "wood") + table("card_table", *L.TABLE, "felt")
    for k, y in enumerate([L.DISCARD_Y, *L.HAND_Y, *L.TRAY_Y]):
        out.append(stand(f"side_stand_{k}", L.SIDE_X, y, False))
    for (row, k), (x, y) in L.SLOTS.items():
        out.append(stand(f"{row}_stand_{k}", x, y, True))
    return "\n".join(out)


def button(name, x, y, rgba):
    """A push button on the table: a collar that is fixed, and a cap on a spring that slides down by its travel."""
    r, h, travel = L.BUTTON
    z = L.COUNTER_Z
    return f'''<geom type="cylinder" pos="{_f((x, y, z + (L.BUTTON_TOP - 2 * h - z) / 2))}" size="{_f((r + 0.012, (L.BUTTON_TOP - 2 * h - z) / 2))}" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="1"/>
<body name="{name}" pos="{_f((x, y, L.BUTTON_TOP - h))}">
  <joint name="{name}" type="slide" axis="0 0 1" range="-{travel} 0" stiffness="300" springref="0" damping="3"/>
  <geom name="{name}" type="cylinder" size="{_f((r, h))}" mass="0.02" rgba="{rgba}" contype="1" conaffinity="1"/>
</body>'''


def item_bodies(layout, look):
    """Each card and each Joker is a flat case, a free body that only friction holds. Its face is drawn on top."""
    out = []
    w, d, t = (v / 2 for v in L.CARD)
    for p in layout["items"]:
        n = p["name"]
        rgba = "0.86 0.80 0.95 1" if n in layout["tray"] else "0.93 0.92 0.88 1"
        q = (math.cos(p["yaw"] / 2), 0, 0, math.sin(p["yaw"] / 2))
        face = f'<geom type="box" pos="0 0 {t + 0.0003:.4f}" size="{w - 0.002:.4f} {d - 0.002:.4f} 0.0003" mass="0" material="m_face_{n}" contype="0" conaffinity="0" group="1"/>' if look else ""
        out.append(f'''<body name="item_{n}" pos="{_f((p["x"], p["y"], L.REST_Z + 0.0003))}" quat="{_f(q)}">
  <freejoint name="item_{n}"/>
  <geom name="item_{n}" type="box" size="{w} {d} {t}" mass="{L.MASS}" rgba="{rgba}" friction="0.6 0.02 0.001" condim="4" solref="0.004 1"/>
  {face}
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
  <geom type="cylinder" pos="{_f((-0.30, 0.30, 0.95))}" size="0.02 0.65" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="1"/>
  <geom type="box" pos="{_f((-0.30, 0.30, 1.62))}" size="0.03 0.06 0.025" rgba="0.1 0.1 0.1 1" contype="0" conaffinity="0" group="1"/>
  <camera name="robot_head" pos="-0.25 0.30 1.62" xyaxes="-0.2873 -0.9578 0.0000 0.5334 -0.1600 0.8306" fovy="62"/>
  <frame name="arm_mount" pos="{_f((mx, my, mz))}" quat="{R.MOUNT_QUAT}"/>
</body>'''


def build(layout, look=False):
    """The MJCF text of one layout."""
    if look:
        from env import decor
    if not ARM.exists():
        raise FileNotFoundError(f"the model of the {R.SHORT} is missing. Run python env/fetch_assets.py in the task folder first")
    x0, x1, y0, y1 = L.ROOM
    return f'''<mujoco model="balatro-joker-order">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.46 0.44 0.42" diffuse="0.34 0.33 0.32"/></visual>
<asset>
  {materials(look, layout)}
  <material name="m_lamp" rgba="1 0.95 0.85 1" emission="2"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.75 0.8 0.85" rgb2="0.5 0.52 0.55" width="256" height="256"/>
</asset>
<worldbody>
  <light name="lamp_table" pos="3.0 4.2 2.7" dir="0 0.1 -1" diffuse="0.85 0.82 0.78" attenuation="1 0.05 0.02" cutoff="70" castshadow="true"/>
  <light name="lamp_side" pos="0.9 2.5 2.7" dir="-0.2 0 -1" diffuse="0.8 0.76 0.7" attenuation="1 0.05 0.02" cutoff="75" castshadow="true"/>
  <light name="lamp_room" pos="4.0 1.8 2.7" dir="0 0 -1" diffuse="0.62 0.55 0.45" attenuation="1 0.05 0.02" cutoff="80"/>
  {room(look)}
  {tables()}
  {decor.build(layout) if look else ""}
  {button("play_button", *L.PLAY_BUTTON, "0.12 0.35 0.90 1")}
  <camera name="player" pos="3.0 3.75 2.0" xyaxes="1 0 0 0 0.821 0.570" fovy="31"/>
  <camera name="side" pos="1.5 2.26 2.2" xyaxes="0 1 0 -0.771 0 0.637" fovy="44"/>
  {robot_body()}
  {item_bodies(layout, look)}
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

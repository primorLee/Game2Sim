"""The MuJoCo model of one layout: the planning office, the landscape table with its board, the robot, the pieces, and a push button.

Every body that can be touched has a contact shape. What is only drawn has contype 0 and conaffinity 0, so the
look can change without changing a trial: the trials of the table run with plain colours, the videos with
textures and with what env/decor.py adds.
"""

import math
from pathlib import Path

from env import layout as L
from env import robot as R
from env.rules import COLS, ROWS, kind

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
    "floor": "0.55 0.42 0.29 1", "wall": "0.86 0.84 0.78 1", "steel": "0.70 0.71 0.72 1", "oak": "0.72 0.56 0.38 1",
    "cabinet": "0.30 0.40 0.38 1", "board": "0.88 0.84 0.72 1", "grassland": "0.42 0.56 0.30 1", "cork": "0.66 0.48 0.32 1",
}
REPEAT = {"floor": "0.7 0.7", "wall": "1 1", "steel": "2 2", "oak": "1.2 1.2", "cabinet": "1 1", "board": "3 3", "grassland": "2 2", "cork": "3 3"}
# what the pieces are painted with. The foot tells the kind from above, the model on it from the side
FOOT = {"grass": "0.62 0.82 0.30 1", "bush": "0.13 0.50 0.28 1", "tree": "0.85 0.70 0.42 1", "hut": "0.50 0.30 0.20 1", "house": "0.75 0.75 0.80 1"}
BRASS = "0.83 0.66 0.28 1"


def materials(look):
    """Plain colours for trials without pictures, and textures made by env/textures.py for the cameras."""
    if not look:
        return "\n".join(f'<material name="m_{n}" rgba="{c}" specular="0.2" shininess="0.2"/>' for n, c in PLAIN.items())
    from env.textures import ensure

    out = []
    for name, path in ensure().items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        if name in REPEAT:
            shiny = "0.5" if name in ("steel",) else "0.1"
            out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="{REPEAT[name]}" texuniform="true" specular="{shiny}" shininess="{shiny}"/>')
        else:            # signs, plans, and the view from the windows: once over their panel, and a little bright
            out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="1 1" emission="0.35" specular="0.1"/>')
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
    hide = 'group="3"' if look else ""      # env/decor.py draws the furniture in place of these boxes
    x0, x1, y0, y1 = L.ROOM
    t, h = L.WALL_T, L.WALL_H
    return "\n".join([
        box("floor", x0 - t, x1 + t, y0 - t, y1 + t, -0.05, 0.0, "floor"),
        wall("west_wall", x0 - t, x0, y0 - t, y1 + t, 0, h),
        wall("north_wall", x0, x1, y1, y1 + t, 0, h),
        wall("south_wall", x0, x1, y0 - t, y0, 0, h),
        wall("east_wall", x1, x1 + t, y0 - t, y1 + t, 0, h),
        box("desks", *L.DESKS, 0, 0.78, "oak", extra=hide),
        box("bookcase", *L.BOOKS, 0, 0.72, "oak", extra=hide),
    ])


def counter(name, where, top):
    """A cabinet with a top of 4 cm. The tray of the deal and the supply shelf are two of these."""
    z = L.COUNTER_Z
    return box(name, *where, 0.0, z - 0.04, "cabinet") + "\n" + box(f"{name}_top", *where, z - 0.04, z, top)


def table():
    """The landscape table with the board of 6 by 6 cells. The cells are only drawn: nothing guides a piece into them."""
    x0, y0 = L.BOARD_X0, L.BOARD_Y0
    x1, y1 = x0 + COLS * L.CELL, y0 + ROWS * L.CELL
    edge = 0.012
    return counter("table", L.TABLE, "oak") + "\n" + box("board", x0 - edge, x1 + edge, y0 - edge, y1 + edge, L.COUNTER_Z, L.BOARD_Z, "board")


def button(name, x, y, rgba):
    """A push button on a counter: a collar that is fixed, and a cap on a spring that slides down by its travel."""
    r, h, travel = L.BUTTON
    z = L.COUNTER_Z
    return f'''<geom type="cylinder" pos="{_f((x, y, z + (L.BUTTON_TOP - 2 * h - z) / 2))}" size="{_f((r + 0.012, (L.BUTTON_TOP - 2 * h - z) / 2))}" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="1"/>
<body name="{name}" pos="{_f((x, y, L.BUTTON_TOP - h))}">
  <joint name="{name}" type="slide" axis="0 0 1" range="-{travel} 0" stiffness="300" springref="0" damping="3"/>
  <geom name="{name}" type="cylinder" size="{_f((r, h))}" mass="0.02" rgba="{rgba}" contype="1" conaffinity="1"/>
</body>'''


def meshes():
    """The two shapes of the pieces that are no boxes: a cone for a tree and a roof for a hut. Drawn only."""
    ring = [(0.022 * math.cos(k * math.pi / 8), 0.022 * math.sin(k * math.pi / 8), 0.0) for k in range(16)]
    cone = ring + [(0.0, 0.0, 0.030)]
    roof = [(sx * 0.021, sy * 0.021, 0.0) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 0.021, 0.0, 0.020) for sx in (-1, 1)]
    one = lambda name, points: f'<mesh name="{name}" vertex="{" ".join(_f(p) for p in points)}"/>'
    return one("cone", cone) + "\n" + one("top", [tuple(0.78 * v for v in p[:2]) + (0.75 * p[2],) for p in cone]) + "\n" + one("roof", roof)


def _model(what):
    """What stands on the foot of a piece, drawn only. Nothing is higher than layout.MODEL_TOP."""
    seen = 'mass="0" contype="0" conaffinity="0" group="1"'
    ball = lambda x, y, z, r, c: f'<geom type="ellipsoid" pos="{_f((x, y, z))}" size="{_f(r)}" rgba="{c}" {seen}/>'
    block = lambda x, y, z, h, c: f'<geom type="box" pos="{_f((x, y, z))}" size="{_f(h)}" rgba="{c}" {seen}/>'
    mesh = lambda m, x, y, z, c: f'<geom type="mesh" mesh="{m}" pos="{_f((x, y, z))}" rgba="{c}" {seen}/>'
    if what == "grass":
        return [ball(0.0165 * math.cos(a), 0.0165 * math.sin(a), 0.013, (0.0028, 0.0028, 0.010), ("0.36 0.62 0.16 1", "0.48 0.74 0.20 1")[k % 2])
                for k, a in enumerate(2 * math.pi * j / 9 for j in range(9))]
    if what == "bush":
        return [ball(0.0125 * math.cos(a), 0.0125 * math.sin(a), 0.021, (0.0105, 0.0105, 0.013), ("0.10 0.42 0.20 1", "0.16 0.54 0.26 1")[k % 2])
                for k, a in enumerate(2 * math.pi * j / 6 for j in range(6))] + [ball(0, 0, 0.029, (0.016, 0.016, 0.012), "0.19 0.58 0.28 1")]
    if what == "tree":
        return [f'<geom type="cylinder" pos="0 0 0.013" size="0.009 0.004" rgba="0.40 0.24 0.12 1" {seen}/>',
                mesh("cone", 0, 0, 0.0155, "0.03 0.30 0.20 1"), mesh("top", 0, 0, 0.0265, "0.05 0.42 0.27 1")]
    wall_, roof_ = ("0.93 0.86 0.70 1", "0.75 0.20 0.13 1") if what == "hut" else ("0.85 0.87 0.92 1", "0.20 0.30 0.52 1")
    return [block(0, 0, 0.0185, (0.0165, 0.0165, 0.0085), wall_), mesh("roof", 0, 0, 0.0265, roof_),
            block(0, -0.0168, 0.0165, (0.004, 0.0005, 0.0065), "0.30 0.17 0.10 1"), block(0.0168, 0, 0.0195, (0.0005, 0.004, 0.003), "0.45 0.65 0.80 1"),
            block(-0.0168, 0, 0.0195, (0.0005, 0.004, 0.003), "0.45 0.65 0.80 1")]


def piece_bodies(layout):
    """Each piece is a square foot, a model that says what it is, and a brass peg in the middle, which the fingers hold.

    The foot and the peg have contact, and so does a block around the model of a bush, a tree, or a hut. The body sits in the middle of the foot, at its bottom.
    """
    out = []
    h, t, g = L.TILE / 2, L.TILE_H / 2, L.PEG / 2
    touch = 'friction="0.6 0.02 0.001" condim="4" solref="0.004 1"'
    for n, x, y, z, yaw in L.pieces(layout):
        what = kind(n)
        q = (math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2))
        inner = "" if what == "grass" else f'<geom type="box" pos="0 0 {(L.TILE_H + L.MODEL_TOP) / 2}" size="0.015 0.015 {(L.MODEL_TOP - L.TILE_H) / 2}" mass="0" rgba="0 0 0 0" group="3" {touch}/>'
        out.append(f'''<body name="piece_{n}" pos="{_f((x, y, z + 0.0003))}" quat="{_f(q)}">
  <freejoint name="piece_{n}"/>
  <geom name="foot_{n}" type="box" pos="0 0 {t}" size="{h} {h} {t}" mass="{0.75 * L.MASS}" rgba="{FOOT[what]}" {touch}/>
  <geom name="peg_{n}" type="box" pos="0 0 {(L.TILE_H + L.TALL) / 2}" size="{g} {g} {(L.TALL - L.TILE_H) / 2}" mass="{0.25 * L.MASS}" rgba="{BRASS}" {touch}/>
  {inner}
  {"".join(_model(what))}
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
  <camera name="robot_head" pos="-0.25 0.30 1.62" xyaxes="-0.2873 -0.9578 0.0000 0.5334 -0.1600 0.8306" fovy="46"/>
  <frame name="arm_mount" pos="{_f((mx, my, mz))}" quat="{R.MOUNT_QUAT}"/>
</body>'''


def build(layout, look=False):
    """The MJCF text of one layout."""
    if look:
        from env import decor
    if not ARM.exists():
        raise FileNotFoundError(f"the model of the {R.SHORT} is missing. Run python env/fetch_assets.py in the task folder first")
    x0, x1, y0, y1 = L.ROOM
    return f'''<mujoco model="triple-town-last-piece">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.46 0.46 0.47" diffuse="0.22 0.22 0.22"/></visual>
<asset>
  {materials(look)}
  {decor.materials() if look else ""}
  {meshes()}
  <material name="m_lamp" rgba="1 0.95 0.85 1" emission="2"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.75 0.8 0.85" rgb2="0.5 0.52 0.55" width="256" height="256"/>
</asset>
<worldbody>
  <light name="lamp_table" pos="3.0 3.6 2.6" dir="0 0.1 -1" diffuse="0.46 0.43 0.37" attenuation="1 0.05 0.02" cutoff="70" castshadow="true"/>
  <light name="window" pos="2.0 5.3 2.5" dir="0.3 -0.8 -0.7" diffuse="0.26 0.30 0.36" attenuation="1 0.02 0.01" cutoff="85" castshadow="true"/>
  <light name="lamp_room" pos="3.2 1.6 2.7" dir="0 0 -1" diffuse="0.55 0.50 0.44" attenuation="1 0.05 0.02" cutoff="80"/>
  {room(look)}
  {table()}
  {counter("tray", L.TRAY, "cork")}
  {counter("supply", L.SUPPLY, "oak")}
  {decor.build(layout) if look else ""}
  {button("start_button", *L.START_BUTTON, "0.80 0.16 0.12 1")}
  <geom name="park" type="box" pos="-22 4 -0.05" size="3 5 0.05" rgba="0 0 0 0" contype="1" conaffinity="1"/>
  <camera name="player" pos="3.0 3.02 2.02" xyaxes="1 0 0 0 0.80 0.60" fovy="28"/>
  {robot_body()}
  {piece_bodies(layout)}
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

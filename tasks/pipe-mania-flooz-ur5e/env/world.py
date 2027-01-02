"""The MuJoCo model of one layout: the workshop, the robot, the bench with the board, the dispenser, the tiles, the valve.

Every body that can be touched has a contact shape. What is only drawn has contype 0 and conaffinity 0, so the look
can change without changing a trial: the trials of the table run with plain colours, the videos with textures. The
flooz in a pipe is drawn in the video from the recording: each tile carries a green channel that is transparent here.
"""

import math
from pathlib import Path

from env import layout as L
from env import robot as R

HERE = Path(__file__).resolve().parent
MENAGERIE = HERE.parent / "downloads" / "mujoco_menagerie"
ARM = MENAGERIE / R.ARM_FILE[0] / R.ARM_FILE[1]      # the arm of env/robot.py

BASE = (0.48, 0.395, 0.148)     # half sizes of the Clearpath Ridgeback body, 0.96 x 0.79 x 0.296 m (data sheet)
BASE_Z = 0.15                   # centre height of the body
PEDESTAL = R.COLUMN              # a column on the base carries the arm, so that it works at the height of the work: how high, env/robot.py says
ARM_MOUNT = (R.MOUNT_X, 0.0, 0.30 + PEDESTAL)   # where the root of the arm sits on the base: how far forward, env/robot.py says
CHANNEL = 0.009                 # half width of the channel of a pipe, drawn on top of a tile
PIPE_RGBA = "0.12 0.12 0.13 1"
FLOOZ_RGBA = "0.35 0.85 0.15 0"  # made visible by tools/render.py where the recording says it is filled


def _f(v):
    return " ".join(f"{x:.4f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in v)


PLAIN = {
    "concrete": "0.55 0.55 0.53 1", "brick": "0.62 0.36 0.28 1", "plaster": "0.85 0.84 0.80 1", "steel": "0.70 0.71 0.72 1",
    "wood": "0.62 0.48 0.32 1", "pegboard": "0.66 0.55 0.40 1", "iron": "0.18 0.18 0.19 1", "cabinet": "0.25 0.38 0.30 1",
}
REPEAT = {"concrete": "0.5 0.5", "brick": "0.8 0.8", "plaster": "1 1", "steel": "4 4", "wood": "1.5 1.5", "pegboard": "1 1",
          "iron": "2 2", "cabinet": "1 1"}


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


def box(name, x0, x1, y0, y1, z0, z1, material=None, touch=True, rgba=None, extra=""):
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    s = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    n = f'name="{name}" ' if name else ""
    look = f'material="m_{material}"' if material else f'rgba="{rgba}"'
    contact = 'contype="1" conaffinity="1"' if touch else 'contype="0" conaffinity="0" group="1"'
    return f'<geom {n}type="box" pos="{_f(c)}" size="{_f(s)}" {look} {contact} {extra}/>'


def wall(name, x0, x1, y0, y1, z0, z1, material="brick"):
    """A wall box turned so that a 2d texture stands upright on its faces."""
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    if hx >= hy:
        quat, size = "0.7071068 0.7071068 0 0", (hx, hz, hy)
    else:
        quat, size = "0.5 0.5 0.5 0.5", (hy, hz, hx)
    return f'<geom name="{name}" type="box" pos="{_f(c)}" quat="{quat}" size="{_f(size)}" material="m_{material}" contype="1" conaffinity="1"/>'


def drawn(kind, pos, size, rgba=None, material=None, extra=""):
    look = f'material="m_{material}"' if material else f'rgba="{rgba}"'
    return f'<geom type="{kind}" pos="{_f(pos)}" size="{_f(size)}" {look} contype="0" conaffinity="0" group="1" {extra}/>'


def room():
    x0, x1, y0, y1 = L.ROOM
    t, h = L.WALL_T, L.WALL_H
    out = [
        box("floor", x0 - t, x1 + t, y0 - t, y1 + t, -0.05, 0.0, "concrete"),
        wall("west_wall", x0 - t, x0, y0 - t, y1 + t, 0, h),
        wall("north_wall", x0, x1, y1, y1 + t, 0, h),
        wall("east_wall", x1, x1 + t, y0 - t, y1 + t, 0, h),
        wall("south_wall", x0, x1, y0 - t, y0, 0, h, "plaster"),
        # a window in the north wall, over the bench: frame and glass, drawn only
        box(None, 3.6, 4.5, y1 - 0.02, y1, 1.55, 2.45, rgba="0.75 0.85 0.95 0.35", touch=False),
        box(None, 3.58, 4.52, y1 - 0.03, y1, 1.53, 1.56, rgba="0.2 0.2 0.2 1", touch=False),
        box(None, 3.58, 4.52, y1 - 0.03, y1, 2.44, 2.47, rgba="0.2 0.2 0.2 1", touch=False),
        box(None, 4.03, 4.07, y1 - 0.03, y1, 1.55, 2.45, rgba="0.2 0.2 0.2 1", touch=False),
        # a safety line painted on the floor along the bench
        box(None, L.BENCH[0], L.BENCH[1], L.FRONT - 1.35, L.FRONT - 1.30, 0.0, 0.001, rgba="0.9 0.75 0.1 1", touch=False),
    ]
    return "\n".join(out)


def bench():
    x0, x1, y0, y1 = L.BENCH
    z = L.BENCH_Z
    out = [box("bench_top", x0, x1, y0, y1, z - 0.05, z, "wood")]
    for lx in (x0 + 0.06, x1 - 0.06):
        for ly in (y0 + 0.06, y1 - 0.06):
            out.append(box(None, lx - 0.03, lx + 0.03, ly - 0.03, ly + 0.03, 0.0, z - 0.05, "iron"))
    out.append(box(None, x0 + 0.05, x1 - 0.05, y0 + 0.1, y1 - 0.05, 0.15, 0.17, "wood", touch=False))   # the shelf below
    # a pegboard over the bench with tools, and a shelf with boxes: drawn only, out of reach
    out.append(box(None, x0, 3.5, y1 - 0.02, y1, z + 0.15, z + 1.05, "pegboard", touch=False))
    for k, (px, pz, s) in enumerate([(0.9, 1.6, 0.12), (1.2, 1.55, 0.18), (1.55, 1.7, 0.1), (2.0, 1.6, 0.15), (2.5, 1.62, 0.2), (3.0, 1.55, 0.12)]):
        out.append(drawn("box", (px, y1 - 0.04, pz), (0.012, 0.012, s), rgba="0.15 0.15 0.16 1"))
        out.append(drawn("box", (px, y1 - 0.05, pz - s - 0.03), (0.02, 0.015, 0.035), rgba=("0.8 0.1 0.1 1" if k % 2 else "0.95 0.7 0.1 1")))
    out.append(box(None, 3.6, 4.6, y1 - 0.30, y1, 2.55, 2.58, "wood", touch=False))
    for k in range(4):
        out.append(drawn("box", (3.75 + 0.25 * k, y1 - 0.15, 2.69), (0.1, 0.12, 0.11), rgba="0.55 0.42 0.28 1"))
    # a vice at the east end of the bench, a coil of hose and a toolbox on the floor
    out.append(drawn("box", (4.35, y0 + 0.2, z + 0.06), (0.08, 0.05, 0.06), material="iron"))
    out.append(drawn("cylinder", (5.3, 0.6, 0.08), (0.25, 0.08), rgba="0.1 0.3 0.1 1"))
    out.append(drawn("box", (5.4, 3.6, 0.2), (0.3, 0.2, 0.2), rgba="0.75 0.1 0.08 1"))
    out.append(drawn("box", (0.4, 1.5, 0.9), (0.3, 0.6, 0.9), material="cabinet"))          # a tall cabinet on the west wall
    return "\n".join(out)


def board():
    """The steel plate with the 5 x 5 sockets, drawn as dark squares with a thin rim."""
    z = L.BENCH_Z
    cx = L.BOARD_X
    cy = L.FRONT + L.ROW0_INSET + 2 * L.PITCH
    half = 2.5 * L.PITCH + 0.02
    out = [box("board", cx - half, cx + half, cy - half, cy + half, z, z + L.PLATE_T, "steel")]
    for r in range(L.ROWS):
        for c in range(L.COLS):
            x, y = L.cell_xy(r, c)
            out.append(drawn("box", (x, y, L.BOARD_Z + 0.0003), (0.034, 0.034, 0.0003), rgba="0.25 0.26 0.27 1"))
    return "\n".join(out)


def rack():
    """The dispenser: a wooden tray with dividers, the front place nearest the board, and a green arrow at the front."""
    z = L.BENCH_Z
    xa, y = L.rack_xy(L.QUEUE_MAX - 1)
    xb, _ = L.rack_xy(0)
    out = [box("rack", xa - 0.05, xb + 0.05, y - 0.05, y + 0.05, z, L.RACK_Z, "wood")]
    for k in range(L.QUEUE_MAX + 1):
        x = xb + 0.05 - k * L.RACK_STEP
        out.append(drawn("box", (x, y, L.RACK_Z + 0.004), (0.003, 0.05, 0.004), material="iron"))
    out.append(drawn("box", (xb + 0.08, y, L.RACK_Z + 0.001), (0.012, 0.02, 0.001), rgba="0.2 0.7 0.2 1"))
    out.append(drawn("box", ((xa + xb) / 2, y + 0.07, z + 0.08), ((xb - xa) / 2 + 0.05, 0.01, 0.08), material="steel"))   # back plate
    return "\n".join(out)


def valve():
    """A push button on a steel box: a fixed collar, and a cap on a spring."""
    x, y = L.VALVE
    r, h, travel = L.BUTTON
    z = L.BENCH_Z
    collar = (L.BUTTON_TOP - 2 * h - z) / 2
    return f'''{drawn("cylinder", (x, y, z + collar), (r + 0.014, collar), rgba="0.15 0.15 0.15 1")}
{drawn("box", (x, y + 0.09, z + 0.10), (0.05, 0.03, 0.10), rgba="0.6 0.62 0.6 1")}
{drawn("cylinder", (x, y + 0.09, z + 0.24), (0.04, 0.04), rgba="0.35 0.85 0.15 0.8")}
<body name="valve" pos="{_f((x, y, L.BUTTON_TOP - h))}">
  <joint name="valve" type="slide" axis="0 0 1" range="-{travel} 0" stiffness="300" springref="0" damping="3"/>
  <geom name="valve" type="cylinder" size="{_f((r, h))}" mass="0.02" rgba="0.85 0.1 0.1 1" contype="1" conaffinity="1"/>
</body>'''


def channel(name, sides, z):
    """The pipe drawn on top of a tile: one arm from the centre to each open side, dark, with a flooz arm over it."""
    out = []
    reach = L.TILE[0]
    for k, s in enumerate(sides):
        dr, dc = L.DIRS[s]
        cx, cy = dc * reach / 2, dr * reach / 2
        hx = reach / 2 + CHANNEL if dc else CHANNEL
        hy = reach / 2 + CHANNEL if dr else CHANNEL
        out.append(f'<geom name="{name}_pipe{k}" type="box" pos="{_f((cx, cy, z + 0.0005))}" size="{_f((hx, hy, 0.0005))}" rgba="{PIPE_RGBA}" contype="0" conaffinity="0" group="1"/>')
        out.append(f'<geom name="{name}_flooz{k}" type="box" pos="{_f((cx, cy, z + 0.0012))}" size="{_f((hx - 0.003, hy - 0.003, 0.0004))}" rgba="{FLOOZ_RGBA}" contype="0" conaffinity="0" group="1"/>')
    return "\n".join(out)


def tile_body(name, x, y, z, sides, rgba, mass=L.TILE_MASS, extra=""):
    hx, hy, hz = L.TILE
    return f'''<body name="{name}" pos="{_f((x, y, z + hz + 0.0005))}">
  <freejoint name="{name}"/>
  <geom name="{name}" type="box" size="{_f((hx, hy, hz))}" mass="{mass}" rgba="{rgba}" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  {channel(name, sides, hz)}
  {extra}
</body>'''


def pieces(layout):
    out = []
    for q in layout["queue"]:
        out.append(tile_body(q["id"], q["x"], q["y"], L.RACK_Z, L.PIECES[q["piece"]], "0.80 0.78 0.72 1"))
    hz = L.TILE[2]
    sx, sy = L.cell_xy(*layout["start_cell"])
    tank = f'<geom type="cylinder" pos="0 0 {hz + 0.012}" size="0.016 0.012" rgba="0.2 0.45 0.75 1" contype="0" conaffinity="0" group="1"/>'
    out.append(tile_body("start", sx, sy, L.BOARD_Z, "E", "0.30 0.50 0.80 1", mass=0.08, extra=tank))
    ex, ey = L.cell_xy(*layout["end_cell"])
    drain = f'<geom type="cylinder" pos="0 0 {hz + 0.0008}" size="0.013 0.0008" rgba="0.05 0.05 0.05 1" contype="0" conaffinity="0" group="1"/>'
    out.append(tile_body("end", ex, ey, L.BOARD_Z, "W", "0.85 0.55 0.15 1", mass=0.08, extra=drain))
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
  <geom type="cylinder" pos="{_f((-0.33, 0.0, 0.85))}" size="0.025 0.6" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="1"/>
  <geom type="box" pos="{_f((-0.31, 0.0, 1.42))}" size="0.03 0.06 0.025" rgba="0.1 0.1 0.1 1" contype="0" conaffinity="0" group="1"/>
  <geom type="box" pos="{_f((-0.25, 0.16, 1.52))}" size="0.12 0.16 0.012" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="1"/>
  <geom type="box" pos="{_f((-0.12, 0.32, 1.55))}" size="0.03 0.05 0.025" rgba="0.1 0.1 0.1 1" contype="0" conaffinity="0" group="1"/>
  <camera name="robot_head" pos="{_f((-0.08, 0.32, 1.55))}" xyaxes="-0.305 -0.952 0 0.472 -0.151 0.868" fovy="70"/>
  <frame name="arm_mount" pos="{_f((mx, my, mz))}" quat="{R.MOUNT_QUAT}"/>
</body>'''


def build(layout, look=False):
    """The MJCF text of one layout."""
    if not ARM.exists():
        raise FileNotFoundError(f"the model of the {R.SHORT} is missing. Run python env/fetch_assets.py in the task folder first")
    return f'''<mujoco model="pipe-mania-flooz">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.3 0.3 0.3" diffuse="0.3 0.3 0.3"/></visual>
<asset>
  {materials(look)}
  <material name="m_lamp" rgba="1 0.97 0.9 1" emission="2"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.75 0.82 0.9" rgb2="0.5 0.55 0.6" width="256" height="256"/>
</asset>
<worldbody>
  <light name="lamp_w" pos="1.8 3.4 2.8" dir="0 0 -1" diffuse="0.55 0.54 0.5" attenuation="1 0.05 0.02" cutoff="80" castshadow="true"/>
  <light name="lamp_e" pos="3.8 3.4 2.8" dir="0 0 -1" diffuse="0.45 0.44 0.4" attenuation="1 0.05 0.02" cutoff="80"/>
  <light name="room" pos="3.0 1.2 2.8" dir="0 0.3 -1" diffuse="0.35 0.35 0.33" cutoff="80"/>
  <light name="window" pos="4.05 5.5 2.2" dir="0 -1 -0.6" diffuse="0.3 0.32 0.36" cutoff="60"/>
  <geom type="box" pos="1.8 3.4 2.9" size="0.6 0.08 0.02" material="m_lamp" contype="0" conaffinity="0" group="1"/>
  <geom type="box" pos="3.8 3.4 2.9" size="0.6 0.08 0.02" material="m_lamp" contype="0" conaffinity="0" group="1"/>
  {room()}
  {bench()}
  {board()}
  {rack()}
  {valve()}
  <camera name="player" pos="1.35 2.4 2.85" xyaxes="0.793 -0.61 0 0.433 0.562 0.705" fovy="50"/>
  <camera name="overview" pos="3.0 0.3 2.6" xyaxes="1 0 0 0 0.6 0.8" fovy="70"/>
  {robot_body()}
  {pieces(layout)}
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

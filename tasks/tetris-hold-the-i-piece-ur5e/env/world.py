"""The MuJoCo model of one layout: the arcade room, the machine with its well, the robot, the pieces, and a push button.

Every body that can be touched has a contact shape. What is only drawn has contype 0 and conaffinity 0, so the
look can change without changing a trial: the trials of the table run with plain colours, the videos with
textures and with what env/decor.py adds.
"""

import math
from pathlib import Path

from env import layout as L
from env import robot as R
from env.rules import COLS, ROWS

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
    "carpet": "0.16 0.13 0.26 1", "wall": "0.30 0.28 0.40 1", "steel": "0.70 0.71 0.72 1", "wood": "0.50 0.36 0.24 1",
    "panel": "0.13 0.14 0.18 1", "laminate": "0.10 0.11 0.14 1", "well": "0.05 0.05 0.08 1",
}
REPEAT = {"carpet": "1 1", "wall": "2 2", "steel": "2 2", "wood": "2 2", "panel": "1 1", "laminate": "2 2", "well": "4 4"}
# the colours that the modern rules give the seven pieces, and grey for the stack that lies there at the start
COLORS = {"I": "0.10 0.75 0.85 1", "O": "0.92 0.78 0.10 1", "T": "0.58 0.20 0.72 1", "S": "0.25 0.72 0.25 1", "Z": "0.85 0.15 0.15 1",
          "J": "0.15 0.28 0.85 1", "L": "0.93 0.50 0.10 1", "stack": "0.45 0.47 0.52 1"}


def materials(look):
    """Plain colours for trials without pictures, and textures made by env/textures.py for the cameras."""
    if not look:
        return "\n".join(f'<material name="m_{n}" rgba="{c}" specular="0.2" shininess="0.2"/>' for n, c in PLAIN.items())
    from env.textures import ensure

    out = []
    for name, path in ensure().items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        if name in REPEAT:
            shiny = "0.5" if name in ("steel", "laminate") else "0.1"
            out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="{REPEAT[name]}" texuniform="true" specular="{shiny}" shininess="{shiny}"/>')
        else:            # signs and screens: once over their panel, and they shine
            out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="1 1" emission="0.8" specular="0.1"/>')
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
    hide = 'group="3"' if look else ""      # env/decor.py draws the cabinets in place of these boxes
    x0, x1, y0, y1 = L.ROOM
    t, h = L.WALL_T, L.WALL_H
    return "\n".join([
        box("floor", x0 - t, x1 + t, y0 - t, y1 + t, -0.05, 0.0, "carpet"),
        wall("west_wall", x0 - t, x0, y0 - t, y1 + t, 0, h),
        wall("north_wall", x0, x1, y1, y1 + t, 0, h),
        wall("south_wall", x0, x1, y0 - t, y0, 0, h),
        wall("east_wall", x1, x1 + t, y0 - t, y1 + t, 0, h),
        box("south_cabinets", *L.CABINETS_S, 0, 1.0, "panel", extra=hide),
        box("east_cabinets", *L.CABINETS_E, 0, 1.0, "panel", extra=hide),
    ])


def rack():
    """The queue: a long counter with a numbered place for each of the five pieces."""
    z = L.COUNTER_Z
    x0, x1, y0, y1 = L.RACK
    return "\n".join([
        box("rack", x0, x1, y0, y1, 0.0, z - 0.04, "panel"),
        box("rack_top", x0, x1, y0, y1, z - 0.04, z, "wood"),
    ])


def machine():
    """The table of the machine: the well with its rim, the hold plate, and the start button on a top of dark laminate."""
    z = L.COUNTER_Z
    x0, x1, y0, y1 = L.MACHINE
    wx0, wy0 = L.WELL_X0, L.WELL_Y0
    wx1, wy1 = wx0 + COLS * L.CELL, wy0 + ROWS * L.CELL
    rim, up = 0.012, L.WELL_Z + 0.030
    hx, hy, hh = L.HOLD
    return "\n".join([
        box("machine", x0, x1, y0, y1, 0.0, z - 0.04, "panel"),
        box("machine_top", x0, x1, y0, y1, z - 0.04, z, "laminate"),
        box("well", wx0 - rim, wx1 + rim, wy0 - rim, wy1 + rim, z, L.WELL_Z, "well"),
        box("rim_w", wx0 - rim, wx0, wy0 - rim, wy1 + rim, L.WELL_Z, up, "steel"),
        box("rim_e", wx1, wx1 + rim, wy0 - rim, wy1 + rim, L.WELL_Z, up, "steel"),
        box("rim_s", wx0, wx1, wy0 - rim, wy0, L.WELL_Z, up, "steel"),
        box("hold", hx - hh, hx + hh, hy - hh, hy + hh, z, L.WELL_Z, "well"),
    ])


def button(name, x, y, rgba):
    """A push button on a counter: a collar that is fixed, and a cap on a spring that slides down by its travel."""
    r, h, travel = L.BUTTON
    z = L.COUNTER_Z
    return f'''<geom type="cylinder" pos="{_f((x, y, z + (L.BUTTON_TOP - 2 * h - z) / 2))}" size="{_f((r + 0.012, (L.BUTTON_TOP - 2 * h - z) / 2))}" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="1"/>
<body name="{name}" pos="{_f((x, y, L.BUTTON_TOP - h))}">
  <joint name="{name}" type="slide" axis="0 0 1" range="-{travel} 0" stiffness="300" springref="0" damping="3"/>
  <geom name="{name}" type="cylinder" size="{_f((r, h))}" mass="0.02" rgba="{rgba}" contype="1" conaffinity="1"/>
</body>'''


def piece_bodies(pieces):
    """Each piece is four blocks and a square knob over the middle of its mass, which the fingers hold."""
    out = []
    h, t, (g, gh) = L.BLOCK / 2, L.THICK / 2, L.GRIP
    for p in pieces:
        n, rgba = p["name"], COLORS[p["name"]]
        dark = " ".join(f"{0.55 * float(v):.2f}" for v in rgba.split()[:3]) + " 1"
        q = (math.cos(p["yaw"] / 2), 0, 0, math.sin(p["yaw"] / 2))
        touch = 'friction="0.6 0.02 0.001" condim="4" solref="0.004 1"'
        blocks = "\n".join(f'<geom name="piece_{n}_{k}" type="box" pos="{_f((x, y, 0.0))}" size="{h} {h} {t}" mass="{L.MASS / 5}" rgba="{rgba}" {touch}/>'
                           for k, (x, y) in enumerate(L.offsets(n)))
        off = L.offsets(n)       # the joints between neighbouring blocks, drawn so that the piece looks like one part
        joints = "\n".join(f'<geom type="box" pos="{_f(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, -0.002))}" size="{h - 0.003} {h - 0.003} {t - 0.002}" mass="0" rgba="{dark}" contype="0" conaffinity="0" group="1"/>'
                           for i, a in enumerate(off) for b in off[i + 1:] if abs(math.hypot(a[0] - b[0], a[1] - b[1]) - L.CELL) < 1e-6)
        out.append(f'''<body name="piece_{n}" pos="{_f((p["x"], p["y"], L.COUNTER_Z + t + 0.0005))}" quat="{_f(q)}">
  <freejoint name="piece_{n}"/>
  {blocks}
  {joints}
  <geom name="knob_{n}" type="box" pos="0 0 {t + gh / 2}" size="{g / 2} {g / 2} {gh / 2}" mass="{L.MASS / 5}" rgba="{dark}" {touch}/>
</body>''')
    return "\n".join(out)


def cell_bodies():
    """One block for each cell of the well. It waits below the floor and comes up when the rules fill its cell."""
    h = L.BLOCK / 2
    return "\n".join(f'<body name="cell_{c}_{r}" mocap="true" pos="{_f(cell_pos(c, r, False))}"><geom name="cell_{c}_{r}" type="box" size="{h} {h} {L.THICK / 2}" rgba="{COLORS["stack"]}" friction="0.6 0.02 0.001"/></body>'
                     for c in range(COLS) for r in range(ROWS))


def cell_pos(c, r, filled):
    return (L.WELL_X0 + (c + 0.5) * L.CELL, L.WELL_Y0 + (r + 0.5) * L.CELL, L.WELL_Z + L.THICK / 2 if filled else -1.0)


def show_board(model, data, board, geoms, mocaps):
    for cell, g in geoms.items():
        data.mocap_pos[mocaps[cell]] = cell_pos(*cell, cell in board)
        model.geom_rgba[g] = [float(v) for v in COLORS[board.get(cell, "stack")].split()]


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
    return f'''<mujoco model="tetris-hold-the-i-piece">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.42 0.42 0.45" diffuse="0.35 0.35 0.35"/></visual>
<asset>
  {materials(look)}
  {decor.materials() if look else ""}
  <material name="m_lamp" rgba="1 0.95 0.85 1" emission="2"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.75 0.8 0.85" rgb2="0.5 0.52 0.55" width="256" height="256"/>
</asset>
<worldbody>
  <light name="lamp_machine" pos="3.0 4.2 2.7" dir="0 0.1 -1" diffuse="0.85 0.82 0.78" attenuation="1 0.05 0.02" cutoff="70" castshadow="true"/>
  <light name="lamp_rack" pos="0.9 2.5 2.7" dir="-0.2 0 -1" diffuse="0.8 0.76 0.7" attenuation="1 0.05 0.02" cutoff="75" castshadow="true"/>
  <light name="lamp_room" pos="4.0 1.8 2.7" dir="0 0 -1" diffuse="0.6 0.52 0.66" attenuation="1 0.05 0.02" cutoff="80"/>
  {room(look)}
  {rack()}
  {machine()}
  {decor.build(layout) if look else ""}
  {button("start_button", *L.START_BUTTON, "0.10 0.75 0.25 1")}
  <geom name="park" type="box" pos="-20 0.9 -0.05" size="2 3 0.05" rgba="0 0 0 0" contype="1" conaffinity="1"/>
  <camera name="player" pos="3.0 3.72 2.35" xyaxes="1.0000 -0.0000 0.0000 0.0000 0.8882 0.4594" fovy="25"/>
  {robot_body()}
  {piece_bodies(layout["pieces"])}
  {cell_bodies()}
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

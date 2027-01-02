"""The MuJoCo model of one level: the backyard, the robot, five potted shooter plants, the sun collector, and the
five attackers.

Every body that can be touched has a contact shape. What is only drawn has contype 0 and conaffinity 0, so the
look can change without changing a trial: the trials of the table run with plain colours, the videos with
textures. The attackers and the peas are drawn only: the game moves them (mocap bodies), they touch nothing,
and the robot never comes near them, since they stay on the lawn and the robot on the patio.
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
PEDESTAL = R.COLUMN              # a column on the base carries the arm, so that it works at the height of the work: how high, env/robot.py says
ARM_MOUNT = (R.MOUNT_X, 0.0, 0.30 + PEDESTAL)   # where the root of the arm sits on the base: how far forward, env/robot.py says
PARK = (-30.0, 0.0, -5.0)       # where a drawn body goes when it is out of the game


def _f(v):
    return " ".join(f"{x:.4f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in v)


PLAIN = {
    "grass": "0.36 0.60 0.22 1", "grass_dark": "0.30 0.52 0.18 1", "pavers": "0.62 0.60 0.56 1",
    "brick": "0.62 0.30 0.22 1", "wood": "0.55 0.40 0.26 1", "soil": "0.28 0.20 0.13 1",
    "terracotta": "0.72 0.38 0.22 1", "hedge": "0.18 0.36 0.14 1", "siding": "0.85 0.87 0.83 1",
}
REPEAT = {"grass": "1 1", "grass_dark": "1 1", "pavers": "1.2 1.2", "brick": "1.2 1.2", "wood": "1.5 1.5",
          "soil": "2 2", "terracotta": "4 4", "hedge": "1 1", "siding": "1 1"}


def materials(look):
    """Plain colours for trials without pictures, and textures made by env/textures.py for the cameras."""
    if not look:
        return "\n".join(f'<material name="m_{n}" rgba="{c}" specular="0.1" shininess="0.1"/>' for n, c in PLAIN.items())
    from env.textures import ensure

    out = []
    for name, path in ensure().items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="{REPEAT[name]}" texuniform="true" specular="0.05" shininess="0.05"/>')
    return "\n".join(out)


def box(name, x0, x1, y0, y1, z0, z1, material, touch=True, extra=""):
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    s = ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    n = f'name="{name}" ' if name else ""
    contact = 'contype="1" conaffinity="1"' if touch else 'contype="0" conaffinity="0" group="1"'
    mat = f'material="m_{material}"' if not material[0].isdigit() else f'rgba="{material}"'
    return f'<geom {n}type="box" pos="{_f(c)}" size="{_f(s)}" {mat} {contact} {extra}/>'


def upright(name, x0, x1, y0, y1, z0, z1, material, touch=True):
    """A wall box turned so that its own z axis points out of the wall, so that a 2d texture stands upright."""
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    if hx >= hy:
        quat, size = "0.7071068 0.7071068 0 0", (hx, hz, hy)
    else:
        quat, size = "0.5 0.5 0.5 0.5", (hy, hz, hx)
    n = f'name="{name}" ' if name else ""
    contact = 'contype="1" conaffinity="1"' if touch else 'contype="0" conaffinity="0" group="1"'
    return f'<geom {n}type="box" pos="{_f(c)}" quat="{quat}" size="{_f(size)}" material="m_{material}" {contact}/>'


def ground():
    x0, x1, y0, y1 = L.YARD
    out = [box("patio", x0, L.PATIO_X, y0, y1, -0.05, 0.0, "pavers")]
    # the lawn: one mown stripe per lane, light and dark in turn, and a border of grass on both sides
    for k, y in enumerate(L.LANE_Y):
        out.append(box(f"lane{k + 1}", L.PATIO_X, x1, y - L.LANE_W / 2, y + L.LANE_W / 2, -0.05, 0.0,
                       "grass" if k % 2 == 0 else "grass_dark"))
    out.append(box(None, L.PATIO_X, x1, y0, L.LAWN[2], -0.05, 0.0, "grass_dark"))
    out.append(box(None, L.PATIO_X, x1, L.LAWN[3], y1, -0.05, 0.0, "grass"))
    # a thin line of darker grass between the columns, as a cut edge, drawn only
    for c in range(1, L.COLUMNS):
        xc = L.PATIO_X + c * L.LANE_W
        out.append(box(None, xc - 0.01, xc + 0.01, L.LAWN[2], L.LAWN[3], 0.0, 0.001, "0.24 0.42 0.14 0.5", touch=False))
    # beyond the fence and the hedges: more ground, drawn only
    out.append(box(None, x1 + 0.1, x1 + 30, y0 - 20, y1 + 20, -0.06, -0.01, "grass_dark", touch=False))
    out.append(box(None, x0 - 20, x1 + 0.1, y1 + 0.5, y1 + 20, -0.06, -0.01, "grass", touch=False))
    out.append(box(None, x0 - 20, x1 + 0.1, y0 - 20, y0 - 0.5, -0.06, -0.01, "grass", touch=False))
    return "\n".join(out)


def house():
    y0, y1 = L.YARD[2], L.YARD[3]
    out = [upright("house_wall", -0.30, 0.0, y0, y1, 0.0, 3.0, "brick")]
    out.append(upright(None, -0.30, -0.02, y0, y1, 3.0, 5.6, "siding", touch=False))
    out.append(box(None, -0.9, 0.35, y0 - 0.3, y1 + 0.3, 5.6, 5.75, "0.25 0.22 0.22 1", touch=False))    # eaves
    # a back door with its frame and handle, north of the bench
    out.append(box(None, -0.01, 0.02, 4.55, 5.55, 0.0, 2.15, "wood", touch=False))
    out.append(box(None, 0.0, 0.03, 4.50, 5.60, 2.15, 2.22, "0.9 0.9 0.88 1", touch=False))
    out.append(box(None, 0.02, 0.05, 5.40, 5.45, 0.95, 1.05, "0.75 0.7 0.5 1", touch=False))
    # two windows over the bench
    for wy in (2.3, 3.7):
        out.append(box(None, -0.01, 0.02, wy - 0.55, wy + 0.55, 1.45, 2.45, "0.9 0.9 0.88 1", touch=False))
        out.append(box(None, 0.0, 0.025, wy - 0.5, wy + 0.5, 1.5, 2.4, "0.22 0.30 0.38 1", touch=False))
        out.append(box(None, 0.0, 0.03, wy - 0.02, wy + 0.02, 1.5, 2.4, "0.9 0.9 0.88 1", touch=False))
    # an outdoor lamp by the door and a hose reel at the wall
    out.append(box(None, 0.0, 0.08, 4.35, 4.45, 2.0, 2.2, "0.1 0.1 0.1 1", touch=False))
    out.append(f'<geom type="cylinder" pos="0.25 0.35 0.3" quat="0.7071 0 0.7071 0" size="0.22 0.08" rgba="0.15 0.45 0.2 1" contype="0" conaffinity="0" group="1"/>')
    return "\n".join(out)


def fence_and_trees():
    x1 = L.YARD[1]
    y0, y1 = L.YARD[2], L.YARD[3]
    out = []
    y = y0
    while y < y1:
        out.append(box(None, x1, x1 + 0.03, y, min(y + 0.14, y1), 0.0, 1.8, "wood", touch=False))
        y += 0.15
    for k in range(9):
        yy = y0 + k * (y1 - y0) / 8
        out.append(box(None, x1 + 0.03, x1 + 0.12, yy - 0.045, yy + 0.045, 0.0, 1.9, "wood", touch=False))
    out.append(box(None, x1 + 0.03, x1 + 0.07, y0, y1, 1.4, 1.5, "wood", touch=False))
    # hedges along both sides of the lawn
    for yy in (y0 - 0.25, y1 + 0.25):
        out.append(box(None, L.PATIO_X + 0.5, x1, yy - 0.3, yy + 0.3, 0.0, 1.5, "hedge", touch=False))
    # trees beyond the fence
    for k, (tx, ty, h) in enumerate(((15.0, -1.0, 5.5), (16.5, 2.5, 7.0), (14.5, 5.0, 6.0), (17.0, 7.5, 6.5), (9.0, 10.0, 6.0), (5.0, -4.5, 5.0))):
        out.append(f'<geom type="cylinder" pos="{_f((tx, ty, h / 2 - 0.5))}" size="{_f((0.18, h / 2 - 0.5))}" rgba="0.35 0.26 0.18 1" contype="0" conaffinity="0" group="1"/>')
        out.append(f'<geom type="ellipsoid" pos="{_f((tx, ty, h))}" size="{_f((1.8, 1.8, 1.6))}" material="m_hedge" contype="0" conaffinity="0" group="1"/>')
    return "\n".join(out)


def bench():
    x0, x1, y0, y1 = L.BENCH
    z = L.WORK_Z
    out = [box("bench_top", x0, x1, y0, y1, z - 0.04, z, "wood")]
    for lx in (x0 + 0.05, x1 - 0.05):
        for ly in (y0 + 0.05, y1 - 0.05):
            out.append(box(None, lx - 0.04, lx + 0.04, ly - 0.04, ly + 0.04, 0.0, z - 0.04, "wood"))
    out.append(box(None, x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, 0.25, 0.28, "wood", touch=False))   # lower shelf
    # on the lower shelf: a bag of soil and stacked empty pots, drawn only
    out.append(box(None, 0.1, 0.5, 2.0, 2.6, 0.28, 0.48, "0.45 0.32 0.2 1", touch=False))
    for k in range(3):
        out.append(f'<geom type="cylinder" pos="{_f((0.3, 3.5, 0.33 + 0.05 * k))}" size="0.07 0.05" material="m_terracotta" contype="0" conaffinity="0" group="1"/>')
    # a watering can at the south end of the top, out of the way
    out.append(f'<geom type="cylinder" pos="{_f((0.25, 1.98, z + 0.1))}" size="0.07 0.1" rgba="0.2 0.45 0.55 1" contype="0" conaffinity="0" group="1"/>')
    return "\n".join(out)


def planters():
    z = L.WORK_Z
    out = []
    for k, (x0, x1, y0, y1) in enumerate(L.PLANTERS, start=1):
        out.append(box(f"planter{k}", x0, x1, y0, y1, 0.0, z - 0.03, "wood"))
        out.append(box(f"planter{k}_soil", x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, z - 0.03, z, "soil"))
        # the rim of boards, drawn only, a little above the soil, so that the soil looks sunk in
        for (a, b, c, d) in ((x0, x1, y0, y0 + 0.03), (x0, x1, y1 - 0.03, y1), (x0, x0 + 0.03, y0, y1), (x1 - 0.03, x1, y0, y1)):
            out.append(box(None, a, b, c, d, z - 0.03, z + 0.02, "wood", touch=False))
        cx, cy = L.CELL[k - 1]
        h = L.CELL_HALF
        out.append(box(None, cx - h, cx + h, cy - h, cy + h, z, z + 0.0008, "0.18 0.12 0.08 1", touch=False))   # the planting spot
        # a low plant label with the lane number in dots
        for d in range(k):
            out.append(f'<geom type="sphere" pos="{_f((x0 + 0.02, y1 - 0.08 - 0.045 * d, z + 0.045))}" size="0.012" rgba="0.95 0.95 0.9 1" contype="0" conaffinity="0" group="1"/>')
    return "\n".join(out)


def sun_collector():
    """A push button on the bench, the sun collector: a yellow cap on a spring. A dish beside it shows the sun."""
    r, h, travel = L.BUTTON
    x, y = L.SUN
    z = L.WORK_Z
    collar = (L.BUTTON_TOP - 2 * h - z) / 2
    return f'''<geom type="cylinder" pos="{_f((x, y, z + collar))}" size="{_f((r + 0.015, collar))}" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="1"/>
<geom type="cylinder" pos="{_f((x - 0.2, y, z + 0.01))}" size="0.09 0.01" rgba="0.75 0.75 0.72 1" contype="0" conaffinity="0" group="1"/>
<body name="sun_button" pos="{_f((x, y, L.BUTTON_TOP - h))}">
  <joint name="sun_button" type="slide" axis="0 0 1" range="-{travel} 0" stiffness="300" springref="0" damping="3"/>
  <geom name="sun_button" type="cylinder" size="{_f((r, h))}" mass="0.02" rgba="0.98 0.78 0.10 1" contype="1" conaffinity="1"/>
</body>'''


def sun_tokens():
    """Drawn only: up to eight glowing discs in the dish, one per 25 sun that wait on the collector."""
    x, y = L.SUN
    out = []
    for k in range(8):
        out.append(f'<body name="sun_token{k}" mocap="true" pos="{_f(PARK)}"><geom type="cylinder" size="0.03 0.006" material="m_sun" contype="0" conaffinity="0" group="1"/></body>')
    return "\n".join(out)


def pot_bodies(pots):
    out = []
    rh = L.POT_H / 2
    bx, by, bz = L.BAR
    up_h = (L.HANDLE_TOP - 2 * bz - L.POT_H) / 2
    for p in pots:
        # the pot faces the house on the bench (yaw pi), so that the shooter faces down its lane once planted
        out.append(f'''<body name="{p["name"]}" pos="{_f((p["x"], p["y"], L.WORK_Z + 0.001))}" quat="0 0 0 1">
  <freejoint name="{p["name"]}"/>
  <inertial pos="0 0 0.06" mass="{L.POT_MASS}" diaginertia="0.0009 0.0009 0.0007"/>
  <geom name="{p["name"]}" type="cylinder" pos="0 0 {rh}" size="{_f((L.POT_R, rh))}" material="m_terracotta" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  <geom type="cylinder" pos="0 0 {L.POT_H - 0.004}" size="{_f((L.POT_R + 0.005, 0.008))}" material="m_terracotta" contype="0" conaffinity="0" group="1"/>
  <geom type="cylinder" pos="0 0 {L.POT_H - 0.006}" size="{_f((L.POT_R - 0.004, 0.004))}" material="m_soil" contype="0" conaffinity="0" group="1"/>
  <geom name="{p["name"]}_post_a" type="box" pos="{_f((bx - 0.004, 0, L.POT_H + up_h))}" size="{_f((0.004, 0.004, up_h))}" rgba="0.35 0.36 0.38 1" friction="1.0 0.02 0.001" condim="4" priority="1"/>
  <geom name="{p["name"]}_post_b" type="box" pos="{_f((-bx + 0.004, 0, L.POT_H + up_h))}" size="{_f((0.004, 0.004, up_h))}" rgba="0.35 0.36 0.38 1" friction="1.0 0.02 0.001" condim="4" priority="1"/>
  <geom name="{p["name"]}_bar" type="box" pos="{_f((0, 0, L.HANDLE_TOP - bz))}" size="{_f((bx, by, bz))}" rgba="0.30 0.31 0.33 1" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  <geom type="capsule" fromto="0 0 {L.POT_H - 0.01} 0 0 0.16" size="0.009" rgba="0.25 0.55 0.18 1" contype="0" conaffinity="0" group="1"/>
  <geom type="ellipsoid" pos="0.025 0.03 0.115" size="0.035 0.018 0.006" quat="0.966 0.259 0 0" rgba="0.22 0.55 0.16 1" contype="0" conaffinity="0" group="1"/>
  <geom type="ellipsoid" pos="-0.02 -0.03 0.118" size="0.035 0.018 0.006" quat="0.966 -0.259 0 0" rgba="0.22 0.55 0.16 1" contype="0" conaffinity="0" group="1"/>
  <geom type="sphere" pos="0 0 0.172" size="0.028" rgba="0.36 0.70 0.22 1" contype="0" conaffinity="0" group="1"/>
  <geom type="cylinder" pos="0.034 0 0.176" quat="0.7071 0 0.7071 0" size="0.013 0.014" rgba="0.30 0.62 0.18 1" contype="0" conaffinity="0" group="1"/>
  <geom type="cylinder" pos="0.049 0 0.176" quat="0.7071 0 0.7071 0" size="0.009 0.002" rgba="0.08 0.15 0.05 1" contype="0" conaffinity="0" group="1"/>
</body>''')
    return "\n".join(out)


def walkers():
    """Five plain walkers, like a shop mannequin in a grey work coat: capsules and a sphere, no face. Drawn only."""
    out = []
    for k in range(1, L.LANES + 1):
        out.append(f'''<body name="walker{k}" mocap="true" pos="{_f(PARK)}">
  <geom type="capsule" fromto="0 0.09 0.08 0 0.09 0.85" size="0.055" rgba="0.28 0.30 0.34 1" contype="0" conaffinity="0" group="1"/>
  <geom type="capsule" fromto="0 -0.09 0.08 0 -0.09 0.85" size="0.055" rgba="0.28 0.30 0.34 1" contype="0" conaffinity="0" group="1"/>
  <geom type="capsule" fromto="0 0 0.95 0 0 1.38" size="0.16" rgba="0.48 0.50 0.46 1" contype="0" conaffinity="0" group="1"/>
  <geom type="capsule" fromto="0 0.22 1.42 -0.25 0.22 1.25" size="0.045" rgba="0.48 0.50 0.46 1" contype="0" conaffinity="0" group="1"/>
  <geom type="capsule" fromto="0 -0.22 1.42 -0.25 -0.22 1.25" size="0.045" rgba="0.48 0.50 0.46 1" contype="0" conaffinity="0" group="1"/>
  <geom type="capsule" fromto="0 0 1.55 0 0 1.62" size="0.045" rgba="0.80 0.76 0.70 1" contype="0" conaffinity="0" group="1"/>
  <geom type="sphere" pos="0 0 1.74" size="0.115" rgba="0.82 0.78 0.72 1" contype="0" conaffinity="0" group="1"/>
</body>''')
        out.append(f'<body name="pea{k}" mocap="true" pos="{_f(PARK)}"><geom type="sphere" size="0.022" rgba="0.45 0.85 0.2 1" contype="0" conaffinity="0" group="1"/></body>')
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
  <frame name="arm_mount" pos="{_f((mx, my, mz))}" quat="{R.MOUNT_QUAT}"/>
</body>'''


def build(layout, look=False):
    """The MJCF text of one level."""
    if not ARM.exists():
        raise FileNotFoundError(f"the model of the {R.SHORT} is missing. Run python env/fetch_assets.py in the task folder first")
    return f'''<mujoco model="plants-vs-zombies-lawn">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><map znear="0.02" zfar="80"/><headlight ambient="0.35 0.35 0.35" diffuse="0.25 0.25 0.25"/></visual>
<asset>
  {materials(look)}
  <material name="m_sun" rgba="1 0.85 0.2 1" emission="1.2"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.55 0.72 0.92" rgb2="0.85 0.9 0.95" width="256" height="256"/>
</asset>
<worldbody>
  <light name="sun" directional="true" pos="6 -4 12" dir="-0.35 0.45 -0.82" diffuse="0.75 0.72 0.64" specular="0.2 0.2 0.2" castshadow="true"/>
  <light name="sky_fill" directional="true" pos="6 8 10" dir="0.2 -0.3 -0.9" diffuse="0.22 0.25 0.3" castshadow="false"/>
  {ground()}
  {house()}
  {fence_and_trees()}
  {bench()}
  {planters()}
  {sun_collector()}
  {sun_tokens()}
  <geom name="park" type="box" pos="-30 0 -5.5" size="2 2 0.05" rgba="0 0 0 0" contype="1" conaffinity="1"/>
  <camera name="player" pos="6.2 -7.4 6.4" xyaxes="1 0 0 0 0.62 0.78" fovy="55"/>
  <camera name="overview" pos="-1.5 3.0 5.0" xyaxes="0 -1 0 0.75 0 0.66" fovy="75"/>
  {walkers()}
  {robot_body()}
  {pot_bodies(layout["pots"])}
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

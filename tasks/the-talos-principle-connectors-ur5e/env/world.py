"""The MuJoCo model of one layout: the stone courtyard, the robot, the emitter, the receivers, the gate, the two
connectors, and the sigil.

Geom groups matter here, because beams are rays (mujoco.mj_ray) that see group 0 only:
    group 0   stone that stops beams and the robot: walls, the ruined block, the bay wall, pedestals below the lenses
    group 1   what is only drawn (contype 0): the paving pattern, rubble, plants, the purple barrier, the far hills
    group 2   what beams pass: the robot (with Menagerie's own visual geoms), the connectors, the lenses, the sigil, the gate field
    group 3   Menagerie's collision geoms of the arm and its hand
Every body that can be touched has a contact shape. The look (textures) changes only the materials, so the trials of
the table, which run with plain colours, are the same with and without it.
"""

import math
from pathlib import Path

from env import layout as L
from env import robot as R

HERE = Path(__file__).resolve().parent
MENAGERIE = HERE.parent / "downloads" / "mujoco_menagerie"
ARM = MENAGERIE / R.ARM_FILE[0] / R.ARM_FILE[1]      # the arm of env/robot.py

BASE = (0.48, 0.395, 0.148)     # half sizes of the Clearpath Ridgeback body, 0.96 x 0.79 x 0.296 m (data sheet)
BASE_Z = 0.15                   # centre height of the body. It floats 2 mm above the floor, as in our earlier tasks
PEDESTAL = R.COLUMN              # a column on the base carries the arm, so that it works at the height of the work: how high, env/robot.py says
ARM_MOUNT = (R.MOUNT_X, 0.0, 0.30 + PEDESTAL)   # where the root of the arm sits on the base: how far forward, env/robot.py says
RED = (0.95, 0.12, 0.08)


def _f(v):
    return " ".join(f"{x:.4f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x) for x in v)


PLAIN = {
    "paving": "0.66 0.62 0.55 1", "stone": "0.74 0.69 0.60 1", "darkstone": "0.50 0.47 0.42 1",
    "moss": "0.35 0.42 0.25 1", "bronze": "0.45 0.33 0.18 1", "metal": "0.25 0.26 0.28 1",
}
REPEAT = {"paving": "0.5 0.5", "stone": "0.8 0.8", "darkstone": "1 1", "moss": "1 1", "bronze": "4 4", "metal": "4 4"}


def materials(look):
    """Plain colours for trials without pictures, and textures made by env/textures.py for the cameras."""
    if not look:
        return "\n".join(f'<material name="m_{n}" rgba="{c}" specular="0.1" shininess="0.1"/>' for n, c in PLAIN.items())
    from env.textures import ensure

    out = []
    for name, path in ensure().items():
        out.append(f'<texture name="t_{name}" type="2d" file="{path}"/>')
        shiny = "0.5" if name in ("bronze", "metal") else "0.05"
        out.append(f'<material name="m_{name}" texture="t_{name}" texrepeat="{REPEAT[name]}" texuniform="true" specular="{shiny}" shininess="{shiny}"/>')
    return "\n".join(out)


def wall(name, x0, x1, y0, y1, z0, z1, material="stone"):
    """A stone box turned so that its own z axis points out of the wall, so that a 2d texture stands upright on its faces."""
    c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    if hx >= hy:
        quat, size = "0.7071068 0.7071068 0 0", (hx, hz, hy)
    else:
        quat, size = "0.5 0.5 0.5 0.5", (hy, hz, hx)
    n = f'name="{name}" ' if name else ""
    return f'<geom {n}type="box" pos="{_f(c)}" quat="{quat}" size="{_f(size)}" material="m_{material}" contype="1" conaffinity="1" group="0"/>'


def deco(kind, pos, size, material=None, rgba=None, extra=""):
    look = f'material="m_{material}"' if material else f'rgba="{rgba}"'
    return f'<geom type="{kind}" pos="{_f(pos)}" size="{_f(size)}" {look} contype="0" conaffinity="0" group="1" {extra}/>'


def heights(name):
    """Walls of a ruin: the outer walls are high, the block is lower, the bay wall low. All stand above the beams."""
    return {"ruined block": 2.1, "bay wall": 1.15, "dividing wall w": 1.9, "dividing wall e": 1.9}.get(name, L.WALL_H)


def courtyard(lay):
    out = []
    x0, x1, y0, y1 = L.ROOM
    out.append(f'<geom name="floor" type="box" pos="0 1 -0.05" size="12 12 0.05" material="m_paving" contype="1" conaffinity="1" group="0"/>')
    for name, (a, b, c, d) in L.stone(lay).items():
        out.append(wall(name.replace(" ", "_"), a, b, c, d, 0.0, heights(name)))
    # broken tops: a few blocks missing or standing higher on the outer walls, drawn only (group 1)
    rng = __import__("random").Random(1000 + lay["seed"])
    for name, (a, b, c, d) in L.stone(lay).items():
        h = heights(name)
        long_x = (b - a) >= (d - c)
        length = (b - a) if long_x else (d - c)
        n = int(length / 0.9)
        for k in range(n):
            if rng.random() < 0.45:
                u0 = (a if long_x else c) + k * 0.9 + 0.05
                top = h + rng.choice([0.2, 0.2, 0.35])
                if long_x:
                    out.append(deco("box", ((u0 + 0.4), (c + d) / 2, h + (top - h) / 2), (0.38, (d - c) / 2 - 0.02, (top - h) / 2), "stone"))
                else:
                    out.append(deco("box", ((a + b) / 2, u0 + 0.4, h + (top - h) / 2), ((b - a) / 2 - 0.02, 0.38, (top - h) / 2), "stone"))
    # a dark course of stone at the foot of every wall, and moss
    for name, (a, b, c, d) in L.stone(lay).items():
        out.append(deco("box", ((a + b) / 2, (c + d) / 2, 0.06), ((b - a) / 2 + 0.01, (d - c) / 2 + 0.01, 0.06), "darkstone"))
    # the arch over the gate: a lintel, and the alcove of the sigil behind it
    gx = lay["gate_x"]
    out.append(wall("lintel", gx - L.GATE_W / 2 - 0.1, gx + L.GATE_W / 2 + 0.1, y1, y1 + L.WALL_T, 2.2, L.WALL_H + 0.3))
    out.append(wall("alcove_back", gx - 0.9, gx + 0.9, y1 + L.WALL_T + 0.35, y1 + L.WALL_T + 0.6, 0, L.WALL_H))
    out.append(wall("alcove_w", gx - 0.9, gx - 0.65, y1 + L.WALL_T, y1 + L.WALL_T + 0.35, 0, L.WALL_H))
    out.append(wall("alcove_e", gx + 0.65, gx + 0.9, y1 + L.WALL_T, y1 + L.WALL_T + 0.35, 0, L.WALL_H))
    out.append(wall("alcove_roof", gx - 0.9, gx + 0.9, y1, y1 + L.WALL_T + 0.6, L.WALL_H, L.WALL_H + 0.15))
    p = L.PLINTH
    out.append(f'<geom name="plinth" type="box" pos="{_f((gx, L.SIGIL_Y, L.PLINTH_Z / 2))}" size="{_f((p, p, L.PLINTH_Z / 2))}" material="m_darkstone" contype="1" conaffinity="1" group="0"/>')
    # the gate: a blue field in the arch, solid while it is shut (env/trial.py opens it)
    out.append(f'<geom name="gate" type="box" pos="{_f((gx, sum(L.GATE_Y) / 2, 1.1))}" size="{_f((L.GATE_W / 2, (L.GATE_Y[1] - L.GATE_Y[0]) / 2, 1.1))}" rgba="0.25 0.55 1.0 0.45" contype="1" conaffinity="1" group="2"/>')
    # the purple barrier across the doorway of the dividing wall: it lets the robot pass, not what it carries
    dx = lay["door_x"]
    out.append(f'<geom name="barrier" type="box" pos="{_f((dx, 0.0, 0.95))}" size="{_f((L.DOOR_W / 2, 0.01, 0.95))}" rgba="0.65 0.2 0.85 0.35" contype="0" conaffinity="0" group="1"/>')
    for sx in (dx - L.DOOR_W / 2 - 0.05, dx + L.DOOR_W / 2 + 0.05):
        out.append(deco("box", (sx, 0.0, 0.97), (0.06, 0.22, 0.97), "bronze"))
    return "\n".join(out)


def surroundings(lay):
    """What lies beyond the walls: grass, cypress trees, a broken colonnade, far hills. Drawn only."""
    out = [deco("box", (0, 1, -0.045), (40, 40, 0.04), "moss")]
    rng = __import__("random").Random(77)
    for k in range(26):
        ang = 2 * math.pi * k / 26 + rng.uniform(-0.1, 0.1)
        r = rng.uniform(9.5, 14.0)
        x, y = r * math.cos(ang), 1 + r * math.sin(ang) * 0.9
        h = rng.uniform(3.5, 6.0)
        out.append(deco("cylinder", (x, y, 0.5), (0.12, 0.5), rgba="0.35 0.25 0.16 1"))
        out.append(deco("ellipsoid", (x, y, 1.0 + h / 2), (0.55, 0.55, h / 2), rgba=f"{0.16 + 0.05 * rng.random():.3f} {0.30 + 0.06 * rng.random():.3f} 0.14 1"))
    for k in range(7):
        x = -4.5 + 1.5 * k
        out.append(deco("cylinder", (x, 8.6, 1.6), (0.25, 1.6), "stone"))
        if k % 3 != 2:
            out.append(deco("box", (x + 0.75, 8.6, 3.35), (0.85, 0.3, 0.15), "stone"))
    for k in range(5):
        out.append(deco("ellipsoid", (-30 + 15 * k, 34, 0), (14, 6, 5 + 2 * (k % 2)), rgba="0.42 0.48 0.38 1"))
    # rubble and tufts inside the courtyard, away from every place the robot drives
    for x, y, s in ((-5.2, -3.7, 0.18), (5.2, -3.6, 0.22), (5.1, 5.6, 0.16), (-5.15, 5.7, 0.2), (-3.2, -0.45, 0.12), (4.9, 0.45, 0.12)):
        out.append(deco("ellipsoid", (x, y, s * 0.4), (s, s * 0.8, s * 0.5), "darkstone"))
    return "\n".join(out)


def lens(name, x, y, kind):
    """A stone pedestal up to just below LENS_Z, with a bronze head and a red lens. The emitter glows, a receiver glows once lit."""
    p = L.PEDESTAL
    z = L.LENS_Z
    glow = "glow" if kind == "emitter" else "dim"
    return "\n".join([
        f'<geom name="{name}_pedestal" type="box" pos="{_f((x, y, (z - 0.09) / 2))}" size="{_f((p, p, (z - 0.09) / 2))}" material="m_stone" contype="1" conaffinity="1" group="0"/>',
        f'<geom type="cylinder" pos="{_f((x, y, z - 0.07))}" size="0.11 0.02" material="m_bronze" contype="0" conaffinity="0" group="2"/>',
        f'<geom name="{name}_lens" type="sphere" pos="{_f((x, y, z))}" size="0.06" material="m_{glow}" contype="0" conaffinity="0" group="2"/>',
        f'<geom type="cylinder" pos="{_f((x, y, z + 0.08))}" size="0.09 0.012" material="m_bronze" contype="0" conaffinity="0" group="2"/>',
    ])


def connector(k, x, y, yaw):
    """A light tripod: a heavy foot, a mast, a lens at LENS_Z, a handle on top, and the link button, a sprung cap, on the handle."""
    C = L.CONNECTOR
    q = (math.cos(yaw / 2), 0, 0, math.sin(yaw / 2))
    k0, k1 = C["knob_z"]
    fh, mt = C["foot_h"], C["mast_top"]
    m = C["mass"]
    legs = []
    for j in range(3):
        a = 2 * math.pi * j / 3
        legs.append(f'<geom type="capsule" fromto="{_f((0.15 * math.cos(a), 0.15 * math.sin(a), fh))} {_f((0.02 * math.cos(a), 0.02 * math.sin(a), 0.45))}" size="0.012" material="m_metal" contype="0" conaffinity="0" group="2" mass="0"/>')
    cap_z = k1 + C["cap_travel"] + C["cap_h"]
    return f'''<body name="connector{k}" pos="{_f((x, y, 0.001))}" quat="{_f(q)}">
  <freejoint name="connector{k}"/>
  <geom name="connector{k}_foot" type="cylinder" pos="0 0 {fh / 2}" size="{C['foot_r']} {fh / 2}" material="m_metal" mass="{0.7 * m:.3f}" contype="1" conaffinity="1" group="2" friction="1.0 0.02 0.001"/>
  <geom name="connector{k}_mast" type="cylinder" pos="0 0 {(fh + mt) / 2}" size="{C['mast_r']} {(mt - fh) / 2}" material="m_metal" mass="{0.15 * m:.3f}" contype="1" conaffinity="1" group="2"/>
  {"".join(legs)}
  <geom name="connector{k}_lens" type="sphere" pos="0 0 {L.LENS_Z}" size="{C['lens_r']}" rgba="0.75 0.8 0.85 1" contype="0" conaffinity="0" group="2" mass="0.05"/>
  <geom type="cylinder" pos="0 0 {L.LENS_Z}" size="{C['lens_r'] + 0.012} 0.012" material="m_bronze" contype="0" conaffinity="0" group="2" mass="0"/>
  <geom name="connector{k}_knob" type="cylinder" pos="0 0 {(k0 + k1) / 2}" size="{C['knob_r']} {(k1 - k0) / 2}" material="m_bronze" mass="{0.1 * m:.3f}" contype="1" conaffinity="1" group="2" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  <body name="connector{k}_cap" pos="0 0 {cap_z}">
    <joint name="connector{k}_cap" type="slide" axis="0 0 1" range="-{C['cap_travel']} 0" stiffness="300" springref="0" damping="3"/>
    <geom name="connector{k}_cap" type="cylinder" size="{C['cap_r']} {C['cap_h']}" mass="0.01" rgba="0.9 0.85 0.75 1" contype="1" conaffinity="1" group="2"/>
  </body>
</body>'''


def sigil_body(lay):
    """The sigil: an L of two bars, glowing green, lying on its plinth. Gripped across its long bar."""
    gx = lay["gate_x"]
    hx, hy, hz = L.SIGIL["half"]
    ax, ay, az = L.SIGIL["arm"]
    return f'''<body name="sigil" pos="{_f((gx, L.SIGIL_Y, L.PLINTH_Z + hz + 0.001))}">
  <freejoint name="sigil"/>
  <geom name="sigil" type="box" size="{_f((hx, hy, hz))}" material="m_sigil" mass="{L.SIGIL['mass'] * 0.6:.3f}" contype="1" conaffinity="1" group="2" friction="1.0 0.02 0.001" condim="4" priority="1" solref="0.004 1"/>
  <geom name="sigil_arm" type="box" pos="{_f((hx + ax, 0, -hz + az))}" size="{_f((ax, ay, az))}" material="m_sigil" mass="{L.SIGIL['mass'] * 0.4:.3f}" contype="1" conaffinity="1" group="2"/>
</body>'''


def robot_body():
    """The base slides along x and y and turns, as a Ridgeback on mecanum wheels does. The pose is set in qpos."""
    bx, by, bz = BASE
    mx, my, mz = ARM_MOUNT
    return f'''<body name="chassis" pos="0 0 0">
  <joint name="base_x" type="slide" axis="1 0 0" damping="10"/>
  <joint name="base_y" type="slide" axis="0 1 0" damping="10"/>
  <joint name="base_yaw" type="hinge" axis="0 0 1" damping="10"/>
  <inertial pos="0 0 {BASE_Z}" mass="135" diaginertia="8 12 15"/>
  <geom name="chassis" type="box" pos="0 0 {BASE_Z}" size="{_f((bx, by, bz))}" rgba="0.95 0.75 0.05 1" contype="1" conaffinity="1" group="2"/>
  <geom type="box" pos="0 0 {BASE_Z + bz + 0.005}" size="{_f((bx - 0.03, by - 0.03, 0.005))}" rgba="0.12 0.12 0.12 1" contype="0" conaffinity="0" group="2"/>
  <geom name="pedestal" type="box" pos="{_f((mx, my, 0.30 + PEDESTAL / 2))}" size="0.11 0.11 {PEDESTAL / 2}" rgba="0.2 0.2 0.22 1" contype="1" conaffinity="1" group="2"/>
  <geom type="cylinder" pos="{_f((-0.33, 0.0, 0.85))}" size="0.025 0.55" rgba="0.15 0.15 0.15 1" contype="0" conaffinity="0" group="2"/>
  <geom type="box" pos="{_f((-0.31, 0.0, 1.42))}" size="0.03 0.06 0.025" rgba="0.1 0.1 0.1 1" contype="0" conaffinity="0" group="2"/>
  <camera name="robot_head" pos="{_f((-0.28, 0.0, 1.42))}" xyaxes="0 -1 0 0.5 0 0.866" fovy="75"/>
  <frame name="arm_mount" pos="{_f((mx, my, mz))}" quat="{R.MOUNT_QUAT}"/>
</body>'''


def build(layout, look=False):
    """The MJCF text of one layout."""
    if not ARM.exists():
        raise FileNotFoundError(f"the model of the {R.SHORT} is missing. Run python env/fetch_assets.py in the task folder first")
    ex, ey = L.emitter(layout)
    rec = "\n".join(lens(f"receiver{k}", x, y, "receiver") for k, (x, y) in enumerate(L.receivers(layout)))
    con = "\n".join(connector(k, x, y, w) for k, ((x, y), w) in enumerate(zip(layout["connectors"], layout["connector_yaw"])))
    return f'''<mujoco model="the-talos-principle-connectors">
<compiler angle="radian" autolimits="true"/>
<option timestep="0.002" cone="elliptic" impratio="10" integrator="implicitfast"/>
<size memory="64M"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient="0.25 0.25 0.25" diffuse="0.2 0.2 0.2"/><map znear="0.02" zfar="120" haze="0.4"/></visual>
<asset>
  {materials(look)}
  <material name="m_glow" rgba="{_f(RED)} 1" emission="1.5"/>
  <material name="m_dim" rgba="0.45 0.12 0.10 1" emission="0.05"/>
  <material name="m_sigil" rgba="0.3 0.95 0.45 1" emission="0.6"/>
  <material name="m_beam" rgba="1 0.15 0.1 0.85" emission="2"/>
  <texture name="sky" type="skybox" builtin="gradient" rgb1="0.55 0.72 0.92" rgb2="0.92 0.90 0.85" width="256" height="256"/>
</asset>
<worldbody>
  <light name="sun" pos="-8 -6 14" dir="0.45 0.35 -0.82" diffuse="0.85 0.8 0.7" specular="0.2 0.2 0.2" directional="true" castshadow="true"/>
  <light name="sky" pos="0 1 10" dir="0 0 -1" diffuse="0.25 0.27 0.32" directional="true" castshadow="false"/>
  {courtyard(layout)}
  {surroundings(layout)}
  {lens("emitter", ex, ey, "emitter")}
  {rec}
  <geom name="park" type="box" pos="-30 0 -0.05" size="2 2 0.05" rgba="0 0 0 0" contype="1" conaffinity="1" group="1"/>
  <camera name="overview" pos="0 -9.5 9.5" xyaxes="1 0 0 0 0.72 0.69" fovy="65"/>
  {robot_body()}
  {con}
  {sigil_body(layout)}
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

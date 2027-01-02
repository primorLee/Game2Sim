import gzip
import math
import random
from pathlib import Path

import mujoco as mj
import numpy as np

from env.cast import FIRES, beast, person

D = Path(__file__).resolve().parent
p = D / "hello_robot_stretch_3/stretch.xml"


def build(layout):
    offset = 0
    xml = p.read_text().replace('assetdir="assets"', 'assetdir=""')
    resources = {}
    for asset in (p.parent / "assets").iterdir():
        if asset.suffix == ".gz":
            resources[asset.stem] = gzip.decompress(asset.read_bytes())
        elif asset.suffix in {".obj", ".png", ".stl"}:
            resources[asset.name] = asset.read_bytes()
    xml = xml.split("<keyframe>")[0] + "</mujoco>"
    random.seed(layout["seed"] + 319)
    R = random.uniform
    parts = []
    assets = '<texture type="skybox" builtin="gradient" rgb1=".23 .46 .56" rgb2=".89 .85 .66" width="256" height="1536"/>'
    for key, repeat in [("stone", 1), ("pine", 1)]:
        assets += f'<texture type="2d" name="{key}" file="ember_{key}.png"/><material name="{key}" texture="{key}" texrepeat="{repeat} {repeat}" specular=".06" shininess=".1"/>'
    for key in ["bark", "rings", "forestfloor"]:
        assets += f'<texture type="2d" name="{key}" file="{key}.png"/><material name="{key}" texture="{key}" specular=".09" shininess=".14"/>'
    for key, scale in [
        ("floor", "1 1 1"),
        ("cut", "1 1 1"),
        ("rock", ".084 .079 .074"),
        ("tuft", "1 1 1"),
        ("flame", ".026 .03 .121"),
    ] + [(f"fir{j}", f"{q} {q} {q}") for j, q in enumerate([0.88, 1.13, 1.46])]:
        assets += (
            f'<mesh name="{key}" file="{key}.obj" inertia="shell" scale="{scale}"/>'
        )
    for n, (_, _, r) in enumerate(layout["rocks"]):
        assets += f'<mesh name="boulder{n}" file="rock.obj" scale="{r * 1.07} {r * 1.04} .15" inertia="shell"/>'
    assets += '<material name="bulb" emission="1" rgba="1 .72 .3 1"/>'

    def mesh(key, x, y, z, mat="", yaw=0, color="1 1 1"):
        material = f'material="{mat}"' if mat else ""
        parts.append(
            f'<geom type="mesh" mesh="{key}" pos="{x} {y} {z}" euler="0 0 {yaw}" {material} rgba="{color} 1" mass="0" contype="0" conaffinity="0"/>'
        )

    xml = xml.replace(
        "</asset>",
        assets
        + '<material name="hot" emission="1" specular="0" rgba="1 .33 .015 .8"/><material name="gold" emission="1" specular="0" rgba="1 .74 .09 .85"/></asset>',
    )

    def g(kind, pos, size, color, solid=False, extra=""):
        pack = lambda v: " ".join(str(x) for x in v)
        col = " ".join(str(int(color[i : i + 2], 16) / 255) for i in (0, 2, 4))
        tex = (
            "bark"
            if color in ["513620", "794022"]
            else "stone"
            if color in ["74736a", "535955", "87857a"]
            else None
        )
        if tex:
            extra += f' material="{tex}"'
            col = "1 1 1"
        posattr = "" if "fromto=" in extra else f'pos="{pack(pos)}"'
        parts.append(
            f'<geom type="{kind}" {posattr} size="{pack(size)}" rgba="{col} 1" '
            + ("" if solid else 'contype="0" conaffinity="0" mass="0" ')
            + extra
            + "/>"
        )

    def cyl(x, y, z, r, h, col):
        g("cylinder", [x, y, z], [r, h], col)

    def cam(name, pos, focus, fov):
        v = np.subtract(focus, pos)
        v = v / np.linalg.norm(v)
        x = np.cross(v, [0, 0, 1])
        x /= np.linalg.norm(x)
        fmt = lambda a: " ".join(map(str, a))
        parts.append(
            f'<camera name="{name}" pos="{fmt(pos)}" xyaxes="{fmt(x)} {fmt(np.cross(x, v))}" fovy="{fov}"/>'
        )

    parts.append(
        '<light pos="2 -2 4" dir="-.68 .48 -1" directional="true" diffuse=".75 .63 .44" specular=".18 .18 .18"/><light pos="-1 0 2" dir=".5 -.2 -1" directional="true" diffuse=".21 .26 .32" castshadow="false"/>'
    )
    parts.append('<geom type="plane" size="60 60 .02" rgba="0 0 0 0"/>')
    mesh("floor", -offset, 1.6, 0.0008, "forestfloor")
    art = random.Random(layout["seed"] + 763)
    A = art.uniform
    for j in range(69):
        x, y = A(-6, 6) - offset, A(4.5, 8)
        if j % 3 == 0:
            x, y = art.choice([-1, 1]) * A(4.33, 5.6) - offset, A(-1, 5)
        mesh("fir" + str(j % 3), x, y, 0, "pine", A(0, 6.28))
        cyl(x, y, 1.09, 0.069, 1.09, "513620")
    rear = len(parts)
    for j in range(24):
        x = -5.5 + j * 0.47
        y = -3.55 - 0.31 * (j % 3)
        mesh("fir" + str(j % 3), x, y, 0, "pine", j)
        cyl(x, y, 1, 0.067, 1, "513620")
    for n in range(rear, len(parts)):
        parts[n] = parts[n].replace("<geom ", '<geom group="4" ')
    for j in range(580):
        x, y = A(-4.3, 4.3) - offset, A(-1.6, 4.7)
        if -0.96 < y < 0.34 or (
            y < 3.9 and y > 0 and abs(x + offset) < 3.7 and art.random() < 0.89
        ):
            continue
        mesh(
            "tuft",
            x,
            y,
            0.001,
            "",
            A(0, 6.28),
            art.choice([".39 .46 .14", ".61 .58 .23", ".25 .34 .12"]),
        )
    for j in range(300):
        x, y = A(-4, 4) - offset, A(-1.8, 4)
        if -0.88 < y < 0.4:
            continue
        g(
            "ellipsoid",
            [x, y, 0.003],
            [A(0.011, 0.043), 0.012, 0.005],
            art.choice(["a5783d", "784829", "e7ac44", "b68649"]),
            False,
            f'euler="0 .15 {j}"',
        )
    for n, (x, y, r) in enumerate(layout["rocks"]):
        for k in range(12):
            mesh(
                "tuft",
                x - offset + (r + 0.08) * math.cos(k * 0.524),
                y + (r + 0.08) * math.sin(k * 0.524),
                0,
                "",
                k,
                ".48 .49 .17",
            )
        parts.append(
            f'<geom name="rock{n}" type="ellipsoid" pos="{x - offset} {y} .09" size="{r} {r} .135" rgba="0 0 0 0"/>'
        )
        mesh("boulder" + str(n), x - offset, y, 0.085, "stone", n)
        for k in range(4):
            a = n + k * 0.43
            xx = x - offset + (r + 0.14) * math.cos(a)
            yy = y + (r + 0.14) * math.sin(a)
            cyl(xx, yy, 0.032, 0.009, 0.032, "ebd5a1")
            g("ellipsoid", [xx, yy, 0.065], [0.032, 0.032, 0.019], "bb481e")
            for j in range(4):
                cyl(
                    xx + 0.015 * math.cos(j * 1.57),
                    yy + 0.015 * math.sin(j * 1.57),
                    0.082,
                    0.003,
                    0.0013,
                    "ffeac7",
                )

    def log(i, x, y, z):
        parts.append(f'<body name="item{i}" pos="{x} {y} {z}"><freejoint/>')
        x = y = z = 0
        g(
            "cylinder",
            [x, y, z],
            [0.032, 0.095],
            "794022",
            False,
            'euler="1.5707963 0 0"',
        )
        parts.append(
            '<geom type="box" size=".028 .095 .031" mass=".065" friction="1.7 .012 .002" rgba="0 0 0 0"/>'
        )
        mesh("cut", 0, 0, 0, "rings")
        for j in range(25):
            a = j * 0.25133
            g(
                "capsule",
                [0.031 * math.cos(a), A(-0.012, 0.012), 0.031 * math.sin(a)],
                [A(0.0008, 0.0028), A(0.04, 0.081)],
                art.choice(["472717", "84502b", "56321e", "a06437"]),
                False,
                'euler="1.5708 0 0"',
            )
        parts.append("</body>")

    for site, xx in enumerate(FIRES):
        for j in range(12):
            a = j * math.pi / 6
            g(
                "ellipsoid",
                [xx + 0.24 * math.cos(a), -0.539 + 0.24 * math.sin(a), 0.045],
                [0.082, 0.075, R(0.063, 0.093)],
                random.choice(["74736a", "535955", "87857a"]),
                True,
            )
            mesh(
                "rock",
                xx + 0.24 * math.cos(a),
                -0.539 + 0.24 * math.sin(a),
                0.052,
                "stone",
                a,
            )
        cyl(xx, -0.539, 0.006, 0.224, 0.006, "39291f")
        for j in range(15):
            a = j * 2.4
            g(
                "mesh",
                [xx + 0.082 * math.cos(a), -0.539 + 0.082 * math.sin(a), 0.135],
                [1, 1, 1],
                "ff7623",
                False,
                f'mesh="flame" name="f{site}_{j}" material="{["gold", "hot"][j % 2]}"',
            )
        parts.append(
            f'<light name="glow{site}" pos="{xx} -.6 .39" dir="0 0 -1" cutoff="89" attenuation=".12 .3 3" diffuse="1 .42 .08" castshadow="false"/>'
        )
        for j in [-1, 1]:
            g(
                "cylinder",
                [xx, -0.539, 0.045],
                [0.031, 0.164],
                "794022",
                False,
                f'euler="1.57 0 {j * 0.79}"',
            )
        for side in [-1, 1]:
            parts.append(
                f'<body name="person{site}_{side}" mocap="true" pos="{xx + side * 0.279} -.91 0" euler="0 0 {side * 0.82}">'
            )
            person(g, cyl, side, site)
            parts.append("</body>")
        cam(f"raid{site}", (xx + 1.28, 1.01, 1.07), (xx, -0.96, 0.31), 36)
        cam(f"close{site}", (xx + 0.78, -2.35, 1.09), (xx - 0.08, -0.526, 0.30), 39)
    for i, (x, y) in enumerate(layout["wood"]):
        log(i, x - 0.021, y, 0.033)
    for jaw in range(2):
        parts.append(f'<body name="beast{jaw}" mocap="true" pos="0 -8 0">')
        beast(g, jaw)
        parts.append("</body>")
    cam("watch", (-0.28, -5.28, 2.83), (-0.28, -0.48, 0.56), 34)
    xml = xml.replace("</worldbody>", "".join(parts) + "</worldbody>").replace(
        "<option ",
        '<visual><map znear=".00045" zfar="2.5" shadowscale=".39" fogstart=".175" fogend=".775"/><rgba fog=".64 .74 .76 1"/><global offwidth="1920" offheight="1200"/><quality shadowsize="4096" offsamples="4"/><headlight ambient=".43 .43 .48" diffuse=".25 .25 .25"/></visual><option ',
    )
    m = mj.MjModel.from_xml_string(xml, assets=resources)
    for mat in m.mat_rgba:
        if max(mat[:3]) < 0.21:
            mat[:3] = mat[:3] * 0.72 + [0.115, 0.135, 0.15]
    m.mat("pine").emission = 0.45
    m.mat("bulb").emission = 1
    for idx, mat in enumerate(m.mat_rgba):
        if max(mat[:3]) < 0.39 and mat[3] > 0.99:
            m.mat_emission[idx] = 0.32
    return m


def reset(m):
    d = mj.MjData(m)
    for name, v in [
        ("lift", 0.354),
        ("wrist_pitch", -1.57),
        ("gripper_slide", 0.021),
        ("gripper_finger_left_open", 0.21),
        ("gripper_finger_right_open", 0.21),
        ("head_pan", -1.57),
        ("head_tilt", -0.95),
    ] + [("arm_l" + str(i), 0.105) for i in range(4)]:
        d.joint("joint_" + name).qpos[0] = v
    d.ctrl[:] = [0, 0, 0.354, 0.42, 0, -1.57, 0, 0.021, -1.57, -0.95]
    mj.mj_forward(m, d)
    return d

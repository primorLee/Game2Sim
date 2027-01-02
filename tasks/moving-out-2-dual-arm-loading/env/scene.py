"""Menagerie twins, one free cabinet, four cartons. Rendering adds no contacts."""

import xml.etree.ElementTree as ET
from copy import deepcopy
from functools import lru_cache

import mujoco as mj
import numpy as np

from .arm import HOME, MODEL, assembly
from .layout import DT, GRIP, ITEMS, STANDS, START, H, X, Z

SIDES = ["L", "R"]
A = np.array


def fmt(x):
    return " ".join(f"{v:.10g}" for v in x)


def cam(parent, name, pos, to, fovy):
    z = A(pos) - to
    z = z / np.linalg.norm(z)
    x = np.cross([0.0, 0.0, 1.0], z)
    x /= np.linalg.norm(x)
    ET.SubElement(
        parent,
        "camera",
        name=name,
        pos=fmt(pos),
        xyaxes=fmt(np.r_[x, np.cross(z, x)]),
        fovy=str(fovy),
    )


def sensor(s):
    pivot = A([-s * 0.207, -0.309, 1.825])
    aim = A([-s * 0.744, 0.382, 0.826]) - pivot
    axis = aim / np.linalg.norm(aim)
    # Local +Y faces the load. The optical centre sits 3 cm ahead of the glass.
    ang = (np.arcsin(axis[2]), 0, np.arctan2(-axis[0], axis[1]))
    return pivot, axis, ang


@lru_cache(maxsize=2)
def scene(visual=False):
    root = assembly()
    root.find("option").attrib.update(
        timestep=str(DT),
        cone="elliptic",
        impratio="10",
        iterations="60",
        tolerance="1e-10",
    )
    root.set("model", "Shared loading bay")

    ET.SubElement(root, "statistic", extent="6.5", center="0 0 1")
    vis = ET.SubElement(root, "visual")
    ET.SubElement(vis, "global", offwidth="1600", offheight="1000")
    ET.SubElement(vis, "quality", offsamples="2", shadowsize="2048")
    ET.SubElement(vis, "headlight", active="0")
    ET.SubElement(vis, "map", znear=".0017", zfar="5", shadowscale="1.5")
    world = root.find("worldbody")
    for l in list(world.findall("light")):
        world.remove(l)
    for i, (pos, dr, dif, amb) in enumerate(
        [
            ("-.85 -2 4.2", ".28 .4 -1", ".33 .31 .28", ".14 .14 .14"),
            ("2.5 -2.8 3.95", "-.51 .68 -1", ".225 .247 .274", ".135 .14 .15"),
            ("-4.5 -2 3.6", ".92 .34 -.71", ".235 .22 .20", ".075 .068 .06"),
            ("0 3 2.48", "0 -.2 -1", ".49 .47 .448", ".065 .066 .074"),
        ]
    ):
        ET.SubElement(
            world,
            "light",
            pos=pos,
            dir=dr,
            type="directional" if i != 3 else "spot",
            diffuse=dif,
            ambient=amb,
            specular=".035 .038 .04",
            castshadow="true" if not i else "false",
        )
    cam(world, "player", (0.65, -6.75, 3.44), (0, -0.95, 0.64), 51)
    cam(world, "truck", (-0.16, -1.8, 2.55), (0, 2.2, 0.80), 37)
    bases = []
    for tag in ["worldbody", "tendon", "equality", "actuator", "contact"]:
        group = root.find(tag)
        base = [e for e in group if tag != "worldbody" or e.tag == "body"]
        for old in base:
            group.remove(old)
        for side in SIDES:
            for old in base:
                new = deepcopy(old)
                for el in new.iter():
                    for key in (
                        "name",
                        "joint",
                        "joint1",
                        "joint2",
                        "body1",
                        "body2",
                        "tendon",
                        "target",
                    ):
                        if key in el.attrib:
                            el.set(key, side + el.get(key))
                    if el.tag == "geom" and "fingertip_pad" in el.get("class", ""):
                        el.attrib.update(
                            priority="1", solref=".004 1", friction="1.35 .005 .0001"
                        )
                    if el.tag == "general" and "tendon" in el.attrib:
                        # Tendon length = mean of two finger slides. Up to 32 N per finger.
                        el.attrib.update(
                            ctrlrange="0 .04",
                            gainprm="1350 0 0",
                            biasprm="0 -1350 -32",
                            forcerange="-64 64",
                        )
                if tag == "worldbody":
                    body = ET.SubElement(
                        world,
                        "body",
                        name=side + "cart",
                        pos=fmt(((-1 if side == "L" else 1) * X, START, 0)),
                    )
                    bases.append(body)
                    ET.SubElement(
                        body,
                        "inertial",
                        mass="112",
                        pos="0 0 .235",
                        diaginertia="8.0 6.9 7.8",
                    )
                    for axis, ax, lim in zip(
                        ("x", "y", "yaw"),
                        ("1 0 0", "0 1 0", "0 0 1"),
                        ("-2.3 2.3", "-1.5 7.2", "-6.284 6.284"),
                    ):
                        ET.SubElement(
                            body,
                            "joint",
                            name=side + axis,
                            type="hinge" if axis == "yaw" else "slide",
                            axis=ax,
                            range=lim,
                            damping="2" if axis == "yaw" else "9",
                        )
                    new.set("pos", fmt((0, 0, Z)))
                    if side == "R":
                        new.set("quat", "0 0 0 1")
                    body.append(new)
                else:
                    group.append(new)
    for side in SIDES:
        for axis, limit in zip(("x", "y", "yaw"), (240, 240, 48)):
            ET.SubElement(
                root.find("actuator"),
                "motor",
                name=side + "drive" + axis,
                joint=side + axis,
                ctrlrange=fmt((-limit, limit)),
                forcerange=fmt((-limit, limit)),
            )
    cargo = ET.SubElement(
        world, "body", name="cabinet", pos=fmt((0, START, H + 0.0902))
    )
    ET.SubElement(cargo, "freejoint", name="cabinet")
    ET.SubElement(
        cargo, "inertial", pos="0 0 0", mass="2.45", diaginertia=".023 .129 .136"
    )

    def solid(parent, name, pos, dims):
        ET.SubElement(
            parent,
            "geom",
            name=name,
            type="box",
            pos=fmt(pos),
            size=fmt(0.5 * A(dims)),
            group="3",
            mass="0",
            # A low-friction laminate on the cabinet bottom and receiving deck.
            friction=".34 .005 .0001"
            if name in ("shell", "target")
            else ".86 .005 .0001",
            solref=".013 1" if name in ("shell", "target") else ".006 1",
            contype="4" if name == "apron" else "1",
            conaffinity="1",
        )

    solid(cargo, "shell", (0, 0, 0), (0.772, 0.282, 0.18))
    for s, side in zip((-1, 1), SIDES):
        solid(cargo, side + "lug", (s * GRIP, 0, 0.115), (0.070, 0.042, 0.05))
        pivot, direction, _ = sensor(s)
        cam(
            bases[(s + 1) // 2],
            side + "cam",
            pivot + 0.062 * direction,
            pivot + direction,
            71,
        )
        # Lens mounted on the back of the moving hand, behind the fingertips.
        hand = world.find(".//body[@name='" + side + "hand']")
        cam(hand, side + "wrist", (-0.074, 0, 0.045), (0, 0, 0.119), 83)
        solid(hand, side + "sensor", (-0.064, 0, 0.026), (0.040, 0.037, 0.018))
        solid(hand, side + "bracket", (-0.039, 0, 0.017), (0.05, 0.025, 0.009))
    boxes = []
    for key in ITEMS[1:]:
        body = ET.SubElement(world, "body", name=key, pos=fmt((0, START, H + 0.081)))
        boxes.append(body)
        ET.SubElement(body, "freejoint", name=key)
        ET.SubElement(
            body,
            "inertial",
            pos="0 0 .004",
            mass=".48",
            diaginertia=".0022 .0031 .0031",
        )
        solid(body, key + "_box", (0, 0, 0), (0.216, 0.162, 0.162))
        solid(body, key + "_tab", (0, 0, 0.106), (0.070, 0.042, 0.050))
    for name, (x, y, w, l) in STANDS.items():
        solid(world, name, (x, y, H - 0.018), (w, l, 0.036))
    solid(world, "apron", (0, -3.30, -0.07), (16, 9.40, 0.14))
    from .dock_set import decorate

    decorate(root, world, bases, cargo, boxes, visual)
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def ik(m, idx, points):
    a = int(m.joint(SIDES[idx] + "joint1").qposadr[0])
    joint = slice(a, a + 7)
    side = SIDES[idx]
    bid = m.body(side + "hand").id
    d = mj.MjData(m)
    q = d.qpos[joint]
    q[:] = HOME[MODEL]
    R = np.diag([1.0, -1.0, -1.0] if idx == 0 else [-1.0, 1.0, -1.0])
    jac = np.zeros((6, m.nv))
    result = []
    for point in points:
        for it in range(90):
            mj.mj_kinematics(m, d)
            mj.mj_comPos(m, d)
            rot = np.empty(3)
            quat = np.empty(4)
            mj.mju_mat2Quat(quat, (R @ d.xmat[bid].reshape(3, 3).T).ravel())
            mj.mju_quat2Vel(rot, quat, 1.0)
            err = np.r_[point - d.xpos[bid], rot]
            if np.linalg.norm(err) < 1e-7:
                break
            mj.mj_jacBody(m, d, jac[:3], jac[3:], bid)
            J = jac[:, joint].copy()
            # Keep joint 3 at its home angle to avoid wrist flips near the outside picks.
            J[:, 2] = 0.0
            dq = J.T @ np.linalg.solve(J @ J.T + 1e-6 * np.eye(6), err)
            q[:] += dq * min(1, 0.20 / max(1e-8, np.max(abs(dq))))
        valid = m.jnt_limited[joint].astype(bool)
        if (
            it == 89
            or np.any(q[valid] < m.jnt_range[joint, 0][valid])
            or np.any(q[valid] > m.jnt_range[joint, 1][valid])
        ):
            raise ValueError((idx, point, err, q))
        result.append(q.copy())
    return A(result)

"""Construct an original rigid-body test fixture around a published R5a URDF."""

import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

import mujoco as mj

from env.layout import DECK, HEIGHT, SIDE, SLOTS, SWITCH, TABLE
from env.r5 import bench_path, kin


def tag(parent, kind, **kw):
    return ET.SubElement(
        parent,
        kind,
        {
            k: " ".join(map(str, x)) if isinstance(x, (tuple, list)) else str(x)
            for k, x in kw.items()
        },
    )


@lru_cache(maxsize=1)
def converted():
    p = bench_path() / "assets/r5/R5a"
    urdf = ET.parse(p / "urdf/R5a.urdf")
    for node in urdf.iter("mesh"):
        node.set("filename", Path(node.get("filename")).name)
    assets = {f.name: f.read_bytes() for f in (p / "meshes").glob("*.STL")}
    original = mj.MjModel.from_xml_string(
        ET.tostring(urdf.getroot(), encoding="unicode"), assets
    )
    with TemporaryDirectory() as tmp:
        file = Path(tmp) / "robot.xml"
        mj.mj_saveLastXML(str(file), original)
        return file.read_bytes(), assets


def box(parent, name, pos, sz, color, **kw):
    return tag(
        parent, "geom", name=name, type="box", pos=pos, size=sz, rgba=(*color, 1), **kw
    )


def build(L):
    raw, assets = converted()
    root = ET.fromstring(raw)
    world = root.find("worldbody")
    tag(
        root,
        "option",
        timestep=0.002,
        integrator="implicitfast",
        cone="elliptic",
        impratio=10,
        iterations=40,
        tolerance="1e-9",
    )
    default = tag(root, "default")
    tag(
        default,
        "geom",
        friction=(1.0, 0.003, 0.0001),
        solref=(0.006, 1),
        solimp=(0.93, 0.98, 0.001),
    )
    visual = tag(root, "visual")
    tag(visual, "global", offwidth=1280, offheight=720)
    tag(visual, "quality", shadowsize=4096)
    tag(visual, "map", znear=0.005, zfar=5)
    # Isolate the fixed base from link1 at their permanently overlapping rotary mount only.
    world.find("geom").set("contype", "2")
    world.find("geom").set("conaffinity", "2")
    for g in world.iter("geom"):
        if g.get("mesh") not in ("base_link", "link1"):
            g.set("conaffinity", "3")
    actuators = tag(root, "actuator")
    limits = {v.joint: v for v in kin().profile.operating_limits}
    for i in range(1, 9):
        name = "joint" + str(i)
        joint = world.find('.//joint[@name="' + name + '"]')
        bound = limits[name]
        joint.set("range", f"{bound.lower} {bound.upper}")
        joint.set("armature", ".008" if i <= 6 else ".002")
        force = bound.effort if i <= 6 else 4.0
        joint.set("actuatorfrcrange", f"{-force} {force}")
        body = world.find('.//body[@name="link' + str(i) + '"]')
        if i <= 6:
            body.set("gravcomp", "1")
        tag(
            actuators,
            "position",
            name="servo" + str(i),
            joint=name,
            kp=1500 if i <= 6 else 2000,
            kv=80 if i <= 6 else 40,
            forcerange=(-force, force),
            forcelimited="true",
        )
        if i < 7:
            continue
        # The full STL's convex hull includes the opposing gear rack inside the palm.
        # Preserve the visible mesh and use separate colliders for the mount, shank and pad.
        geom = body.find("geom")
        geom.set("contype", "0")
        geom.set("conaffinity", "0")
        sign = 1 if i == 7 else -1
        for kind, p, sz in [
            ("mount", (-0.004, -0.002 * sign, 0), (0.005, 0.013, 0.028)),
            ("shank", (0.024, -0.010 * sign, 0), (0.023, 0.005, 0.011)),
            ("neck", (0.048, -0.018 * sign, 0), (0.009, 0.004, 0.009)),
            ("pad", (0.0635, -0.023398 * sign, 0), (0.0075, 0.0015, 0.006)),
        ]:
            box(
                body,
                kind + str(i),
                p,
                sz,
                (0.05, 0.07, 0.08),
                group=3,
                conaffinity=3,
                friction=(1.2, 0.004, 0.0001),
                condim=4,
                priority=1,
            )
    box(
        world,
        "table",
        (0.24, 0, TABLE - 0.028),
        (0.58, 0.62, 0.028),
        (0.46, 0.32, 0.206),
    )
    box(world, "plinth", (0, 0, -0.005), (0.054, 0.054, 0.005), (0.22, 0.23, 0.24))
    teal = (0.08, 0.22, 0.21)
    box(world, "rail", (0.391, 0, TABLE + 0.003), (0.053, 0.219, 0.003), teal)
    for n, (x, y) in enumerate(SLOTS):
        box(
            world,
            "seat" + str(n),
            (x, y, DECK - 0.003),
            (0.026, 0.026, 0.003),
            (0.51, 0.55, 0.54),
        )
        for sign in (-1, 1):
            box(
                world,
                f"guide{n}_{sign}",
                (x + sign * 0.028, y, DECK),
                (0.002, 0.027, 0.006),
                teal,
            )
            box(
                world,
                f"stop{n}_{sign}",
                (x, y + sign * 0.028, DECK),
                (0.026, 0.002, 0.006),
                teal,
            )
    colors = {"Y": (0.99, 0.60, 0.06), "R": (0.78, 0.11, 0.09), "B": (0.08, 0.36, 0.80)}
    for i, ((x, y), hue) in enumerate(zip(L["sources"], L["colors"])):
        b = tag(world, "body", name=f"cup{i}", pos=(x, y, TABLE + HEIGHT / 2 + 0.0002))
        tag(b, "freejoint")
        box(
            b,
            f"portion{i}",
            (0, 0, 0),
            (SIDE / 2, SIDE / 2, HEIGHT / 2),
            colors[hue],
            mass=0.042,
        )
        for k, (a, c) in enumerate([(-0.009, -0.008), (0.008, -0.008), (0.001, 0.008)]):
            tag(
                b,
                "geom",
                type="sphere",
                name=f"fruit{i}_{k}",
                pos=(a, c, 0.028),
                size=0.0085,
                rgba=(*colors[hue], 1),
                mass=0.001,
            )
    box(world, "switch_base", (*SWITCH, 0.000), (0.034, 0.034, 0.010), teal)
    b = tag(world, "body", name="switch", pos=(*SWITCH, 0.022))
    tag(
        b,
        "joint",
        name="stroke",
        type="slide",
        axis=(0, 0, -1),
        range=(0, 0.008),
        stiffness=240,
        damping=4,
        limited="true",
    )
    tag(
        b,
        "geom",
        name="cap",
        type="cylinder",
        size=(0.024, 0.004),
        rgba=(0.91, 0.38, 0.08, 1),
        mass=0.018,
    )
    # Solid fixed reservoir outside the load area, with a steel foot and top.
    for name, z, r, h, c in [
        ("foot", 0.004, 0.087, 0.014, (0.095, 0.136, 0.15)),
        ("tank", 0.107, 0.078, 0.089, (0.09, 0.31, 0.30)),
        ("lid", 0.202, 0.082, 0.006, (0.62, 0.70, 0.70)),
        ("knob", 0.217, 0.021, 0.009, (0.13, 0.15, 0.16)),
    ]:
        tag(
            world,
            "geom",
            type="cylinder",
            name="urn_" + name,
            pos=(0.28, 0.356, z),
            size=(r, h),
            rgba=(*c, 1),
        )
    from env.appearance import dress

    assets = dict(assets)
    dress(root, assets, L)
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"), assets)

"""Construct an original rigid-body test fixture around a published arm model."""

import xml.etree.ElementTree as ET

import mujoco as mj

from env.layout import DECK, HEIGHT, SIDE, SLOTS, SWITCH, TABLE


def tag(parent, kind, **kw):
    return ET.SubElement(
        parent,
        kind,
        {
            k: " ".join(map(str, x)) if isinstance(x, (tuple, list)) else str(x)
            for k, x in kw.items()
        },
    )


def box(parent, name, pos, sz, color, **kw):
    return tag(
        parent, "geom", name=name, type="box", pos=pos, size=sz, rgba=(*color, 1), **kw
    )


def build(L):
    from env.arm import BASE, robot

    root, assets = robot()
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
    default = root.find("default")
    if default is None:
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
    box(
        world,
        "table",
        (0.11, 0, TABLE - 0.028),
        (0.72, 0.62, 0.028),
        (0.46, 0.32, 0.206),
    )
    box(world, "plinth", (BASE, 0, -0.005), (0.102, 0.102, 0.005), (0.22, 0.23, 0.24))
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
    # A retracting lid blocks insertion until the hand actually slides it.
    gate = tag(world, "body", name="shutter", pos=(0.391, 0, 0.014))
    tag(
        gate,
        "joint",
        name="travel",
        type="slide",
        axis=(1, 0, 0),
        range=(0, 0.076),
        limited="true",
        damping=14.0,
        frictionloss=0.8,
    )
    box(gate, "cover", (0, 0, 0), (0.032, 0.196, 0.003), teal, mass=0.125)
    box(
        gate,
        "handle",
        (-0.027, 0, 0.021),
        (0.006, 0.025, 0.018),
        (0.84, 0.55, 0.18),
        mass=0.03,
    )
    # A physical, friction-held recipe pointer. Its position is read again on MIX.
    pivot = (0.175, -0.21)
    tag(
        world,
        "geom",
        type="cylinder",
        pos=(*pivot, -0.003),
        size=(0.059, 0.007),
        rgba=(*teal, 1),
    )
    dial = tag(world, "body", name="selector", pos=(*pivot, 0.011))
    tag(
        dial,
        "joint",
        name="dial",
        type="hinge",
        axis=(0, 0, 1),
        range=(-0.67, 0.67),
        limited="true",
        damping=0.015,
        frictionloss=0.009,
        armature=0.00015,
    )
    box(
        dial,
        "lever",
        (0.024, 0, 0),
        (0.029, 0.007, 0.005),
        (0.8, 0.59, 0.26),
        mass=0.03,
    )
    tag(
        dial,
        "geom",
        name="knob",
        type="cylinder",
        pos=(0.048, 0, 0.021),
        size=(0.009, 0.016),
        mass=0.028,
        rgba=(0.77, 0.49, 0.18, 1),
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

    dress(root, assets, L)
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"), assets)

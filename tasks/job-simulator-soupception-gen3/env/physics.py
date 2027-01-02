"""A metered faucet, a shallow pot and five rigid, free bodies."""

import math
import xml.etree.ElementTree as ET

import mujoco as mj

from env.arm import box, button, robot_xml, vec
from env.layout import FLOOR, PARK, PARTS, POT, RADIUS, TAP, layout

NOZZLE = [
    ((0.718, -0.07, 0.01), (0.718, -0.07, 0.181), 0.008),
    ((0.718, -0.07, 0.181), (0.702, -0.07, 0.193), 0.008),
    ((0.702, -0.07, 0.193), (0.65, -0.07, 0.193), 0.008),
    ((0.65, -0.07, 0.193), (0.65, -0.07, 0.17), 0.009),
]


def pitcher(root, w):
    # A pitcher on a kitchen pouring aid. A rack on the carriage turns
    # its pivot. The only input is contact with the grip.
    carrier = ET.SubElement(w, "body", name="carriage", pos=".65 -.207 .015")
    ET.SubElement(
        carrier,
        "joint",
        name="pour_slide",
        type="slide",
        axis="-1 0 0",
        range="0 .136",
        damping="1.4",
        frictionloss=".4",
    )
    box(
        carrier,
        "pitcher_handle",
        (0, 0, 0.034),
        (0.015, 0.016, 0.022),
        0.036,
        (0.09, 0.31, 0.30),
    )
    box(
        carrier,
        "yoke",
        (0, 0.036, 0.005),
        (0.012, 0.039, 0.005),
        0.022,
        (0.5, 0.54, 0.55),
    )
    box(
        carrier,
        "cradle",
        (0, 0.067, 0.052),
        (0.008, 0.006, 0.048),
        0.017,
        (0.53, 0.57, 0.57),
    )
    box(
        carrier,
        "axle",
        (0, 0.087, 0.095),
        (0.006, 0.023, 0.006),
        0.009,
        (0.5, 0.54, 0.55),
    )
    cup = ET.SubElement(carrier, "body", name="cup", pos="0 .137 .095")
    ET.SubElement(
        cup,
        "joint",
        name="pour_tilt",
        type="hinge",
        axis="0 -1 0",
        range="0 1.62",
        damping=".002",
    )
    ET.SubElement(
        cup,
        "geom",
        type="cylinder",
        name="pitcher_shell",
        size=".029 .035",
        mass=".072",
        rgba="0 0 0 0",
    )
    ET.SubElement(
        root.find("equality"),
        "joint",
        joint1="pour_tilt",
        joint2="pour_slide",
        polycoef="0 11.6 0 0 0",
        solref=".008 1",
    )


def model(seed, visual=False):
    loose, plate = layout(seed)
    root = robot_xml(visual)
    w = root.find("worldbody")
    box(w, "counter", (0.255, 0, -0.027), (0.493, 0.728, 0.027))
    # Shelf for consumed items and the two outputs before their recipe event.
    box(w, "storage", (-0.30, 0, -0.625), (0.11, 0.46, 0.025))
    for i, name in enumerate(PARTS):
        p = [*loose[i], 0.0001] if i < 3 else [*PARK[i], -0.5999]
        b = ET.SubElement(w, "body", name=name, pos=vec(p))
        ET.SubElement(b, "freejoint")
        box(b, name + "_base", [0, 0, 0.012], [0.020, 0.020, 0.012], 0.035)
        box(b, name + "_grip", [0, 0, 0.045], [0.017, 0.018, 0.021], 0.025)
    ET.SubElement(
        w,
        "geom",
        name="floor",
        type="cylinder",
        size=vec([RADIUS, 0.015]),
        pos=vec([*POT, FLOOR - 0.015]),
        solref=".006 1",
    )
    for i in range(24):
        t = math.tau * i / 24
        x = POT[0] + RADIUS * math.cos(t)
        y = POT[1] + RADIUS * math.sin(t)
        wall = box(w, f"wall{i}", [x, y, FLOOR + 0.018], [0.0028, 0.015, 0.019])
        wall.set("euler", vec([0, 0, t]))
    ET.SubElement(
        w,
        "geom",
        name="plate",
        type="cylinder",
        size=".077 .002",
        pos=vec([*plate, 0.002]),
        solref=".006 1",
    )
    # Rigid keep-out geometry for the faucet and pipe, identical to the display.
    for i, (a, b, radius) in enumerate(NOZZLE):
        ET.SubElement(
            w,
            "geom",
            name=f"faucet{i}",
            type="capsule",
            fromto=vec((*a, *b)),
            size=str(radius),
            rgba="0 0 0 0",
        )
    from env.controls import install

    pitcher(root, w)
    install(w)
    button(w, TAP)
    files = {}
    if visual:
        from env.appearance import dress

        files = dress(root, plate)
    return mj.MjModel.from_xml_string(
        ET.tostring(root, encoding="unicode"), assets=files
    )


def transform(d, consumed, output):
    """The single rule that swaps food for a soup can. No transfer by the policy."""
    for i in (*consumed, output):
        joint = d.model.body(PARTS[i]).jntadr[0]
        address = d.model.jnt_qposadr[joint]
        velocity = d.model.jnt_dofadr[joint]
        pos = (*POT, FLOOR + 0.0002) if i == output else (*PARK[i], -0.5999)
        d.qpos[address : address + 7] = (*pos, 1, 0, 0, 0)
        d.qvel[velocity : velocity + 6] = 0.0

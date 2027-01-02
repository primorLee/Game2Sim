"""A metered faucet, a shallow pot and five rigid, free bodies."""

import math
import xml.etree.ElementTree as ET

import mujoco as mj

from env.arm import box, button, robot_xml, vec
from env.layout import FLOOR, PARK, PARTS, POT, RADIUS, TAP, layout

NOZZLE = [
    ((0.592, -0.184, 0.015), (0.592, -0.184, 0.098), 0.009),
    ((0.592, -0.184, 0.098), (0.587, -0.177, 0.114), 0.009),
    ((0.587, -0.177, 0.114), (0.572, -0.163, 0.120), 0.009),
    ((0.572, -0.163, 0.120), (0.517, -0.090, 0.120), 0.009),
    ((0.517, -0.090, 0.120), (0.514, -0.082, 0.104), 0.009),
    ((0.514, -0.082, 0.104), (0.514, -0.082, 0.098), 0.012),
]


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

    install(w)
    button(w, TAP)
    files = {}
    if visual:
        from env.appearance import dress

        files = dress(root, plate)
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"), assets=files)


def transform(d, consumed, output):
    """The single rule that swaps food for a soup can. No transfer by the policy."""
    for i in (*consumed, output):
        joint = d.model.body(PARTS[i]).jntadr[0]
        address = d.model.jnt_qposadr[joint]
        velocity = d.model.jnt_dofadr[joint]
        pos = (*POT, FLOOR + 0.0002) if i == output else (*PARK[i], -0.5999)
        d.qpos[address : address + 7] = (*pos, 1, 0, 0, 0)
        d.qvel[velocity : velocity + 6] = 0.0

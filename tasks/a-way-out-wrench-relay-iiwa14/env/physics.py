"""Two mechanical arms, one set of collision meshes, a sliding bin and a loose tool."""

import xml.etree.ElementTree as ET
from copy import deepcopy

import mujoco as mj

from env.arm import box, robot_xml, vec
from env.layout import BASE, BIN_X, GRIP, LANE, layout


def pair(visual=False):
    root = robot_xml(visual)
    world = root.find("worldbody")
    first = world.find("body")
    first.set("pos", vec((-BASE, 0, 0.36)))
    second = deepcopy(first)
    second.set("pos", vec((BASE, 0, 0.36)))
    second.set("quat", "0 0 0 1")

    def rename(node):
        for e in node.iter():
            for attr in (
                "name",
                "joint",
                "joint1",
                "joint2",
                "body1",
                "body2",
                "tendon",
            ):
                if attr in e.attrib:
                    e.set(attr, "B_" + e.get(attr))

    rename(second)
    world.append(second)
    for section in ("tendon", "actuator", "contact", "equality"):
        parent = root.find(section)
        for node in list(parent):
            copy = deepcopy(node)
            rename(copy)
            parent.append(copy)
    return root


def model(seed, visual=False):
    sign, start, tray = layout(seed)
    root = pair(visual)
    w = root.find("worldbody")
    box(w, "worktop", (0, 0, -0.028), (0.85, 0.52, 0.028))
    box(w, "tray", (*tray, 0.002), (0.208, 0.073, 0.002))
    for i, (y, width) in enumerate(((0, 0.035), (0.304, 0.010), (-0.304, 0.010))):
        box(w, "divider" + str(i), (0, y, 0.119), (0.012, width, 0.119))
    box(w, "sill", (0, 0, 0.026), (0.058, 0.313, 0.026))
    box(w, "lintel", (0, 0, 0.225), (0.009, 0.313, 0.016))
    for side in (-1, 1):
        for j, delta in enumerate((-0.094, -0.079, 0.079, 0.094)):
            ET.SubElement(
                w,
                "geom",
                type="capsule",
                name=f"bar{side}_{j}",
                fromto=vec((0, LANE * side + delta, 0.055, 0, LANE * side + delta, 0.214)),
                size=".004",
                rgba="0 0 0 0",
            )
    b = ET.SubElement(w, "body", name="cart", pos=vec([BIN_X, sign * LANE, 0.099]))
    ET.SubElement(
        b,
        "joint",
        name="slide",
        type="slide",
        axis=vec([0, sign, 0]),
        range="0 .255",
        damping="3",
        frictionloss=".55",
    )
    box(b, "bin", (0, 0, 0), (0.080, 0.080, 0.093), 0.36)
    tool = ET.SubElement(w, "body", name="wrench", pos=vec([*start, 0.0001]))
    ET.SubElement(tool, "freejoint", name="tool_pose")
    box(tool, "shank", (0, 0, 0.006), (0.151, 0.015, 0.006), 0.012)
    for key, x in (("west", -GRIP), ("east", GRIP)):
        box(tool, key, (x, 0, 0.035), (0.026, 0.019, 0.023), 0.014)
    # Lightweight replica with a ring end and a fork end.
    ET.SubElement(
        tool,
        "geom",
        name="ring_proxy",
        type="cylinder",
        pos="-.174 0 .007",
        size=".026 .006",
        mass=".001",
    )
    for k in (-1, 1):
        box(
            tool,
            "fork" + str(k),
            (0.172, k * 0.023, 0.007),
            (0.024, 0.008, 0.006),
            0.0005,
        )
    # A sliding shutter on the workshop side, parked by dry friction.
    grille = ET.SubElement(w, "body", name="grille", pos=vec([-0.026, sign * LANE, 0.132]))
    ET.SubElement(
        grille,
        "joint",
        name="shutter",
        type="slide",
        axis=vec([0, sign, 0]),
        range="0 .260",
        damping="1.0",
        frictionloss=".3",
    )
    box(grille, "screen", (0, 0, 0), (0.006, 0.115, 0.077), 0.035, (0.22, 0.27, 0.27))
    box(grille, "bracket", (-0.096, 0, -0.005), (0.097, 0.009, 0.006), 0.012, (0.52, 0.58, 0.59))
    box(
        grille, "grille_handle", (-0.190, 0, 0.024), (0.016, 0.016, 0.022), 0.018, (0.81, 0.4, 0.11)
    )
    files = {}
    if visual:
        from env.appearance import dress

        files = dress(root, sign, tray)
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"), assets=files)

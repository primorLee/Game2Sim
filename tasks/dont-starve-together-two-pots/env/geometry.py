"""Collision shapes, all in SI units. No cosmetic shape controls scoring."""

from xml.etree import ElementTree as ET

from env import layout
from env.arm import base_xml, compile_robot, numbers


def box(parent, name, pos, half, **kw):
    return ET.SubElement(
        parent,
        "geom",
        name=name,
        type="box",
        pos=numbers(pos),
        size=numbers(half),
        solref=".006 1",
        friction=".85 .003 .0001",
        **kw,
    )


def make(setup, dt):
    xml, world = base_xml(dt)
    box(world, "table", (0.35, 0, -0.023), (0.59, 0.60, 0.023))
    front, back = setup["sources"][0], setup["sources"][-1]
    center = [0.5 * (lo + hi) for lo, hi in zip(front, back)]
    hx = 0.13
    box(world, "cutting_board", (*center[:2], center[2] / 2), (hx, 0.197, center[2] / 2))
    n, pitch = layout.ROWS, layout.PITCH
    span = pitch * n / 2
    for tray, (x, y, z) in enumerate(setup["trays"]):
        box(world, f"bed{tray}", (x, y, z / 2), (span + 0.007, span + 0.007, z / 2))
        for line in range(n + 1):
            offset = (line - n / 2) * pitch
            box(world, f"rim_x{tray}_{line}", (x + offset, y, z + 0.004), (0.0028, span + 0.0028, 0.004))
            box(world, f"rim_y{tray}_{line}", (x, y + offset, z + 0.004), (span + 0.0028, 0.0028, 0.004))
        box(world, f"console{tray}", (x, y + 0.135, 0.021), (0.101, 0.036, 0.021))
    for i, (x, y, top) in enumerate(setup["buttons"]):
        ET.SubElement(
            world,
            "geom",
            name=f"socket{i}",
            type="cylinder",
            pos=numbers([x, y, (top - 0.026) / 2]),
            size=numbers([0.037, (top - 0.026) / 2]),
        )
        body = ET.SubElement(
            world, "body", name=f"switch{i}", pos=numbers([x, y, top - 0.006]), gravcomp="1"
        )
        ET.SubElement(
            body,
            "joint",
            name=f"stroke{i}",
            type="slide",
            axis="0 0 -1",
            range="0 .010",
            stiffness="520",
            damping="6",
            solreflimit=".004 1",
        )
        ET.SubElement(
            body,
            "geom",
            name=f"button{i}",
            type="cylinder",
            size=".019 .006",
            mass=".035",
            solref=".004 1",
        )
    for i, (kind, (x, y, floor)) in enumerate(zip(setup["stock"], setup["sources"])):
        half = layout.HEIGHT / 2
        obj = ET.SubElement(world, "body", name=f"object{i}", pos=numbers([x, y, floor + half]))
        ET.SubElement(obj, "freejoint")
        box(obj, f"grip{i}", (0, 0, 0), (0.022, 0.022, half), mass=str(layout.MASSES[kind]))
    return compile_robot(xml)

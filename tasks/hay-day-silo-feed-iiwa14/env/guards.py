"""Passive safety covers. Travel follows contact, with no actuator or reset command."""

import xml.etree.ElementTree as ET

from env.layout import BUTTON, SCALE


def guards(world, box, vec):
    for name, (x, y), direction in (("shutter", SCALE, 1), ("latch", BUTTON, -1)):
        for side in (-1, 1):
            center = x + direction * 0.065
            box(
                world,
                name + str(side) + "foot",
                (center, y + side * 0.054, 0.035),
                (0.115, 0.003, 0.035),
                ".22 .28 .29",
            )
            box(
                world,
                name + str(side) + "guide",
                (center, y + side * 0.054, 0.074),
                (0.115, 0.003, 0.004),
                ".61 .64 .65",
            )
        lid = ET.SubElement(world, "body", name=name, pos=vec((x, y, 0.083)))
        ET.SubElement(
            lid,
            "joint",
            name=name,
            type="slide",
            axis=vec((direction, 0, 0)),
            range="0 .144",
            damping="4",
            frictionloss=".6",
        )
        box(
            lid,
            name + "plate",
            (0, 0, 0),
            (0.049, 0.057, 0.004),
            ".12 .32 .33",
            mass=".15",
        )
        box(
            lid,
            name + "bar",
            (0, 0, 0.027),
            (0.008, 0.043, 0.023),
            ".94 .49 .09",
            mass=".065",
        )
        box(
            lid,
            name + "trim",
            (0, 0, 0.051),
            (0.009, 0.044, 0.002),
            ".29 .22 .17",
            mass=".01",
        )


def prepare(s):
    s.grip = 0
    for name, (x, y), sign, verb in (
        ("shutter", SCALE, 1, "push"),
        ("latch", BUTTON, -1, "pull"),
    ):
        if s.d.joint(name).qpos[0] >= 0.11:
            continue
        start = (x - sign * 0.056, y)
        end = (x + sign * 0.114, y)
        s.move(start, 0.206, 0.83, "approach_cover")
        s.move(start, 0.119, 0.52, "engage")
        s.move(end, 0.119, 1.05, verb)
        s.move(end, 0.206, 0.52, "clear_cover")

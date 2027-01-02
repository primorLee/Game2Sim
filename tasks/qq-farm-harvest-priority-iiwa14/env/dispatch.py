"""A spring-loaded dispatch key on a fixed pedestal at the head of the row."""

import xml.etree.ElementTree as ET

from env.compliance import EXTERNAL
from env.layout import OFFSET, START, X, Z


def dispatch(world, box, vec):
    x, y = X, START - OFFSET
    top = Z + 0.184
    box(world, (x, y, top / 2), (0.047, 0.065, top / 2), ".13 .28 .28", name="post")
    box(world, (x, y, top + 0.004), (0.054, 0.072, 0.004), ".92 .52 .09", name="bezel")
    key = ET.SubElement(world, "body", name="dispatch", pos=vec((x, y, top + 0.030)))
    ET.SubElement(
        key,
        "joint",
        name="dispatch",
        type="slide",
        axis="0 0 -1",
        range="0 .016",
        stiffness="360",
        damping="6",
    )
    box(
        key, (0, 0, 0), (0.05, 0.06, 0.006), ".12 .65 .37", mass=".06", name="start_key"
    )

    # Guided safety slide. The hand pushes the raised edge before pressing the key.
    for side in (-1, 1):
        box(
            world,
            (x + side * 0.089, y - 0.064, Z + 0.210),
            (0.004, 0.128, 0.018),
            ".39 .46 .45",
            name=f"guide{side}",
        )
    # The guided carriage and world fixtures cannot move into each other.
    # Keep both touchable by hand, key, guard and fruit.
    for geom in world.findall("geom"):
        if geom.get("name") in ("bezel", "post", "guide-1", "guide1"):
            geom.attrib.update(contype="0", conaffinity=str(EXTERNAL))
    shield = ET.SubElement(world, "body", name="shield", pos=vec((x, y, Z + 0.230)))
    ET.SubElement(
        shield,
        "joint",
        name="shield",
        type="slide",
        axis="0 -1 0",
        range="0 .152",
        frictionloss=".8",
        damping="4",
    )
    box(
        shield,
        (0, 0, 0),
        (0.084, 0.045, 0.003),
        ".08 .31 .32",
        name="guard_panel",
        mass=".095",
    )
    box(
        shield,
        (0, 0.031, 0.026),
        (0.054, 0.007, 0.023),
        ".91 .47 .05",
        name="guard_handle",
        mass=".06",
    )

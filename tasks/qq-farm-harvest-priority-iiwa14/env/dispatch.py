"""A spring-loaded dispatch key on a fixed pedestal at the head of the row."""

import xml.etree.ElementTree as ET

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

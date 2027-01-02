"""Contact surfaces for an electronic dice key, nine hinged selectors and a drawbar."""

import xml.etree.ElementTree as ET
from functools import lru_cache

import mujoco as mj

from env.layout import CLOSED, DECK, KEY, OPEN, PIVOT, SLIDER, STEP, lane
from env.robot import assembly


def vec(v):
    return " ".join(str(k) for k in v)


@lru_cache(maxsize=2)
def model(order):
    p = assembly()
    p.find("option").attrib.update(timestep=str(STEP), cone="elliptic", impratio="10")
    w = p.find("worldbody")
    ET.SubElement(
        w, "geom", name="surface", type="box", size=".19 .273 .013", pos=".47 0 .013"
    )
    ET.SubElement(
        w, "geom", name="table", type="box", size=".85 .94 .045", pos=".31 0 -.045"
    )
    key = ET.SubElement(w, "body", name="key", pos=vec((*KEY, DECK + 0.017)))
    ET.SubElement(
        key,
        "joint",
        type="slide",
        name="spring",
        axis="0 0 -1",
        stiffness="450",
        damping="6",
        range="0 .012",
    )
    ET.SubElement(
        key,
        "geom",
        name="cap",
        type="cylinder",
        size=".027 .006",
        mass=".04",
        rgba=".82 .23 .065 1",
        solref=".004 1",
    )
    bar = ET.SubElement(w, "body", name="bar", pos=vec((SLIDER, 0, 0.064)))
    ET.SubElement(
        bar,
        "joint",
        type="slide",
        name="draw",
        axis="-1 0 0",
        stiffness="35",
        damping="2.8",
        range="0 .06",
    )
    ET.SubElement(
        bar,
        "geom",
        name="handle",
        type="capsule",
        size=".009 .036",
        euler="1.570796 0 0",
        mass=".065",
        rgba=".73 .38 .13 1",
        solref=".004 1",
    )
    for sign in (-1, 1):
        ET.SubElement(
            bar,
            "geom",
            type="cylinder",
            size=".005 .017",
            pos=vec((0, 0.033 * sign, -0.019)),
            mass=".008",
            rgba=".64 .4 .22 1",
        )
    for n in range(1, 10):
        tile = ET.SubElement(
            w, "body", name=f"tile{n}", pos=vec((PIVOT, lane(n, order), 0.034))
        )
        ET.SubElement(
            tile,
            "joint",
            type="hinge",
            name=f"hinge{n}",
            axis="0 1 0",
            range=vec((OPEN, CLOSED)),
            damping=".0012",
            solreflimit=".004 1",
        )
        ET.SubElement(
            tile,
            "geom",
            name=f"piece{n}",
            type="box",
            pos="-.036 0 0",
            size=".035 .021 .006",
            mass=".035",
            priority="1",
            friction=".3 .003 .0001",
            solref=".004 1",
        )
    from env.decor import decorate

    decorate(p)
    # Use the two visible mounting meshes for contact. The stock shoulder
    # capsule extends inside the fixed flange at their common bearing.
    for geom in w.findall("./body[@name='base']/geom"):
        geom.attrib.update(contype="1", conaffinity="1")
    if p.find("contact") is None:
        ET.SubElement(p, "contact")
    ET.SubElement(p.find("contact"), "exclude", body1="base", body2="shoulder_link")
    return mj.MjModel.from_xml_string(ET.tostring(p, encoding="unicode"))

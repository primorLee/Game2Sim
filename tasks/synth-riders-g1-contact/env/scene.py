"""Layout v1, pure Python so the scan can run without MuJoCo."""

from random import Random
import xml.etree.ElementTree as ET
from env.rules import sequence

PADS = ("left", "right", "center")


def layout(seed):
    r = Random(73_001 + seed)
    return {
        key: [
            round(x + r.uniform(-0.006, 0.006), 3),
            round(y + r.uniform(-0.012, 0.012), 3),
            round(z + r.uniform(-0.018, 0.018), 3),
        ]
        for key, x, y, z in [
            ("left", 0.482, 0.18, 0.985),
            ("right", 0.482, -0.18, 0.985),
            ("center", 0.45, 0, 0.957),
        ]
    }


def describe(seed):
    pads = layout(seed)
    gap = min(abs(pads[k][1] - pads["center"][1]) for k in PADS[:2]) - 0.134
    problems = []
    if gap < 0.01:
        problems.append("switches overlap or lack separation")
    for name, (x, y, z) in pads.items():
        if x > 0.49 or x < 0.44 or abs(y) > 0.2 or not 0.93 <= z <= 1.01:
            problems.append(f"{name} outside calibrated region")
    return dict(
        objects=3,
        gap_m=round(gap, 3),
        problems=problems,
        layout=dict(version=1, pads=pads, cues=[c.__dict__ for c in sequence(seed)]),
    )


def station(seed):
    from env.body import robot_xml

    xml = robot_xml()
    world = xml.find("worldbody")
    for name, (x, y, z) in layout(seed).items():
        pad = ET.SubElement(world, "body", name=name, pos=f"{x} {y} {z}")
        ET.SubElement(
            pad,
            "joint",
            type="slide",
            name=name,
            axis="1 0 0",
            range="0 .13",
            stiffness="22",
            damping="1.7",
        )
        ET.SubElement(
            pad,
            "geom",
            type="box",
            name=name,
            size=".012 .067 .082",
            mass=".075",
            rgba=".3 .4 .5 1",
        )
    torso = world.find(".//body[@name='torso_link']")
    ET.SubElement(
        torso,
        "camera",
        name="eyes",
        pos=".093 0 .44",
        xyaxes="0 -1 0 .56 0 .83",
        fovy="78",
    )
    ET.SubElement(
        world,
        "camera",
        name="overview",
        pos="1.85 -2 1.55",
        xyaxes=".76 .65 0 -.17 .2 .97",
        fovy="37",
    )
    return xml

"""Build the published arm and its physical end effector in one MJCF tree."""

import xml.etree.ElementTree as ET
from pathlib import Path

from env.variant import ROBOT

ROOT = Path(__file__).resolve().parents[1]
ARMS = {
    "panda": ("franka_emika_panda", "panda.xml"),
    "ur5e": ("universal_robots_ur5e", "ur5e.xml"),
    "iiwa": ("kuka_iiwa_14", "iiwa14.xml"),
}
DOF = 6 if ROBOT == "ur5e" else 7
DEX = ROBOT == "iiwa"
PALM = "palm" if DEX else "hand"
TIPS = ("mf_distal", "mf_tip") if DEX else ("left_finger", "right_finger")
# Point with the middle digit. Flex the adjacent digits away from the row.
POSTURE = (
    [0, 1.42, 1.50, 0.85, 0, 0, 0, 0, 0, 1.42, 1.50, 0.85, 0.52, 0.25, 0.34, 0.48]
    if DEX
    else [0.002, 0.002]
)
OFFSET = 0.1505 if DEX else 0.1114


def read(folder, filename):
    root = ROOT / "downloads" / folder
    p = ET.parse(root / filename).getroot()
    p.find("compiler").attrib.pop("meshdir", None)
    for mesh in p.findall("./asset/mesh"):
        mesh.set("file", str(root / "assets" / mesh.get("file")))
    return p


def attach(p, source, hand):
    # Namespace defaults and materials so both source descriptions keep their own settings.
    materials = {mat.get("name") for mat in source.findall("./asset/material")}
    for node in source.iter():
        for attr in ("class", "childclass"):
            if attr in node.attrib:
                node.set(attr, "grip_" + node.get(attr))
        if node.get("material") in materials:
            node.set("material", "grip_" + node.get("material"))
    for mat in source.findall("./asset/material"):
        mat.set("name", "grip_" + mat.get("name"))
    p.find("default").extend(source.find("default"))
    for asset in source.find("asset"):
        if (
            not DEX
            and asset.tag == "mesh"
            and not Path(asset.get("file")).stem.startswith(("hand", "finger"))
        ):
            continue
        p.find("asset").append(asset)
    site = p.find(".//site[@name='attachment_site']")
    link = p.find(".//body[@name='link7']" if DEX else ".//body[@name='wrist_3_link']")
    if DEX:
        hand.attrib.update(pos="0 0 .14", quat="1 0 0 0")
        if p.find("contact") is None:
            ET.SubElement(p, "contact")
        p.find("contact").extend(source.find("contact"))
        for a in source.find("actuator"):
            a.attrib.update(kp="25", kv=".24", forcerange="-.65 .65")
        p.find("actuator").extend(source.find("actuator"))
        for a, limit in zip(
            p.findall("./actuator/general"), (200, 200, 100, 100, 60, 30, 30)
        ):
            a.set("forcerange", f"-{limit} {limit}")
    else:
        hand.attrib.update(
            pos=site.get("pos"), quat=site.get("quat"), childclass="grip_panda"
        )
        for tag in ("tendon", "equality"):
            p.append(source.find(tag))
        p.find("actuator").append(source.find("./actuator/general[@name='actuator8']"))
    link.append(hand)


def assembly():
    p = read(*ARMS[ROBOT])
    p.remove(p.find("keyframe"))
    if DEX:
        p.find("./worldbody/body").set("pos", "-.135 0 0")
        h = read("wonik_allegro", "right_hand.xml")
        attach(p, h, h.find("./worldbody/body"))
    elif ROBOT == "ur5e":
        p.find("./worldbody/body").set("quat", "1 0 0 0")
        h = read(*ARMS["panda"])
        attach(p, h, h.find(".//body[@name='hand']"))
    return p

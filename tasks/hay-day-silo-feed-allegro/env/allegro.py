"""Wonik Allegro V3 right hand on a Panda wrist, using the Menagerie joints and meshes."""

from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

# Joint targets for spread and tripod pinch. Solved offline in the palm frame
# at x=93 mm, y=24 mm, with a 27.6 mm separation between index and middle.
OPEN = np.array(
    [
        -0.12013,
        0.72157,
        0.29723,
        1.07079,
        0.10934,
        0.72756,
        0.30157,
        1.0986,
        0,
        0.18,
        1.37,
        1.15,
        1.03642,
        0.88934,
        0.40254,
        1.33941,
    ]
)
CLOSE = np.array(
    [
        -0.10155,
        0.81873,
        0.4195,
        1.24905,
        0.10928,
        0.82726,
        0.4343,
        1.24792,
        0,
        0.18,
        1.37,
        1.15,
        1.19555,
        0.52109,
        0.51691,
        1.00983,
    ]
)


def mount(root):
    path = Path(__file__).resolve().parents[1] / "downloads" / "wonik_allegro"
    source = ET.parse(path / "right_hand.xml").getroot()
    # Isolate the two Menagerie default trees and duplicate material names.
    for node in source.iter():
        for k in ("class", "childclass", "material"):
            if k in node.attrib:
                node.set(k, "av3_" + node.get(k))
    for mat in source.findall("asset/material"):
        mat.set("name", "av3_" + mat.get("name"))
    for mesh in source.findall("asset/mesh"):
        mesh.set("file", (path / "assets" / mesh.get("file")).as_posix())
    root.find("asset").extend(source.find("asset"))
    root.find("default").extend(source.find("default"))
    root.find("contact").extend(source.find("contact"))
    root.remove(root.find("tendon"))
    root.find("equality").remove(root.find("equality/joint"))
    acts = root.find("actuator")
    acts.remove(acts.find("general[@name='actuator8']"))
    for servo in source.find("actuator"):
        servo.attrib.update(kp="14", kv=".10", forcerange="-.42 .42")
        acts.append(servo)
    hand = root.find(".//body[@name='hand']")
    for child in list(hand):
        if child.tag in {"geom", "inertial", "body"}:
            hand.remove(child)
    # Rigid flange adapter. The palm normal points along tool Z.
    ET.SubElement(
        hand,
        "geom",
        type="cylinder",
        pos="0 0 .0065",
        size=".032 .0065",
        mass=".06",
        rgba=".22 .25 .26 1",
    )
    palm = source.find("worldbody/body")
    palm.attrib.update(pos="0 -.046 .043", quat=".5 -.5 -.5 -.5")
    for j in palm.iter("joint"):
        j.set("armature", ".0002")
    for g in palm.iter("geom"):
        if "collision" in g.get("class", ""):
            g.attrib.update(friction="1.3 .004 .0002", condim="4", solref=".005 1")
    hand.append(palm)
    hand.find("site[@name='tcp']").set("pos", ".024 -.032 .136")
    cam = hand.find("camera[@name='wrist']")
    if cam is not None:
        cam.attrib.update(pos="-.137 -.032 .06", xyaxes="0 1 0 .51 0 -.86")
    return hand


class Fingers:
    """Thumb opposition is needed for grasp credit. Every digit blocks release."""

    def __init__(self, model):
        self.thumb = set()
        self.other = set()
        for i in range(model.nbody):
            name = model.body(i).name
            if name.startswith("th_"):
                self.thumb.add(i)
            if name.startswith(("ff_", "mf_", "rf_")):
                self.other.add(i)
        self.all = (
            self.thumb | self.other | {model.body("palm").id, model.body("hand").id}
        )

    def grips(self, hits):
        return bool(self.thumb & hits and self.other & hits)

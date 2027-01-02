"""Adapter for a published seven-axis arm and the common Panda Hand."""

import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

MODEL = "iiwa14"
NAMES = {"panda": "Franka Panda", "iiwa14": "KUKA LBR iiwa 14", "gen3": "Kinova Gen3"}
HOME = {
    "panda": [0, -0.30, 0, -2.20, 0, 1.90, 0.785398],
    "iiwa14": [0, 0.35, 0, -1.90, 0, 0.89, 0],
    "gen3": [0, 0.59, 3.14159265, -1.54, -3.14159265, 1.01, 3.14159265],
}
SPEED = {
    "panda": [2.175] * 4 + [2.61] * 3,
    "iiwa14": np.radians([85, 85, 100, 75, 130, 135, 135]),
    "gen3": [1.39] * 4 + [1.22] * 3,
}


def assembly():
    folder = Path(__file__).resolve().parents[1] / "downloads"
    panda = folder / "franka_emika_panda"
    root = ET.parse(panda / "panda.xml").getroot()
    root.find("compiler").set("meshdir", str(panda / "assets"))
    root.remove(root.find("keyframe"))
    if MODEL == "panda":
        return root
    kuka = MODEL == "iiwa14"
    directory = folder / ("kuka_iiwa_14" if kuka else "kinova_gen3")
    replacement = ET.parse(directory / (MODEL + ".xml")).getroot()
    # Retain only the hand, its finger tendon, masks and servo from the Panda.
    world = root.find("worldbody")
    hand = world.find(".//body[@name='hand']")
    hand.set("childclass", "panda")
    world.remove(world.find("body"))
    assets = root.find("asset")
    for mesh in assets.findall("mesh"):
        if not mesh.get("file").startswith(("hand", "finger")):
            assets.remove(mesh)
    # Keep the arm's native collision proxies and inertias, isolating default classes.
    for elem in replacement.iter():
        for att in ("class", "childclass", "material"):
            if att in elem.attrib:
                elem.set(att, "arm_" + elem.get(att))
        if elem.tag == "material" and "name" in elem.attrib:
            elem.set("name", "arm_" + elem.get("name"))
    for node in replacement.find("default").findall("default"):
        root.find("default").append(node)
    for node in replacement.find("asset"):
        if node.tag == "mesh":
            node.set("file", str(directory / "assets" / node.get("file")))
        assets.append(node)
    body = replacement.find("worldbody/body")
    world.append(body)
    mount = body.find(".//body[@name='" + ("link7" if kuka else "bracelet_link") + "']")
    hand.set("pos", "0 0 .045" if kuka else "0 0 -.061525")
    for onboard in mount.findall("camera"):
        mount.remove(onboard)
    hand.set("quat", "0 0 0 1" if kuka else "0 1 0 0")
    mount.append(hand)
    group = root.find("contact")
    group.clear()
    group.extend(replacement.find("contact"))
    motors = root.find("actuator")
    grip = motors[-1]
    motors.clear()
    limits = [120, 120, 80, 80, 30, 20, 20] if kuka else [39] * 4 + [9] * 3
    for i, joint in enumerate(body.iter("joint")):
        if i >= 7:
            break
        key = "joint" + str(i + 1)
        joint.set("name", key)
        joint.set("armature", "0.1")
        joint.set("damping", "1")
        tor = limits[i]
        limits_q = joint.get("range", "-6.28319 6.28319")
        if kuka:
            r = [2.96706, 2.0944, 2.96706, 2.0944, 2.96706, 2.0944, 3.05433][i]
            limits_q = f"{-r} {r}"
        gain = (4500, 4500, 3500, 3500, 2000, 2000, 2000)[i]
        ET.SubElement(
            motors,
            "general",
            name="actuator" + str(i + 1),
            joint=key,
            gaintype="fixed",
            biastype="affine",
            ctrlrange=limits_q,
            gainprm=str(gain),
            biasprm=f"0 {-gain} {-gain / 10}",
            forcerange=f"{-tor} {tor}",
        )
    motors.append(grip)
    return root

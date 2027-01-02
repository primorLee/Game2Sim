"""Mount the Menagerie Panda parallel hand on the published kuka_iiwa_14 flange."""

import xml.etree.ElementTree as ET
from pathlib import Path


def install(root, directory):
    folder = directory.parent / "kuka_iiwa_14"
    source = ET.parse(folder / "iiwa14.xml").getroot()
    world = root.find("worldbody")
    hand = world.find(".//body[@name='hand']")
    world.remove(world.find("body"))
    hand.set("childclass", "panda")
    # Keep just the hand meshes from the Panda file.
    assets = root.find("asset")
    used = {g.get("mesh") for g in hand.iter("geom")}
    for mesh in assets.findall("mesh"):
        if mesh.get("name", Path(mesh.get("file")).stem) not in used:
            assets.remove(mesh)
    for node in source.iter():
        for attr in ("class", "childclass", "material"):
            if attr in node.attrib:
                node.set(attr, "arm_" + node.get(attr))
    for item in source.find("asset"):
        if item.tag == "mesh":
            item.set("file", (folder / "assets" / item.get("file")).as_posix())
        if item.tag == "material":
            item.set("name", "arm_" + item.get("name"))
        assets.append(item)
    root.find("default").extend(source.find("default"))
    arm = source.find("worldbody/body")
    flange = arm.find(".//site[@name='attachment_site']/..")
    hand.set("pos", flange.find("site[@name='attachment_site']").get("pos"))
    flange.append(hand)
    arm.set("pos", "-.16 0 0")
    world.append(arm)
    root.remove(root.find("contact"))
    root.append(source.find("contact"))
    actuators = root.find("actuator")
    grip = actuators[-1]
    actuators.clear()
    actuators.extend(source.find("actuator"))
    actuators.append(grip)
    # Conservative torque caps and joint damping for the iiwa position servo.
    for drive, cap, kp in zip(
        list(actuators)[:7],
        (176, 176, 110, 110, 100, 40, 40),
        (4500, 4500, 3500, 3500, 2000, 2000, 2000),
    ):
        drive.attrib.update(
            forcerange=f"-{cap} {cap}", gainprm=str(kp), biasprm=f"0 -{kp} -{kp / 11}"
        )
    for joint in arm.iter("joint"):
        if joint.get("name", "").startswith("joint"):
            joint.attrib.update(armature=".08", damping=".25")

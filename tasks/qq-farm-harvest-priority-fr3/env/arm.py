"""Mount the Menagerie Panda parallel hand on the published franka_fr3 flange."""

import xml.etree.ElementTree as ET
from pathlib import Path


def install(root, directory):
    folder = directory.parent / "franka_fr3"
    source = ET.parse(folder / "fr3.xml").getroot()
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
    # The mounting flange is carried in the 72 kg trolley budget.
    for geom in arm.findall(".//body[@name='fr3_link0']/geom[@class='arm_visual']"):
        geom.set("mass", "0")
    flange = arm.find(".//site[@name='attachment_site']/..")
    hand.set("pos", flange.find("site[@name='attachment_site']").get("pos"))
    flange.append(hand)
    world.append(arm)
    root.remove(root.find("contact"))
    root.append(source.find("contact"))
    actuators = root.find("actuator")
    grip = actuators[-1]
    actuators.clear()
    actuators.extend(source.find("actuator"))
    actuators.append(grip)

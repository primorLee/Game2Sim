"""Compose the stock named Stretch3 with the exact common Ghost scene."""
from xml.etree import ElementTree as ET
from env.scene import world
from env.stretch import assemble
def combined(seed):
 root=ET.fromstring(world(seed))
 wb=root.find("worldbody")
 wb.remove(wb.find("body[@name='base']"))
 for a in list(root.find("actuator")):root.find("actuator").remove(a)
 root.find("option").set("timestep",".008")
 return assemble(root)

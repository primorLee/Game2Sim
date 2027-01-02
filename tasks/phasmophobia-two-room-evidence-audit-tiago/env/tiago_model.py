"""Compose published TIAGo with the exact common journal and room scene."""
from xml.etree import ElementTree as ET
from env.scene import world
from env.pal_tiago_adapter import assemble,FINGER_JOINTS
from env.pal_tiago_collision_adapter import decompose_native_fingers
def combined(seed):
 root=ET.fromstring(world(seed));wb=root.find("worldbody")
 wb.remove(wb.find("body[@name='base']"))
 for a in list(root.find("actuator")):root.find("actuator").remove(a)
 root.find("option").set("timestep",".008")
 # PAL published end-effector travel is 40 mm/finger; the upstream
 # simulation asset has a looser 45-mm range. Tighten to hardware travel.
 native=ET.fromstring(decompose_native_fingers(assemble(root)))
 for j in native.iter("joint"):
  if j.get("name") in FINGER_JOINTS:
   j.set("range","0 .04")
   j.set("solreflimit",".004 1")
 for a in native.iter("position"):
  if a.get("joint") in FINGER_JOINTS:
   a.set("kv","120")
 return ET.tostring(native,encoding="unicode")

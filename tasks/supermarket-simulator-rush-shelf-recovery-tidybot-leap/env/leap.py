"""Physical TidyBot base + Kinova Gen3 + Menagerie LEAP hand adapter."""
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1] / "downloads"
BASE_JOINTS = ("joint_x", "joint_y", "joint_th")
ARM_JOINTS = tuple(f"joint_{j}" for j in range(1, 8))
HAND_JOINTS = tuple(f"h_{d}_{k}" for d in ("if","mf","rf") for k in ("mcp","rot","pip","dip")) + tuple(f"h_th_{k}" for k in ("cmc","axl","mcp","ipl"))
JOINTS = BASE_JOINTS + ARM_JOINTS + HAND_JOINTS
ACT = BASE_JOINTS + ARM_JOINTS + tuple(f"{n}_act" for n in HAND_JOINTS)


def prefix(branch):
    """Namespace all joint, asset, contact and class references from the hand."""
    for elem in branch.iter():
        for key in ("name", "body1", "body2", "joint", "class", "childclass", "mesh", "material"):
            if elem.get(key):
                elem.set(key, "h_" + elem.get(key))


def assemble(root):
    files = ROOT / "tidybot"
    files_h = ROOT / "leap"
    arm = ET.parse(files / "tidybot.xml").getroot()
    hand = ET.parse(files_h / "right_hand.xml").getroot()
    for section, directory in ((arm,files), (hand,files_h)):
        for asset in section.find("asset").findall("mesh"):
            asset.set("file", str((directory / "assets" / asset.get("file")).resolve()))
    prefix(hand)
    for asset in arm.find("asset"):
        if not (asset.tag=="mesh" and "2f85" in asset.get("file", "")) and not asset.get("name","").startswith("2f85/"):
            root.find("asset").append(asset)
    for asset in hand.find("asset"):
        root.find("asset").append(asset)
    for default in arm.find("default").findall("default"):
        if default.get("class") != "2f85":
            root.find("default").append(default)
    hdefault=hand.find("default")
    hdefault.set("class","h_native")
    # Preserve the published kinematic chain and collision geometry, with
    # friction of clean rubber-on-carton and timestep-compatible compliance.
    hdefault.find("geom").set("solref",".01 1")
    hdefault.find("geom").set("solimp",".92 .99 .001")
    for subgroup in ("h_tip", "h_thumb_tip"):
        hdefault.find(f"default[@class='{subgroup}']/geom").set("friction","1.1 .008 .001")
    # Anticipatory native end-stop margin: preserve published joint range,
    # but resolve contacts before a motor can push against its real end stops.
    for jc in hdefault.findall("default"):
        native_joint=jc.find("joint")
        if native_joint is not None:
            native_joint.set("margin",".080" if jc.get("class")=="h_mcp" else ".035")
            native_joint.set("solreflimit",".016 1")
            native_joint.set("solimplimit",".98 .999 .0005")
    root.find("default").append(hdefault)
    base = arm.find("worldbody/body")
    root.find("worldbody").append(base)
    base.find("camera").set("name", "nav_camera_rgb")
    ET.SubElement(base,"camera",name="d435i_camera_rgb",pos=".24 0 .77",xyaxes="0 -1 0 .25 0 1",fovy="68")
    wrist = next(elem for elem in base.iter("body") if elem.get("name")=="bracelet_link")
    wrist.remove(wrist.find("body[@name='base']"))
    palm=hand.find("worldbody/body")
    palm.set("pos",".03 -.06 -.089025")
    palm.set("quat",".70710678 0 0 -.70710678")
    palm.set("childclass","h_native")
    wrist.append(palm)
    ET.SubElement(palm,"site",name="hand_frame",pos="0 0 0",size=".001",group="4")
    ET.SubElement(palm,"camera",name="d405_rgb",pos="-.057 -.108 .085",xyaxes=".756 -.656 0 .527 .608 .593",fovy="76")
    contacts=hand.find("contact")
    # The commercial wrist adapter occupies the palm/bracelet mounting planes.
    ET.SubElement(contacts,"exclude",body1="bracelet_link",body2="h_palm")
    root.append(contacts)
    actuators=root.find("actuator")
    for elem in arm.find("actuator"):
        n=elem.get("name")
        if n=="fingers_actuator": continue
        opts=((6500,200,285) if n in BASE_JOINTS[:2] else (750,40,30) if n==BASE_JOINTS[2] else
              (350,20,38) if n in ARM_JOINTS[:4] else (135,8,9))
        for key,val in zip(("kp","kv","forcerange"),(str(opts[0]),str(opts[1]),f"-{opts[2]} {opts[2]}")):
            elem.set(key,val)
        elem.set("forcelimited","true")
        actuators.append(elem)
    for elem in hand.find("actuator"):
        elem.set("kp","3.0")
        elem.set("kv",".08")
        elem.set("forcerange","-.42 .42")
        elem.set("forcelimited","true")
        actuators.append(elem)
    root.find("option").set("cone","elliptic")
    root.find("option").set("impratio","10")
    root.find("option").set("noslip_iterations","3")
    return ET.tostring(root,encoding="unicode")

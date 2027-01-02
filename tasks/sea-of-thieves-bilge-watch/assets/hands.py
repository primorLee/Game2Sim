"""Attach both published three-finger hands when compiling the G1 assets."""

from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import mujoco as mj


def vector(text):
    return np.fromstring(text, sep=" ")


def numbers(v):
    return " ".join(map(str, v))


def dynamics(urdf, link, offset):
    inertia = urdf.find(f"link[@name='{link}']/inertial")
    origin = inertia.find("origin")
    assert not vector(origin.get("rpy")).any()
    center = vector(origin.get("xyz")) + offset
    mass = float(inertia.find("mass").get("value"))
    node = inertia.find("inertia")
    tensor = np.array(
        [[float(node.get("i" + "".join(sorted((a, b))))) for b in "xyz"] for a in "xyz"]
    )
    return mass, center, tensor


def insert_inertia(body, parts):
    """A fixed wrist and palm share a rigid body. Shift both tensors to the COM."""
    mass = sum(p[0] for p in parts)
    center = sum(m * r for m, r, _ in parts) / mass
    tensor = np.zeros((3, 3))
    for m, r, t in parts:
        delta = r - center
        tensor += t + m * (np.dot(delta, delta) * np.eye(3) - np.outer(delta, delta))
    ET.SubElement(
        body,
        "inertial",
        mass=str(mass),
        pos=numbers(center),
        fullinertia=numbers(tensor[[0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]]),
    )


def model(root):
    root = Path(root).resolve()
    xml = ET.parse(root / "g1/g1.xml").getroot()
    xml.find("compiler").set("meshdir", str(root / "g1/assets"))
    urdf = ET.parse(root / "dex/dex.urdf").getroot()
    finger = []
    for side in ("left", "right"):
        wrist = side + "_wrist_yaw_link"
        palm = side + "_hand_palm_link"
        w = xml.find(f".//body[@name='{wrist}']")
        w.remove(w.find("inertial"))
        w.remove(w.find(f"geom[@mesh='{side}_rubber_hand']"))
        for joint in urdf.findall("joint"):
            name = joint.get("name")
            if not name.startswith(side + "_hand_"):
                continue
            link = joint.find("child").get("link")
            pos = vector(joint.find("origin").get("xyz"))
            assert not vector(joint.find("origin").get("rpy")).any()
            if link == palm:
                body = w
                offset = pos
                insert_inertia(body, [dynamics(urdf, wrist, 0), dynamics(urdf, link, pos)])
            else:
                parent = joint.find("parent").get("link")
                base = w if parent == palm else xml.find(f".//body[@name='{parent}']")
                body = ET.SubElement(
                    base, "body", name=link, pos=numbers(pos + offset if parent == palm else pos)
                )
                insert_inertia(body, [dynamics(urdf, link, 0)])
                limit = joint.find("limit")
                lo, hi = float(limit.get("lower")), float(limit.get("upper"))
                ET.SubElement(
                    body,
                    "joint",
                    name=name,
                    axis=joint.find("axis").get("xyz"),
                    range=numbers([lo, hi]),
                )
                curl = 0.26 if "thumb_0" in name else (0.60 if abs(hi) >= abs(lo) else -0.60)
                finger.append((name, float(limit.get("effort")), curl))
            ET.SubElement(
                xml.find("asset"),
                "mesh",
                name=link,
                file=str(root / "dex/meshes" / (link + ".STL")),
            )
            for geom in ("visual", "collision"):
                g = ET.SubElement(body, "geom", {"class": geom, "mesh": link})
                if geom == "visual" and ("palm" in link or "_0_link" in link):
                    g.set("material", "black")
                if link == palm:
                    g.set("pos", numbers(offset))
    assert len(finger) == 14
    return mj.MjModel.from_xml_string(ET.tostring(xml, encoding="unicode")), finger

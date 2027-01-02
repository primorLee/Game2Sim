"""Contact surfaces for rigid robot parts and mechanically attached role markers.

The imported link inertias include their housings. Reusing visual shells for
contact therefore adds neither a second mass nor another moving body.
"""

from xml.etree import ElementTree as ET


def _activate(geom, role):
    # Bit 0 is shared by the environment. Bits 1–3 identify the three
    # robots. All physical parts can touch any role. The explicit
    # mechanical exclusions below cover joints with nested surfaces.
    bit = {"A": 2, "B": 4, "C": 8}[role]
    geom.set("contype", str(bit))
    geom.set("conaffinity", "15")


def fixed(body, model, role):
    """Retain the calibrated contact pads of the closed industrial grippers."""
    for link in body.iter("body"):
        name = link.get("name")
        for geom in list(link.findall("geom")):
            mesh = geom.get("mesh", "")
            if model == "ur5e":
                # Replace long, overlapping capsule proxies with each link's
                # local shell, including the mounting base and spring links.
                # The closed gripper retains the two calibrated pad boxes per side.
                if mesh and not mesh.endswith("_pad"):
                    _activate(geom, role)
                elif not mesh and not (
                    name.endswith("_robotiq")
                    and geom.get("type") == "box"
                    and float(geom.get("pos").split()[-1]) >= 0.14
                ):
                    link.remove(geom)
            elif name.endswith("_finger") and geom.get("type") == "box":
                # Hard clip-on shoes on the locked jaws. Their outer shape is
                # visible all the way to the mechanical pressure surface. On
                # the raw gripper, the hidden box crossed the tapered knuckle.
                geom.set("group", "2")
                geom.set("rgba", ".135 .155 .164 1")


def stretch(root, base):
    """Use local convex contact pieces throughout lift, slides and wrist."""
    # The local convex hull of a telescopic section fills its hollow bore.
    # Exclude only the sleeves and housing nested inside each other.
    contact = root.find("contact")
    nested = ["B_link_lift", *(f"B_link_arm_l{k}" for k in range(4, -1, -1))]
    for i, first in enumerate(nested):
        for second in nested[i + 1 :]:
            ET.SubElement(contact, "exclude", body1=first, body2=second)
    # Carry the blue role badge on a bracket fixed to the mast.
    ET.SubElement(
        base,
        "geom",
        name="B_tag_mount",
        type="box",
        size=".028 .010 .019",
        pos="-.053 .110 1.225",
        material="van_steel",
        mass="0",
    )
    head = base.find(".//body[@name='B_link_head_pan']")
    for side in (-1, 1):
        ET.SubElement(
            head,
            "geom",
            type="box",
            size=".014 .021 .011",
            pos=f"0 {side * 0.040} -.044",
            material="van_steel",
            mass="0",
        )
    for index, geom in enumerate(base.iter("geom")):
        mesh = geom.get("mesh", "")
        if not geom.get("name"):
            geom.set("name", f"B_headgear_{index}")
        if geom.get("class") == "B_visual":
            # Existing exact wheel, caster, gripper pad, head and mast
            # proxies already cover these parts. Flat decals sit flush.
            if (
                not mesh
                or (mesh.startswith("B_link_head_") and "pan" not in mesh)
                or any(
                    t in mesh
                    for t in (
                        "_base_link_",
                        "_link_mast",
                        "_aruco_",
                        "_wheel_",
                        "_arm_l4_",
                        "_gripper_body",
                        "fingertip",
                    )
                )
            ):
                continue
        if geom.get("name", "").startswith("B_tip_"):
            # Visible hard shoes around the fixed fingertips, with the same
            # rectangular area used by the contact model.
            geom.set("rgba", ".137 .15 .18 1")
            geom.set("group", "2")
        _activate(geom, "B")


def humanoid(root, base):
    """Close the missing waist, shoe, arm guard and attached shell surfaces."""
    # The shin wraps around the ankle and the torso guard shrouds the
    # two-axis waist joint. A convex mesh cannot preserve these cutouts.
    contacts = ET.SubElement(root, "contact")
    for side in ("left", "right"):
        ET.SubElement(contacts, "exclude", body1=f"C_{side}_knee_link", body2=f"C_{side}_ankle_roll_link")
    ET.SubElement(contacts, "exclude", body1="C_waist_yaw_link", body2="C_torso_link")
    torso = base.find(".//body[@name='C_torso_link']")
    ET.SubElement(
        torso,
        "geom",
        name="C_badge_mount",
        type="box",
        size=".019 .030 .019",
        pos=".086 0 .170",
        material="van_shadow",
        mass="0",
    )
    for link in base.iter("body"):
        name = link.get("name", "")
        shoulder = name.endswith(("_shoulder_pitch_link", "_shoulder_roll_link"))
        for index, geom in enumerate(list(link.findall("geom"))):
            mesh = geom.get("mesh", "")
            if not geom.get("name"):
                geom.set("name", f"{name}_trim_{index}")
            if geom.get("class") == "C_visual":
                if mesh.endswith("_ankle_roll_link"):
                    # A rigid shoe lies 3 mm above the four compliant sole
                    # pads. Preserve the original rolling support contacts.
                    ET.SubElement(
                        link,
                        "geom",
                        name=name + "_shoe",
                        type="mesh",
                        mesh=mesh,
                        pos="0 0 .003",
                        rgba="0 0 0 0",
                        group="3",
                        mass="0",
                        contype="8",
                        conaffinity="15",
                    )
                    continue
                if not shoulder and not mesh.startswith("C_waist_"):
                    continue
            if shoulder and geom.get("class") == "C_collision":
                link.remove(geom)
                continue
            _activate(geom, "C")

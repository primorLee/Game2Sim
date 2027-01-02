"""Passive joints and contact shapes shared by camera and trial models."""

import xml.etree.ElementTree as ET

from env.scene import vec

# Bit 0 is the robot and dispatch hardware. The five fruit each have
# their own bit so adjoining lobes cannot generate internal contacts.
EXTERNAL = (1 << 6) - 1
LOBES = ("east", "west", "north", "south")


def tomato(crop, i):
    """An 86 g fruit with a broad base and four compressible cheeks.

    Tunable material choices in SI units. Each 12 g cheek moves radially
    under contact. 25 N compresses the spring by 1 mm. Local armature
    reduces the mode frequency without adding to carried mass.
    """
    bit = 1 << (i + 1)
    contact = {
        "contype": str(bit),
        "conaffinity": str(EXTERNAL ^ bit),
        "solref": ".005 1",
        "friction": "1 .003 .0001",
        "rgba": "0 0 0 0",
    }
    ET.SubElement(
        crop,
        "geom",
        type="box",
        size=".017 .017 .028",
        mass=".038",
        name=f"fruit{i}",
        **contact,
    )
    for index, label in enumerate(LOBES):
        axis = index // 2
        sign = 1 if index % 2 == 0 else -1
        normal = [0, 0, 0]
        normal[axis] = sign
        cheek = ET.SubElement(crop, "body", name=f"{label}{i}")
        ET.SubElement(
            cheek,
            "joint",
            name=f"{label}{i}",
            axis=vec(normal),
            type="slide",
            range="-.003 .0005",
            stiffness="25000",
            damping="45",
            armature=".055",
        )
        size = [0.016, 0.020, 0.014]
        size[axis] = 0.005
        pos = [0, 0, 0]
        pos[axis] = sign * (0.022 if axis == 0 else 0.021)
        ET.SubElement(
            cheek,
            "geom",
            type="box",
            name=f"{label}{i}",
            size=vec(size),
            pos=vec(pos),
            mass=".012",
            **contact,
        )


def bend(parent, name, pivot, axis, mass, stiffness, damping):
    """Keep branch coordinates local to the bed, with a hinge at the node."""
    branch = ET.SubElement(parent, "body", name=name)
    # Effective rotational inertia includes the foliage distributed along the shoot.
    ET.SubElement(
        branch,
        "inertial",
        mass=str(mass),
        pos=vec(pivot),
        diaginertia=vec([mass * 0.003] * 3),
    )
    ET.SubElement(
        branch,
        "joint",
        type="hinge",
        axis=vec(axis),
        pos=vec(pivot),
        name=name,
        range="-1.1 1.1",
        stiffness=str(stiffness),
        damping=str(damping),
    )
    return branch

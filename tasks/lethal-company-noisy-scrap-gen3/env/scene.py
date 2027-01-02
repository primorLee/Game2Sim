"""MuJoCo model for an industrial loading lane. All lengths are metres."""

from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj

E = ET.SubElement

from env.appearance import dress


REACH = 0.5545
PINCH = 0.8015
DECK = PINCH - 0.035
MASS = (0.105, 0.14, 0.12, 0.13, 0.13)
SLOTS = (3.16, 3.38, 3.60, 3.82, 4.04)
LEVER = 4.40
FOLDER = Path(__file__).with_name("robot")


def yard(world, base):
    """The long central divider forces an actual choice at the fork."""

    def block(name, x, y, z, sx, sy, sz, color):
        ET.SubElement(
            world,
            "geom",
            name=name,
            type="box",
            pos=f"{x} {y} {z}",
            size=f"{sx} {sy} {sz}",
            rgba=color,
        )

    dark = ".12 .18 .23 1"
    amber = ".95 .58 .09 1"
    block("divider", -2.58, 0, 0.65, 1.25, 2.53, 0.65, ".18 .33 .40 1")
    for side in (-1, 1):
        block(f"end{side}", -2, side * 5.12, 0.76, 3.3, 0.1, 0.76, dark)
    for i, x in enumerate((-5.20, 1.16)):
        block(f"wall{i}", x, 0, 0.6, 0.1, 5.12, 0.6, dark)
    for station, y in enumerate((-3.60, 3.60)):
        for side in (-1, 1):
            block(
                f"leg{station}_{side}",
                REACH,
                y + side * 0.51,
                0.336,
                0.12,
                0.045,
                0.336,
                dark,
            )
    block("switch", REACH, LEVER, 0.314, 0.095, 0.09, 0.314, dark)
    # Paint and wheel covers are visual only. The fixed-heading base slides.
    for x in (-0.19, 0.19):
        for y in (-0.212, 0.212):
            ET.SubElement(
                base,
                "geom",
                type="cylinder",
                pos=f"{x} {y} .081",
                size=".08 .035",
                euler="1.5708 0 0",
                mass="0",
                rgba=".05 .06 .07 1",
                contype="0",
                conaffinity="0",
            )
    for x in (-4.60, 0):
        for i in range(-5, 6):
            ET.SubElement(
                world,
                "geom",
                type="box",
                size=".024 .13 .001",
                pos=f"{x} {i * 0.5} .001",
                rgba=amber,
                contype="0",
                conaffinity="0",
            )


def interlock(r, obstructed):
    w = r.find("worldbody")
    act = r.find("actuator")
    E(
        w,
        "geom",
        name="post",
        type="box",
        pos=".5545 4.22 .359",
        size=".048 .05 .359",
        material="bluegrey",
    )
    btn = E(w, "body", name="close_button", pos=".5545 4.22 .812", gravcomp="1")
    E(
        btn,
        "joint",
        name="plunger",
        type="slide",
        axis="0 0 -1",
        range="0 .030",
        stiffness="260",
        damping="5",
    )
    E(
        btn,
        "geom",
        name="pushpad",
        type="box",
        size=".036 .062 .012",
        mass=".08",
        material="ochre",
    )
    E(
        btn,
        "geom",
        type="cylinder",
        size=".017 .035",
        contype="0",
        conaffinity="0",
        pos="0 0 -.046",
        mass=".025",
        rgba=".2 .24 .25 1",
    )
    door = E(w, "body", name="shutter", pos="-.125 2.63 3.225", gravcomp="1")
    E(
        door,
        "joint",
        name="hatch",
        type="slide",
        axis="0 0 -1",
        range="0 2.15",
        damping="4",
    )
    E(
        door,
        "geom",
        name="hatch_panel",
        type="box",
        size="1.15 .035 1.075",
        mass="3.5",
        material="paint",
    )

    # One two-sided shutter covers the direct lane and the side of the bypass.
    # The faces share a carriage. Either can stop the motor on contact.
    E(
        door,
        "geom",
        name="side_panel",
        type="box",
        pos="-1.18 1.195 0",
        size=".035 1.175 1.075",
        mass="3.5",
        material="paint",
    )
    if obstructed:
        stops = {"front": ".98 2.63 .55", "side": "-1.305 4.8 .55"}
        E(
            w,
            "geom",
            name="test_stop",
            type="box",
            pos=stops[obstructed],
            size=".03 .032 .04",
            material="redox",
        )
    act.insert(
        len(act) - 2,
        ET.Element(
            "position",
            name="door_drive",
            joint="hatch",
            kp="3600",
            kv="330",
            forcerange="-120 120",
        ),
    )


def compile_model(spec):
    """The hardware file supplies the robot. The rest of the world is shared."""
    pickups = spec["pickups"]
    root = ET.parse(FOLDER / "hardware.xml").getroot()
    root.find("compiler").set("meshdir", str(FOLDER / "assets"))
    world = root.find("worldbody")
    base = world.find("body[@name='base']")
    drives = root.find("actuator")
    ET.SubElement(root, "visual").append(
        ET.Element("global", offwidth="1280", offheight="720")
    )
    ET.SubElement(world, "geom", type="plane", size="8 7 .1", rgba=".32 .38 .41 1")
    for name, y in [("rack", -3.60), ("bay", 3.60)]:
        ET.SubElement(
            world,
            "geom",
            name=name,
            type="box",
            size=".19 .62 .05",
            pos=f"{REACH} {y} {DECK - 0.05}",
            rgba=".25 .36 .42 1",
        )
    for i, y in enumerate(pickups):
        body = ET.SubElement(
            world, "body", name=f"piece{i}", pos=f"{REACH} {y} {PINCH}"
        )
        ET.SubElement(body, "freejoint", name=f"cargo{i}")
        ET.SubElement(
            body,
            "geom",
            name=f"scrap{i}",
            type="box",
            size=".042 .025 .035",
            mass=str(MASS[i]),
            rgba=(".84 .34 .09 1", ".14 .60 .66 1", ".46 .57 .32 1", ".95 .74 .23 1")[
                min(i, 3)
            ],
        )
    # The unpowered bar sweeps forward about a transverse axle.
    lever = E(world, "body", name="handle", pos=f"{REACH} {LEVER} .660", gravcomp="1")
    E(
        lever,
        "joint",
        name="lever",
        type="hinge",
        axis="0 1 0",
        range="0 .52",
        stiffness=".22",
        damping=".045",
    )
    E(
        lever,
        "geom",
        name="knob",
        type="box",
        pos="-.035 0 .141",
        size=".017 .066 .023",
        mass=".09",
        rgba=".9 .18 .05 1",
    )
    E(
        lever,
        "geom",
        type="capsule",
        fromto="0 0 0 -.032 0 .126",
        size=".011",
        mass=".02",
        material="steel",
    )
    guard = ET.SubElement(world, "body", name="guard")
    for axis, direction in zip("xy", ("1 0 0", "0 1 0")):
        ET.SubElement(
            guard, "joint", name="guard_" + axis, axis=direction, type="slide"
        )
        ET.SubElement(
            drives, "velocity", joint="guard_" + axis, kv="180", forcerange="-95 95"
        )
    ET.SubElement(
        guard,
        "geom",
        name="patrol",
        conaffinity="3",
        type="cylinder",
        size=".24 .48",
        pos="0 0 .50",
        mass="14",
        rgba=".73 .2 .15 1",
    )
    yard(world, base)

    interlock(root, spec.get("obstruction"))
    # Contact envelopes for the rigid posts, console and sensor mast.
    # Their detailed skins are in appearance.py.
    for name, pos, half in [
        ("receiving_cabinet", ".548 3.60 .333", ".177 .581 .332"),
        ("exit_bottles", "-2.41 -4.79 .852", ".62 .190 .840"),
        ("return_bottles", "-2.41 4.79 .852", ".62 .190 .840"),
        ("safety_south", ".922 -1.69 1.48", ".108 .329 .34"),
        ("safety_north", ".922 1.69 1.48", ".108 .329 .34"),
        ("bypass_pipes", "-5.031 0 1.262", ".05 5.0 .126"),
        ("direct_rail", ".957 0 .69", ".037 2.12 .69"),
        ("outlet_sign", ".948 -1.41 .773", ".015 .51 .17"),
        ("console", "-.22 4.91 1.22", ".57 .115 .38"),
        ("flasks", "-.884 4.88 .865", ".158 .079 .551"),
        ("guide_corner", "-1.315 2.63 1.121", ".051 .051 1.121"),
        ("guide_side", "-1.305 4.934 1.121", ".051 .051 1.121"),
        ("guide_main", ".988 2.63 1.121", ".051 .051 1.121"),
    ]:
        E(
            world,
            "geom",
            name=name,
            type="box",
            pos=pos,
            size=half,
            rgba="0 0 0 0",
            contype="2",
            conaffinity="0",
        )
    E(
        base,
        "geom",
        name="mast",
        type="box",
        pos="-.218 0 .876",
        size=".024 .021 .604",
        mass="0",
        rgba="0 0 0 0",
    )
    E(
        base,
        "geom",
        name="mast_head",
        type="cylinder",
        pos="-.22 0 1.525",
        size=".06 .055",
        mass="0",
        rgba="0 0 0 0",
    )
    for side in (-1, 1):
        E(
            world,
            "geom",
            type="cylinder",
            name=f"valve_{side}",
            pos=f"-4.954 {side * 1.42} 1.34",
            euler="0 1.570796 0",
            size=".152 .024",
            contype="2",
            conaffinity="0",
            rgba="0 0 0 0",
        )
    # Robot, cargo and patrol see bit 2. The panels slide inside their rails.
    for node in world.findall("body"):
        if node is not base and not node.get("name", "").startswith("piece"):
            continue
        for g in node.iter("geom"):
            if (
                g.get("contype") != "0"
                and g.get("conaffinity") != "0"
                and g.get("class") not in ("visual", "gen3_visual")
            ):
                g.set("conaffinity", "3")
    dress(root)
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))

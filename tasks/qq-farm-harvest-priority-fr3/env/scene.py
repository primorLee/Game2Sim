"""A real Panda on a guided trolley. The five independent crops are free bodies."""

import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj

from env.layout import OFFSET, X, Z

MODEL = Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda"


def vec(values):
    return " ".join(str(x) for x in values)


def box(parent, pos, size, color, **kw):
    return ET.SubElement(
        parent,
        "geom",
        type="box",
        pos=vec(pos),
        size=vec(size),
        rgba=color + " 1",
        **kw,
    )


def build(beds, visual=False):
    root = ET.parse(MODEL / "panda.xml").getroot()
    root.remove(root.find("keyframe"))
    from env.arm import install

    install(root, MODEL)
    root.find("compiler").set("meshdir", (MODEL / "assets").as_posix())
    root.find("option").attrib.update(timestep="0.002", cone="elliptic", impratio="10")
    lights = ET.SubElement(root, "visual")
    ET.SubElement(lights, "global", offwidth="1280", offheight="720")
    ET.SubElement(lights, "quality", shadowsize="2048", offsamples="2")
    world = root.find("worldbody")
    arm = world.find("body")
    world.remove(arm)
    base = ET.SubElement(world, "body", name="cart", pos="0 0 .51")
    ET.SubElement(
        base,
        "joint",
        name="rail",
        type="slide",
        axis="0 1 0",
        range="-1.24 1.24",
        damping="35",
    )
    box(
        base, (0, 0, -0.175), (0.205, 0.23, 0.175), ".08 .19 .2", mass="72", name="base"
    )
    base.append(arm)
    ET.SubElement(
        root.find("actuator"),
        "position",
        joint="rail",
        name="traction",
        kp="16000",
        kv="2300",
        forcerange="-310 310",
        ctrlrange="-1.22 1.22",
    )
    grip = root.find("actuator/general[@name='actuator8']")
    # 0..255 maps to 0..40 mm per jaw in the stock coupled tendon.
    grip.attrib.update(gainprm="0.62745098", biasprm="0 -4000 -55", forcerange="-50 50")
    for finger in ("left_finger", "right_finger"):
        for pad in arm.find(f".//body[@name='{finger}']").findall("geom"):
            if "visual" not in pad.get("class", ""):
                pad.attrib.update(
                    friction="1.2 .003 .0001", condim="4", solref=".005 1"
                )
    hand = arm.find(".//body[@name='hand']")
    ET.SubElement(hand, "site", name="tcp", pos="0 0 .103", size=".001", rgba="0 0 0 0")
    ET.SubElement(
        base,
        "camera",
        name="robot",
        pos=".12 -.37 .48",
        xyaxes="0.68 -0.73 0 .36 .335 .87",
        fovy="54",
    )
    ET.SubElement(
        world,
        "camera",
        name="row",
        pos="-1.32 -.41 2.37",
        xyaxes=".24 -.971 0 .737 .182 .65",
        fovy="51",
    )
    ET.SubElement(
        world,
        "light",
        pos="-.6 -1.1 3.5",
        dir=".5 .08 -1",
        type="directional",
        diffuse=".56 .525 .47",
        specular=".22 .22 .22",
    )
    box(world, (0, 0, -0.04), (3, 3, 0.04), ".37 .41 .35", name="floor")
    for i, (y, dx, value) in enumerate(beds):
        bed = ET.SubElement(world, "body", name=f"bed{i}", pos=vec((X, y, Z)))
        box(
            bed,
            (0, -OFFSET, -0.06),
            (0.15, 0.083, 0.06),
            ".32 .18 .09",
            name=f"soil{i}",
        )
        box(
            bed,
            (0, OFFSET, -0.025),
            (0.15, 0.082, 0.025),
            ".12 .32 .31",
            name=f"tray{i}",
        )
        for sign in (-1, 1):
            box(
                bed,
                (0, OFFSET + sign * 0.077, 0.024),
                (0.15, 0.005, 0.024),
                ".16 .42 .39",
            )
            box(
                bed, (sign * 0.145, OFFSET, 0.024), (0.005, 0.072, 0.024), ".16 .42 .39"
            )
        crop = ET.SubElement(
            world, "body", name=f"crop{i}", pos=vec((X + dx, y - OFFSET, Z + 0.114))
        )
        ET.SubElement(crop, "freejoint")
        ET.SubElement(
            root.find("equality"),
            "connect",
            name=f"stem{i}",
            body1=f"crop{i}",
            body2=f"bed{i}",
            anchor="0 0 .035",
            solref=".008 1",
            solimp=".91 .97 .002",
        )
        box(
            crop,
            (0, 0, 0),
            (0.027, 0.026, 0.028),
            ".92 .12 .03" if value == 2 else ".98 .63 .05",
            mass=".086",
            name=f"fruit{i}",
            solref=".005 1",
            friction="1 .003 .0001",
        )
    from env.dispatch import dispatch

    dispatch(world, box, vec)
    if visual:
        from env.garden import decorate

        decorate(root, beds)
    else:
        # Skip expensive decorative meshes in headless trials.
        for parent in arm.iter("body"):
            for geom in parent.findall("geom"):
                if geom.get("class") not in ("visual", "arm_visual"):
                    continue
                parent.remove(geom)
        used = {g.get("mesh") for g in arm.iter("geom")}
        assets = root.find("asset")
        for mesh in assets.findall("mesh"):
            if mesh.get("name", Path(mesh.get("file")).stem) not in used:
                assets.remove(mesh)
    model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    if visual:
        from env.garden import materials

        materials(model)
    return model

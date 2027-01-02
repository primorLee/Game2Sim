"""Build the mill alongside a fixed, torque-limited Menagerie arm."""

import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco as mj
import numpy as np

from env.layout import BUTTON, SCALE
from env.rules import HZ

MODEL = Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda"


def vec(seq):
    return " ".join(map(str, seq))


def box(body, name, pos, size, color, **kw):
    return ET.SubElement(
        body,
        "geom",
        name=name,
        type="box",
        pos=vec(pos),
        size=vec(size),
        rgba=color + " 1",
        **kw,
    )


def camera(body, name, eye, focus, fov):
    z = np.subtract(eye, focus)
    x = np.cross([0, 0, 1], z)
    ET.SubElement(
        body,
        "camera",
        name=name,
        pos=vec(eye),
        xyaxes=vec([*x, *np.cross(z, x)]),
        fovy=str(fov),
    )


def build(cfg):
    root = ET.parse(MODEL / "panda.xml").getroot()
    root.remove(root.find("keyframe"))
    from env.arm import install

    install(root, MODEL)
    root.find("compiler").set("meshdir", (MODEL / "assets").as_posix())
    root.find("option").attrib.update(
        timestep=str(1 / HZ), cone="elliptic", impratio="10"
    )
    vis = ET.SubElement(root, "visual")
    ET.SubElement(vis, "global", offwidth="1280", offheight="720")
    ET.SubElement(vis, "quality", offsamples="2", shadowsize="2048")
    ET.SubElement(
        vis,
        "headlight",
        ambient=".34 .34 .36",
        diffuse=".28 .27 .26",
        specular=".1 .1 .1",
    )
    world = root.find("worldbody")
    ET.SubElement(
        world,
        "light",
        pos=".1 -.6 1.45",
        dir=".15 .38 -1",
        cutoff="52",
        diffuse=".85 .80 .7",
    )
    hand = root.find(".//body[@name='hand']")
    ET.SubElement(hand, "site", name="tcp", pos="0 0 .103", size=".001", rgba="0 0 0 0")
    ET.SubElement(
        hand,
        "camera",
        name="wrist",
        pos="-.125 0 .04",
        xyaxes="0 1 0 .59 0 -.81",
        fovy="78",
    )
    camera(world, "overview", (1.32, -0.67, 1.21), (0.30, 0, 0.235), 43)
    camera(world, "station", (0.46, -0.45, 0.88), (0.435, -0.02, 0), 46)
    camera(world, "closeup", (0.536, -0.427, 0.123), (0.52, -0.225, 0.033), 31)
    camera(world, "detail", (0.74, -0.52, 0.32), (0.45, -0.15, 0.032), 38)
    box(world, "bench", (0.32, 0, -0.03), (0.46, 0.39, 0.03), ".35 .25 .18")
    box(world, "bin", (0.33, 0, -0.415), (0.28, 0.12, 0.015), ".15 .16 .16")
    box(world, "scale", (*SCALE, 0.017), (0.065, 0.062, 0.017), ".30 .51 .55")
    box(world, "console", (*BUTTON, 0.013), (0.047, 0.05, 0.013), ".15 .23 .23")
    key = ET.SubElement(world, "body", name="switch", pos=vec((*BUTTON, 0.052)))
    ET.SubElement(
        key,
        "joint",
        name="travel",
        type="slide",
        axis="0 0 -1",
        range="0 .015",
        stiffness="500",
        damping="7",
        armature=".015",
    )
    ET.SubElement(
        key,
        "geom",
        type="cylinder",
        size=".032 .008",
        rgba=".24 .78 .25 1",
        mass=".035",
        name="cap",
    )
    for i, (x, y) in enumerate(cfg["positions"]):
        lot = ET.SubElement(world, "body", name=f"packet{i}", pos=vec((x, y, 0.03)))
        ET.SubElement(lot, "freejoint", name=f"free{i}")
        color = ".85 .51 .27" if cfg["crops"][i] == "W" else "1 .84 .06"
        box(
            lot,
            f"lot{i}",
            (0, 0, 0),
            (0.022, 0.022, 0.03),
            color,
            mass=".08",
            friction="1.5 .005 .0001",
            solref=".007 1",
        )
    camera(world, "front", (0.87, -1.24, 0.997), (0.332, 0.035, 0.235), 42)
    camera(world, "scale_view", (0.667, -0.345, 0.44), (0.445, 0.224, 0.125), 38)
    from env import mill

    mill.configure(root, cfg)
    from env.guards import guards

    guards(world, box, vec)
    model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    mill.finish(model)
    mill.status(
        model, 2 * int(cfg["preload"] == "W"), 2 * int(cfg["preload"] == "C"), 0
    )
    return model

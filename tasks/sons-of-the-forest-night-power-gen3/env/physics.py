"""The same load-bearing contacts are used in recorded and interactive runs."""

import xml.etree.ElementTree as ET

import mujoco as mj

from env.arm import box, button, robot_xml, vec
from env.layout import DOCKS, PARTS, SOCKETS, SWITCH, layout


def model(seed, visual=False):
    loose, bus = layout(seed)
    root = robot_xml(visual)
    w = root.find("worldbody")
    box(w, "bench", (0.2535, 0, -0.019), (0.4755, 0.485, 0.019))
    for i, (name, (x, y)) in enumerate(zip(PARTS, loose)):
        b = ET.SubElement(w, "body", name=name, pos=vec([x, y, 0.0001]))
        ET.SubElement(b, "freejoint")
        hw = 0.032 if i == 0 else 0.021
        box(
            b,
            name + "_base",
            [0, 0, 0.012],
            [hw, hw, 0.012],
            0.065 if i == 0 else 0.035,
        )
        box(
            b,
            name + "_grip",
            [0, 0, 0.045],
            [0.017, 0.018, 0.021],
            0.035 if i == 0 else 0.025,
        )
    for i, (x, y) in enumerate(DOCKS + SOCKETS):
        a = (0.032 if i < 2 else 0.021) + 0.007
        box(w, f"pad{i}", [x, y, 0.0003], [a, a, 0.0003])
        for k in (-1, 1):
            box(
                w,
                f"x{i}_{k}",
                [x + k * (a + 0.002), y, 0.005],
                [0.002, a + 0.004, 0.005],
            )
            box(w, f"y{i}_{k}", [x, y + k * (a + 0.002), 0.005], [a, 0.002, 0.005])
    # Contact proxies for the fixed hardware beside the insertion space.
    for i, (x, _) in enumerate(DOCKS):
        # Both modules pivot around balanced shafts. The captive lead doubles
        # as a rack with 9 radians of rotation per metre of travel.
        mount = ET.SubElement(w, "body", name=f"array{i}", pos=vec((x, 0.601, 0.120)))
        ET.SubElement(
            mount,
            "joint",
            name=f"tilt{i}",
            type="hinge",
            axis="1 0 0",
            range="0 .60",
            damping=".009",
        )
        panel = box(mount, f"panel{i}", (0, 0, 0), (0.098, 0.142, 0.007), 0.24)
        panel.set("rgba", "0 0 0 0")
        ET.SubElement(
            root.find("equality"),
            "joint",
            joint1=f"tilt{i}",
            joint2="travel",
            polycoef="0 9 0 0 0",
            solref=".008 1",
        )
    from env.controls import install

    install(w)
    button(w, SWITCH)
    files = {}
    if visual:
        from env.appearance import dress

        files = dress(root, bus)
    return mj.MjModel.from_xml_string(
        ET.tostring(root, encoding="unicode"), assets=files
    )

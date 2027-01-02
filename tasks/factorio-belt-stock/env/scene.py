"""The live MuJoCo world. Contacts and rendering use the same transforms."""

import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

from .arm import arm, node


def color(s):
    return [int(s[i : i + 2], 16) / 255 for i in (0, 2, 4)] + [1]


def box(b, pos, size, c, **kw):
    return node(b, "geom", type="box", pos=pos, size=size, rgba=color(c), **kw)


def trim(b, p, h, c, **kw):
    return box(b, p, h, c, contype=0, conaffinity=0, mass=0, **kw)


def cam(b, name, eye, focus, fov):
    z = np.subtract(eye, focus)
    x = np.cross([0, 0, 1], z)
    y = np.cross(z, x)
    node(b, "camera", name=name, pos=eye, xyaxes=[*x, *y], fovy=fov)


def build(name, kind, layout):
    mobile = kind == "warehouse"
    root = arm(name, mobile)
    w = root.find("worldbody")
    node(root, "statistic", extent=1.55, center=(0.36, 0.18 if mobile else 0, 0.22))
    visual = node(root, "visual")
    node(visual, "map", shadowscale=1.1, znear=0.01, zfar=6)
    node(visual, "global", offwidth=1280, offheight=720)
    node(visual, "quality", shadowsize=1536, offsamples=2)
    node(
        visual,
        "headlight",
        ambient=(0.19, 0.18, 0.2),
        diffuse=(0.29, 0.28, 0.28),
        specular=(0.15, 0.15, 0.15),
    )
    node(
        w,
        "light",
        pos=(0.05, -0.45, 1.65),
        dir=(0.32, 0.32, -1),
        castshadow="true",
        directional="true",
        diffuse=(0.67, 0.64, 0.59),
        specular=(0.33, 0.32, 0.3),
    )
    node(
        w,
        "light",
        pos=(0.97, 0.7, 1.1),
        dir=(-0.6, -0.3, -1),
        castshadow="false",
        diffuse=(0.34, 0.39, 0.45),
    )
    eye = {
        "warehouse": (1.58, -1.12, 1.66),
        "study": (1.27, -0.78, 1.21),
        "bench": (1.32, -0.45, 1.18),
        "plant": (1.12, -0.73, 1.54),
    }[kind]
    cam(
        w,
        "main",
        eye,
        (0.345, 0.31, 0.125) if mobile else (0.34, -0.015, 0.19),
        44 if mobile else 42,
    )
    cam(w, "detail", (0.91, -0.52, 0.64), (0.53, -0.025, 0.045), 36)
    box(
        w,
        (0.511, 0.327 if mobile else 0, -0.026),
        (0.245, 0.714 if mobile else 0.39, 0.026),
        "8A7862",
        name="surface",
    )
    if not mobile:
        box(w, (0, 0, -0.151), (0.12, 0.12, 0.05), "495458")
    for i, (x, y, width, length) in enumerate(layout["items"]):
        body = node(w, "body", name=f"item{i}", pos=(x, y, 0.0251))
        node(body, "freejoint", name=f"free{i}")
        c = {
            "study": ["EFB54C", "297D8B", "DE684B", "435C82", "843D46"][i],
            "bench": ["21282E", "15634D", "205868"][i % 3],
            "plant": "615144",
            "warehouse": "BE864F",
        }[kind]
        box(
            body,
            (0, 0, 0),
            (width / 2, length / 2, 0.025),
            c,
            mass=0.056,
            name=f"cargo{i}",
            friction=(0.91, 0.003, 0.0001),
            solref=(0.006, 1),
        )
    for i, (x, y) in enumerate(layout["dest"]):
        if kind == "study":
            half = [0.03, 0.022, 0.0195, 0.027, 0.023][i]
            span = [0.039, 0.025, 0.033, 0.034, 0.03][i]
        else:
            half, span = 0.033, 0.054 if kind == "bench" else 0.037
        for side in [-1, 1]:
            trim(w, (x + side * half, y, 0.0005), (0.001, span, 0.0005), "FFDD78")
            trim(w, (x, y + side * span, 0.0005), (half, 0.001, 0.0005), "FFDD78")
    # A passive cover over the source and a captured pull handle on the receiver.
    push = node(w, "body", name="cover")
    node(
        push,
        "joint",
        name="push",
        type="slide",
        axis=(1, 0, 0),
        range=(0, 0.083),
        damping=4,
        frictionloss=0.7,
    )
    box(
        push,
        (0.44, 0, 0.064),
        (0.033, 0.213, 0.003),
        "405566",
        mass=0.13,
        name="shutter",
    )
    box(push, (0.414, -0.227, 0.064), (0.021, 0.018, 0.003), "63727A", mass=0.025)
    box(
        push,
        (0.397, -0.262, 0.047),
        (0.009, 0.02, 0.024),
        "E3A13F",
        mass=0.04,
        name="tab",
    )
    pull = node(w, "body", name="drawer")
    node(
        pull,
        "joint",
        name="pull",
        type="slide",
        axis=(-1, 0, 0),
        range=(0, 0.054),
        damping=5,
        frictionloss=0.85,
    )
    box(
        pull,
        (0.655, -0.262, 0.043),
        (0.014, 0.022, 0.024),
        "3AA7A1",
        mass=0.1,
        name="handle",
    )
    box(pull, (0.684, -0.262, 0.013), (0.044, 0.029, 0.012), "28363F", mass=0.08)
    key = node(w, "body", name="switch", gravcomp=1)
    node(
        key,
        "joint",
        name="press",
        type="slide",
        axis=(0, 0, -1),
        range=(0, 0.009),
        damping=2,
        stiffness=190,
    )
    box(
        key,
        (0.534, -0.262, 0.034),
        (0.02, 0.021, 0.012),
        "D64636",
        mass=0.035,
        name="button",
    )
    box(w, (0.534, -0.262, 0.005), (0.025, 0.024, 0.005), "2E323E")
    if kind == "plant":
        switch = node(w, "body", name="assembler", gravcomp=1)
        node(
            switch,
            "joint",
            name="assemble",
            type="slide",
            axis=(0, 0, -1),
            range=(0, 0.009),
            damping=2,
            stiffness=190,
        )
        box(
            switch,
            (0.534, 0.262, 0.034),
            (0.02, 0.021, 0.012),
            "39AA74",
            mass=0.035,
            name="green",
        )
        box(w, (0.534, 0.262, 0.005), (0.025, 0.024, 0.005), "2E323E")
        tray = node(w, "body", name="output")
        node(
            tray,
            "joint",
            name="dispense",
            type="slide",
            axis=(0, -1, 0),
            range=(0, 0.105),
            damping=3,
        )
        box(
            tray,
            (0.671, 0.354, 0.012),
            (0.067, 0.031, 0.009),
            "232932",
            name="steel",
            mass=0.12,
        )
        node(
            root.find("actuator"),
            "position",
            joint="dispense",
            kp=40,
            kv=5,
            forcerange=(-1, 1),
        )
        for i in range(2):
            piece = node(
                w, "body", name=f"belt{i}", pos=(0.641 + 0.06 * i, 0.354, 0.0291)
            )
            node(piece, "freejoint", name=f"piece{i}")
            box(
                piece,
                (0, 0, 0),
                (0.028, 0.023, 0.008),
                "D99B36",
                mass=0.025,
                name=f"piece_geom{i}",
            )
            for j in range(-2, 3):
                trim(piece, (j * 0.01, 0, 0.008), (0.004, 0.017, 0.001), "41454B")
    from .decor import furnish

    furnish(root, w, layout, kind)
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))

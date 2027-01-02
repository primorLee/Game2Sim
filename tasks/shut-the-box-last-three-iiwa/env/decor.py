"""Furniture and fittings have contact. Inlaid graphics use the underlying solid."""

import math
import xml.etree.ElementTree as ET

from env.layout import KEY, PIVOT, SLIDER
from env.robot import DEX, PALM


def decorate(p):
    w = p.find("worldbody")
    ET.SubElement(
        w,
        "camera",
        name="player",
        pos=".89 -.095 .79",
        xyaxes=".22 .976 0 -.85 .192 .49",
        fovy="38",
    )
    ET.SubElement(
        w,
        "camera",
        name="room",
        pos="1.32 -1.04 1.02",
        xyaxes=".73 .68 0 -.33 .36 .875",
        fovy="45",
    )
    ET.SubElement(
        w,
        "camera",
        name="detail",
        pos=".795 0 .44",
        xyaxes="0 1 0 -.67 0 .74",
        fovy="28",
    )
    hand = p.find(f".//body[@name='{PALM}']")
    ET.SubElement(
        hand,
        "camera",
        name="wrist",
        pos="-.124 0 .018" if DEX else "-.106 0 .023",
        xyaxes="0 1 0 .63 0 -.776",
        fovy="78",
    )
    ET.SubElement(
        w,
        "light",
        pos=".76 -.27 .86",
        dir="-.25 .31 -.93",
        cutoff="50",
        diffuse=".59 .53 .43",
        specular=".35 .32 .23",
        attenuation="1 0 .2",
    )
    ET.SubElement(
        w,
        "light",
        pos=".32 .3 .7",
        dir=".1 -.45 -1",
        cutoff="62",
        castshadow="false",
        diffuse=".35 .38 .41",
        specular=".16 .16 .16",
        attenuation="1 0 .2",
    )
    v = ET.SubElement(p, "visual")
    ET.SubElement(v, "global", offwidth="1280", offheight="720")
    ET.SubElement(
        v,
        "headlight",
        ambient=".34 .33 .32",
        diffuse=".14 .14 .14",
        specular=".06 .06 .06",
    )
    ET.SubElement(v, "quality", shadowsize="3072", offsamples="4")
    ET.SubElement(v, "map", znear=".003", zfar="6", shadowscale="1.0")
    assets = p.find("asset")
    for name, sz, rep in [
        ("oak", 1024, "2 2"),
        ("walnut", 512, "1 1"),
        ("enamel", 1536, "1 1"),
        ("plaque", 256, "1 1"),
        ("shut", 256, "1 1"),
    ] + [("ivory" + str(n), 256, "1 1") for n in range(1, 10)]:
        ET.SubElement(
            assets,
            "texture",
            name=name,
            type="2d",
            builtin="flat",
            width=str(sz),
            height=str(sz),
        )
        ET.SubElement(
            assets,
            "material",
            name=name,
            texture=name,
            texrepeat=rep,
            specular=".09" if name == "enamel" else ".23",
            shininess=".38",
        )
    for name, mat in [("surface", "enamel"), ("table", "oak")] + [
        (f"piece{n}", "walnut") for n in range(1, 10)
    ]:
        g = p.find(f".//geom[@name='{name}']")
        g.attrib.pop("rgba", None)
        g.set("material", mat)
    for name, colour, gloss in [
        ("brass", ".87 .61 .28", 0.85),
        ("rim", ".39 .22 .08", 0.75),
        ("bone", ".96 .90 .73", 0.33),
        ("ink", ".045 .075 .080", 0.39),
        ("tea", ".18 .07 .028", 0.82),
        ("red", ".68 .105 .05", 0.42),
        ("porcelain", ".71 .81 .78", 0.65),
        ("ebony", ".07 .065 .047", 0.12),
    ]:
        ET.SubElement(
            assets,
            "material",
            name=name,
            rgba=colour + " 1",
            specular=str(gloss),
            shininess=".54",
        )

    def shape(kind, mat, xyz, sz, parent=w, **attr):
        def v(a):
            return " ".join(str(k) for k in a)

        # Printed skins are flush with their parent solid. Fixed fittings
        # share the exact render mesh with the collision solver.
        solid = attr.pop("solid", False)
        return ET.SubElement(
            parent,
            "geom",
            type=kind,
            material=mat,
            pos=v(xyz),
            size=v(sz),
            mass="0",
            contype="1" if solid else "0",
            conaffinity="1" if solid else "0",
            group="2",
            **attr,
        )

    def box(mat, x, y, z, a, b, c, parent=w, **kw):
        return shape("box", mat, (x, y, z), (a, b, c), parent, **kw)

    def disc(mat, x, y, z, r, h, parent=w, **kw):
        return shape("cylinder", mat, (x, y, z), (r, h), parent, **kw)

    for n in range(1, 10):
        t = w.find(f"body[@name='tile{n}']")
        box("ivory" + str(n), -0.036, 0, 0.00605, 0.032, 0.020, 0.00015, t)
        box("shut", -0.036, 0, -0.00605, 0.032, 0.020, 0.00015, t)
    for i in range(-5, 5):
        y = (i + 0.5) * 0.056
        box("rim", PIVOT, y, 0.032, 0.008, 0.004, 0.006, solid=True)
        shape(
            "cylinder",
            "brass",
            (PIVOT, y, 0.034),
            (0.004, 0.0065),
            solid=True,
            euler="1.5708 0 0",
        )
    for sign in (-1, 1):
        box("brass", SLIDER - 0.025, sign * 0.033, 0.0266, 0.035, 0.008, 0.0005)
        box("ink", SLIDER - 0.025, sign * 0.033, 0.0272, 0.032, 0.006, 0.0005)
        disc(
            "brass", 0, sign * 0.033, -0.034, 0.008, 0.002, w.find("body[@name='bar']")
        )
    for j in range(3):
        for sign in (-1, 1):
            box(
                "brass",
                0.556 - j * 0.009,
                0.007 * sign,
                0.0264,
                0.001,
                0.008,
                0.00035,
                euler=f"0 0 {sign * 0.62}",
            )
    # Walnut case, mitred rail caps, brass hardware and enamel deck.
    # Identical outer rail volumes constrain the arm in the rendered and replayed scene.
    for j, (x, y, a, b) in enumerate(
        [
            (0.27, 0, 0.010, 0.293),
            (0.67, 0, 0.010, 0.293),
            (0.47, -0.283, 0.19, 0.01),
            (0.47, 0.283, 0.19, 0.01),
        ]
    ):
        ET.SubElement(
            w,
            "geom",
            type="box",
            name="rail" + str(j),
            pos=f"{x} {y} .021",
            size=f"{a} {b} .019",
            group="3",
        )
    box("ebony", 0.47, 0, 0.002, 0.209, 0.293, 0.002)
    for sign in (-1, 1):
        x = 0.47 + sign * 0.200
        y = sign * 0.283
        box("walnut", x, 0, 0.021, 0.010, 0.293, 0.019)
        box("oak", x, 0, 0.039, 0.008, 0.291, 0.002)
        box("walnut", 0.47, y, 0.021, 0.190, 0.010, 0.019)
        box("oak", 0.47, y, 0.039, 0.19, 0.008, 0.002)
        box("brass", x, 0, 0.0411, 0.00075, 0.270, 0.00025)
        box("brass", 0.47, y, 0.0411, 0.177, 0.00075, 0.00025)
        box("rim", x - sign * 0.010, 0, 0.027, 0.001, 0.273, 0.001)
        box("rim", 0.47, y - sign * 0.010, 0.027, 0.19, 0.001, 0.001)
        for side in (-1, 1):
            box("brass", x, side * 0.270, 0.0415, 0.010, 0.023, 0.0007)
            box("brass", x - sign * 0.021, side * 0.283, 0.0415, 0.011, 0.010, 0.0007)
            box("brass", x + sign * 0.010, side * 0.270, 0.023, 0.0007, 0.023, 0.019)
            box("brass", x - sign * 0.011, side * 0.293, 0.023, 0.021, 0.0007, 0.019)
            for xx, yy in [(x, side * 0.259), (x - sign * 0.020, side * 0.283)]:
                disc("rim", xx, yy, 0.0423, 0.0025, 0.00035)
                box("ink", xx, yy, 0.0427, 0.0003, 0.0017, 0.00005, euler="0 0 .63")
    for yy in (-0.144, 0.144):
        box("brass", 0.681, yy, 0.022, 0.001, 0.021, 0.013)
        box("rim", 0.683, yy, 0.024, 0.001, 0.011, 0.011)
        box("brass", 0.685, yy, 0.024, 0.001, 0.008, 0.009)
        disc("brass", 0.684, yy, 0.019, 0.003, 0.017, euler="1.570796 0 0")
    # A dark sleeve on the drawbar with two brass end collars.
    bar = w.find("body[@name='bar']")
    for y in [-0.029, 0.029]:
        shape("cylinder", "brass", (0, y, 0), (0.0093, 0.0024), bar, euler="1.5708 0 0")
    shape("cylinder", "walnut", (0, 0, 0), (0.0092, 0.0265), bar, euler="1.5708 0 0")
    # Plunger flange, moving key cap and two electronic dice.
    # An open annulus lets the key descend without striking a solid disk.
    for j in range(32):
        theta = j * math.tau / 32
        for mat, r, dz, half_width, half_height in [
            ("rim", 0.032, 0.029, 0.004, 0.003),
            ("brass", 0.031, 0.032, 0.003, 0.0015),
            ("ink", 0.029, 0.0335, 0.001, 0.0006),
        ]:
            box(
                mat,
                KEY[0] + r * math.cos(theta),
                KEY[1] + r * math.sin(theta),
                dz,
                half_width,
                r * 0.099,
                half_height,
                solid=True,
                euler=f"0 0 {theta}",
            )
    for dx in [-0.022, 0.022]:
        for dy in [-0.022, 0.022]:
            disc("rim", KEY[0] + dx, KEY[1] + dy, 0.0339, 0.0018, 0.0002)
    key = w.find("body[@name='key']")
    disc("red", 0, 0, 0.0055, 0.0269, 0.0007, key)
    disc("brass", 0, 0, 0.00625, 0.021, 0.0001, key)
    disc("red", 0, 0, 0.0064, 0.0198, 0.0001, key)
    for dx, dy in [(-0.008, -0.008), (0, 0), (0.008, 0.008)]:
        disc("bone", dx, dy, 0.0066, 0.003, 0.0002, key)
    box("rim", 0.546, 0.149, 0.027, 0.029, 0.056, 0.001, solid=True)
    box("brass", 0.546, 0.149, 0.028, 0.027, 0.054, 0.0005, solid=True)
    box("ink", 0.546, 0.149, 0.029, 0.026, 0.053, 0.0005, solid=True)
    for side, y in enumerate((0.124, 0.174)):
        box("bone", 0.546, y, 0.0298, 0.020, 0.020, 0.0004, solid=True)
        for i in range(9):
            disc(
                "ink",
                0.546 + (i // 3 - 1) * 0.0116,
                y + (i % 3 - 1) * 0.0116,
                0.0304,
                0.0036,
                0.00015,
                name=f"pip{side}_{i}",
            )
    # Panelled back wall and wainscot behind the desk, outside the arm workspace.
    for i in range(-6, 7):
        y = i * 0.20
        box("walnut", -0.602, y, 0.19, 0.016, 0.0995, 0.81, solid=True)
        box("oak", -0.58, y + 0.095, 0.19, 0.012, 0.009, 0.81, solid=True)
    for h in (-0.14, 0.32, 0.82):
        box("oak", -0.573, 0, h, 0.018, 1.29, 0.018, solid=True)
        box("brass", -0.554, 0, h - 0.012, 0.001, 1.29, 0.002, solid=True)
    box("walnut", 0.12, 0.99, 0.19, 0.8, 0.022, 0.81, solid=True)
    box("oak", 0.12, 0.955, 0.32, 0.8, 0.018, 0.018, solid=True)
    box("walnut", 0.12, -0.99, 0.19, 0.8, 0.022, 0.81, solid=True)
    box("oak", 0.12, -0.955, 0.32, 0.8, 0.018, 0.018, solid=True)
    box("walnut", 0.12, 0, -0.601, 1.4, 1.25, 0.02, solid=True)
    for x in (-0.46, 1.05):
        for y in (-0.84, 0.84):
            box("walnut", x, y, -0.32, 0.042, 0.042, 0.26, solid=True)
    # Desk dressing stays outside the robot tools' swept region.
    for y in [-0.766, -0.554, -0.342, -0.13, 0.082, 0.294, 0.506, 0.718]:
        box("ebony", 0.31, y, 0.0001, 0.848, 0.00045, 0.00009)
    # A brass die emblem and a screwed-down rules plaque are parts of the desk.
    for mat, z, r, h in [
        ("walnut", 0.005, 0.068, 0.005),
        ("brass", 0.011, 0.062, 0.001),
        ("rim", 0.0125, 0.056, 0.0005),
    ]:
        disc(mat, 0.345, -0.378, z, r, h, solid=True)
    box("ink", 0.345, -0.378, 0.013, 0.034, 0.034, 0.001, solid=True, euler="0 0 -.22")
    for i, j in [(0, 0), (-1, -1), (1, 1), (1, -1), (-1, 1)]:
        disc(
            "brass",
            0.345 + 0.0195 * i + 0.0044 * j,
            -0.378 + 0.0195 * j - 0.0044 * i,
            0.0142,
            0.005,
            0.0003,
        )
    plaque = ET.SubElement(
        w, "body", name="rule_plate", pos=".516 .421 0", euler="0 0 -.14"
    )
    box("walnut", 0, 0, 0.009, 0.125, 0.086, 0.009, plaque, solid=True)
    box("brass", 0, 0, 0.018, 0.121, 0.081, 0.002, plaque, solid=True)
    box("plaque", 0, 0, 0.020, 0.116, 0.076, 0.001, plaque, solid=True)
    for x in [-0.109, 0.109]:
        for y in [-0.069, 0.069]:
            disc("rim", x, y, 0.021, 0.003, 0.0006, plaque, solid=True)
            box("brass", x, y, 0.02165, 0.0004, 0.0024, 0.0001, plaque, euler="0 0 .63")

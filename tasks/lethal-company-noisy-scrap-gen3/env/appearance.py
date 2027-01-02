"""Yard surfaces and contact fixtures. Body masses come from the scene model."""

from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np


def vec(v):
    return " ".join(f"{float(s):.7g}" for s in v)


# Seven segments, ordered clockwise from the top, then the middle.
SEGMENTS = (
    "abcdef",
    "bc",
    "abdeg",
    "abcdg",
    "bcfg",
    "acdfg",
    "acdefg",
    "abc",
    "abcdefg",
    "abcdfg",
)


def show_status(model, cargo, value, sealed):
    """Set instrument lights from the same public numbers in live and saved views."""
    dark = model.material("unlit").id
    green = model.material("greenled").id
    amber = model.material("amberled").id
    for i, digit in enumerate(f"{value:03d}"):
        for seg in "abcdefg":
            g = model.geom(f"digit{i}_{seg}").id
            model.geom_matid[g] = amber if seg in SEGMENTS[int(digit)] else dark
    for i in range(5):
        model.geom_matid[model.geom(f"load{i}").id] = green if i < cargo else dark
    for i in range(3):
        model.geom_matid[model.geom(f"latch{i}").id] = green if sealed else amber


def dress(root):
    folder = Path(__file__).with_name("materials")
    world = root.find("worldbody")
    assets = root.find("asset")
    visual = root.find("visual")
    visual.find("global").attrib.update(offwidth="1920", offheight="1080")
    ET.SubElement(visual, "quality", shadowsize="2048", offsamples="4", numslices="32")
    ET.SubElement(visual, "headlight", active="0")
    ET.SubElement(visual, "map", znear=".002", zfar="8", shadowscale=".63", haze=".05")

    ET.SubElement(
        assets,
        "texture",
        type="skybox",
        name="dusk",
        file=str(folder / "dusk.png"),
        gridsize="2 3",
        gridlayout="RLUDFB",
    )

    def material(name, color, shine=0.22, gloss=0.25, emit=0):
        return ET.SubElement(
            assets,
            "material",
            name=name,
            rgba=vec([c / 255 for c in color] + [1]),
            specular=str(shine),
            shininess=str(gloss),
            emission=str(emit),
        )

    def texture(name, shine=0.10):
        entry = material(name, (255, 255, 255), shine, 0.2)
        entry.set("texture", name)
        tex = ET.SubElement(
            assets,
            "texture",
            name=name,
            type="cube",
            file=str(folder / (name + ".png")),
        )
        if name == "floor":
            tex.set("type", "2d")
            entry.attrib.update(texuniform="true", texrepeat=".55 .55")
        else:
            tex.attrib.update(gridsize="1 1", gridlayout=".")

    for name, shine in [
        ("floor", 0.09),
        ("paint", 0.29),
        ("concrete", 0.08),
        ("steel", 0.64),
        ("bluegrey", 0.34),
        ("mat", 0.12),
        ("warning", 0.19),
        ("ochre", 0.34),
        ("redox", 0.22),
        ("jade", 0.2),
        ("hatch_id", 0.1),
        ("electric", 0.1),
        ("service", 0.1),
        ("hold", 0.1),
        ("push", 0.1),
        ("value", 0.0),
        ("outer", 0.1),
        ("lane", 0.1),
    ]:
        texture(name, shine)
    for name in ("depot", "freight", "lock", "safety", "cold", "motor", "cell", "tag"):
        texture(name)
    material("unlit", (32, 44, 46), 0.06)
    material("rubber", (21, 28, 31), 0.15, 0.24)
    material("gunmetal", (46, 55, 61), 0.55, 0.34)
    material("brass", (198, 138, 57), 0.6, 0.35)
    material("aluminium", (193, 205, 211), 0.8, 0.38)
    material("chalk", (231, 222, 196), 0.19)
    material("lamp", (255, 245, 211), 0.0, emit=1.0)
    material("greenled", (66, 255, 189), 0.2, emit=0.95)
    material("amberled", (255, 128, 16), 0.2, emit=0.85)

    def shape(parent, typ, pos, size, mat, **kwargs):
        # Contact the actual fixtures, including the spaces between rails.
        # The rack and bay already have load-bearing geoms. Their flat
        # coatings must not take contacts away from those support sensors.
        fixed = parent is world
        # The bumper already covers its paint, trim and lamps (0–8 mm).
        # A separate contact on those overlays would duplicate the impact.
        bumper_trim = parent.get("name") == "base" and pos[2] < 0.26
        moving = parent.get("name") in {"guard", "base", "hand"} and not bumper_trim
        # Painted stripes on the floor, like the rack markings, share
        # their support surface. A raised collision ridge would snag wheels.
        marking = typ == "box" and pos[2] + size[2] <= 0.006
        coating = 0.36 < pos[0] < 0.75 and 0.76 <= pos[2] <= 0.768
        skin = fixed and (marking or coating)
        return ET.SubElement(
            parent,
            "geom",
            type=typ,
            pos=vec(pos),
            size=vec(size),
            material=mat,
            contype="2" if fixed and not skin else "1" if moving else "0",
            conaffinity="3" if moving else "0",
            mass="0",
            group="1",
            **kwargs,
        )

    def box(pos, sz, mat, b=world, **kw):
        return shape(b, "box", pos, sz, mat, **kw)

    def cyl(pos, r, h, mat, b=world, axis="z"):
        angles = {"x": "0 1.570796 0", "y": "1.570796 0 0", "z": "0 0 0"}
        return shape(b, "cylinder", pos, (r, h), mat, euler=angles[axis])

    def tube(a, b, r, mat):
        return ET.SubElement(
            world,
            "geom",
            type="capsule",
            fromto=vec((*a, *b)),
            size=str(r),
            material=mat,
            contype="2",
            conaffinity="0",
            mass="0",
            group="1",
        )

    def coat(g, mat):
        g.attrib.pop("rgba", None)
        g.set("material", mat)

    def plate(tag, pos, w, h):
        box(pos, (0.002, w / 2, h / 2), tag)

    # Floor, concrete footing, steel wall cladding and the receiving hatch.
    coat(world.find("geom[@type='plane']"), "floor")
    for g in world.findall("geom"):
        if g.get("name", "").startswith(("wall", "end")):
            coat(g, "concrete")
        if g.get("name", "").startswith("leg"):
            coat(g, "gunmetal")
    box((1.17, -3.56, 1.73), (0.09, 1.58, 1.67), "paint")
    box((-0.97, -5.115, 1.68), (2.15, 0.1, 1.72), "paint")
    for y in np.arange(-4.95, -1.8, 0.38):
        box((1.045, y, 1.72), (0.022, 0.015, 1.64), "gunmetal")
        box((1.019, y, 1.74), (0.007, 0.006, 1.66), "steel")
        for z in (0.17, 0.74, 1.33, 1.84, 2.56):
            cyl((1.008, y, z), 0.009, 0.006, "aluminium", axis="x")
    box((0.995, -2.01, 1.26), (0.047, 0.05, 1.25), "gunmetal")
    for z in (0.095, 0.48, 1.79, 2.26):
        box((1.018, -3.50, z), (0.029, 1.50, 0.028), "gunmetal")
        box((0.985, -3.50, z + 0.016), (0.006, 1.50, 0.005), "steel")
    for x in np.arange(-2.8, 1.1, 0.24):
        box((x, -4.99, 1.50), (0.028, 0.02, 1.48), "bluegrey")
    # Recessed roll shutter with capped slats.
    box((1.003, -3.53, 1.06), (0.04, 0.68, 0.70), "rubber")
    for i in range(17):
        z = 0.45 + 0.076 * i
        box((0.962, -3.53, z), (0.018, 0.635, 0.034), "bluegrey")
        box((0.944, -3.53, z + 0.026), (0.004, 0.632, 0.004), "steel")
    for x in (-0.48, -0.391):
        box((x, -3.6, 0.001), (0.008, 0.97, 0.001), "ochre")
    for y in (-4.21, -2.85):
        box((0.949, y, 1.03), (0.065, 0.052, 0.94), "gunmetal")
        box((0.879, y, 1.07), (0.009, 0.036, 0.86), "ochre")
        for z in (0.29, 0.62, 0.95, 1.28, 1.61, 1.88):
            cyl((0.867, y, z), 0.009, 0.003, "steel", axis="x")
    box((0.949, -3.53, 1.78), (0.064, 0.733, 0.089), "gunmetal")
    box((0.875, -3.53, 1.73), (0.023, 0.565, 0.024), "steel")
    box((0.851, -3.53, 1.727), (0.012, 0.534, 0.012), "lamp")
    plate("depot", (0.933, -3.257, 1.316), 0.598, 0.223)
    plate("electric", (0.832, -4.52, 1.017), 0.218, 0.061)
    plate("service", (0.831, -4.52, 1.099), 0.247, 0.033)
    for dy in (-0.135, 0.135):
        for z in (0.774, 1.241):
            cyl((0.833, -4.52 + dy, z), 0.007, 0.006, "aluminium", axis="x")
    # Supply conduits and an electrical enclosure.
    for j in range(3):
        box((0.834, -4.59 + j * 0.07, 1.17), (0.006, 0.032, 0.032), "gunmetal")
    for k, mat in enumerate(("steel", "redox", "steel")):
        y = -2.68 + 0.087 * k
        tube((0.944, y, 0.1), (0.944, y, 2.33), 0.022, mat)
        for z in (0.29, 1.01, 1.81):
            cyl((0.944, y, z), 0.028, 0.018, "gunmetal")
    box((0.964, -4.52, 1.00), (0.106, 0.18, 0.28), "gunmetal", name="supply_box")
    box((0.851, -4.52, 1.0), (0.014, 0.173, 0.271), "bluegrey")
    for i in range(8):
        box((0.830, -4.52, 0.8 + i * 0.015), (0.009, 0.134, 0.004), "rubber")
    for j, mat in enumerate(("greenled", "amberled", "rubber")):
        cyl((0.824, -4.59 + j * 0.07, 1.17), 0.021, 0.012, "rubber", axis="x")
        cyl((0.811, -4.59 + j * 0.07, 1.17), 0.014, 0.006, mat, axis="x")
    for y in (-4.60, -4.51, -4.42):
        tube((0.924, y, 0.72), (0.924, y, 0.11), 0.013, "rubber")
    # Metal bench with inset rubber pads and brushed aluminium extrusions.
    coat(world.find("geom[@name='rack']"), "gunmetal")
    box((0.5545, -3.60, 0.762), (0.1905, 0.621, 0.00495), "steel")
    box((0.362, -3.6, 0.703), (0.004, 0.616, 0.018), "ochre")
    for y in (-4.11, -3.09):
        box((0.5545, y, 0.337), (0.121, 0.048, 0.327), "paint")
        box((0.5545, y, 0.035), (0.143, 0.073, 0.035), "gunmetal")
        box((0.5545, y, 0.635), (0.159, 0.063, 0.026), "steel")
        box((0.431, y, 0.331), (0.005, 0.022, 0.255), "bluegrey")
        for z in (0.13, 0.55, 0.636):
            cyl((0.42, y, z), 0.009, 0.008, "steel", axis="x")
    box((0.586, -3.60, 0.20), (0.05, 0.51, 0.035), "steel")
    for i, y in enumerate(np.linspace(-4.04, -3.16, 5)):
        box((0.55, y, 0.7671), (0.145, 0.097, 0.00018), "mat")
        box((0.392, y, 0.76725), (0.006, 0.09, 0.00019), "ochre")
        for x in (0.377, 0.726):
            cyl((x, y - 0.095, 0.7673), 0.0045, 0.0012, "gunmetal")
        for x in (0.418, 0.667):
            for dy in (-0.080, 0.080):
                box((x, y + dy, 0.7676), (0.011, 0.0014, 0.0002), "chalk")
        box((0.356, y, 0.706), (0.002, 0.043, 0.013), "rubber")
        for tick in range(i + 1):
            box(
                (0.353, y - 0.006 * i + 0.012 * tick, 0.706),
                (0.001, 0.003, 0.007),
                "chalk",
            )
    for y in (-4.21, -2.99):
        box((0.5545, y, 0.707), (0.189, 0.011, 0.043), "steel")
        for x in (0.387, 0.696):
            cyl((x, y - 0.012, 0.71), 0.008, 0.005, "gunmetal", axis="y")
    # Five palm-sized salvage components. The matching modules are identical.
    for i in range(5):
        b = world.find(f"body[@name='piece{i}']")
        coat(b.find("geom"), ("redox", "jade", "bluegrey", "ochre", "ochre")[i])
        for z in (-0.030, 0.030):
            box((0, 0, z), (0.0425, 0.0255, 0.0028), "gunmetal", b)
        for x in (-0.037, 0.037):
            for y in (-0.019, 0.019):
                cyl((x, y, 0.0353), 0.0026, 0.0012, "aluminium", b)
        if i == 0:
            for x in (-0.021, 0.021):
                cyl((x, 0, 0.036), 0.012, 0.002, "rubber", b)
                cyl((x, 0, 0.039), 0.007, 0.002, "brass", b)
            box((-0.043, 0, 0.010), (0.001, 0.021, 0.009), "cell", b)
            for j in range(3):
                box(
                    (-0.0426, 0, -0.013 + 0.007 * j),
                    (0.001, 0.016, 0.0018),
                    "gunmetal",
                    b,
                )
        elif i == 1:
            for x in np.linspace(-0.033, 0.033, 10):
                box((x, 0, 0.036), (0.0018, 0.015, 0.002), "aluminium", b)
            cyl((-0.043, 0, 0), 0.017, 0.002, "rubber", b, "x")
            cyl((-0.046, 0, 0), 0.011, 0.002, "brass", b, "x")
        elif i == 2:
            box((0, 0, 0.036), (0.026, 0.015, 0.002), "rubber", b)
            for x in (-0.017, 0, 0.017):
                box((x, 0, 0.038), (0.005, 0.009, 0.001), "greenled", b)
            box((-0.043, 0, 0.018), (0.001, 0.019, 0.008), "steel", b)
            for y in (-0.009, 0.009):
                cyl((-0.044, y, 0), 0.006, 0.002, "aluminium", b, "x")
        else:
            for r, z, mat in (
                (0.019, 0.0356, "gunmetal"),
                (0.015, 0.037, "brass"),
                (0.008, 0.038, "steel"),
            ):
                cyl((-0.009, 0, z), r, 0.0016, mat, b)
            box((-0.009, 0, 0.040), (0.013, 0.002, 0.001), "gunmetal", b)
            for a in np.arange(8) * np.pi / 4:
                cyl(
                    (-0.009 + 0.012 * np.cos(a), 0.012 * np.sin(a), 0.0395),
                    0.0011,
                    0.001,
                    "gunmetal",
                    b,
                )
            box((-0.043, 0, 0.024), (0.001, 0.02, 0.007), "tag", b)
            for j in range(5):
                box(
                    (0.025, 0.006 * j - 0.012, 0.0356),
                    (0.008, 0.001, 0.001),
                    "rubber",
                    b,
                )
            cyl((-0.043, 0, 0), 0.014, 0.002, "steel", b, "x")
            cyl((-0.045, 0, 0), 0.009, 0.002, "gunmetal", b, "x")
            cyl((-0.047, 0, 0), 0.005, 0.002, "brass", b, "x")
    # The mobile platform has a flanged shoulder, fixed pedestal and access panels.
    platform = world.find("body[@name='base']")
    coat(platform.find("geom[@name='bumper']"), "bluegrey")
    cyl((0, 0, 0.27), 0.126, 0.015, "gunmetal", platform)
    cyl((0, 0, 0.282), 0.114, 0.004, "ochre", platform)
    for s in (-1, 1):
        box((s * 0.277, 0, 0.208), (0.007, 0.222, 0.025), "gunmetal", platform)
        box((s * 0.284, 0, 0.20), (0.001, 0.20, 0.006), "ochre", platform)
        box((0, s * 0.226, 0.245), (0.265, 0.006, 0.009), "rubber", platform)
        for x in (-0.19, 0.19):
            cyl((x, s * 0.249, 0.081), 0.049, 0.004, "steel", platform, "y")
            cyl((x, s * 0.254, 0.081), 0.028, 0.004, "gunmetal", platform, "y")
            cyl((x, s * 0.26, 0.081), 0.013, 0.004, "brass", platform, "y")
    for x in (-0.225, 0.225):
        for y in (-0.17, 0.17):
            cyl((x, y, 0.259), 0.011, 0.002, "steel", platform)
            cyl((x, y, 0.262), 0.005, 0.002, "gunmetal", platform)
    for x in (-0.18, 0.18):
        for j in range(6):
            box((x, -0.07 + 0.028 * j, 0.26), (0.042, 0.005, 0.002), "rubber", platform)
    for j in range(16):
        box(
            (-0.283, -0.15 + 0.020 * j, 0.116),
            (0.004, 0.005, 0.036),
            "rubber",
            platform,
        )
    # Rigid mounting plate and a four-direction optical head. The gimbal-free
    # sensor post sits behind the arm, clear of the elbow and the load.
    coat(platform.find("geom[@name='pedestal']"), "steel")
    for z, r, h, mat in [
        (0.302, 0.106, 0.014, "rubber"),
        (0.337, 0.104, 0.016, "bluegrey"),
        (0.386, 0.111, 0.018, "gunmetal"),
        (0.407, 0.121, 0.007, "aluminium"),
    ]:
        cyl((0, 0, z), r, h, mat, platform)
    for y in (-0.066, 0.066):
        box((-0.218, y, 0.307), (0.042, 0.021, 0.055), "steel", platform)
    box((-0.218, 0, 0.876), (0.024, 0.021, 0.604), "gunmetal", platform)
    box((-0.244, 0, 0.88), (0.004, 0.012, 0.54), "steel", platform)
    for z in (0.344, 0.58, 1.08, 1.43):
        box((-0.22, 0, z), (0.032, 0.033, 0.018), "ochre", platform)
    cyl((-0.22, 0, 1.525), 0.058, 0.044, "gunmetal", platform)
    for z in (1.477, 1.572):
        cyl((-0.22, 0, z), 0.061, 0.006, "steel", platform)
    cyl((-0.22, 0, 1.58), 0.042, 0.006, "greenled", platform)
    for s in (-1, 1):
        for pos, axis in [
            ((-0.22 + s * 0.052, 0, 1.525), "x"),
            ((-0.22, s * 0.052, 1.525), "y"),
        ]:
            cyl(pos, 0.028, 0.009, "rubber", platform, axis)
        box((s * 0.282, 0, 0.139), (0.006, 0.117, 0.038), "motor", platform)
        for x in (-0.20, 0.20):
            box((s * 0.285, x, 0.208), (0.003, 0.019, 0.007), "lamp", platform)
        box((0, s * 0.233, 0.184), (0.096, 0.004, 0.008), "amberled", platform)
    hand = platform.find(".//body[@name='hand']")
    box((-0.082, 0, 0.009), (0.028, 0.022, 0.009), "steel", hand)
    box((-0.113, 0, 0.016), (0.016, 0.027, 0.019), "gunmetal", hand)
    cyl((-0.12, 0, 0.037), 0.013, 0.004, "rubber", hand)
    box((-0.129, 0, 0.02), (0.001, 0.016, 0.003), "greenled", hand)

    # Ceiling strip and local work light.
    box((-0.4, -3.4, 2.78), (0.135, 1.16, 0.045), "gunmetal")
    box((-0.4, -3.4, 2.73), (0.109, 1.12, 0.01), "lamp")
    box((-1.1, -4.51, 1.65), (0.092, 0.11, 0.018), "gunmetal")
    box((-1.1, -4.51, 1.626), (0.077, 0.09, 0.01), "lamp")

    # Sealed cargo hatch. Five recessed pads and the spring-loaded departure lever.
    coat(world.find("geom[@name='bay']"), "steel")
    coat(world.find("geom[@name='switch']"), "gunmetal")
    lever = world.find("body[@name='handle']")
    coat(lever.find("geom[@name='knob']"), "redox")
    box((-0.035, 0, 0.1643), (0.015, 0.057, 0.0005), "warning", lever)
    for side in (-1, 1):
        cyl((-0.035, side * 0.066, 0.141), 0.014, 0.001, "steel", lever, axis="y")
        cyl((-0.035, side * 0.067, 0.141), 0.006, 0.001, "brass", lever, axis="y")
        box((0.5545, 4.4 + side * 0.047, 0.644), (0.038, 0.011, 0.035), "steel")
    cyl((0.5545, 4.4, 0.660), 0.018, 0.063, "brass", axis="y")
    box((0.456, 4.4, 0.534), (0.004, 0.079, 0.074), "ochre")
    plate("push", (0.448, 4.4, 0.534), 0.144, 0.07)
    box((0.548, 3.60, 0.333), (0.177, 0.581, 0.332), "paint")
    box((0.361, 3.6, 0.602), (0.015, 0.566, 0.047), "gunmetal")
    box((0.344, 3.6, 0.598), (0.003, 0.530, 0.008), "greenled")
    box((0.363, 3.6, 0.702), (0.003, 0.613, 0.021), "jade")
    for y in np.linspace(3.16, 4.04, 5):
        box((0.55, y, 0.7667), (0.142, 0.098, 0.0002), "mat")
        box((0.392, y, 0.7669), (0.007, 0.091, 0.0002), "jade")
        for x in (0.409, 0.693):
            for dy in (-0.079, 0.079):
                box((x, y + dy, 0.7671), (0.012, 0.002, 0.0002), "chalk")
        box((0.366, y, 0.308), (0.008, 0.102, 0.219), "bluegrey")
        for i in range(6):
            box((0.354, y, 0.15 + 0.026 * i), (0.005, 0.071, 0.005), "rubber")
    box((1.17, 3.61, 1.74), (0.098, 1.53, 1.66), "paint")
    box((0.996, 3.68, 1.25), (0.058, 1.02, 1.20), "gunmetal")
    for y in (3.12, 4.24):
        box((0.927, y, 1.16), (0.034, 0.544, 1.077), "bluegrey")
        for z in (0.4, 1.94):
            box((0.88, y, z), (0.015, 0.54, 0.038), "steel")
        for z in (1.06, 1.13, 1.20):
            box((0.877, y, z), (0.011, 0.468, 0.018), "paint")
        box((0.89, y, 1.5), (0.03, 0.456, 0.17), "rubber")
        box((0.85, y, 1.5), (0.014, 0.444, 0.157), "paint")
    plate("freight", (0.829, 3.12, 1.50), 0.832, 0.30)
    for y in (2.55, 4.81):
        box((0.905, y, 1.16), (0.096, 0.068, 1.15), "gunmetal")
        box((0.805, y, 1.18), (0.007, 0.027, 1.04), "jade")
        for z in (0.12, 0.78, 1.65, 2.19):
            cyl((0.795, y, z), 0.017, 0.008, "steel", axis="x")
    for z in (2.26, 2.57):
        box((0.947, 3.68, z), (0.111, 1.21, 0.058), "gunmetal")
        box((0.829, 3.68, z - 0.017), (0.009, 0.854, 0.011), "greenled")
    for y in (2.16, 2.29, 4.95):
        tube((0.954, y, 0.13), (0.954, y, 3.26), 0.044, "steel")
        for z in (0.26, 1.52, 2.62):
            cyl((0.954, y, z), 0.054, 0.032, "paint")
    for x in (-0.48, -0.391):
        box((x, 3.84, 0.002), (0.008, 0.97, 0.001), "jade")
    for y in (2.88, 4.78):
        box((0.152, y, 0.002), (0.622, 0.013, 0.001), "jade")

    # The divider and outer wall form two continuous routes around a service module.
    coat(world.find("geom[@name='divider']"), "paint")
    for x, sign in ((-3.83, -1), (-1.33, 1)):
        for z in (0.12, 1.206):
            box((x, 0, z), (0.019, 2.524, 0.043), "gunmetal")
        for y in np.linspace(-2.47, 2.47, 21):
            box((x, y, 0.66), (0.015, 0.029, 0.51), "bluegrey")
        for y in (-2.47, 2.47):
            box((x + sign * 0.019, y, 0.66), (0.01, 0.04, 0.51), "ochre")
        for y in (-1.86, 0, 1.86):
            box((x + sign * 0.021, y, 1.17), (0.008, 0.21, 0.014), "amberled")
    for sign in (-1, 1):
        y = 2.53 * sign
        for x in (-3.715, -2.58, -1.445):
            box((x, y, 0.67), (0.068, 0.021, 0.62), "gunmetal")
            box((x, y + 0.023 * sign, 0.67), (0.042, 0.005, 0.54), "warning")
        for z in (0.12, 1.16):
            box((-2.58, y, z), (1.219, 0.016, 0.034), "steel")
        for x in (-3.18, -2.0):
            for i in range(9):
                box((x, y, 0.38 + 0.064 * i), (0.408, 0.022, 0.02), "bluegrey")
    for y in np.linspace(-2.14, 2.14, 6):
        box((-2.58, y, 1.304), (1.176, 0.396, 0.008), "bluegrey")
        for x in (-3.62, -1.54):
            box((x, y, 1.316), (0.024, 0.332, 0.005), "steel")
    for x in (-5.01, -3.93, -1.21, 0.84):
        box((x, 0, 0.002), (0.017, 2.54, 0.001), "ochre")
    # Outside the facility exit the walkways are open to the horizon. The concrete
    # parapets are also the colliders. The rail tubes have open gaps.
    for y in np.linspace(-4.85, 4.85, 13):
        box((-5.111, y, 0.67), (0.035, 0.036, 0.67), "bluegrey")
        box((-5.077, y, 1.102), (0.004, 0.024, 0.095), "ochre")
    for z, mat in ((0.29, "gunmetal"), (1.19, "steel"), (1.34, "redox")):
        tube((-5.027, -5, z), (-5.027, 5, z), 0.044, mat)
    for y in (-3.52, 0, 3.52):
        box((-5.146, y, 1.386), (0.049, 0.168, 0.067), "gunmetal")
        box((-5.094, y, 1.386), (0.008, 0.143, 0.017), "amberled")
    for y in np.linspace(-1.72, 1.82, 6):
        box((1.039, y, 0.715), (0.023, 0.025, 0.716), "bluegrey")
    for z in (0.35, 1.04, 1.36):
        rail = tube(
            (0.957, -2.12, z),
            (0.957, 2.17, z),
            0.033,
            "ochre" if z > 1.3 else "gunmetal",
        )
        if z == 0.35:
            rail.set("name", "direct_rail")
    box((0.962, -1.41, 0.773), (0.023, 0.51, 0.17), "gunmetal")
    plate("lane", (0.937, -1.41, 0.773), 0.96, 0.18)
    plate("outer", (-3.852, 0, 0.69), 1.28, 0.32)

    # The aft bulkhead stops at the edge of the ship, leaving the long way
    # round exposed. Overhead lamps sit on steel outriggers.
    box((-0.16, 5.106, 1.75), (1.22, 0.085, 1.66), "paint")
    for x in np.arange(-1.26, 1.05, 0.56):
        box((x, 4.98, 1.68), (0.041, 0.029, 1.62), "bluegrey")
    for side in (-1, 1):
        extent = 1.28 if side == 1 else 3.0
        for z in (0.13, 1.43, 2.28):
            box((1.0 - extent, side * 4.94, z), (extent, 0.031, 0.033), "gunmetal")
        for x in (-4.5, -2.31):
            box((x, side * 4.99, 1.76), (0.037, 0.037, 0.292), "bluegrey")
            box((x, side * 4.91, 1.96), (0.46, 0.052, 0.07), "gunmetal")
            box((x, side * 4.851, 1.96), (0.398, 0.009, 0.024), "lamp")
        for x in np.linspace(-4.94, -1.43, 8 if side == 1 else 5):
            if side < 0 and x > -3.18:
                continue
            box((x, side * 5.013, 1.16), (0.025, 0.033, 0.524), "bluegrey")
        box((-3.22, side * 5.012, 1.69), (1.8, 0.025, 0.022), "ochre")
    for x0, x1, y in (
        (-5.095, -4.45, 0),
        (1.16, -0.10, 0),
        (1.16, -0.40, -3.92),
    ):
        box((x0, y, 2.045), (0.041, 0.052, 0.79), "gunmetal")
        for dy in (-0.72, 0.72):
            box(
                ((x0 + x1) / 2, y + dy, 2.842),
                (abs(x0 - x1) / 2 + 0.069, 0.022, 0.032),
                "gunmetal",
            )
        box((x0, y, 2.842), (0.037, 0.803, 0.032), "gunmetal")
        box((x1, y, 2.79), (0.086, 1.01, 0.044), "gunmetal")
        box((x1, y, 2.737), (0.068, 1.0, 0.011), "lamp")

    # Silhouettes of the adjacent plant. Keep all of these behind the parapet.
    for x, y, r, h in [
        (-9.1, -2.7, 0.89, 3.38),
        (-9.1, -4.78, 0.87, 3.16),
        (4.56, 3.77, 1.20, 3.89),
        (5.81, 1.47, 0.94, 3.48),
        (6.08, -1.15, 0.93, 2.99),
        (-6.84, 9.6, 0.93, 2.91),
    ]:
        cyl((x, y, (h - 3) / 2), r, (h + 3) / 2, "bluegrey")
        for f in (0.51, 0.84, 0.962, 1.0):
            cyl((x, y, h * f), r + 0.048, 0.048, "gunmetal")
        cyl((x, y, h + 0.096), r * 0.43, 0.1, "steel")
        for a in np.arange(0, 2 * np.pi, np.pi / 4):
            xx = x + r * np.cos(a)
            yy = y + r * np.sin(a)
            tube((xx, yy, 1.01), (xx, yy, h + 0.25), 0.019, "gunmetal")
        cyl((x, y, h + 0.28), 0.026, 0.213, "gunmetal")
        cyl((x, y, h + 0.497), 0.048, 0.041, "amberled")

    def relay(x, y, w, h):
        for a in (-1, 1):
            for b in (-1, 1):
                tube(
                    (x + a * w, y + b * w, -2.0),
                    (x + a * w * 0.45, y + b * w * 0.45, h),
                    0.029,
                    "gunmetal",
                )
        for t in np.arange(8) / 8:
            u = w * (1 - 0.55 * t)
            v = u - w * 0.55 / 8
            for a in (-1, 1):
                tube(
                    (x + a * u, y - u, t * h),
                    (x - a * v, y - v, (t + 0.125) * h),
                    0.019,
                    "gunmetal",
                )
                tube(
                    (x - u, y + a * u, t * h),
                    (x - v, y - a * v, (t + 0.125) * h),
                    0.019,
                    "gunmetal",
                )
        box((x, y, h), (0.49, 0.49, 0.059), "bluegrey")
        cyl((x, y, h + 0.38), 0.043, 0.38, "steel")
        cyl((x, y, h + 0.78), 0.068, 0.059, "amberled")
        for z in (h - 0.11, h - 0.88):
            box((x, y, z), (0.052, 1.17, 0.051), "gunmetal")
            for s in (-1, 1):
                cyl((x, y + s * 1.08, z - 0.169), 0.056, 0.128, "jade")

    relay(-8.38, 4.5, 0.46, 5.07)
    relay(-8.38, -6.58, 0.44, 4.53)
    relay(4.78, -3.28, 0.39, 4.63)
    for z in (4.96, 4.19):
        for side in (-1, 1):
            t = np.linspace(0.0, 1.0, 15)
            pts = [
                (
                    -8.38,
                    4.5 + side * 1.08 - 11.08 * f,
                    z - 0.54 * f - 0.31 - 2.3 * f * (1 - f),
                )
                for f in t
            ]
            for a, b in zip(pts, pts[1:]):
                tube(a, b, 0.014, "rubber")
    # A freighter backs up to the pad. Both roller shutters retract into the
    # upper cassette, behind a ribbed skirt with a row of running lights.
    material("ceramic", (167, 163, 143), 0.39, 0.32, 0.20)
    material("nav", (198, 45, 22), 0.22, 0.30, 0.78)
    material("primer", (118, 54, 31), 0.19, 0.40, 0.20)
    for shell, glow in [("bluegrey", 0.07), ("ochre", 0.08), ("redox", 0.075)]:
        assets.find(f"material[@name='{shell}']").set("emission", str(glow))
    box((-0.15, 4.57, 3.58), (1.139, 1.78, 0.673), "bluegrey")
    box((-0.15, 5.67, 2.43), (1.205, 0.606, 1.642), "paint")
    for z in (2.47, 4.20):
        box((-0.15, 4.44, z), (1.36, 2.04, 0.088), "gunmetal")
        box((-0.15, 2.395, z), (0.69, 0.012, 0.016), "amberled")
        box((-1.517, 3.86, z), (0.018, 1.13, 0.016), "amberled")
    for i in range(6):
        x = -1.26 + 0.444 * i
        box(
            (x, 2.468, 3.32),
            (0.217, 0.055, 0.77),
            "ceramic" if i in [0, 5] else "bluegrey",
        )
        for z in (2.615, 4.03):
            box((x, 2.401, z), (0.198, 0.012, 0.035), "gunmetal")
        box((x, 2.402, 3.664), (0.216, 0.012, 0.122), "primer")
        if 1 <= i <= 4:
            box((x, 2.392, 3.142), (0.185, 0.018, 0.24), "gunmetal")
            for blade in range(6):
                box(
                    (x, 2.36, 2.964 + 0.063 * blade),
                    (0.171, 0.017, 0.015),
                    "steel",
                    euler="-.23 0 0",
                )
        else:
            for z in (2.904, 3.889):
                box((x, 2.389, z), (0.068, 0.019, 0.032), "nav")
    for i in range(8):
        y = 2.698 + 0.46 * i
        box(
            (-1.456, y, 3.323),
            (0.059, 0.219, 0.77),
            "bluegrey" if i in (0, 1, 6, 7) else "ceramic",
        )
        box((-1.52, y, 3.664), (0.009, 0.218, 0.122), "primer")
        for z in (2.625, 4.005):
            box((-1.523, y, z), (0.012, 0.188, 0.047), "gunmetal")
        if i in (1, 2, 3):
            box((-1.53, y, 3.13), (0.02, 0.204, 0.161), "gunmetal")
            box((-1.553, y, 3.13), (0.009, 0.171, 0.133), "jade")
    # Telescoping support and running gear beyond the right fence.
    for x, y in [(1.808, 3.19), (1.808, 5.151), (-1.918, 5.969)]:
        box((x * 0.65, y, 2.883), (0.417, 0.284, 0.192), "gunmetal")
        for z, r, h, mat in [
            (2.934, 0.362, 0.731, "ceramic"),
            (3.36, 0.375, 0.117, "primer"),
            (3.719, 0.264, 0.067, "steel"),
            (2.42, 0.385, 0.096, "gunmetal"),
            (2.304, 0.39, 0.017, "amberled"),
            (2.065, 0.341, 0.188, "bluegrey"),
            (1.851, 0.362, 0.027, "gunmetal"),
        ]:
            cyl((x, y, z), r, h, mat)
        for az in np.arange(8) * np.pi / 4:
            u, v = x + 0.352 * np.cos(az), y + 0.352 * np.sin(az)
            tube((u, v, 2.39), (u, v, 3.32), 0.019, "steel")
            cyl((u, v, 2.461), 0.033, 0.069, "gunmetal")
        cyl((x, y, 0.95), 0.088, 0.94, "steel")
        cyl((x, y, 0.48), 0.127, 0.39, "redox")
        cyl((x, y, 0.071), 0.298, 0.071, "rubber")
    for x, y in ((-0.99, 3.133), (0.748, 3.133), (-0.99, 5.449)):
        cyl((x, y, 4.357), 0.076, 0.105, "gunmetal")
        cyl((x, y, 4.503), 0.052, 0.041, "nav")
    cyl((0.16, 4.94, 4.61), 0.046, 0.426, "steel")
    tube((0.16, 4.94, 4.928), (-0.06, 4.69, 5.191), 0.055, "gunmetal")
    shape(
        world,
        "ellipsoid",
        (-0.079, 4.673, 5.216),
        (0.438, 0.434, 0.082),
        "ceramic",
        euler=".58 -.32 0",
    )
    tube((-0.079, 4.673, 5.218), (-0.18, 4.45, 5.521), 0.017, "steel")
    cyl((-0.18, 4.45, 5.521), 0.029, 0.044, "nav")

    # Inside the pressure bay a strip hangs below the roof cassette.
    box((-0.40, 3.73, 2.363), (0.127, 0.945, 0.018), "gunmetal")
    box((-0.40, 3.73, 2.337), (0.105, 0.89, 0.009), "lamp")
    for y in (2.873, 4.57):
        for x in (-0.32, -0.48):
            cyl((x, y, 2.389), 0.018, 0.032, "steel")

    # The service island is a twin-fan heat exchanger. All housings, ducts and
    # rigid conduits stay inside the island or against the walls, clear of both routes.
    def ring(center, radius, gauge, mat, count=24, vertical=False):
        points = []
        for a in np.arange(count + 1) * (2 * np.pi / count):
            u, v = radius * np.cos(a), radius * np.sin(a)
            points.append(np.add(center, (0, u, v) if vertical else (u, v, 0)))
        for start, stop in zip(points, points[1:]):
            tube(start, stop, gauge, mat)

    for y in (-1.10, 1.10):
        x = -2.52
        box((x, y, 1.365), (0.864, 0.868, 0.052), "paint")
        for r, z, h, mat in [
            (0.808, 1.435, 0.036, "gunmetal"),
            (0.769, 1.483, 0.022, "steel"),
            (0.726, 1.503, 0.018, "rubber"),
            (0.205, 1.545, 0.035, "steel"),
            (0.159, 1.580, 0.016, "ochre"),
            (0.089, 1.597, 0.014, "gunmetal"),
        ]:
            cyl((x, y, z), r, h, mat)
        for a in np.arange(11) * (2 * np.pi / 11):
            c, s = np.cos(a), np.sin(a)
            box(
                (x + 0.434 * c, y + 0.434 * s, 1.54),
                (0.254, 0.087, 0.014),
                "bluegrey",
                euler=vec((0, 0, a + 0.24)),
            )
        for r in (0.34, 0.52, 0.695):
            ring((x, y, 1.59), r, 0.009, "gunmetal")
        for a in np.arange(8) * np.pi / 4:
            c, s = np.cos(a), np.sin(a)
            tube(
                (x + 0.18 * c, y + 0.18 * s, 1.59),
                (x + 0.77 * c, y + 0.77 * s, 1.59),
                0.013,
                "gunmetal",
            )
            cyl((x + 0.776 * c, y + 0.776 * s, 1.486), 0.024, 0.024, "brass")
        for a in (-1, 1):
            for b in (-1, 1):
                box(
                    (x + a * 0.74, y + b * 0.746, 1.43), (0.083, 0.07, 0.012), "warning"
                )
    for i, x in enumerate((-3.63, -3.47, -1.57)):
        mat = ("redox", "steel", "jade")[i]
        tube((x, -2.14, 1.46), (x, 2.14, 1.46), 0.057, mat)
        for sy in (-1, 1):
            tube((x, sy * 2.14, 1.46), (x, sy * 2.34, 1.26), 0.057, mat)
            for y in (0.12, 1.16, 2.04):
                cyl((x, y * sy, 1.46), 0.07, 0.03, "gunmetal", axis="y")
                box((x, y * sy, 1.377), (0.074, 0.027, 0.064), "steel")
    for sy in (-1, 1):
        box((-2.58, sy * 2.272, 1.385), (0.773, 0.16, 0.075), "gunmetal")
        for x in np.linspace(-3.26, -1.90, 24):
            box((x, sy * 2.272, 1.47), (0.013, 0.147, 0.01), "steel")
    # Flanged pipes and two shutoffs along the cold side of the bypass.
    for y in (-2.2, -0.72, 0.72, 2.2):
        box((-3.86, y, 0.72), (0.026, 0.119, 0.35), "gunmetal")
        for z in (0.43, 0.99):
            cyl((-3.894, y, z), 0.034, 0.018, "brass", axis="x")
        box((-3.894, y, 0.72), (0.01, 0.095, 0.172), "warning")
        box((-4.997, y, 1.25), (0.04, 0.045, 0.175), "gunmetal")
        for z in (1.19, 1.34):
            cyl((-5.027, y, z), 0.065, 0.057, "steel", axis="y")
    for y in (-1.42, 1.42):
        cyl((-5.0, y, 1.34), 0.077, 0.042, "brass", axis="x")
        cyl((-4.966, y, 1.34), 0.031, 0.025, "steel", axis="x")
        ring((-4.946, y, 1.34), 0.136, 0.016, "redox", 16, True)
        for a in (0, 2.094, 4.189):
            tube(
                (-4.946, y, 1.34),
                (-4.946, y + 0.134 * np.cos(a), 1.34 + 0.134 * np.sin(a)),
                0.011,
                "redox",
            )
        box((-3.855, y, 0.734), (0.026, 0.328, 0.141), "gunmetal")
        plate("cold", (-3.886, y, 0.734), 0.596, 0.236)
    # Recessed trench covers run along the outward edge of each lane.
    for x in (-4.91, 0.733):
        box((x, 0, 0.002), (0.071, 2.44, 0.001), "rubber")
        for y in np.linspace(-2.38, 2.38, 80):
            box((x, y, 0.003), (0.062, 0.009, 0.001), "steel")
    # Wall-mounted service area outside the transport envelope.
    for side in (-1, 1):
        y = side * 4.79
        for x, mat in [(-2.77, "jade"), (-2.41, "brass"), (-2.05, "bluegrey")]:
            cyl((x, y, 0.61), 0.14, 0.50, mat)
            for z in (0.13, 0.34, 1.02, 1.114):
                cyl((x, y, z), 0.15, 0.023, "gunmetal")
            cyl((x, y, 1.18), 0.062, 0.056, "steel")
            cyl((x, y, 1.263), 0.081, 0.022, "redox")
            tube((x, y, 1.22), (x, y, 1.63), 0.025, "gunmetal")
        for z in (0.065, 1.65):
            box((-2.41, y, z), (0.62, 0.19, 0.042), "steel")
        for x in (-3, -1.82):
            box((x, y, 0.848), (0.023, 0.114, 0.784), "gunmetal")
        for z in (0.42, 0.95):
            box((-2.41, y - side * 0.165, z), (0.60, 0.022, 0.022), "ochre")
    for y in (-1.69, 1.69):
        box((0.937, y, 1.48), (0.082, 0.329, 0.34), "gunmetal")
        box((0.846, y, 1.488), (0.014, 0.298, 0.301), "steel")
        box((0.826, y, 1.507), (0.01, 0.242, 0.099), "rubber")
        plate("safety", (0.814, y, 1.507), 0.47, 0.183)
        for z in (1.27, 1.32, 1.68):
            box((0.825, y, z), (0.008, 0.228, 0.009), "gunmetal")
        for dy in (-0.173, 0.173):
            tube((0.97, y + dy, 0.04), (0.97, y + dy, 1.20), 0.028, "redox")

    # A mobile acoustic beacon. Its two rubber rings follow the patrol contact radius.
    guard = world.find("body[@name='guard']")
    coat(guard.find("geom[@name='patrol']"), "rubber")
    for z, r, h, mat in [
        (0.081, 0.205, 0.058, "gunmetal"),
        (0.218, 0.222, 0.026, "steel"),
        (0.411, 0.207, 0.175, "redox"),
        (0.572, 0.212, 0.017, "ochre"),
        (0.634, 0.24, 0.044, "rubber"),
        (0.71, 0.195, 0.032, "redox"),
        (0.793, 0.156, 0.052, "gunmetal"),
        (0.857, 0.173, 0.013, "steel"),
        (0.878, 0.163, 0.009, "amberled"),
        (0.904, 0.16, 0.017, "redox"),
        (0.951, 0.069, 0.029, "amberled"),
    ]:
        cyl((0, 0, z), r, h, mat, guard)
    for angle in np.arange(16) * np.pi / 8:
        c, s = np.cos(angle), np.sin(angle)
        for radius, z, sz, mat in [
            (0.206, 0.409, (0.008, 0.015, 0.116), "gunmetal"),
            (0.156, 0.796, (0.004, 0.012, 0.034), "aluminium"),
        ]:
            box((radius * c, radius * s, z), sz, mat, guard, euler=vec((0, 0, angle)))

    # The blind patrol's transducers sit under a perforated protective cage.
    for a in np.arange(4) * np.pi / 2:
        c, s = np.cos(a), np.sin(a)
        for r, depth, width, mat in [
            (0.196, 0.024, 0.099, "gunmetal"),
            (0.218, 0.008, 0.087, "aluminium"),
            (0.226, 0.005, 0.071, "rubber"),
            (0.232, 0.003, 0.041, "brass"),
        ]:
            shape(
                guard,
                "cylinder",
                (r * c, r * s, 0.414),
                (width, depth),
                mat,
                zaxis=vec((c, s, 0)),
            )
        for k in range(-2, 3):
            box(
                (0.236 * c, 0.236 * s, 0.414 + 0.023 * k),
                (0.002, 0.046, 0.003),
                "gunmetal",
                guard,
                euler=vec((0, 0, a)),
            )
        shape(
            guard,
            "cylinder",
            (0.16 * c, 0.16 * s, 0.075),
            (0.072, 0.037),
            "rubber",
            zaxis=vec((c, s, 0)),
        )
        shape(
            guard,
            "cylinder",
            (0.20 * c, 0.20 * s, 0.075),
            (0.042, 0.01),
            "steel",
            zaxis=vec((c, s, 0)),
        )
    for a in np.arange(8) * np.pi / 4:
        c, s = np.cos(a), np.sin(a)
        box(
            (0.198 * c, 0.198 * s, 0.715),
            (0.005, 0.042, 0.009),
            "amberled",
            guard,
            euler=vec((0, 0, a)),
        )
        cyl((0.126 * c, 0.126 * s, 0.928), 0.012, 0.008, "steel", guard)
        box(
            (0.238 * c, 0.238 * s, 0.156),
            (0.002, 0.022, 0.009),
            "ochre",
            guard,
            euler=vec((0, 0, a)),
        )
    # Hardware and illuminated cargo indicators above the five marked cradles.
    for i, y in enumerate(np.linspace(3.16, 4.04, 5)):
        box((0.817, y, 0.978), (0.027, 0.099, 0.112), "gunmetal")
        box((0.786, y, 0.978), (0.006, 0.085, 0.094), "paint")
        for t in range(i + 1):
            box(
                (0.777, y + (t - 0.5 * i) * 0.024, 0.972),
                (0.004, 0.006, 0.038),
                "chalk",
            )
        box((0.773, y, 1.049), (0.004, 0.073, 0.006), "unlit", name=f"load{i}")
        box((0.746, y, 0.791), (0.008, 0.088, 0.024), "gunmetal")
        for dy in (-0.083, 0.083):
            box((0.553, y + dy, 0.77), (0.14, 0.003, 0.003), "steel")
    box((0.815, 4.391, 1.08), (0.055, 0.203, 0.15), "gunmetal")
    plate("lock", (0.756, 4.391, 1.08), 0.368, 0.145)
    for i, y in enumerate((4.245, 4.28, 4.315)):
        cyl((0.751, y, 1.19), 0.008, 0.009, "amberled", axis="x").set(
            "name", f"latch{i}"
        )
    for y in (2.728, 4.65):
        for z in (0.49, 1.86):
            box((0.83, y, z), (0.06, 0.05, 0.171), "gunmetal")
            cyl((0.813, y, z), 0.044, 0.133, "steel")
            for off in (-0.1, 0.1):
                cyl((0.813, y, z + off), 0.05, 0.018, "brass")
    for z in (1.314, 1.682):
        box((0.829, 3.67, z), (0.028, 1.006, 0.016), "steel")
    for y in (3.818, 4.658):
        box((0.816, y, 1.5), (0.025, 0.012, 0.169), "gunmetal")
    # The ship's readout is visible in the scene, including through robot cameras.
    box((0.816, 4.356, 1.50), (0.021, 0.272, 0.123), "gunmetal")
    box((0.793, 4.356, 1.50), (0.003, 0.259, 0.109), "rubber")
    plate("value", (0.787, 4.50, 1.50), 0.204, 0.166)
    segments = [
        (0, 0.071),
        (-0.034, 0.036),
        (-0.034, -0.036),
        (0, -0.071),
        (0.034, -0.036),
        (0.034, 0.036),
        (0, 0),
    ]
    for i, y in enumerate((4.336, 4.240, 4.144)):
        for name, (dy, dz) in zip("abcdefg", segments):
            size = (0.0018, 0.027, 0.005) if dy == 0 else (0.0018, 0.005, 0.028)
            box((0.786, y + dy, 1.50 + dz), size, "unlit", name=f"digit{i}_{name}")
    for y in (3.960,):
        for x, r, mat in (
            (0.817, 0.102, "gunmetal"),
            (0.804, 0.085, "steel"),
            (0.795, 0.074, "chalk"),
        ):
            cyl((x, y, 1.50), r, 0.008, mat, axis="x")
        for a in np.linspace(-2.1, 2.1, 11):
            box(
                (0.785, y + 0.061 * np.sin(a), 1.5 + 0.061 * np.cos(a)),
                (0.002, 0.003, 0.009),
                "rubber",
                euler=vec((-a, 0, 0)),
            )
        tube((0.78, y, 1.50), (0.78, y + 0.031, 1.544), 0.004, "redox")
        cyl((0.78, y, 1.50), 0.009, 0.004, "gunmetal", axis="x")

    # The main shutter and bypass face travel on a single carriage. The
    # close button has a stationary sleeve, with the chevrons on the plunger.
    shutter = world.find("body[@name='shutter']")
    button = world.find("body[@name='close_button']")
    cyl((0.5545, 4.22, 0.751), 0.027, 0.020, "gunmetal")
    cyl((0.5545, 4.22, 0.773), 0.023, 0.002, "brass")
    box((0, 0, 0.0122), (0.0315, 0.054, 0.00025), "rubber", button)
    for y in (-0.021, 0.021):
        for v in (-1, 1):
            box(
                (v * 0.009, y, 0.01265),
                (0.012, 0.003, 0.0002),
                "amberled",
                button,
                euler=vec((0, 0, 0.58 * v * np.sign(y))),
            )
    for x in (-0.03, 0.03):
        for y in (-0.057, 0.057):
            cyl((x, y, 0.0124), 0.0026, 0.00055, "steel", button)
    for sign in (-1, 1):
        for z in np.linspace(-0.945, 0.945, 10):
            box((0, sign * 0.036, z), (1.148, 0.003, 0.008), "steel", shutter)
            box(
                (-1.18 + sign * 0.036, 1.195, z),
                (0.003, 1.171, 0.008),
                "steel",
                shutter,
            )
        for z in (-1.032, 1.032):
            box((0, sign * 0.038, z), (1.148, 0.005, 0.036), "warning", shutter)
            box(
                (-1.18 + sign * 0.038, 1.195, z),
                (0.005, 1.171, 0.036),
                "warning",
                shutter,
            )
        for d1 in (-1.09, -0.725, 0.725, 1.09):
            box((d1, sign * 0.041, 0), (0.024, 0.003, 1.048), "bluegrey", shutter)
            box(
                (-1.18 + sign * 0.041, 1.19 + d1, 0),
                (0.003, 0.024, 1.048),
                "bluegrey",
                shutter,
            )
        for delta in (-0.5, 0.5):
            box((delta, sign * 0.041, 0.36), (0.134, 0.004, 0.021), "rubber", shutter)
            box((delta, sign * 0.046, 0.36), (0.119, 0.001, 0.009), "amberled", shutter)
            box(
                (-1.18 + sign * 0.041, 1.19 + delta, 0.36),
                (0.004, 0.134, 0.021),
                "rubber",
                shutter,
            )
            box(
                (-1.18 + sign * 0.046, 1.19 + delta, 0.36),
                (0.001, 0.119, 0.009),
                "amberled",
                shutter,
            )
    for side in (-1, 1):
        box((-0.125, 2.63 + side * 0.074, 2.255), (1.187, 0.024, 0.105), "bluegrey")
        box((-0.125, 2.63 + side * 0.1, 2.212), (1.102, 0.005, 0.014), "amberled")
        box((-1.305 + side * 0.074, 3.825, 2.255), (0.024, 1.18, 0.105), "bluegrey")
        box((-1.305 + side * 0.10, 3.825, 2.212), (0.005, 1.1, 0.014), "amberled")
    for x, y in [(-1.315, 2.63), (0.988, 2.63), (-1.305, 4.934)]:
        box((x, y, 1.121), (0.052, 0.052, 1.121), "gunmetal")
        for z in (0.185, 1.04, 1.95):
            box((x, y, z), (0.059, 0.059, 0.044), "ochre")
        for z in (0.69, 1.48):
            cyl((x + 0.053, y, z), 0.019, 0.007, "steel", axis="x")
    for i in range(18):
        x = -1.21 + i * 0.122
        y = 2.76 + i * 0.122
        box((x, 2.628, 0.002), (0.046, 0.034, 0.001), "ochre", euler="0 0 -.35")
        box((-1.302, y, 0.002), (0.034, 0.046, 0.001), "ochre", euler="0 0 .35")
    # Twin pressure flasks and a recessed navigation console beside the airlock.
    for x in (-0.972, -0.797):
        cyl((x, 4.872, 0.81), 0.074, 0.355, "ochre")
        for z in (0.459, 1.168):
            shape(world, "ellipsoid", (x, 4.872, z), (0.073, 0.073, 0.058), "ochre")
        for z in (0.62, 1.034):
            cyl((x, 4.872, z), 0.076, 0.024, "steel")
        cyl((x, 4.872, 1.253), 0.031, 0.044, "brass")
        cyl((x, 4.872, 1.306), 0.057, 0.012, "redox")
        tube((x, 4.872, 1.3), (x, 4.872, 1.52), 0.013, "rubber")
        tube((x, 4.872, 1.52), (x, 4.99, 1.585), 0.013, "rubber")
        box((x, 4.877, 0.355), (0.082, 0.081, 0.048), "gunmetal")
    for x in (-0.508, 0.06):
        box((x, 4.898, 1.372), (0.275, 0.06, 0.214), "steel")
        box((x, 4.824, 1.372), (0.265, 0.024, 0.205), "rubber")
        box((x, 4.797, 1.372), (0.235, 0.005, 0.165), "bluegrey")
        for z in (1.254, 1.367, 1.480):
            box((x, 4.791, z), (0.23, 0.001, 0.001), "jade")
        for dx in (-0.163, -0.082, 0, 0.082, 0.163):
            box((x + dx, 4.791, 1.372), (0.001, 0.001, 0.161), "jade")
        for n in range(3):
            cyl(
                (x - 0.159 + 0.03 * n, 4.796, 1.184),
                0.007,
                0.004,
                "greenled" if n == 0 else "steel",
                axis="y",
            )
    for k in (1, 2, 3):
        for a in np.arange(24) * (np.pi / 12):
            tube(
                (-0.508 + 0.048 * k * np.cos(a), 4.786, 1.372 + 0.048 * k * np.sin(a)),
                (
                    -0.508 + 0.048 * k * np.cos(a + np.pi / 12),
                    4.786,
                    1.372 + 0.048 * k * np.sin(a + np.pi / 12),
                ),
                0.0016,
                "greenled",
            )
    for a, b in [((-0.51, 1.37), (-0.396, 1.456)), ((-0.51, 1.37), (-0.59, 1.275))]:
        tube((a[0], 4.785, a[1]), (b[0], 4.785, b[1]), 0.003, "greenled")
    for k in range(21):
        box(
            (-0.123 + k * 0.018, 4.787, 1.322),
            (0.004, 0.002, 0.031 + 0.014 * (k % 5)),
            "greenled",
        )
    box((0.055, 4.787, 1.46), (0.188, 0.002, 0.009), "amberled")
    box((-0.22, 4.926, 0.975), (0.537, 0.08, 0.089), "gunmetal")
    for k in range(9):
        cyl(
            (-0.562 + k * 0.086, 4.841, 0.99),
            0.016,
            0.009,
            "brass" if k % 3 == 0 else "steel",
            axis="y",
        )
        box(
            (-0.562 + k * 0.086, 4.841, 0.949),
            (0.023, 0.008, 0.005),
            "greenled" if k % 4 else "amberled",
        )

    # Driver views share the chassis transform. No changes to the physics or the policy camera.
    ET.SubElement(
        platform,
        "camera",
        name="grip",
        pos=".25 -.30 1.126",
        xyaxes=".70 -.71 0 .43 .43 .79",
        fovy="52",
    )
    for name, dx, dy in [
        ("outbound", 0, 1),
        ("inbound", 0, -1),
        ("west", -1, 0),
        ("east", 1, 0),
    ]:
        ET.SubElement(
            platform,
            "camera",
            name=name,
            pos=vec((-0.22 + 0.071 * dx, 0.071 * dy, 1.525)),
            xyaxes=vec((dy, -dx, 0, 0.226 * dx, 0.226 * dy, 0.974)),
            fovy="71",
        )
    for pos, target, power, color, shadow in [
        ((-0.40, -3.92, 2.69), (0.46, -3.52, 0.7), 0.83, (0.97, 0.99, 1), "true"),
        ((0.79, -3.42, 1.68), (0.25, -3.64, 0.7), 0.57, (1, 0.86, 0.64), "false"),
        ((-0.40, 3.68, 2.285), (0.46, 3.71, 0.7), 0.93, (0.93, 1, 0.98), "true"),
        ((0.79, 3.96, 2.1), (0.25, 3.75, 0.7), 0.53, (0.65, 0.92, 1), "false"),
        ((-0.15, 0, 2.69), (-0.3, 0, 0), 1.28, (0.99, 0.87, 0.75), "true"),
        ((-4.45, 0, 2.69), (-4.48, 0, 0.5), 1.34, (0.64, 0.85, 1), "false"),
        ((-3.6, 4.76, 2.47), (-3.5, 3.43, 0.5), 0.94, (0.89, 0.97, 1), "false"),
        ((-3.6, -4.76, 2.47), (-3.5, -3.43, 0.5), 0.94, (1, 0.88, 0.74), "false"),
    ]:
        ET.SubElement(
            world,
            "light",
            pos=vec(pos),
            dir=vec(np.subtract(target, pos)),
            diffuse=vec(np.array(color) * power),
            specular=vec(np.array(color) * power * 0.58),
            ambient=".034 .034 .043",
            attenuation="1 .05 .07",
            cutoff="72",
            exponent="1",
            castshadow=shadow,
        )

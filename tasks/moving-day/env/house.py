from pathlib import Path
from copy import deepcopy
import xml.etree.ElementTree as E
import numpy as np, mujoco as mj, math

D = Path(__file__).resolve().parent / "assets"
ROWS = [-2.78, 2.78, -1.02, 1.02, 0.0]
DEFAULT_WIDTH = 3.16
# Lane centre + load or robot half-width + clearance, on both sides.
TEAM_WIDTH = 3.0  # 2 * (1.169 + 0.32), rounded up
PAIR_WIDTH = 2.2  # 2 * (0.68 + 0.38 + 0.04)
EMPTY_WIDTH = 2.1  # 2 * (0.68 + 0.32 + 0.05)


def width_for(seed):
    from random import Random
    return Random(seed).choice((1.0, 1.5, 2.2, DEFAULT_WIDTH))


def pickup_x(width):
    # Leave a turning bay between the partition and the uncollected tables.
    return -3.65 if width < TEAM_WIDTH else START


SILL = 0.055
START = -2.95
END = 2.64
SPAN = [1.8, 1.8, 0.76, 0.76, 0.76]
COLORS = ["168e93", "ef8047"]


def vec(a):
    return " ".join(map(str, a))


def rgba(c):
    return vec([int(c[i : i + 2], 16) / 255 for i in [0, 2, 4]] + [1])


def geom(parent, p, size, c, t="box", solid=False, **kw):
    return E.SubElement(
        parent,
        "geom",
        type=t,
        pos=vec(p),
        size=vec(size),
        rgba=rgba(c),
        contype=str(int(solid)),
        conaffinity=str(int(solid)),
        mass="0",
        **kw,
    )


def assemble(flex=False, width=DEFAULT_WIDTH):
    if not 1.0 <= width <= 3.6:
        raise ValueError("Supported door width is 1.0 to 3.6 metres")
    half_door = width / 2
    root = E.parse(D / "h1.xml").getroot()
    root.find("compiler").set("meshdir", str(D / "meshes"))
    for k in ["actuator", "contact", "statistic"]:
        root.remove(root.find(k))
    E.SubElement(
        root, "option", timestep=".004", integrator="implicitfast", iterations="35"
    )
    vis = E.SubElement(root, "visual")
    E.SubElement(vis, "global", offwidth="1600", offheight="1000")
    E.SubElement(vis, "quality", shadowsize="4096", offsamples="4")
    E.SubElement(vis, "map", znear=".001", shadowscale=".52")
    E.SubElement(vis, "headlight", ambient=".49 .49 .5", diffuse=".32 .32 .32")
    asset = root.find("asset")
    for k in ["cedar", "forestfloor"]:
        E.SubElement(asset, "texture", name=k, type="2d", file=str(D / (k + ".png")))
        E.SubElement(
            asset, "material", name=k, texture=k, texrepeat="1 1", specular=".08"
        )
    w = root.find("worldbody")
    original = w.find("body")
    w.remove(original)
    for i in range(2):
        b = deepcopy(original)
        b.remove(b.find("freejoint"))
        b.set("mocap", "true")
        for e in b.iter():
            if "name" in e.attrib:
                e.set("name", str(i) + "_" + e.get("name"))
            if e.tag == "geom":
                e.set("contype", "0")
                e.set("conaffinity", "0")
                if e.get("class") == "collision" or e.get("class", "").startswith(
                    "foot"
                ):
                    e.set("rgba", "0 0 0 0")
                    e.set("contype", "2")
                elif e.get("mesh") in [
                    "pelvis",
                    "left_shoulder_roll_link",
                    "right_shoulder_roll_link",
                    "left_knee_link",
                    "right_knee_link",
                ]:
                    e.set("rgba", rgba(COLORS[i]))
                elif e.get("mesh") != "logo_link.stl" and e.get("material") != "white":
                    e.set("rgba", rgba("35434c"))
        for side in ["left", "right"]:
            hand = b.find(f".//body[@name='{i}_{side}_elbow_link']")
            geom(hand, [0.29, 0, -0.014], [0.052, 0.04, 0.04], COLORS[i])
            E.SubElement(
                hand, "site", name=f"grip{i}{side}", pos=".305 0 -.02", size=".004"
            )
        torso = b.find(f".//body[@name='{i}_torso_link']")
        geom(torso, [-0.076, 0, 0.24], [0.025, 0.118, 0.134], COLORS[i])
        for j in range(i + 1):
            geom(
                torso,
                [-0.104, (j - i * 0.5) * 0.049, 0.24],
                [0.003, 0.012, 0.07],
                "faf4d5",
            )
        w.append(b)
    E.SubElement(
        w,
        "light",
        pos="-3 -3 8",
        dir=".44 .3 -1",
        directional="true",
        diffuse=".73 .66 .53",
        specular=".2 .2 .2",
    )

    def box(p, s, c, **k):
        return geom(w, p, s, c, **k)

    def cyl(p, s, c):
        return geom(w, p, s, c, "cylinder")

    def cam(name, pos, target, fov):
        v = np.subtract(target, pos)
        v = v / np.linalg.norm(v)
        x = np.cross(v, [0, 0, 1])
        x /= np.linalg.norm(x)
        E.SubElement(
            w,
            "camera",
            name=name,
            pos=vec(pos),
            xyaxes=vec([*x, *np.cross(x, v)]),
            fovy=str(fov),
        )

    cam("overview", [-2.9, -9.5, 16.6], [0.25, 0, 0.38], 36)
    cam("duo", [-3.8, -4.65, 4.25], [0, 0, 0.85], 46)
    cam("yard", [-8, -6, 5.2], [-2.2, -0.1, 0.85], 47)
    cam("linen", [2.94, -2.65, 3.36], [5.06, 0, 0.97], 39)
    cam("top", [5.12, -0.01, 5.33], [5.12, 0, 0], 35)
    cam("bed", [8, -4, 4.4], [5, 0, 0.86], 41)
    cam("team", [-4.7, -7, 3.1], [-2.72, -2.72, 0.92], 44)
    box([0, 0, -0.14], [7.5, 5.4, 0.139], "675947", solid=True)
    box([-3.5, 0, -0.045], [3.5, 4.8, 0.045], "ffffff", material="forestfloor")
    for i in range(32):
        y = -4.65 + 0.30 * i
        for j in range(4):
            box(
                [0.874 + 1.75 * j, y, -0.02],
                [0.872, 0.149, 0.02],
                "fff1db",
                material="cedar",
            )
    for y in [-4.78, 4.78]:
        box([-3.5, y, 0.44], [3.5, 0.045, 0.046], "855138")
        for j in range(39):
            box([-6.95 + 0.18 * j, y, 0.34], [0.078, 0.037, 0.34], "c49a6e")
        box([3.5, y, 0.13], [3.5, 0.065, 0.13], "255650")

    # Mask 1 blocks furniture and mask 2 detects H1 collision proxies.
    def barrier(name, pos, size, color):
        g = box(pos, size, color, solid=True, name=name)
        g.set("conaffinity", "3")

    for sign in (-1, 1):
        edge = sign * (half_door + 4.95) / 2
        barrier(
            f"wall{sign}",
            [0, edge, 1.29],
            [0.105, (4.95 - half_door) / 2, 1.29],
            "e5d8b8",
        )
        for x in (-0.116, 0.116):
            box([x, edge, 0.14], [0.012, (4.95 - half_door) / 2, 0.14], "245951")
            box([x, edge, 2.45], [0.012, (4.95 - half_door) / 2, 0.042], "95663e")
        box([0, sign * (half_door + 0.067), 1.17], [0.147, 0.067, 1.17], "23534d")
        box([0, edge, 2.59], [0.145, (4.95 - half_door) / 2, 0.036], "245951")
    barrier("header", [0, 0, 2.45], [0.14, half_door, 0.15], "23534d")
    barrier("threshold", [0, 0, SILL / 2], [0.055, half_door, SILL / 2], "db922b")
    for x in [-0.041, 0.041]:
        box([x, 0, SILL + 0.0003], [0.006, half_door, 0.0003], "583920")
    cam("portal", [-5.95, -1.34, 2.06], [0, 0, 1.08], 44)
    cam("feet", [-1.75, -1.38, 0.55], [0, 0, 0.27], 36)
    cam("cross", [-4.8, -3.4, 3.8], [0, 0, 0.95], 46)
    for j in range(14):
        box([-6.82, -4.55 + 0.69 * j, 0.39], [0.08, 0.32, 0.39], "a77a54")
    for x, y in [
        (-5.8, -3.7),
        (-4.8, 4),
        (-6.2, 2),
        (-1.6, 4.5),
        (-6.1, -1.65),
        (6.5, 4),
        (6.5, -4),
    ]:
        cyl([x, y, 0.23], [0.24, 0.23], "bd623c")
        cyl([x, y, 0.82], [0.067, 0.52], "614631")
        for j in range(8):
            a = 2.4 * j
            geom(
                w,
                [x + 0.29 * math.sin(a), y + 0.29 * math.cos(a), 1.34 + 0.14 * (j % 3)],
                [0.36, 0.35, 0.44],
                ["396446", "60864a", "719e55"][j % 3],
                "ellipsoid",
            )
    box([3.5, 4.81, 1.05], [3.5, 0.08, 1.05], "e7dbbe")
    for x in [1.1, 3.3, 5.5]:
        box([x, 4.7, 1.28], [0.84, 0.045, 0.62], "427574")
        for dx in [-0.395, 0.395]:
            box([x + dx, 4.64, 1.28], [0.365, 0.019, 0.54], "97c9cf")
    for y in [-2.85, 2.85]:
        box([5.32, y, 0.24], [0.53, 1.16, 0.24], "225858")
        box([5.78, y, 0.67], [0.12, 1.16, 0.45], "2d7170")
        for j in [-1, 0, 1]:
            box([5.2, y + j * 0.73, 0.51], [0.43, 0.35, 0.10], "499287")
        for j in [-1, 1]:
            box(
                [5.42, y + j * 0.88, 0.78],
                [0.13, 0.22, 0.23],
                "eca94d",
                euler="0 -.23 0",
            )
    for i, y in enumerate(ROWS):
        half = SPAN[i] / 2
        box(
            [END, y, 0.001],
            [0.47, half + 0.063, 0.001],
            "317576" if i < 2 else "b76d45",
        )
        box([END, y, 0.002], [0.45, half + 0.043, 0.001], "d9b987")
        b = E.SubElement(w, "body", name="table" + str(i), pos=vec([pickup_x(width), y, 0.785]))
        E.SubElement(b, "freejoint")
        top = geom(
            b, [0, 0, 0], [0.355, half, 0.043], "ffffff", solid=True, material="cedar"
        )
        top.set("mass", str(9 if i < 2 else 3.2))
        geom(
            b,
            [0, 0, -0.063],
            [0.336, half - 0.018, 0.024],
            "225558" if i < 2 else "c86230",
        )
        for a in [-1, 1]:
            for s in [-1, 1]:
                leg = geom(
                    b,
                    [a * 0.284, s * (half - 0.077), -0.41],
                    [0.032, 0.032, 0.368],
                    "433932",
                    solid=True,
                )
                leg.set("mass", ".42")
                geom(
                    b,
                    [a * 0.284, s * (half - 0.077), -0.741],
                    [0.034, 0.034, 0.032],
                    "cc9947",
                )
        for side in [-1, 1]:
            if i < 2:
                geom(b, [0, side * (half + 0.034), 0], [0.267, 0.036, 0.021], "215d60")
            elif side < 0:
                geom(b, [-0.389, 0, 0], [0.036, 0.262, 0.021], "bd562b")

    box([5.25, 0, 0.27], [1.29, 0.87, 0.26], "5d3927", solid=True)
    box(
        [5.25, 0, 0.633],
        [1.24, 0.841, 0.102],
        "fff3d6",
        solid=True,
        friction=".22 .01 .001",
    )
    box([6.53, 0, 0.68], [0.092, 0.93, 0.68], "225957")
    for s in [-1, 1]:
        geom(w, [6.14, s * 0.405, 0.818], [0.31, 0.373, 0.118], "fcf5e5", "ellipsoid")
    if flex:
        from .cloth import blanket

        E.SubElement(
            asset, "texture", name="textile", type="2d", file=str(D / "quilt.png")
        )
        E.SubElement(asset, "material", name="weave", texture="textile", specular=".04")
        blanket(w)
        root.find("option").attrib.update(
            timestep=".002",
            solver="CG",
            jacobian="sparse",
            iterations="12",
            cone="elliptic",
        )
    return mj.MjModel.from_xml_string(E.tostring(root, encoding="unicode"))

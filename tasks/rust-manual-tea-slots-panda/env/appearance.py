"""Native visuals for RGB observations and replay. Flush paint uses its substrate for contact."""

import io
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.layout import DECK, RECIPE, SLOTS, SWITCH, TABLE
from env.r5 import bench_path


def look(world, name, p, at, fovy):
    from env.scene import tag

    axis = np.subtract(p, at)
    axis /= np.linalg.norm(axis)
    right = np.cross([0, 0, 1], axis)
    right /= np.linalg.norm(right)
    tag(
        world,
        "camera",
        name=name,
        pos=p,
        xyaxes=(*right, *np.cross(axis, right)),
        fovy=fovy,
    )


@lru_cache(maxsize=26)
def texture(name):
    if name in ("kitchen_wood", "concrete_floor_02"):
        src = bench_path() / f"assets/appearance/textures/{name}_diff.jpg"
        image = Image.open(src).convert("RGB")
    else:
        image = Image.new("RGB", (256, 256), "#203938" if name != "MIX" else "#dc6419")
        draw = ImageDraw.Draw(image)
        font = ImageFont.load_default(
            size=74 if len(name) > 3 else 90 if len(name) > 1 else 185
        )
        draw.text(
            (128, 120), name, anchor="mm", font=font, fill="#fff6d9", stroke_width=2
        )
    buf = io.BytesIO()
    image.save(buf, "PNG", compress_level=1)
    return buf.getvalue()


def dress(root, assets, L):
    from env.arm import BASE
    from env.scene import tag

    a = root.find("asset")
    w = root.find("worldbody")
    v = root.find("visual")
    tag(
        v,
        "headlight",
        ambient=(0.33, 0.34, 0.38),
        diffuse=(0.19, 0.185, 0.17),
        specular=(0.07, 0.07, 0.07),
    )
    tag(
        w,
        "light",
        pos=(0.55, -0.53, 1.35),
        dir=(-0.16, 0.34, -1),
        diffuse=(0.67, 0.63, 0.55),
        specular=(0.25, 0.23, 0.21),
        cutoff=62,
        exponent=0.8,
        castshadow="true",
    )
    tag(
        w,
        "light",
        pos=(-0.13, 0.65, 0.78),
        dir=(0.31, -0.49, -1),
        diffuse=(0.35, 0.39, 0.44),
        specular=(0.35, 0.38, 0.4),
        cutoff=75,
        exponent=0,
        castshadow="false",
    )
    # Diffuse bounce on the tiled backsplash.
    tag(
        w,
        "light",
        pos=(-0.29, 0, 0.81),
        type="directional",
        dir=(-1.0, 0.30, -0.4),
        diffuse=(0.39, 0.37, 0.33),
        specular=(0.04, 0.04, 0.04),
        cutoff=79,
        exponent=0,
        castshadow="false",
    )
    # Warm backsplash task light, under a metal valance.
    tag(a, "material", name="lamp", emission=0.93)
    for txt in (
        "kitchen_wood",
        "concrete_floor_02",
        "1",
        "2",
        "3",
        "4",
        "ORE",
        "WOOD",
        "OPEN",
        "MIX",
        "TEA",
        "MINT",
        "CHAI",
        "LEAF",
        "ROSE",
        "EARL",
        "HERB",
        "SAGE",
        "Y",
        "R",
        "B",
    ):
        key = txt + ".png"
        assets[key] = texture(txt)
        tag(a, "texture", name=txt, type="cube", file=key)
        tag(a, "material", name=txt, texture=txt, texrepeat=(1, 1), specular=0.10)
    tag(a, "material", name="chrome", specular=0.91, shininess=0.48)
    tag(a, "material", name="enamel", specular=0.36, shininess=0.30)
    ink = (0.067, 0.091, 0.10)
    green = (0.085, 0.24, 0.23)
    steel = (0.51, 0.58, 0.60)
    ivory = (0.92, 0.84, 0.66)
    brass = (0.72, 0.47, 0.18)
    berry = {
        "Y": (0.97, 0.57, 0.02),
        "B": (0.06, 0.26, 0.64),
        "R": (0.78, 0.065, 0.032),
    }

    def solid(p, sz, c, b=w, t="box", *, paint=False, **kw):
        return tag(
            b,
            "geom",
            type=t,
            pos=p,
            size=sz,
            rgba=(*c, 1),
            contype=int(not paint),
            conaffinity=int(not paint),
            mass=0,
            **kw,
        )

    def disk(p, r, h, c, b=w, **kw):
        return solid(p, (r, h), c, b, "cylinder", **kw)

    def mark(p, s, txt, b=w):
        solid(
            p,
            (s, s, 0.00012),
            (1, 1, 1),
            b,
            paint=True,
            material=txt,
            euler=(0, 0, np.pi / 2),
        )

    table = w.find('geom[@name="table"]')
    table.attrib.pop("rgba")
    table.set("material", "kitchen_wood")
    for g in w.iter("geom"):
        if BASE == 0 and g.get("mesh"):
            g.set("material", "enamel")
            if g.get("mesh") in ("link1", "link3", "link5"):
                g.set("rgba", ".20 .245 .275 1")
        if g.get("group") == "3":
            g.set("rgba", "0 0 0 0")
    # Workshop beyond the robot's accessible region.
    solid(
        (-0.726, 0, 0.33),
        (0.023, 2, 1.1),
        (0.72, 0.77, 0.75),
        material="concrete_floor_02",
    )
    solid(
        (0, 1.0, 0.26),
        (2, 0.022, 1.2),
        (0.88, 0.89, 0.84),
        material="concrete_floor_02",
    )
    solid(
        (0, 0, -0.69), (3, 3, 0.012), (0.74, 0.74, 0.74), material="concrete_floor_02"
    )
    solid((0.12, 0, -0.372), (0.40, 0.575, 0.306), green)
    for j in range(-6, 9):
        for k in range(13):
            shade = 0.76 + 0.035 * ((j * 11 + k * 3) % 5)
            solid(
                (-0.700, j * 0.173 + 0.0865 * (k % 2), k * 0.087),
                (0.004, 0.0855, 0.0424),
                (0.90 * shade, 1.03 * shade, 1.01 * shade),
                material="concrete_floor_02",
            )
    # Exposed copper supply lines, clips and two downlights on the back wall.
    for z in (0.62, 0.66):
        solid(
            (-0.665, 0, z), (0.011, 1.6, 0.011), (0.53, 0.26, 0.107), material="chrome"
        )
        for y in np.arange(-1.1, 1.4, 0.29):
            solid((-0.675, y, z), (0.023, 0.009, 0.015), steel, material="chrome")
    for y in (-0.34, 0.34):
        solid((-0.63, y, 0.788), (0.075, 0.184, 0.023), ink)
        solid(
            (-0.627, y, 0.764), (0.072, 0.172, 0.005), (1, 0.91, 0.74), material="lamp"
        )
    for z in (0.399, 0.409):
        solid((-0.687, 0, z), (0.013, 1.95, 0.004), brass, material="chrome")
    # Fixed backsplash panels under a wall-mounted counter.
    solid((0.29, 0.964, -0.135), (0.85, 0.014, 0.544), ink)
    for j in range(8):
        x = -0.45375 + 0.2125 * j
        solid((x, 0.935, -0.135), (0.105, 0.016, 0.544), green)
        for z in (0.20, 0.27, 0.34):
            solid((x, 0.917, z), (0.079, 0.003, 0.005), brass, material="chrome")
    solid(
        (0.29, 0.805, 0.43),
        (0.85, 0.177, 0.021),
        (0.8, 0.75, 0.69),
        material="kitchen_wood",
    )
    solid((-0.631, 0.07, 0.421), (0.068, 0.611, 0.009), ink)
    solid(
        (-0.585, 0.07, 0.405), (0.014, 0.584, 0.008), (1, 0.88, 0.61), material="lamp"
    )
    solid((-0.565, 0.07, 0.419), (0.004, 0.61, 0.016), brass, material="chrome")

    def label(parent, pos, half, text):
        solid(
            pos,
            (*half, 0.0002),
            (1, 1, 1),
            parent,
            paint=parent is not w,
            material=text,
            xyaxes=(0, 1, 0, 0, 0, 1),
        )

    # Staggered storage jars, painted bands and screw lids.
    solid(
        (-0.491, 0.046, 0.006),
        (0.085, 0.468, 0.016),
        (0.57, 0.48, 0.38),
        material="kitchen_wood",
    )
    for j in range(7):
        y = -0.332 + j * 0.125
        x = -0.492 + 0.014 * (j % 2)
        h = 0.088 + 0.024 * ((j * 5) % 4)
        r = 0.043 + 0.005 * (j % 2)
        jar = [(0.21, 0.083, 0.035), (0.105, 0.245, 0.21), (0.36, 0.17, 0.06)][j % 3]
        disk((x, y, 0.024), r * 0.93, 0.003, ink)
        disk((x, y, 0.026 + h / 2), r, h / 2, jar, material="enamel")
        solid((x, y, 0.026 + h), (r, r, 0.016), jar, w, "ellipsoid", material="enamel")
        disk((x, y, h + 0.041), r * 0.79, 0.008, jar)
        disk((x, y, h + 0.052), r * 0.88, 0.007, brass, material="chrome")
        for dz in (0.046, 0.05, 0.054, 0.058):
            disk(
                (x, y, h + dz), r * 0.89, 0.0007, (0.53, 0.36, 0.17), material="chrome"
            )
        disk((x, y, h + 0.060), r * 0.76, 0.001, ink)
        disk((x, y, 0.024 + h * 0.52), r + 0.0002, 0.024, ivory)
        for dz in (-0.020, 0.020):
            disk((x, y, 0.024 + h * 0.52 + dz), r + 0.0004, 0.0011, jar)
        label(
            w,
            (x + r + 0.0005, y, 0.024 + h * 0.52),
            (0.022, 0.015),
            ("MINT", "CHAI", "LEAF", "ROSE", "EARL", "HERB", "SAGE")[j],
        )
    # Worktop brewing unit. Rigid fittings are attached to the tank.
    for name in ("lid", "tank", "knob"):
        w.find(f'geom[@name="urn_{name}"]').set(
            "material", "chrome" if name == "lid" else "enamel"
        )
    for z, r, h, c in [
        (0.014, 0.0875, 0.002, brass),
        (0.024, 0.079, 0.006, steel),
        (0.034, 0.0785, 0.0018, brass),
        (0.18, 0.0785, 0.002, brass),
        (0.191, 0.0795, 0.005, steel),
        (0.208, 0.075, 0.001, ink),
    ]:
        disk((0.28, 0.356, z), r, h, c, material="chrome")
    # Sight glass and fill markers.
    for z in (0.052, 0.16):
        disk((0.357, 0.328, z), 0.009, 0.007, brass, material="chrome")
    disk((0.357, 0.328, 0.106), 0.005, 0.049, ivory)
    disk((0.357, 0.328, 0.088), 0.0051, 0.031, (0.61, 0.27, 0.075))
    for k in range(8):
        solid(
            (0.363, 0.328, 0.068 + k * 0.011),
            (0.0005, 0.002 + 0.002 * (k % 2), 0.0008),
            ink,
        )
    # Analog dial on the front of the boiler.
    for x, r, h, c in [
        (0.357, 0.025, 0.005, ink),
        (0.363, 0.023, 0.002, brass),
        (0.365, 0.020, 0.0005, ivory),
    ]:
        disk((x, 0.374, 0.123), r, h, c, euler=(0, np.pi / 2, 0), material="chrome")
    for theta in np.linspace(-2.13, 2.13, 13):
        solid(
            (0.366, 0.374 + 0.016 * np.sin(theta), 0.123 + 0.016 * np.cos(theta)),
            (0.0005, 0.0006, 0.002),
            ink,
            euler=(-theta, 0, 0),
        )
    solid(
        (0.367, 0.377, 0.128),
        (0.0006, 0.001, 0.009),
        (0.73, 0.15, 0.06),
        euler=(-0.54, 0, 0),
    )
    # A pair of bent metal supply pipes runs beside the loading rail.
    for j in range(2):
        x = 0.37 + 0.021 * j
        col = brass if j == 0 else ink
        feed_y = 0.316 + 0.016 * j
        for start, end in [
            ((x, 0.212, -0.005), (x, feed_y, -0.005)),
            ((x, feed_y, -0.005), (x, feed_y, 0.031)),
            ((x, feed_y, 0.031), (0.34, feed_y, 0.031)),
        ]:
            tag(
                w,
                "geom",
                type="capsule",
                fromto=(*start, *end),
                size=0.004,
                rgba=(*col, 1),
                mass=0,
                contype=1,
                conaffinity=1,
            )
        for y in [0.223, 0.23, 0.291]:
            solid((x, y, -0.004), (0.005, 0.002, 0.005), steel, material="chrome")
    # Screen-printed worktop, stamped rails, guide edges and fasteners.
    solid(
        (0.239, 0.04, TABLE - 0.00011),
        (0.098, 0.204, 0.00038),
        (0.095, 0.14, 0.148),
        paint=True,
    )
    for y in np.linspace(-0.16, 0.24, 56):
        solid(
            (0.24, y, TABLE + 0.00031),
            (0.094, 0.00032, 0.00005),
            (0.16, 0.208, 0.22),
            paint=True,
        )
    for x, y in L["sources"]:
        disk((x, y, TABLE + 0.0004), 0.034, 0.0001, (0.4, 0.54, 0.52), paint=True)
        disk((x, y, TABLE + 0.00062), 0.032, 0.0001, (0.115, 0.16, 0.174), paint=True)
    for x in (0.342, 0.441):
        solid((x, 0, DECK - 0.007), (0.002, 0.218, 0.005), steel, material="chrome")
        for y in [-0.21, 0.21, -0.106, 0, 0.106]:
            disk((x, y, DECK - 0.0015), 0.0025, 0.00065, ink)
            solid((x, y, DECK - 0.0007), (0.0017, 0.00032, 0.00015), steel)
    for i, (x, y) in enumerate(SLOTS):
        mark((x + 0.039, y, DECK - 0.0057), 0.0087, str(i + 1))
        for side in (-1, 1):
            solid(
                (x + side * 0.028, y, DECK + 0.006),
                (0.0019, 0.027, 0.00018),
                steel,
                material="chrome",
            )
            solid(
                (x, y + side * 0.028, DECK + 0.006),
                (0.026, 0.0019, 0.00018),
                steel,
                material="chrome",
            )
        disk((x, y, DECK + 0.00008), 0.018, 0.00006, (0.35, 0.41, 0.43), paint=True)
        disk((x, y, DECK + 0.00023), 0.016, 0.00007, (0.47, 0.53, 0.54), paint=True)
    for x in (BASE - 0.09, BASE + 0.09):
        for y in (-0.09, 0.09):
            disk((x, y, 0.001), 0.004, 0.002, steel, material="chrome")
            disk((x, y, 0.003), 0.0018, 0.0002, ink)
    # Leave the full 8 mm switch stroke clear inside the bezel.
    for angle in np.linspace(0, 2 * np.pi, 24, endpoint=False):
        solid(
            (
                SWITCH[0] + 0.028 * np.cos(angle),
                SWITCH[1] + 0.028 * np.sin(angle),
                0.0115,
            ),
            (0.0018, 0.00375, 0.0015),
            brass,
            material="chrome",
            euler=(0, 0, angle),
        )
    button = w.find('.//body[@name="switch"]')
    mark((0, 0, 0.0042), 0.0165, "MIX", button)
    for j in (-1, 1):
        for k in (-1, 1):
            disk(
                (SWITCH[0] + j * 0.028, SWITCH[1] + k * 0.028, 0.0101),
                0.0021,
                0.0007,
                steel,
            )
    lid = w.find('body[@name="shutter"]')
    for sign in (-1, 1):
        solid(
            (0.43, sign * 0.20, 0.006), (0.077, 0.003, 0.015), steel, material="chrome"
        )
        solid((0, sign * 0.189, 0.0035), (0.032, 0.002, 0.0007), brass, lid)
        for y in (0.06, 0.075, 0.09, 0.105, 0.12, 0.135):
            solid((0, sign * y, 0.0036), (0.025, 0.001, 0.0005), steel, lid)
    mark((0.001, 0, 0.0033), 0.018, "OPEN", lid)
    disk(
        (0, 0, 0.0015),
        0.011,
        0.0084,
        steel,
        w.find('body[@name="selector"]'),
        material="chrome",
    )
    mark((0.2, -0.25, 0.0043), 0.013, "ORE")
    mark((0.2, -0.17, 0.0043), 0.013, "WOOD")
    for a0 in np.linspace(-0.72, 0.72, 13):
        disk(
            (0.175 + 0.057 * np.cos(a0), -0.21 + 0.057 * np.sin(a0), 0.0043),
            0.0011,
            0.0002,
            ivory,
        )
    # Printed recipe strip sits flush with the bench, clear of portions.
    solid((0.534, 0, TABLE + 0.00014), (0.021, 0.119, 0.00015), green)
    mark((0.534, -0.092, TABLE + 0.00044), 0.018, "TEA")
    for i, hue in enumerate(RECIPE[L["request"]]):
        y = -0.045 + i * 0.047
        disk((0.534, y, TABLE + 0.00037), 0.014, 0.00013, ivory)
        disk((0.534, y, TABLE + 0.00065), 0.012, 0.00012, berry[hue])
    for i, hue in enumerate(L["colors"]):
        b = w.find(f'.//body[@name="cup{i}"]')
        g = b.find(f'geom[@name="portion{i}"]')
        g.set("rgba", ".68 .68 .61 1")
        g.set("material", "chrome")
        band = berry[hue]
        # Enamel printing is flush on the rigid shell and uses its collider.
        solid(
            (0, 0, -0.006),
            (0.01912, 0.01912, 0.015),
            band,
            b,
            paint=True,
            material="enamel",
        )
        label(b, (0.0194, 0, -0.006), (0.009, 0.01), hue)
        for side in (-1, 1):
            for k in range(5):
                solid(
                    (0, side * 0.01916, -0.014 + k * 0.004),
                    (0.014, 0.00008, 0.00042),
                    tuple(0.71 * v for v in band),
                    b,
                    paint=True,
                    material="enamel",
                )
        for height, color in [
            (-0.026, ink),
            (-0.021, brass),
            (0.010, brass),
            (0.024, steel),
        ]:
            solid(
                (0, 0, height),
                (0.01918, 0.01918, 0.00135),
                color,
                b,
                paint=True,
                material="chrome",
            )
        # Pressed rim with a coloured centre and a printed batch mark.
        for side in (-1, 1):
            for axis in (0, 1):
                pos = [0, 0, 0.0348]
                pos[axis] = side * 0.018
                half = [0.017, 0.017, 0.0005]
                half[axis] = 0.001
                solid(pos, half, steel, b, material="chrome")
        mark((0, 0, 0.0347), 0.0068, hue, b)
    if BASE >= 0:
        look(w, "main", (1.16, -0.52, 0.77), (0.192, 0, 0.191), 46)
    else:
        look(w, "main", (1.24, -0.84, 0.875), (0.05, 0, 0.235), 45)
    look(w, "detail", (0.77, -0.162, 0.40), (0.346, -0.012, 0.046), 41)
    look(w, "bench", (0.77, -0.26, 0.68), (0.32, 0, 0.038), 44)
    look(w, "work", (0.62, -0.296, 0.33), (0.29, 0.033, 0.094), 42)
    tag(
        w,
        "camera",
        name="overhead",
        pos=(0.319, 0, 0.84),
        xyaxes=(0, 1, 0, -1, 0, 0),
        fovy=36,
    )

"""Original room dressing. No screen-space replacement of scene pixels."""

import math

from .arm import ROOT, node
from .scene import box, color, trim


def cylinder(b, p, r, h, c, **kw):
    return node(
        b,
        "geom",
        pos=p,
        type="cylinder",
        size=(r, h),
        rgba=color(c),
        mass=0,
        contype=0,
        conaffinity=0,
        **kw,
    )


def rod(b, a, z, r, c):
    return node(
        b,
        "geom",
        type="capsule",
        fromto=(*a, *z),
        size=r,
        rgba=color(c),
        mass=0,
        contype=0,
        conaffinity=0,
    )


def furnish(root, w, layout, kind):
    asset = root.find("asset")
    home = kind in ("study", "bench")
    dock = kind == "warehouse"
    wood = "oak_wood_planks" if home else "painted_metal_shutter"
    for name, src, scale in [
        ("grain", wood, 1.3),
        ("ground", "hangar_concrete_floor", 0.84),
        ("paint", "painted_plaster_wall", 1.05),
    ]:
        node(
            asset,
            "texture",
            type="2d",
            name=name,
            file=(ROOT / "textures" / (src + ".png")).as_posix(),
        )
        node(
            asset,
            "material",
            name=name,
            texture=name,
            texuniform="true",
            texrepeat=(scale, scale),
            specular=0.14,
            shininess=0.24,
        )
    w.find('geom[@name="surface"]').set("material", "grain")
    w.find('geom[@name="surface"]').attrib.pop("rgba")
    floor = -0.384 if dock else -0.74
    back = 1.17 if dock else 0.71
    box(w, (0.25, 0, floor - 0.048), (2.5, 2, 0.046), "FFFFFF", material="ground")
    box(w, (-0.73, 0, 0.35), (0.05, 2, 1.3), "FFFFFF", material="paint")
    box(w, (0.35, back, 0.35), (1.4, 0.05, 1.3), "FFFFFF", material="paint")
    trim(w, (-0.674, 0, floor + 0.17), (0.008, 1.9, 0.17), "25444A")
    trim(w, (0.4, back - 0.056, floor + 0.17), (1.1, 0.008, 0.17), "25444A")
    trim(w, (-0.674, 0, floor + 0.35), (0.009, 1.9, 0.012), "CC8C43")
    for x in [-0.61, 0.92]:
        trim(w, (x, back - 0.077, 0.27), (0.039, 0.03, 0.97), "47505A")
    for x in [-0.47, 0, 0.47]:
        trim(w, (x, back - 0.058, 0.78), (0.204, 0.01, 0.35), "BBD9E4")
        for a in [-1, 1]:
            trim(w, (x + 0.206 * a, back - 0.076, 0.78), (0.012, 0.012, 0.36), "23313F")
        for z in [0.435, 0.77, 1.12]:
            trim(w, (x, back - 0.076, z), (0.21, 0.012, 0.01), "354654")
        for i in range(5):
            trim(w, (x, back - 0.082, 0.84 + i * 0.056), (0.21, 0.009, 0.004), "E8E4D7")
    for i in range(3):
        trim(w, (-0.65, -0.6 + 0.6 * i, 0.8), (0.015, 0.23, 0.021), "FBE8CC")
    for x in [0.303, 0.719]:
        for y in [-0.33, 0.86 if dock else 0.33]:
            box(
                w,
                (x, y, (floor - 0.05) / 2),
                (0.022, 0.024, (-floor - 0.05) / 2),
                "363940",
            )
            trim(w, (x, y, floor + 0.026), (0.025, 0.028, 0.025), "1D2022")
    if not dock:
        box(
            w,
            (0, 0, (floor - 0.201) / 2),
            (0.087, 0.087, (-floor - 0.201) / 2),
            "353A3F",
        )
        for a in [-0.085, 0.085]:
            for b in [-0.085, 0.085]:
                cylinder(w, (a, b, -0.098), 0.008, 0.003, "90979D")
    # The handles translate with the passive parts, not with the controller.
    slide = w.find('body[@name="cover"]')
    drawer = w.find('body[@name="drawer"]')
    for y in (-0.2, 0.2):
        trim(slide, (0.44, y, 0.0675), (0.032, 0.006, 0.001), "A8B3B6")
        for x in [0.418, 0.462]:
            cylinder(slide, (x, y, 0.069), 0.003, 0.001, "303C48")
    for i in range(12):
        trim(slide, (0.44, -0.17 + i * 0.031, 0.0675), (0.028, 0.002, 0.0007), "637787")
    for x in [0.385, 0.635]:
        trim(w, (x + 0.022, -0.262, 0.001), (0.069, 0.035, 0.001), "334350")
    for i in range(4):
        trim(
            drawer, (0.655, -0.277 + i * 0.01, 0.067), (0.011, 0.001, 0.0008), "1C5454"
        )
        trim(slide, (0.397, -0.277 + i * 0.01, 0.071), (0.007, 0.001, 0.0008), "935C2D")
    for i, (x, y, width, length) in enumerate(layout["items"]):
        b = w.find(f'body[@name="item{i}"]')
        a, h = width / 2, length / 2
        if dock:
            trim(b, (0, 0, 0.0253), (0.005, h, 0.0004), "E0AE6F")
            trim(b, (0, 0, 0.0258), (0.0004, h, 0.0002), "8A5531")
            trim(b, (0.013, -0.007, 0.0255), (0.007, 0.012, 0.0005), "FFF0C8")
            for j in range(6):
                trim(
                    b,
                    (0.009 + j * 0.0016, -0.011, 0.0261),
                    (0.00045, 0.005, 0.0001),
                    "412E22",
                )
            for s in (-1, 1):
                trim(b, (0, s * h, 0), (0.005, 0.0004, 0.025), "DCA967")
                trim(b, (s * a, 0, 0.003), (0.0004, 0.009, 0.007), "EEE4D6")
        if kind == "study":
            ink = ["F8DB6D", "357E85", "DC5836", "264870", "752635"][i]
            trim(b, (0, 0, 0.0255), (a, h, 0.0007), ink)
            if i == 2:
                for t in (-1, 1):
                    trim(b, (t * a, 0, 0.019), (0.001, h, 0.001), "C8C4B2")
                trim(b, (0, 0, 0.0263), (0.006, 0.017, 0.0002), "F5CD9F")
                for j in range(3):
                    trim(
                        b,
                        (-0.003 + j * 0.003, 0, 0.0268),
                        (0.00045, 0.011, 0.0002),
                        "7D4129",
                    )
            else:
                for j in range(4):
                    trim(
                        b,
                        (a, 0, -0.015 + 0.009 * j),
                        (0.0004, h - 0.001, 0.0038),
                        "EDE0C6",
                    )
                trim(b, (0, -h, 0), (a - 0.002, 0.0004, 0.021), "F7E9CE")
                if i == 1:
                    trim(b, (-0.009, 0.035, 0.0258), (0.013, 0.005, 0.0005), "E9BA62")
                if i == 3:
                    for j in range(7):
                        rod(
                            b,
                            (-a - 0.001, -0.024 + j * 0.008, 0.024),
                            (-a + 0.004, -0.024 + j * 0.008, 0.028),
                            0.001,
                            "B7BDC1",
                        )
                if i == 4:
                    trim(b, (0.013, 0, 0.026), (0.0018, h, 0.00055), "34242B")
                trim(b, (0, 0.006, 0.0265), (0.011, 0.007, 0.0003), "EAE1CB")
                for j in range(3):
                    trim(
                        b,
                        (0, 0.003 + j * 0.003, 0.027),
                        (0.007, 0.00045, 0.00015),
                        "776452",
                    )
        if kind == "bench":
            for j in range(8):
                trim(
                    b,
                    (0, -0.041 + j * 0.0116, 0.0255),
                    (0.014, 0.0047, 0.001),
                    "1D222C",
                )
                trim(b, (a, -0.041 + j * 0.0116, 0), (0.0008, 0.004, 0.014), "252C31")
            for j in range(24):
                trim(
                    b,
                    (a, -0.046 + j * 0.004, -0.021),
                    (0.00045, 0.001, 0.003),
                    "DBAD55",
                )
            trim(b, (0, 0, 0.027), (0.011, 0.018, 0.0004), "F3F2E9")
            trim(
                b,
                (0, 0, 0.0276),
                (0.006, 0.014, 0.0004),
                "AC3139" if i == 0 else ("1F9380" if i == layout["good"] else "C38230"),
            )
        if kind == "plant":
            for j in range(7):
                u = j * 2.4 + i
                node(
                    b,
                    "geom",
                    type="ellipsoid",
                    size=(0.008 + 0.002 * (j % 2), 0.011, 0.009),
                    pos=(
                        0.011 * math.sin(u),
                        0.017 * math.cos(u),
                        0.021 - 0.002 * (j % 3),
                    ),
                    euler=(u, 0, u),
                    rgba=color(["935D37", "A87952", "6F4831", "BC8767"][j % 4]),
                    mass=0,
                    contype=0,
                    conaffinity=0,
                )
    if kind == "study":
        study(w)
    if kind == "warehouse":
        dockside(w)
    if kind == "bench":
        computer(w)
    if kind == "plant":
        mill(w)


def study(w):
    for x in [0.383, 0.496]:
        box(w, (x, 0, 0.022), (0.002, 0.21, 0.022), "B08A5F")
    for y in [-0.212, 0.212]:
        box(w, (0.44, y, 0.022), (0.059, 0.002, 0.022), "C49967")
    trim(w, (0.44, 0.252, 0.011), (0.045, 0.036, 0.002), "D4AF76", euler=(0.24, 0, 0))
    for x in [0.28, 0.69]:
        box(w, (x, 0.347, 0.01), (0.058, 0.037, 0.01), "533C27")
    for i in range(8):
        x = 0.375 + i * 0.026
        z = 0.084 + i % 3 * 0.014
        box(
            w,
            (x, 0.345, z),
            (0.011, 0.041, z),
            ["8A4836", "748879", "BF8A47", "2D4558"][i % 4],
        )
        for v in [0.023, 2 * z - 0.024]:
            trim(w, (x, 0.303, v), (0.009, 0.001, 0.002), "CEB681")
    cylinder(w, (0.7, 0.32, 0.066), 0.043, 0.047, "B46146")
    cylinder(w, (0.7, 0.32, 0.115), 0.044, 0.005, "8B5230")
    for i in range(14):
        a = i * 2.4
        node(
            w,
            "geom",
            type="ellipsoid",
            pos=(
                0.7 + 0.03 * math.cos(a),
                0.32 + 0.03 * math.sin(a),
                0.146 + 0.015 * (i % 3),
            ),
            size=(0.014, 0.012, 0.056),
            euler=(0, 0.76, a),
            rgba=color(["336842", "738848", "376652"][i % 3]),
            contype=0,
            conaffinity=0,
        )
    rod(w, (0.28, 0.346, 0.025), (0.25, 0.345, 0.259), 0.007, "272F35")
    rod(w, (0.25, 0.345, 0.259), (0.367, 0.337, 0.32), 0.007, "272F35")
    cylinder(w, (0.367, 0.337, 0.305), 0.054, 0.034, "B06B3C")
    cylinder(w, (0.367, 0.337, 0.269), 0.05, 0.003, "FFF4BD")
    node(
        w,
        "light",
        pos=(0.367, 0.33, 0.257),
        dir=(0.12, -0.5, -1),
        cutoff=52,
        attenuation=(1, 3, 6),
        diffuse=(0.77, 0.57, 0.33),
        castshadow="false",
    )
    for i in range(4):
        trim(w, (-0.44, 0.26, 0.06 + i * 0.18), (0.17, 0.29, 0.082), "845E42")
        trim(w, (-0.264, 0.26, 0.06 + i * 0.18), (0.008, 0.284, 0.08), "B8926B")
        rod(
            w,
            (-0.248, 0.204, 0.06 + i * 0.18),
            (-0.248, 0.316, 0.06 + i * 0.18),
            0.007,
            "413328",
        )


def computer(w):
    trim(w, (0.437, 0, 0.00025), (0.113, 0.218, 0.00025), "174544")
    for i in range(22):
        y = -0.2 + i * 0.018
        trim(w, (0.378, y, 0.00065), (0.048, 0.00045, 0.00015), "B58F56")
        trim(w, (0.51, y, 0.00065), (0.027, 0.00044, 0.00015), "698D72")
    for s in [-1, 1]:
        box(w, (0.44, 0.222 * s, 0.026), (0.12, 0.003, 0.026), "272D32")
        trim(w, (0.44, 0.056 * s, 0.009), (0.031, 0.005, 0.009), "C9CAC5")
        for i in range(10):
            trim(w, (0.339, 0.02 * i * s, 0.004), (0.006, 0.006, 0.004), "989B97")
        for x in [0.312, 0.552]:
            box(w, (x, 0.11 * s, 0.023), (0.004, 0.112, 0.023), "454B51")
    for y in [-0.136, 0.136]:
        box(w, (0.36, y, 0.014), (0.035, 0.038, 0.014), "1A2025")
        cylinder(w, (0.36, y, 0.03), 0.032, 0.004, "374145")
        for i in range(9):
            a = i * 0.698
            trim(
                w,
                (0.36 + 0.018 * math.cos(a), y + 0.018 * math.sin(a), 0.036),
                (0.012, 0.004, 0.001),
                "849697",
                euler=(0, 0, a + 0.45),
            )
        cylinder(w, (0.36, y, 0.038), 0.009, 0.003, "242E35")
    for j in range(3):
        for i in range(8):
            cylinder(
                w, (0.522 - j * 0.011, 0.04 + i * 0.019, 0.01), 0.004, 0.01, "C1C6C5"
            )
    for y in [-0.13, 0.13]:
        for j in range(5):
            rod(
                w,
                (0.316, y + j * 0.005, 0.013),
                (0.26, y + j * 0.006, 0.055),
                0.002,
                ["383939", "973F31", "BD8F25"][j % 3],
            )
            rod(
                w,
                (0.26, y + j * 0.006, 0.055),
                (0.21, y + j * 0.009, -0.12),
                0.002,
                "212526",
            )
    box(w, (0.6, 0.353, 0.156), (0.155, 0.016, 0.107), "1D242B")
    trim(w, (0.6, 0.335, 0.156), (0.145, 0.001, 0.096), "13324A")
    for i in range(8):
        r = 0.032 + (i * 17 % 14) * 0.005
        trim(w, (0.475 + r, 0.333, 0.226 - i * 0.018), (r, 0.0008, 0.002), "69ABAB")
    box(w, (0.6, 0.353, 0.024), (0.059, 0.014, 0.025), "2E3136")


def dockside(w):
    for i in range(18):
        trim(
            w,
            (0.67, -0.34 + i * 0.071, -0.054),
            (0.082, 0.016, 0.002),
            "C39A43",
            euler=(0, 0, 0.38),
        )
    for y in [0.332, 0.772]:
        box(w, (0.618, y, 0.031), (0.105, 0.006, 0.031), "466875")
        trim(w, (0.618, y, 0.064), (0.105, 0.006, 0.002), "D59F53")
    box(w, (0.728, 0.55, 0.047), (0.015, 0.216, 0.047), "354F62")
    box(w, (0.53, 0.977, 0.125), (0.202, 0.079, 0.126), "C67234")
    trim(w, (0.52, 0.896, 0.173), (0.177, 0.002, 0.057), "223846")
    for x in [0.35, 0.69]:
        trim(w, (x, 0.894, 0.078), (0.022, 0.003, 0.016), "FFEAC0")
    for y in [0.405, 0.715]:
        cylinder(w, (0.74, y, -0.261), 0.115, 0.03, "20252B", quat=(1, 0, 1, 0))
        cylinder(w, (0.77, y, -0.261), 0.061, 0.009, "85949C", quat=(1, 0, 1, 0))
    box(w, (0.54, 0.64, -0.12), (0.192, 0.315, 0.064), "3F4750")
    for j in range(4):
        for i in range(j % 2 + 2):
            x = -0.43 + j * 0.008
            y = -0.38 + j * 0.329
            z = -0.237 + i * 0.288
            box(w, (x, y, z), (0.127, 0.148, 0.142), "B88653")
            trim(w, (x + 0.128, y, z), (0.001, 0.024, 0.141), "E0AF75")
            trim(w, (x, y, z + 0.142), (0.127, 0.024, 0.001), "E0AF75")
            trim(w, (x + 0.129, y + 0.072, z + 0.057), (0.001, 0.036, 0.026), "F3E6C6")
    for x in [-0.24, 0.23]:
        trim(w, (x, 0, -0.381), (0.01, 1.5, 0.001), "E5BE58")


def mill(w):
    for y in [-0.162, -0.082, 0, 0.084]:
        for s in [-1, 1]:
            trim(w, (0.609, y + s * 0.035, 0.001), (0.042, 0.002, 0.001), "CA943C")
    for x in [0.324, 0.705]:
        for i in range(18):
            trim(w, (x, -0.19 + 0.023 * i, 0.006), (0.036, 0.009, 0.005), "394346")
            trim(w, (x, -0.19 + 0.023 * i, 0.012), (0.011, 0.002, 0.001), "EDB942")
        for s in [-1, 1]:
            box(w, (x + s * 0.036, 0, 0.013), (0.003, 0.213, 0.012), "916436")
    for i in range(2):
        x = 0.378 + 0.117 * i
        cylinder(w, (x, 0.332, 0.085), 0.056, 0.084, "673B2A")
        for j in range(5):
            cylinder(w, (x, 0.332, 0.024 + j * 0.032), 0.058, 0.005, "424A4E")
        cylinder(w, (x, 0.332, 0.212), 0.028, 0.066, "3B4046")
        cylinder(w, (x, 0.332, 0.278), 0.034, 0.009, "A47F55")
        for j in range(4):
            trim(w, (x, 0.277, 0.043 + j * 0.012), (0.021, 0.003, 0.003), "FF9B2F")
        node(
            w,
            "light",
            pos=(x, 0.249, 0.07),
            dir=(0, -1, -0.2),
            diffuse=(0.77, 0.26, 0.05),
            attenuation=(1, 12, 38),
            castshadow="false",
        )
    for i in range(4):
        y = -0.26 + i * 0.25
        cylinder(w, (-0.39, y, -0.35), 0.103, 0.38, "495A64")
        for j in range(7):
            cylinder(w, (-0.39, y, -0.64 + j * 0.1), 0.109, 0.012, "AA6E39")
        rod(w, (-0.39, y, 0.03), (-0.39, y, 0.39), 0.031, "6B7574")
        rod(w, (-0.39, y, 0.39), (-0.65, y, 0.39), 0.031, "A3704B")

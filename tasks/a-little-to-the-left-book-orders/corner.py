"""Visual proposal for #25. Reuse seed 0 poses without changing the measured task."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path
from random import Random

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from audit import rows
from env.rules import layout
from env.scene import xml
from env.variation import configure

OAK = "wood"
GOLD = ".78 .56 .28"
PALE = ".84 .79 .67"
INK = ".10 .145 .15"


def vec(v):
    return " ".join(str(float(x)) for x in v)


def shape(parent, pos, size, color, kind="box", angles=(0, 0, 0)):
    style = {"material": color} if " " not in color else {"rgba": color + " 1"}
    return ET.SubElement(
        parent,
        "geom",
        type=kind,
        pos=vec(pos),
        size=vec(size),
        euler=vec(angles),
        contype="0",
        conaffinity="0",
        mass="0",
        **style,
    )


def room(w):
    rng = Random(778)

    def box(*args):
        return shape(w, *args)

    # Plank floor, painted plaster, millwork and tall sash window.
    for j in range(-11, 9):
        for i in (-1, 0, 1):
            g = box(
                (i * 0.89 + 0.21 * (j % 2), j * 0.112, -0.351),
                (0.444, 0.0556, 0.012),
                OAK,
            )
            tone = rng.uniform(0.46, 0.75)
            g.set("rgba", vec([tone, tone * 0.94, tone * 0.82, 1]))
    box((0, 0.94, 0.34), (1.7, 0.025, 0.70), ".68 .69 .61")
    box((-0.92, 0, 0.34), (0.025, 1.25, 0.70), ".56 .62 .58")
    box((-0.885, 0.08, 0.39), (0.008, 0.49, 0.45), "sky")
    for y in [-0.41, 0.08, 0.57]:
        box((-0.864, y, 0.39), (0.02, 0.012, 0.46), PALE)
    for z in [-0.06, 0.39, 0.84]:
        box((-0.864, 0.08, z), (0.02, 0.504, 0.012), PALE)
    box((-0.837, 0.08, -0.078), (0.071, 0.543, 0.014), OAK)
    box((0, 0.90, -0.29), (1.6, 0.018, 0.05), INK)
    # A single case of linen-bound reference books behind the robot.
    box((-0.04, 0.875, 0.04), (0.77, 0.012, 0.38), ".23 .15 .105")
    for x in [-0.80, -0.295, 0.215, 0.73]:
        box((x, 0.78, 0.04), (0.012, 0.128, 0.38), OAK)
    colors = [
        ".16 .28 .27",
        ".29 .38 .30",
        ".40 .17 .12",
        ".64 .42 .23",
        ".21 .26 .31",
        ".64 .60 .46",
        ".32 .18 .14",
        ".11 .19 .21",
    ]
    for z in [-0.33, -0.078, 0.17, 0.42]:
        box((-0.035, 0.775, z), (0.78, 0.132, 0.011), OAK)
        box((-0.035, 0.642, z), (0.78, 0.004, 0.009), ".35 .19 .095")
        if z == 0.42:
            break
        for x0 in [-0.78, -0.275, 0.235]:
            x = x0
            while x < x0 + 0.42:
                width = rng.uniform(0.013, 0.028)
                h = rng.uniform(0.064, 0.109)
                y = rng.uniform(0.670, 0.693)
                box(
                    (x + width, y + 0.076, z + 0.011 + h),
                    (width, 0.076, h),
                    rng.choice(colors),
                )
                for k in (0.13, 0.19, 1.49, 1.80):
                    box(
                        (x + width, y - 0.001, z + 0.011 + k * h),
                        (0.86 * width, 0.001, 0.0011),
                        GOLD,
                    )
                x += 2 * width + 0.0016
    # A glazed planter on a small window-side cabinet.
    box((-0.623, 0.117, -0.192), (0.125, 0.167, 0.148), ".22 .29 .26")
    box((-0.623, 0.117, -0.036), (0.14, 0.18, 0.012), OAK)
    for i in range(3):
        box((-0.623, -0.053, -0.10 - i * 0.092), (0.112, 0.005, 0.042), ".30 .36 .31")
        box((-0.623, -0.062, -0.10 - i * 0.092), (0.03, 0.006, 0.004), GOLD)
    for z, r, h, c in [
        (0.021, 0.062, 0.045, ".68 .34 .21"),
        (0.066, 0.067, 0.009, ".76 .40 .26"),
        (0.076, 0.058, 0.003, ".18 .12 .08"),
    ]:
        box((-0.61, 0.17, z), (r, h), c, "cylinder")
    for i in range(31):
        a = 2.4 * i
        d = rng.uniform(0.024, 0.106)
        h = 0.083 + rng.uniform(0.06, 0.13) - 0.36 * d
        xx, yy = d * math.cos(a), d * math.sin(a)
        box(
            (-0.61 + xx, 0.17 + yy, h),
            (0.019, 0.006, 0.072),
            rng.choice([".16 .36 .18", ".29 .43 .17", ".09 .25 .16"]),
            "ellipsoid",
            (0, 40 + 230 * d, math.degrees(a)),
        )
        ET.SubElement(
            w,
            "geom",
            type="capsule",
            size=".002",
            fromto=vec((-0.61, 0.17, 0.076, -0.61 + xx, 0.17 + yy, h)),
            rgba=".25 .35 .14 1",
            mass="0",
            contype="0",
            conaffinity="0",
        )
    for i in range(3):
        box(
            (-0.62, -0.003, -0.011 + 0.024 * i),
            (0.084, 0.049, 0.0115),
            colors[i + 2],
            "box",
            (0, 0, 5 - 7 * i),
        )
    # A task light with a metal shade.
    for z, r, h, c in [
        (0.68, 0.003, 0.23, INK),
        (0.51, 0.027, 0.036, GOLD),
        (0.469, 0.076, 0.012, INK),
        (0.455, 0.077, 0.003, GOLD),
        (0.451, 0.069, 0.002, "sky"),
    ]:
        box((0.30, 0.432, z), (r, h), c, "cylinder")


def sample():
    books = layout(0)
    root = ET.fromstring(xml(books, 0))
    root.find("visual/global").attrib.update(offwidth="1600", offheight="1200")
    root.find("visual/headlight").set("active", "0")
    assets = root.find("asset")
    ET.SubElement(assets, "material", name="sky", emission="1", rgba=".94 .97 1 1")
    w = root.find("worldbody")
    for elem in list(w.findall("light")):
        w.remove(elem)
    for elem in list(w.findall("geom")):
        if elem.get("name") == "floor":
            elem.set("rgba", "0 0 0 0")
        elif -0.33995 < float(elem.get("pos").split()[2]) < -0.33985:
            w.remove(elem)

    room(w)
    ET.SubElement(
        w,
        "light",
        pos="-.70 -.25 .70",
        dir=".85 .37 -.90",
        cutoff="80",
        attenuation=".95 .06 .12",
        diffuse=".86 .89 .92",
        specular=".21 .21 .22",
    )
    ET.SubElement(
        w,
        "light",
        pos=".30 .432 .445",
        dir="-.35 -.67 -1",
        cutoff="78",
        attenuation="1 .15 .26",
        diffuse=".42 .34 .24",
        specular=".3 .2 .13",
    )
    ET.SubElement(
        w,
        "light",
        pos="-.80 .28 .24",
        dir="1 -.23 -.27",
        directional="true",
        diffuse=".58 .61 .65",
        castshadow="false",
    )
    ET.SubElement(
        w,
        "light",
        pos="-.80 -.34 .67",
        dir=".24 .70 -.85",
        directional="true",
        diffuse=".56 .53 .49",
        castshadow="false",
    )
    # Secondary illumination from the window reflected by the pale front wall.
    ET.SubElement(
        w,
        "light",
        pos=".58 -.88 .26",
        dir="-.58 1 -.25",
        directional="true",
        castshadow="false",
        diffuse=".49 .44 .37",
        specular=".04 .04 .04",
    )
    ET.SubElement(
        w,
        "camera",
        name="corner",
        pos=".55 -.99 .59",
        xyaxes=".96 .51 0 -.202 .40 1",
        fovy="41",
    )
    for i, b in enumerate(books):
        body = w.find(f"body[@name='book{i}']")
        a, h = b["thickness"] / 2000, b["height"] / 2000
        for g in list(body.findall("geom"))[1:]:
            if 0.002 < float(g.get("pos").split()[1]) < h - 0.015:
                body.remove(g)
        ET.SubElement(
            assets,
            "texture",
            name=f"tag{i}",
            type="2d",
            builtin="flat",
            width="320",
            height="192",
        )
        ET.SubElement(
            assets,
            "material",
            name=f"tag{i}",
            texture=f"tag{i}",
            specular=".18",
            shininess=".25",
        )
        shape(body, (0, h * 0.24, 0.01535), (a * 0.87, a * 0.52, 0.00028), f"tag{i}")
        for s in (-1, 1):
            for k in range(1, 24):
                shape(
                    body,
                    (0, s * (h + 0.00033), -0.013 + 0.00105 * k),
                    (a - 0.002, 0.000045, 0.00005),
                    ".66 .55 .43",
                )
            shape(
                body,
                (s * (a - 0.001), 0, 0.0151),
                (0.00038, h - 0.001, 0.00012),
                ".20 .11 .08",
            )
            for k in range(2):
                shape(
                    body,
                    (s * (a - 0.003 - 0.001 * k), 0, 0.01518),
                    (0.00014, h - 0.014, 0.00008),
                    GOLD,
                )

    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def label(model, i, title):
    t = model.texture(f"tag{i}").id
    label = Image.new("RGB", (320, 192), (53, 34, 27))
    d = ImageDraw.Draw(label)
    gold = (225, 183, 106)
    for b in (8, 14):
        d.rectangle((b, b, 319 - b, 191 - b), outline=gold, width=2)
    for y in (40, 152):
        d.line((90, y, 230, y), fill=gold, width=2)
        d.polygon([(150, y), (160, y - 6), (170, y), (160, y + 6)], fill=gold)
    d.text(
        (160, 95),
        title,
        fill=(247, 218, 158),
        font=ImageFont.load_default(size=44),
        anchor="mm",
    )
    offset = model.tex_adr[t]
    model.tex_data[offset : offset + 320 * 192 * 3] = np.asarray(label).ravel()


def main():
    m = sample()
    configure(m, 0)
    for i, title in enumerate(["MOSS", "ATLAS", "TIDES", "FERNS", "DUNES", "CEDAR"]):
        label(m, i, title)
    data = mj.MjData(m)
    trace = rows("win", 0)
    record = min(trace, key=lambda r: abs(r["t"] - 1.4))
    data.qpos[:] = record["q"]
    mj.mj_forward(m, data)
    with mj.Renderer(m, height=1200, width=1600, max_geom=4000) as camera:
        for name in ("corner", "hand", "bench"):
            camera.update_scene(data, camera=name)
            Image.fromarray(camera.render()).save(
                Path("media") / (name + ".jpg"), quality=95
            )


if __name__ == "__main__":
    main()

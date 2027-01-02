"""Original mill fittings and fixed obstructions. Coordinates are in metres."""

from math import cos, pi, sin
from pathlib import Path
from xml.etree.ElementTree import SubElement as add

import numpy as np

from env import tins
from env.layout import BUTTON, SCALE, SLOTS

DIR = Path(__file__).resolve().parents[1] / "surfaces"
TEAL = ".075 .315 .319"
ENAMEL = ".16 .48 .47"
BRASS = ".87 .56 .20"
IRON = ".105 .145 .155"
MILK = ".935 .858 .674"
STEEL = ".61 .67 .66"
RED = ".69 .225 .105"
BLACK = ".05 .072 .083"


def v(seq):
    return " ".join(map(str, seq))


def style(root):
    world = root.find("worldbody")
    asset = root.find("asset")
    add(root, "statistic", center=".33 .01 .17", extent="2.2")
    vis = root.find("visual")
    vis.find("quality").attrib.update(
        offsamples="4", shadowsize="4096", numslices="32", numstacks="14"
    )
    vis.find("global").attrib.update(offwidth="1920", offheight="1080")
    add(vis, "map", znear=".003", zfar="9", shadowclip=".78")
    vis.find("headlight").set("active", "0")
    sun = world.find("light")
    sun.attrib.update(
        type="directional",
        dir="-.53 .26 -1",
        diffuse=".68 .565 .42",
        specular=".41 .33 .23",
    )
    for direction, color in [
        (".25 -.24 -1", ".32 .38 .45"),
        ("-.6 .83 -.28", ".305 .36 .398"),
        (".78 .2 -.24", ".25 .305 .365"),
        ("0 1 .13", ".19 .15 .12"),
        ("-.22 -.78 -.17", ".29 .32 .38"),
        ("0 .13 1", ".29 .25 .21"),
    ]:
        add(
            world,
            "light",
            type="directional",
            pos="0 0 2",
            dir=direction,
            diffuse=color,
            specular=".068 .076 .08",
            castshadow="false",
        )
    add(
        asset,
        "texture",
        name="outdoors",
        type="skybox",
        builtin="flat",
        rgb1=".4 .6 .8",
        width="512",
        height="3072",
    )
    for mat, file, repeat in [
        ("grain", "wood_table_001", "1.05 1.15"),
        ("oak", "wood_table_001", "1.45 1.5"),
        ("slab", "concrete_floor_02", ".65 .65"),
    ]:
        add(
            asset,
            "texture",
            name=mat,
            type="cube" if mat == "oak" else "2d",
            file=(DIR / (file + ".png")).as_posix(),
        )
        add(
            asset,
            "material",
            name=mat,
            texture=mat,
            texuniform="true",
            texrepeat=repeat,
            specular=".105",
            shininess=".19",
        )
    for mat, spec in [
        ("paint", ".21"),
        ("metal", ".57"),
        ("weave", ".05"),
        ("rubber", ".045"),
    ]:
        add(
            asset,
            "texture",
            name=mat,
            type="cube",
            builtin="flat",
            width="256",
            height="256",
            rgb1="1 1 1",
        )
        add(
            asset,
            "material",
            name=mat,
            texture=mat,
            texuniform="true",
            texrepeat="4 4" if mat != "weave" else "17 17",
            specular=spec,
            shininess=".32",
        )
    tins.materials(asset)
    for j in range(4):
        add(
            asset,
            "material",
            name=f"board{j}",
            texture="grain",
            texuniform="true",
            texrepeat=f"{1.03 + j * 0.14} {1.25 + j * 0.34}",
            specular=".09",
            shininess=".2",
        )
    for mat in (
        "horizon",
        "feed",
        "weigh",
        "wmark",
        "cmark",
        "order_plate",
        "hen_plate",
        "queue_plate",
    ):
        add(
            asset,
            "texture",
            name=mat,
            type="cube",
            file=(DIR / (mat + ".png")).as_posix(),
        )
        add(asset, "material", name=mat, texture=mat, specular=".07", shininess=".2")


def finish(m):
    from env.optics import skybox

    skybox(m, DIR / "flower_road.jpg")
    for mat in ("oak", "grain", "slab"):
        i = m.texture(mat).id
        a = m.tex_adr[i]
        pixels = m.tex_data[a : a + m.tex_width[i] * m.tex_height[i] * 3].reshape(-1, 3)
        if mat in ("oak", "grain"):
            pixels[:] = np.clip(pixels * [1.16, 1.65, 2.55] + [60, 45, 29], 0, 247)
        else:
            pixels[:] = np.clip(pixels * 0.39 + [108, 111, 116], 0, 255)
    rng = np.random.default_rng(9)
    for mat in ("paint", "metal", "weave", "rubber"):
        i = m.texture(mat).id
        a = m.tex_adr[i]
        n = m.tex_width[i]
        y, x = np.indices((n, n))
        pat = rng.normal(0, 4, (n, n))
        if mat == "weave":
            pat += 10 * np.sin(x * 2.1) + 8 * np.cos(y * 2.1) + rng.normal(0, 6, (n, n))
        if mat == "metal":
            pat += rng.normal(0, 7, (n, 1))
        tex = np.clip(pat + 236, 155, 255).astype("uint8")
        m.tex_data[a : a + n * n * 18] = np.tile(np.repeat(tex.ravel(), 3), 6)


def part(parent, pos, size, color, kind="box", mat="paint", solid=False, **kw):
    attrs = (
        {} if solid else {"group": "2", "contype": "0", "conaffinity": "0", "mass": "0"}
    )
    return add(
        parent,
        "geom",
        type=kind,
        pos=v(pos),
        size=v(size),
        rgba=color + " 1",
        material=mat,
        **attrs,
        **kw,
    )


def pipe(parent, a, b, r, color=STEEL, mat="metal"):
    return add(
        parent,
        "geom",
        type="cylinder",
        fromto=v((*a, *b)),
        size=str(r),
        material=mat,
        rgba=color + " 1",
        group="2",
        contype="0",
        conaffinity="0",
        mass="0",
    )


def bolt(parent, x, y, z, r=0.003):
    part(parent, (x, y, z), (r, 0.0012), STEEL, "cylinder", "metal")
    part(
        parent, (x, y, z + 0.0013), (r * 0.62, r * 0.14, 0.00022), IRON, euler="0 0 .56"
    )


def configure(root, cfg):
    style(root)
    w = root.find("worldbody")

    def block(p, s, c, mat="paint", **kw):
        return part(w, p, s, c, mat=mat, **kw)

    def disk(p, s, c, **kw):
        return part(w, p, s, c, "cylinder", "metal", **kw)

    for name in ("bench", "bin", "scale", "console"):
        w.find(f"geom[@name='{name}']").set("group", "3")
    # Eight thick boards, a steel edge and a cabinet around the recovery bin.
    for j in range(8):
        block(
            (0.32, -0.34125 + 0.0975 * j, -0.02998),
            (0.46, 0.04847, 0.03),
            v((0.94 - j % 3 * 0.035, 0.865 - j % 2 * 0.055, 0.72)),
            f"board{j % 4}",
            euler="0 0 3.141593" if j >= 4 else "0 0 0",
        )
    skirt = len(w)
    for y in (-0.391, 0.391):
        block((0.32, y, -0.035), (0.462, 0.004, 0.024), TEAL)
        block((0.32, y, -0.018), (0.46, 0.0044, 0.002), BRASS)
        for x in np.arange(-0.10, 0.78, 0.105):
            pipe(w, (x, y - 0.006, -0.036), (x, y + 0.006, -0.036), 0.004)
    for x in (-0.142, 0.782):
        block((x, 0, -0.035), (0.004, 0.39, 0.025), TEAL)
    for xi in (-0.08, 0.72):
        block((xi, 0, -0.44), (0.009, 0.34, 0.38), TEAL, solid=True)
    for yi in (-0.33, 0.33):
        block((0.32, yi, -0.44), (0.39, 0.01, 0.38), TEAL, solid=True)
    for i in range(3):
        x = 0.059 + i * 0.263
        block((x, -0.345, -0.42), (0.128, 0.012, 0.337), ENAMEL)
        block((x, -0.359, -0.435), (0.11, 0.005, 0.296), TEAL)
        pipe(w, (x - 0.052, -0.376, -0.182), (x + 0.052, -0.376, -0.182), 0.008)
        for dx in (-0.048, 0.048):
            pipe(w, (x + dx, -0.376, -0.182), (x + dx, -0.354, -0.182), 0.006)
    worktop = len(w)
    for x, y in SLOTS:
        block((x, y, 0.0001), (0.057, 0.054, 0.0001), ".23 .32 .31", "rubber")
        block((x, y, 0.00023), (0.054, 0.051, 0.00008), ".16 .208 .21", "rubber")
        for sign in (-1, 1):
            for b in (-1, 1):
                block(
                    (x + sign * 0.032, y + b * 0.032, 0.00038),
                    (0.008, 0.001, 0.00012),
                    MILK,
                )
                block(
                    (x + sign * 0.039, y + b * 0.025, 0.00038),
                    (0.001, 0.008, 0.00012),
                    MILK,
                )
    for i in range(5):
        body = w.find(f"body[@name='packet{i}']")
        body.find("geom").set("group", "3")
        tins.packet(body, i, cfg["crops"][i])
    x, y = SCALE
    block((x, y, 0.011), (0.065, 0.062, 0.011), TEAL)
    block((x, y, 0.023), (0.059, 0.056, 0.002), BLACK)
    block((x, y, 0.028), (0.064, 0.061, 0.003), STEEL, "metal")
    block((x, y, 0.0325), (0.062, 0.060, 0.0015), ".835 .826 .736", "metal")
    disk((x, y, 0.03405), (0.047, 0.0001), ".5 .545 .51")
    disk((x, y, 0.03417), (0.046, 0.000075), ".765 .79 .702")
    for a in (-1, 1):
        for b in (-1, 1):
            bolt(w, x + a * 0.057, y + b * 0.054, 0.034)
    block((x, y - 0.087, 0.0003), (0.053, 0.017, 0.0003), "1 1 1", "weigh")
    x, y = BUTTON
    block((x, y, 0.012), (0.047, 0.05, 0.012), ".8 .39 .065")
    block((x, y, 0.025), (0.046, 0.049, 0.001), IRON)
    disk((x, y, 0.027), (0.038, 0.001), STEEL)
    disk((x, y, 0.028), (0.035, 0.0005), BLACK)
    for a in (-1, 1):
        for b in (-1, 1):
            bolt(w, x + a * 0.039, y + b * 0.042, 0.026)
    key = w.find("body[@name='switch']")
    key.find("geom").set("group", "3")
    part(key, (0, 0, -0.016), (0.023, 0.009), IRON, "cylinder", "metal")
    part(key, (0, 0, 0), (0.032, 0.007), ".02 .395 .19", "cylinder")
    part(key, (0, 0, 0.007), (0.029, 0.001), ".16 .88 .395", "cylinder")
    part(key, (0, 0, 0.008), (0.026, 0.0003), ".08 .61 .31", "cylinder")
    block((x, y - 0.075, 0.0003), (0.046, 0.016, 0.0003), "1 1 1", "feed")
    from env.shop import building, install

    block((-0.21, 0, -0.03), (0.07, 0.14, 0.03), TEAL, solid=True)
    # The robot base has a machined mounting plate.
    for j in range(8):
        angle = 2 * pi * j / 8
        bolt(w, -0.16 + 0.098 * cos(angle), 0.098 * sin(angle), 0.002, 0.005)
    disk((-0.16, 0, 0.0005), (0.106, 0.0007), IRON)
    disk((-0.16, 0, 0.0013), (0.09, 0.0003), STEEL)
    fittings = len(w)
    install(w)
    building(w)
    # Give fixed scenery its own surfaces, including the gaps between slats,
    # supports and pipes. Flush artwork and moving dial marks share the panel.
    # The worktop, key base and pan already have continuous collision solids.
    for geom in list(w)[skirt:worktop] + list(w)[fittings:]:
        if geom.tag == "geom" and not geom.get("name", "").startswith("needle"):
            geom.set("contype", "1")
            geom.set("conaffinity", "1")
    # The exposed shaft telescopes into the key housing. Its lower section
    # stays inside the socket. Ignore the socket alone for the shaft.
    w.find("geom[@name='console']").attrib.update(contype="2", conaffinity="1")
    key.findall("geom")[1].attrib.update(contype="4", conaffinity="1")


def status(m, wheat, corn, queued):
    for level in range(5):
        m.geom(f"needle{level}").rgba[3] = float(level == min(wheat + corn, 4))
    for i in range(4):
        m.geom(f"cell{i}").rgba[:3] = (
            (0.87, 0.395, 0.105)
            if i < wheat
            else (1, 0.855, 0.10)
            if i < wheat + corn
            else (0.13, 0.185, 0.176)
        )
        m.geom(f"order{i}").rgba[:3] = (
            (1.0, 1.0, 1.0) if i < queued else (0.18, 0.24, 0.24)
        )

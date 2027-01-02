"""Original geometry and surface setup for the greenhouse cameras."""

import xml.etree.ElementTree as ET
from pathlib import Path
from random import Random

from env import botany, hardware, structure
from env.compliance import EXTERNAL
from env.scene import vec

SURFACES = Path(__file__).resolve().parents[1] / "surfaces"


def daylight(root, world, assets):
    # Bound the directional shadow map to the working aisle, not the landscape.
    ET.SubElement(root, "statistic", center=".18 0 .83", extent="5")
    visual = root.find("visual")
    visual.find("quality").attrib.update(
        shadowsize="4096", offsamples="4", numslices="32", numstacks="18"
    )
    visual.find("global").attrib.update(offwidth="1920", offheight="1080")
    ET.SubElement(visual, "map", shadowclip=".63", znear=".004", zfar="5")
    ET.SubElement(visual, "headlight", active="0")
    ET.SubElement(
        assets,
        "texture",
        type="skybox",
        name="outdoors",
        builtin="flat",
        rgb1=".7 .8 .9",
        width="768",
        height="4608",
    )
    sun = world.find("light")
    sun.attrib.update(
        name="sun",
        dir=".52 .08 -1",
        diffuse=".555 .502 .414",
        specular=".32 .29 .245",
        castshadow="true",
    )
    # Diffuse skylight through the roof, lateral glazing and reflected floor light.
    for direction, rgb in [
        (".2 .3 -1", ".268 .295 .35"),
        ("-1 -.1 -.3", ".23 .275 .31"),
        (".63 .87 -.32", ".42 .44 .476"),
        (".5 -.85 -.16", ".29 .31 .36"),
        ("0 .12 1", ".345 .31 .25"),
    ]:
        ET.SubElement(
            world,
            "light",
            type="directional",
            pos="0 0 3",
            dir=direction,
            diffuse=rgb,
            specular="0 0 0",
            castshadow="false",
        )
    ET.SubElement(
        world,
        "light",
        type="directional",
        pos="0 0 3",
        dir=".85 -.46 -.32",
        diffuse=".04 .036 .03",
        specular=".34 .33 .32",
        castshadow="false",
    )


def finishes(assets):
    for name, image, repeat in [
        ("loam", "brown_mud_03", "2.5 2.5"),
        ("paver", "concrete_floor_02", ".48 .48"),
        ("cedar", "wood_table_001", "1.8 2.5"),
    ]:
        ET.SubElement(
            assets,
            "texture",
            name=name,
            type="cube" if name == "cedar" else "2d",
            file=(SURFACES / (image + ".png")).as_posix(),
        )
        ET.SubElement(
            assets,
            "material",
            name=name,
            texture=name,
            texuniform="true",
            texrepeat=repeat,
            specular=".06",
            shininess=".2",
        )
    for name, color, gloss in [
        ("aluminum", ".75 .79 .78", ".52"),
        ("enamel", "1 1 1", ".18"),
        ("clay", "1 1 1", ".04"),
        ("polymer", "1 1 1", ".14"),
    ]:
        ET.SubElement(
            assets,
            "texture",
            name=name,
            type="2d",
            builtin="flat",
            rgb1="1 1 1",
            width="256",
            height="256",
        )
        ET.SubElement(
            assets,
            "material",
            name=name,
            texture=name,
            rgba=color + " 1",
            texuniform="true",
            texrepeat="3 3",
            specular=gloss,
            shininess=".3",
        )


def decorate(root, beds, visual):
    rng = Random(803)
    world, assets = root.find("worldbody"), root.find("asset")
    if visual:
        daylight(root, world, assets)
        finishes(assets)

    def detail(parent, pos, size, color, kind="box", **options):
        if color in ("cedar", "loam", "paver", "aluminum"):
            style = {"material": color}
        else:
            style = {"material": "enamel", "rgba": color + " 1"}
        return ET.SubElement(
            parent,
            "geom",
            type=kind,
            group="2",
            pos=vec(pos),
            size=vec(size),
            contype="0",
            conaffinity=str(EXTERNAL),
            mass="0",
            **style,
            **options,
        )

    plants = botany.Botany(assets, detail, rng, visual)
    structure.decorate(world, assets, detail)
    hardware.decorate(world, beds, detail)
    for i, (_, dx, price) in enumerate(beds):
        bed = world.find(f"body[@name='bed{i}']")
        for geom in bed.findall("geom"):
            if geom.get("name") == f"soil{i}":
                geom.attrib.update(material="loam", rgba="1 1 1 1")
            elif geom.get("group") != "2":
                geom.set("material", "polymer")
        for _ in range(58):
            x, y = rng.uniform(-0.13, 0.13), rng.uniform(-0.163, -0.021)
            r = rng.uniform(0.0012, 0.005)
            detail(
                bed,
                (x, y, 0),
                (r, r * 0.7, r * 0.56),
                rng.choice([".42 .285 .14", ".15 .09 .046", ".59 .47 .32"]),
                "ellipsoid",
                euler=vec((0, 0, rng.uniform(0, 3))),
            )
        plants.vine(bed, dx)
        detail(
            bed,
            (0.125, -0.151, 0.012),
            (0.004, 0.038),
            ".067 .08 .066",
            "cylinder",
            zaxis="0 1 0",
        )
        detail(bed, (0.125, -0.11, 0.012), (0.007, 0.012), ".08 .3 .27", "cylinder")
        detail(bed, (0.127, -0.184, -0.057), (0.004, 0.07), ".067 .08 .066", "cylinder")
        for z in (-0.02, -0.09):
            detail(bed, (0.127, -0.185, z), (0.008, 0.006, 0.003), "aluminum")
        fruit = world.find(f"body[@name='crop{i}']")
        fruit.find("geom").set("rgba", "0 0 0 0")
        plants.fruit(fruit, price)
    nursery(world, plants, detail, rng)
    from env.plots import install

    install(world, assets, detail)
    if not visual:
        for geom in world.iter("geom"):
            if geom.get("group") == "2" or geom.get("material") in ("loam", "polymer"):
                geom.attrib.pop("material", None)
        for i in range(5):
            for tag in ("texture", "material"):
                assets.remove(assets.find(f"{tag}[@name='plot{i}']"))


def nursery(world, plants, detail, rng):
    steel = ".22 .29 .28"
    rubber = ".06 .08 .076"
    for x in [0.88, 1.42]:
        for k in (-1, 0, 1):
            detail(world, (x + k * 0.13, 0, 0.46), (0.063, 2.2, 0.027), "cedar")
        for j in range(-8, 9):
            y = j * 0.25
            if x < 1 and j % 5 in (0, 1):
                detail(world, (x, y, 0.526), (0.158, 0.119, 0.039), steel)
                for a in (-0.10, 0, 0.10):
                    for b in (-0.056, 0.056):
                        detail(
                            world, (x + a, y + b, 0.566), (0.046, 0.052, 0.002), "loam"
                        )
                        plants.plant(
                            world, x + a, y + b, 0.568, rng.uniform(0.028, 0.046), 5
                        )
            else:
                tint = rng.uniform(0.83, 1.1)
                for radius, h, z, c in [
                    (0.094, 0.08, 0.566, 0.8),
                    (0.102, 0.053, 0.593, 0.95),
                    (0.11, 0.011, 0.638, 1.05),
                ]:
                    geom = detail(
                        world,
                        (x, y, z),
                        (radius, h),
                        vec([v * tint * c for v in (0.76, 0.39, 0.222)]),
                        "cylinder",
                    )
                    geom.set("material", "clay")
                detail(world, (x, y, 0.648), (0.099, 0.005), "loam", "cylinder")
                plants.plant(world, x, y, 0.653, rng.uniform(0.115, 0.176), 11)
                if (j + int(x)) % 3:
                    # Split bamboo supports and a dark twist tie.
                    detail(
                        world,
                        (x + 0.016, y, 0.801),
                        (0.0038, 0.161),
                        ".78 .62 .35",
                        "cylinder",
                    )
                    detail(
                        world,
                        (x + 0.007, y, 0.754),
                        (0.016, 0.003, 0.002),
                        ".17 .24 .14",
                    )
                if j % 3 == 1:
                    detail(
                        world,
                        (x - 0.071, y + 0.031, 0.687),
                        (0.0015, 0.004, 0.039),
                        ".85 .845 .74",
                    )
                    detail(
                        world,
                        (x - 0.071, y + 0.031, 0.726),
                        (0.0015, 0.02, 0.014),
                        ".92 .91 .81",
                    )
                    detail(
                        world,
                        (x - 0.073, y + 0.031, 0.736),
                        (0.0006, 0.02, 0.003),
                        ".1 .44 .31",
                    )
                    for dz in (0, 0.006):
                        detail(
                            world,
                            (x - 0.073, y + 0.031, 0.728 - dz),
                            (0.0006, 0.012 - dz, 0.0008),
                            steel,
                        )
                detail(world, (x - 0.18, y, 0.603), (0.005, 0.078), rubber, "cylinder")
                detail(
                    world,
                    (x - 0.135, y, 0.68),
                    (0.005, 0.05),
                    rubber,
                    "cylinder",
                    zaxis="1 0 0",
                )
                detail(
                    world,
                    (x - 0.087, y, 0.676),
                    (0.007, 0.012),
                    ".05 .28 .25",
                    "cylinder",
                )
            if j % 3 == 0:
                for sx in (-1, 1):
                    detail(world, (x + sx * 0.155, y, 0.22), (0.017, 0.02, 0.22), steel)
        detail(
            world,
            (x - 0.18, 0, 0.525),
            (0.009, 2.18),
            rubber,
            "cylinder",
            zaxis="0 1 0",
        )


def materials(model):
    """Set the reflectance of scanned surfaces and grain of man-made finishes."""
    import numpy as np

    rng = np.random.default_rng(42)
    for name, scale in [
        ("loam", [1.07, 0.92, 0.76]),
        ("cedar", [2.28, 3.56, 5.48]),
        ("paver", [1.44, 1.55, 1.69]),
    ]:
        i = model.texture(name).id
        count = model.tex_width[i] * model.tex_height[i] * model.tex_nchannel[i]
        pixels = model.tex_data[model.tex_adr[i] : model.tex_adr[i] + count].reshape(
            -1, model.tex_nchannel[i]
        )
        if name == "paver":
            # Reduce the range of light and dark aggregate under the glass.
            pixels[:, :3] = np.clip(
                (pixels[:, :3].astype(float) - [119, 109, 90]) * 0.34 + [149, 151, 148],
                0,
                255,
            )
        else:
            pixels[:, :3] = np.clip(pixels[:, :3] * scale, 0, 255)
    for name, base, grain, fine in [
        ("aluminum", 218, 13, 8),
        ("clay", 223, 4, 19),
        ("polymer", 223, 1, 9),
        ("enamel", 233, 2, 7),
    ]:
        start = model.tex_adr[model.texture(name).id]
        level = rng.normal(base, grain, (256, 1)) + rng.normal(0, fine, (256, 256))
        if name == "clay":
            level += rng.normal(0, 9, (16, 16)).repeat(16, axis=0).repeat(16, axis=1)
        model.tex_data[start : start + 256 * 256 * 3] = np.repeat(
            np.clip(level, 0, 255).astype("uint8"), 3
        )
    botany.materials(model)
    from env.optics import skybox

    skybox(model, SURFACES / "flower_road.jpg")

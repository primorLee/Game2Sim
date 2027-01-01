"""Procedural visual layer only. All task contacts use the original physics geometry."""

import xml.etree.ElementTree as ET
from math import cos, pi, sin
from random import Random

from env.scene import vec


def decorate(root, beds):
    rng = Random(803)
    world = root.find("worldbody")
    assets = root.find("asset")
    ET.SubElement(
        root.find("visual"),
        "headlight",
        ambient=".38 .395 .415",
        diffuse=".30 .315 .34",
        specular=".11 .11 .11",
    )
    ET.SubElement(
        assets,
        "texture",
        type="skybox",
        builtin="gradient",
        rgb1=".42 .69 .85",
        rgb2=".87 .92 .81",
        width="256",
        height="1536",
    )
    for name, dark, light, scale in [
        ("loam", "0.18 .088 .035", ".38 .24 .11", "2 2"),
        ("paver", ".48 .51 .48", ".54 .55 .52", "1 1"),
        ("cedar", ".52 .28 .11", ".77 .51 .28", "1 1"),
    ]:
        ET.SubElement(
            assets,
            "texture",
            name=name,
            type="2d",
            builtin="checker",
            rgb1=dark,
            rgb2=light,
            width="128",
            height="128",
            mark="random",
            markrgb=".24 .21 .12",
            random=".08",
        )
        ET.SubElement(
            assets,
            "material",
            name=name,
            texture=name,
            texrepeat=scale,
            specular=".06",
            shininess=".12",
        )

    def detail(parent, pos, size, color, kind="box", **options):
        style = (
            {"material": color}
            if color in ("cedar", "loam", "paver")
            else {"rgba": color + " 1"}
        )
        return ET.SubElement(
            parent,
            "geom",
            type=kind,
            group="2",
            pos=vec(pos),
            size=vec(size),
            contype="0",
            conaffinity="0",
            mass="0",
            **style,
            **options,
        )

    steel = ".20 .29 .28"
    white = ".86 .89 .84"
    green = ".04 .32 .28"
    gold = ".98 .59 .10"
    rubber = ".055 .075 .077"
    foliage = [
        ".13 .36 .085",
        ".25 .51 .115",
        ".33 .56 .12",
        ".11 .28 .075",
        ".21 .43 .12",
    ]

    def plant(parent, x, y, z, r, count):
        for i in range(count):
            a = 2 * pi * i / count + rng.uniform(-0.3, 0.3)
            l = r * rng.uniform(0.7, 1.12)
            slope = rng.uniform(0.22, 0.66) if i % 2 else rng.uniform(0.72, 1.35)
            # The long axis points outwards, the wide axis stays horizontal.
            axes = vec((cos(a), sin(a), slope, -sin(a), cos(a), 0))
            center = (
                x + 0.46 * l * cos(a),
                y + 0.46 * l * sin(a),
                z + 0.46 * l * slope,
            )
            detail(
                parent,
                center,
                (0.61 * l, 0.245 * l, 0.048 * l),
                rng.choice(foliage),
                "ellipsoid",
                xyaxes=axes,
            )
            if i % 2:
                detail(
                    parent,
                    (*center[:2], center[2] + 0.054 * l),
                    (0.47 * l, 0.013 * l, 0.014 * l),
                    ".45 .62 .17",
                    "ellipsoid",
                    xyaxes=axes,
                )

    def finish(geom, mat):
        geom.set("rgba", "1 1 1 1")
        geom.set("material", mat)

    floor = world.find("geom[@name='floor']")
    floor.set("rgba", ".29 .32 .30 1")
    for i in range(-3, 5):
        for j in range(-5, 6):
            detail(world, (0.48 * i, j * 0.46, -0.003), (0.238, 0.228, 0.004), "paver")
    for x in [-0.18, 0.18]:
        detail(world, (x, 0, 0.008), (0.035, 2.7, 0.008), steel)
        detail(world, (x, 0, 0.017), (0.017, 2.7, 0.002), ".62 .65 .61")
    cart = world.find("body[@name='cart']")
    detail(cart, (0, 0, -0.032), (0.21, 0.237, 0.033), white)
    detail(cart, (0, 0, -0.245), (0.21, 0.235, 0.094), white)
    detail(cart, (0, 0, -0.145), (0.211, 0.238, 0.009), gold)
    for side in (-1, 1):
        for j in (-1, 1):
            detail(
                cart,
                (side * 0.18, j * 0.158, -0.421),
                (0.071, 0.043),
                rubber,
                "cylinder",
                zaxis="1 0 0",
            )
            detail(
                cart,
                (side * 0.225, j * 0.158, -0.421),
                (0.046, 0.008),
                steel,
                "cylinder",
                zaxis="1 0 0",
            )
            detail(
                cart,
                (side * 0.235, j * 0.158, -0.421),
                (0.022, 0.008),
                white,
                "cylinder",
                zaxis="1 0 0",
            )
        for k in range(8):
            detail(
                cart,
                (side * 0.213, -0.13 + k * 0.036, -0.243),
                (0.004, 0.009, 0.045),
                steel,
            )
        detail(cart, (0, side * 0.236, -0.09), (0.15, 0.004, 0.025), rubber)
        detail(cart, (0, side * 0.242, -0.09), (0.098, 0.002, 0.007), ".1 .96 .74")
    for i, (y, dx, price) in enumerate(beds):
        bed = world.find(f"body[@name='bed{i}']")
        finish(bed.find(f"geom[@name='soil{i}']"), "loam")
        for sx in (-1, 1):
            for sy in (-1, 1):
                detail(
                    bed, (sx * 0.126, sy * 0.146, -0.37), (0.015, 0.015, 0.25), steel
                )
            detail(bed, (sx * 0.13, 0, -0.14), (0.016, 0.18, 0.022), steel)
            detail(bed, (sx * 0.148, -0.092, -0.061), (0.006, 0.087, 0.061), "cedar")
            for sy in (-1, 1):
                detail(
                    bed,
                    (sx * 0.155, -0.092 + sy * 0.067, -0.024),
                    (0.004, 0.002),
                    steel,
                    "cylinder",
                    zaxis="1 0 0",
                )
            detail(bed, (0, -0.092 + sx * 0.082, -0.06), (0.146, 0.005, 0.06), "cedar")
            detail(bed, (0, 0.092 + sx * 0.08, 0.049), (0.15, 0.006, 0.004), green)
            detail(bed, (sx * 0.147, 0.092, 0.049), (0.006, 0.082, 0.004), green)
            for k in range(6):
                detail(
                    bed,
                    (sx * 0.151, 0.034 + k * 0.023, 0.01),
                    (0.002, 0.003, 0.031),
                    green,
                )
        detail(bed, (0, 0, -0.104), (0.144, 0.177, 0.012), "cedar")
        for k in range(15):
            detail(bed, (-0.13 + 0.0185 * k, 0.092, 0.001), (0.002, 0.07, 0.001), green)
        for k in range(35):
            px, py = rng.uniform(-0.14, 0.14), rng.uniform(-0.161, -0.023)
            if abs(px) > 0.045:
                detail(
                    bed,
                    (px, py, 0),
                    (0.006, 0.004, 0.003),
                    rng.choice([".42 .26 .12", ".21 .105 .04"]),
                    "ellipsoid",
                )
        for sx in [-1, 1]:
            plant(bed, 0.096 * sx, -0.094, 0, 0.053, 9)
        # A marker is still visible after the crop has been picked.
        detail(bed, (-0.156, -0.09, -0.055), (0.003, 0.037, 0.019), rubber)
        for k in range(int(price)):
            detail(
                bed,
                (-0.16, -0.09 + 0.022 * (k - (price - 1) / 2), -0.055),
                (0.008, 0.001),
                gold,
                "cylinder",
                zaxis="1 0 0",
            )
        fruit = world.find(f"body[@name='crop{i}']")
        fruit.find("geom").set("rgba", "0 0 0 0")
        color = ".94 .115 .042" if price == 2 else "1 .63 .035"
        for k in range(5):
            a = k * 2 * pi / 5
            detail(
                fruit,
                (0.009 * cos(a), 0.009 * sin(a), 0),
                (0.019, 0.019, 0.028),
                color,
                "ellipsoid",
            )
            detail(
                fruit,
                (0.008 * cos(a), 0.008 * sin(a), 0.026),
                (0.003, 0.002, 0.011),
                foliage[0],
                "ellipsoid",
                zaxis=vec((cos(a), sin(a), -0.24)),
            )
        detail(
            fruit,
            (0, 0, 0.030),
            (0.003, 0.006),
            foliage[0],
            "cylinder",
            zaxis=".3 .2 1",
        )

    # Perimeter benches, greenhouse glazing, posts and irrigation outside the aisle.
    for x in [0.88, 1.42]:
        detail(world, (x, 0, 0.46), (0.195, 2.2, 0.027), "cedar")
        for j in range(-8, 9):
            y = j * 0.25
            if x < 1 and j % 5 in (0, 1):
                # Nursery plugs at an earlier growth stage.
                detail(world, (x, y, 0.526), (0.158, 0.119, 0.039), steel)
                for a in (-0.10, 0, 0.10):
                    for b in (-0.056, 0.056):
                        detail(
                            world, (x + a, y + b, 0.566), (0.046, 0.052, 0.002), "loam"
                        )
                        plant(world, x + a, y + b, 0.568, rng.uniform(0.028, 0.046), 5)
            else:
                detail(world, (x, y, 0.56), (0.105, 0.081), ".65 .30 .15", "cylinder")
                detail(world, (x, y, 0.633), (0.113, 0.016), ".78 .41 .23", "cylinder")
                detail(world, (x, y, 0.651), (0.103, 0.005), ".23 .12 .06", "cylinder")
                plant(world, x, y, 0.653, rng.uniform(0.115, 0.176), 11)
                detail(world, (x - 0.18, y, 0.603), (0.006, 0.078), rubber, "cylinder")
                detail(
                    world,
                    (x - 0.135, y, 0.68),
                    (0.006, 0.05),
                    rubber,
                    "cylinder",
                    zaxis="1 0 0",
                )
                detail(world, (x - 0.087, y, 0.676), (0.009, 0.012), green, "cylinder")
            if j % 3 == 0:
                for sx in [-1, 1]:
                    detail(world, (x + sx * 0.155, y, 0.22), (0.017, 0.02, 0.22), steel)
    for x in [0.70, 1.24]:
        detail(world, (x, 0, 0.525), (0.009, 2.18), rubber, "cylinder", zaxis="0 1 0")
    for j in range(-5, 6):
        detail(world, (1.75, j * 0.49, 1.22), (0.022, 0.018, 1.22), white)
        detail(world, (1.782, j * 0.49, 1.22), (0.005, 0.245, 1.22), ".68 .83 .86")
        detail(world, (1.84, j * 0.49, 2.35), (0.022, 0.022, 0.15), steel)
    for z in [0.22, 1.16, 2.28]:
        detail(world, (1.72, 0, z), (0.025, 2.52, 0.024), white)
    for j in (-1, 1):
        for k in range(-3, 5):
            detail(world, (k * 0.5, 2.22 * j, 1.25), (0.015, 0.018, 1.25), white)
            detail(world, (k * 0.5, 2.25 * j, 1.25), (0.25, 0.008, 1.25), ".63 .78 .77")
        for z in [0.3, 1.18, 2.31]:
            detail(world, (0.25, 2.2 * j, z), (1.8, 0.025, 0.023), steel)


def materials(model):
    """Generate tiled soil, brushed timber and concrete albedos."""
    import numpy as np

    rng = np.random.default_rng(42)
    v, u = np.mgrid[:128, :128] * (2 * np.pi / 128)
    grain = np.sin(13 * v + 1.5 * np.cos(u) + 0.75 * np.sin(3 * u + v))
    for name, rgb, noise in [
        ("loam", [83, 52, 30], 0.24),
        ("cedar", [174, 118, 68], 0.045),
        ("paver", [153, 161, 155], 0.035),
    ]:
        g = rng.normal(1, noise, u.shape)
        if name == "cedar":
            g += (
                grain * 0.075
                + 0.055 * np.sin(39 * v + grain)
                + 0.025 * np.cos(7 * u + v)
            )
        if name == "loam":
            g += 0.12 * np.roll(g, 1, axis=1) - 0.12 * np.roll(g, 1, axis=0)
        a = model.tex_adr[model.texture(name).id]
        model.tex_data[a : a + 128 * 128 * 3] = (
            np.clip(g[:, :, None] * rgb, 0, 255).astype("uint8").ravel()
        )

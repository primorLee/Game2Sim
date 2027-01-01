"""Open-sided greenhouse set. All dimensions here are visual only."""

import xml.etree.ElementTree as ET
from math import hypot

from env.scene import vec


def decorate(world, assets, detail):
    ET.SubElement(
        assets,
        "material",
        name="glazing",
        rgba=".72 .91 .96 .21",
        specular=".65",
        shininess=".6",
        emission=".35",
    )

    def surface(pos, size, material, kind="box", **options):
        geom = detail(world, pos, size, "1 1 1", kind, **options)
        geom.attrib.pop("rgba", None)
        geom.set("material", material)
        return geom

    # Concrete slabs and a linear drain along the open edge of the aisle.
    world.find("geom[@name='floor']").set("rgba", "0 0 0 0")
    detail(world, (0.07, 0, -0.01), (1.75, 2.55, 0.009), ".22 .235 .215")
    for i in range(-3, 4):
        for j in range(-5, 5):
            detail(
                world,
                (0.07 + 0.5 * i, 0.51 * (j + 0.5), -0.003),
                (0.248, 0.253, 0.004),
                "paver",
            )
    dark = ".135 .175 .16"
    detail(world, (-0.68, 0, 0.002), (0.059, 2.51, 0.001), dark)
    for x in (-0.735, -0.625):
        detail(world, (x, 0, 0.004), (0.005, 2.51, 0.002), "aluminum")
    for i in range(-40, 41):
        detail(world, (-0.68, i * 0.062, 0.004), (0.051, 0.017, 0.0015), ".42 .47 .44")

    # The long wall and end walls share a galvanized section with recessed
    # seals. Local u follows the wall, v points in towards the nursery.
    def wall(side):
        span = 1.75 if side else 2.55
        bays = 6 if side else 8

        def point(u, v, z):
            return (0.07 + u, side * (2.55 - v), z) if side else (1.82 - v, u, z)

        def section(u, v, z, w, d, h, mat):
            size = (w, d, h) if side else (d, w, h)
            surface(point(u, v, z), size, mat)

        section(0, 0, 0.094, span, 0.058, 0.094, "paver")
        section(0, -0.02, 1.31, span, 0.003, 1.12, "glazing")
        for z in (0.205, 1.18, 2.42):
            section(0, 0.003, z, span, 0.031, 0.021, "aluminum")
            detail(
                world,
                point(0, 0.006, z - 0.023),
                (span, 0.021, 0.004) if side else (0.021, span, 0.004),
                dark,
            )
        for i in range(bays + 1):
            u = span * (2 * i / bays - 1)
            width = 0.024 if i % 2 == 0 else 0.013
            section(u, 0.012, 1.31, width, 0.03, 1.12, "aluminum")
            section(u, 0.044, 1.31, width * 0.46, 0.003, 1.12, "aluminum")
            if i % 2 == 0:
                section(u, 0.022, 0.224, 0.046, 0.035, 0.048, "aluminum")
                detail(
                    world,
                    point(u, 0.06, 0.24),
                    (0.009, 0.006),
                    dark,
                    "cylinder",
                    zaxis=vec((0, -side, 0) if side else (-1, 0, 0)),
                )
        for sign in (-1, 1):
            run = sign * 4 * span / bays
            axis = (run, 0, 2.18) if side else (0, run, 2.18)
            detail(
                world,
                point(sign * span - run / 2, 0.062, 1.32),
                (0.009, hypot(run, 2.18) / 2),
                "aluminum",
                "cylinder",
                zaxis=vec(axis),
            )

    for side in (0, 1, -1):
        wall(side)
    # The near roof half is open for the elevated tracking view.
    for i in range(-2, 3):
        detail(
            world,
            (0.945, 1.275 * i, 2.72),
            (hypot(0.875, 0.30), 0.018, 0.027),
            "aluminum",
            xyaxes="1 0 -.342857 0 1 0",
        )
    detail(world, (0.07, 0, 3.02), (0.04, 2.57, 0.042), "aluminum")

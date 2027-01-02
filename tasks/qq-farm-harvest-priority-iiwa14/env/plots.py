"""Numbered crop markers, five yield lamps and the nursery boundary."""

import xml.etree.ElementTree as ET
from math import cos, pi, sin
from pathlib import Path

from env.compliance import bend
from env.scene import vec


def install(world, assets, detail):
    # The labels are behind the collection boxes, outside the gripper corridor.
    for i in range(5):
        bed = world.find(f"body[@name='bed{i}']")
        mat = f"plot{i}"
        file = Path(__file__).resolve().parents[1] / "surfaces" / (mat + ".png")
        ET.SubElement(assets, "texture", name=mat, type="cube", file=file.as_posix())
        ET.SubElement(
            assets, "material", name=mat, texture=mat, specular=".04", emission=".15"
        )
        y = 0.078
        detail(bed, (0.165, y, 0.074), (0.009, 0.013, 0.167), "cedar")
        detail(bed, (0.167, y, 0.178), (0.011, 0.080, 0.055), ".28 .139 .052")
        detail(bed, (0.155, y, 0.178), (0.003, 0.077, 0.052), ".97 .717 .353")
        detail(bed, (0.151, y, 0.177), (0.003, 0.074, 0.049), ".052 .165 .127")
        # Local plate axes point down the aisle and up.
        face = detail(
            bed,
            (0.147, y, 0.190),
            (0.071, 0.032, 0.001),
            "1 1 1",
            xyaxes="0 -1 0 0 0 1",
        )
        face.set("material", mat)
        for j in range(5):
            yy = y + 0.025 * (2 - j)
            detail(
                bed,
                (0.145, yy, 0.144),
                (0.003, 0.009, 0.006),
                ".99 .77 .18",
                name=f"yield{i}_{j}",
            )
        for b in (-1, 1):
            detail(
                bed, (0.144, y + b * 0.067, 0.143), (0.0035,), ".64 .62 .53", "sphere"
            )
    # Whitewashed rail fence separates the seedling bench from the mature pots.
    for h in (0.625, 0.717):
        detail(world, (1.147, 0, h), (0.013, 1.74, 0.012), ".84 .805 .641")
    for n in range(-17, 18):
        y = n * 0.097
        height = 0.762 + 0.012 * cos(n)
        detail(
            world,
            (1.127, y, 0.5 * height + 0.235),
            (0.012, 0.032, 0.5 * height - 0.235),
            ".93 .895 .76",
        )
        detail(
            world,
            (1.127, y, height),
            (0.012, 0.0225, 0.0225),
            ".93 .895 .76",
            euler=".7854 0 0",
        )
    for j in range(-4, 5):
        y = j * 0.33
        flower = bend(
            world, f"sunflower{j}", (1.189, y, 0.49), (0, 1, 0), 0.075, 0.9, 0.02
        )
        h = 0.996 + 0.063 * cos(j * 3.1)
        detail(
            flower,
            (1.189, y, 0.5 * h + 0.245),
            (0.005, 0.5 * h - 0.245),
            ".19 .43 .12",
            "cylinder",
        )
        for k in range(12):
            a = k * pi / 6
            detail(
                flower,
                (1.176, y + 0.038 * cos(a), h + 0.038 * sin(a)),
                (0.007, 0.014, 0.035),
                ".98 .68 .095" if k % 2 else ".97 .50 .04",
                "ellipsoid",
                zaxis=vec((-0.28, cos(a), sin(a))),
            )
        detail(
            flower, (1.164, y, h), (0.016, 0.034, 0.034), ".37 .175 .055", "ellipsoid"
        )


def indicate(model, units, picked, stored):
    """The crop still on its plant is amber. Keep lost units dark red."""
    for i, amount in enumerate(units):
        color = (
            (0.35, 0.94, 0.46)
            if i in stored
            else ((0.51, 0.82, 1) if i in picked else (0.99, 0.77, 0.18))
        )
        for j in range(5):
            model.geom(f"yield{i}_{j}").rgba[:3] = (
                color if j < amount else (0.69, 0.085, 0.035)
            )

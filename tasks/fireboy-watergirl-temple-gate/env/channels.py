"""Recessed basins behind flush grating. Lava crust, pebbles and menisci are visual detail."""

from math import pi

import numpy as np

from env.metalwork import BASALT, BRASS, CAST, IRON, OIL, PATINA, SLAG, STEEL, Parts
from env.paint import paint
from env.shapes import Skin, block, cylinder, ellipsoid, moved, prism
from env.stuff import real

RIVER = real("dry_river_pebbles", "565744", rough=0.37, coat=0.43, wide=1.13)
FERRIC = real("rock_boulder_cracked", "934421", rough=0.61, wide=0.84)
CRUST = [
    real("dark_rock", c, rough=0.62, bump=0.87, wide=0.49)
    for c in ("2d2724", "564032", "423630")
]
CLINKER = [
    paint(c, glow=t, rough=0.68)
    for c, t in (("ff8231", 4.8), ("df4617", 2.5), ("f66012", 3.8))
]
WATER = paint("72b6bd", rough=0.147, clear=0.775, ior=1.333)
SLUDGE = real(
    "wet_mossy_concrete_wall", "68612a", rough=0.21, coat=0.83, bump=0.17, wide=0.83
)
BUBBLE = paint("817528", rough=0.18, coat=0.85)
PIT = real("mossy_rock", "464737", rough=0.40, coat=0.32, wide=0.92)


def surface(w, d, z, ripple):
    """Closed mesh, carrying the geometric normals of the disturbed fluid surface."""
    nx, ny = max(16, int(w / 0.019)), max(16, int(d / 0.019))
    y, x = np.mgrid[-d / 2 : d / 2 : ny * 1j, -w / 2 : w / 2 : nx * 1j]
    levels = z + ripple * (
        0.53 * np.sin(18 * x + 41 * y)
        + 0.38 * np.sin(37 * x - 26 * y)
        + 0.42 * np.cos(23 * x + 8 * y)
        + 0.23 * np.sin(70 * np.hypot(x - 0.28, y - 0.11))
    )
    gy, gx = np.gradient(levels, y[1, 0] - y[0, 0], x[0, 1] - x[0, 0])
    normals = np.stack((-gx, -gy, np.ones_like(x)), -1).reshape(-1, 3)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    verts = np.stack((x, y, levels), -1).reshape(-1, 3)
    uv = np.stack((x, y), -1).reshape(-1, 2)
    faces = []
    for i in range(ny - 1):
        for j in range(nx - 1):
            k = i * nx + j
            faces.extend(((k, k + 1, k + nx), (k + 1, k + nx + 1, k + nx)))
    edges = [
        *range(nx),
        *range(2 * nx - 1, nx * ny, nx),
        *range(ny * nx - 2, (ny - 1) * nx - 1, -1),
        *range((ny - 2) * nx, 0, -nx),
    ]
    bottom = verts[edges].copy()
    bottom[:, 2] = z - 0.135
    end = len(verts)
    for i, a in enumerate(edges):
        j = (i + 1) % len(edges)
        faces.extend(
            (
                (a, end + i, end + j),
                (a, end + j, edges[j]),
                (end + len(edges), end + j, end + i),
            )
        )
    bottom = np.vstack([bottom, [0, 0, z - 0.135]])
    return Skin(
        np.vstack([verts, bottom]),
        faces,
        np.vstack([uv, bottom[:, :2]]),
        np.vstack([normals, np.tile([0, 0, -1], (len(bottom), 1))]),
    )


def magma(p, w, d, rng):
    """Irregular plates over an incandescent seam, with cooler edges and a lower bed."""
    p.box(FERRIC, (0, 0, -0.196), (w / 2, d / 2, 0.031))
    xy = (rng.random((round(w * d * 49), 2)) - 0.5) * (w, d)
    for i, site in enumerate(xy):
        # Clip the liner rectangle by successive bisectors, nearest first.
        outline = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        delta = xy - site
        radii = (delta**2).sum(axis=1)
        for j in np.argsort(radii)[1:]:
            if radii[j] > 4 * max(
                (x - site[0]) ** 2 + (y - site[1]) ** 2 for x, y in outline
            ):
                break
            dx, dy = delta[j]
            off = dx * site[0] + dy * site[1] + radii[j] / 2
            clipped = []
            for a, b in zip(outline, outline[1:] + outline[:1]):
                u, v = a[0] * dx + a[1] * dy - off, b[0] * dx + b[1] * dy - off
                if u <= 0:
                    clipped.append(a)
                if (u <= 0) != (v <= 0):
                    t = u / (u - v)
                    clipped.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            outline = clipped
        ring = np.asarray(outline)
        centre = ring.mean(axis=0)
        p.add(CLINKER[i % 3], prism(ring, -0.166, rng.uniform(-0.152, -0.140)))
        plate = centre + (ring - centre) * rng.uniform(0.86, 0.98)
        vertices, faces = prism(plate, -0.149, rng.uniform(-0.127, -0.083))
        vertices[len(plate) : 2 * len(plate), 2] += rng.uniform(
            -0.009, 0.009, len(plate)
        )
        vertices[-1, 2] += 0.014
        p.add(CRUST[i % 3], (vertices, faces))
    for _ in range(100):
        x, y = (rng.random(2) - 0.5) * (w - 0.075, d - 0.075)
        p.add(SLAG, ellipsoid((0.033, 0.022, 0.022), (x, y, -0.115), 5, 7))


def drainage(p, w, d, rng):
    p.box(RIVER, (0, 0, -0.218), (w / 2, d / 2, 0.015))
    stones = [
        real("mossy_rock", c, rough=0.34, wide=0.56, coat=0.4)
        for c in ("576251", "736d5d", "343e42", "857b62")
    ]
    for j in range(240):
        x, y = (rng.random(2) - 0.5) * (w - 0.14, d - 0.15)
        r = rng.uniform(0.02, 0.070)
        stone = ellipsoid((r, r * 0.65, r * 0.62), rings=5, sides=10)
        p.add(
            stones[j % 4], moved(stone, (x, y, -0.196 + r * 0.42), rng.uniform(-pi, pi))
        )
    p.add(WATER, surface(w, d, -0.077, 0.0043))


def sump(p, w, d, rng):
    p.add(SLUDGE, surface(w, d, -0.091, 0.0023))
    for i in range(54):
        x, y = (rng.random(2) - 0.5) * (w - 0.12, d - 0.12)
        radius = rng.uniform(0.006, 0.031)
        p.add(BUBBLE, ellipsoid((radius, radius, radius * 0.53), (x, y, -0.092), 7, 13))
        if i % 6 == 0:
            p.rim(OIL, (x, y, -0.09), radius + 0.014, 0.0025, 18)


def channel(name, rect):
    a, b, c, e = rect
    w, d = b - a, e - c
    p = Parts()
    rng = np.random.default_rng(735)
    p.box(PIT, (0, 0, -0.397), (w / 2, d / 2, 0.028))
    for s in (-1, 1):
        p.box(BASALT, (s * (w / 2 - 0.036), 0, -0.17), (0.036, d / 2, 0.167), 0.007)
        p.box(BASALT, (0, s * (d / 2 - 0.036), -0.17), (w / 2, 0.036, 0.167), 0.007)
        p.box(IRON, (s * (w / 2 - 0.025), 0, -0.022), (0.027, d / 2, 0.024), 0.005)
        p.box(CAST, (0, s * (d / 2 - 0.040), -0.035), (w / 2, 0.04, 0.036))
        for y in np.arange(-d / 2 + 0.08, d / 2, 0.23):
            p.bolt(STEEL, (s * (w / 2 - 0.024), y, 0.003), (0, 0, 1), 0.009)
        # A segmented, flamed stone curb flush with the grates.
        count = round(d / 0.37)
        for j in range(count):
            y = (j + 0.5) * d / count - d / 2
            p.box(
                BASALT,
                (s * (w / 2 + 0.057), y, -0.052),
                (0.054, d / (2 * count) - 0.004, 0.055),
                0.006,
            )
            if name == "goo_pool":
                for off in (-0.068, 0.062):
                    p.add(
                        BRASS,
                        moved(
                            block((0.047, 0.018, 0.001)),
                            (s * (w / 2 + 0.056), y + off, 0.0042),
                            0.68 * s,
                        ),
                    )
    {"lava_pool": magma, "water_pool": drainage, "goo_pool": sump}[name](
        p, w - 0.13, d - 0.13, rng
    )
    for y in np.linspace(-d / 2 + 0.116, d / 2 - 0.116, round(d / 0.15)):
        p.box(IRON, (0, y, -0.018), (w / 2 - 0.049, 0.009, 0.017), 0.002)
    for x in np.linspace(-w / 2 + 0.131, w / 2 - 0.131, round(w / 0.21)):
        p.box(CAST, (x, 0, -0.038), (0.011, d / 2 - 0.058, 0.011))
    for y in np.linspace(-d / 2 + 0.19, d / 2 - 0.19, 4):
        for s in (-1, 1):
            p.add(
                PATINA,
                moved(
                    cylinder(0.036, 0.072), (s * (w / 2 - 0.033), y, -0.11), lean=pi / 2
                ),
            )
    return p.done()

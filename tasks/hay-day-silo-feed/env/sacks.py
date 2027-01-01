"""Sewn grain samples. A ruled 3D cloth surface around each rigid grasp proxy."""

from functools import lru_cache
from pathlib import Path
from xml.etree.ElementTree import SubElement as add

import numpy as np

# Horizontal and depth radii measured from the centre of the 44 mm grip.
# The bottom is tucked under, the shoulders flatten into a folded double hem.
PROFILE = np.array(
    [
        [-30, 14.5, 14.5],
        [-29.6, 18.1, 17.7],
        [-28.1, 20.0, 19.4],
        [-25, 20.9, 20.6],
        [-21, 21.6, 21.1],
        [-16, 22.0, 21.7],
        [-8, 22.1, 22.2],
        [0, 22.0, 22.3],
        [7, 22.0, 21.9],
        [12, 21.8, 20.8],
        [16, 21.2, 18.7],
        [19, 20.4, 15.7],
        [21, 19.8, 12.6],
        [23, 19.5, 8.2],
        [24.7, 19.8, 3.6],
        [25.4, 20.3, 1.7],
        [25.85, 20.8, 1.25],
        [26.3, 21.35, 1.65],
        [27.3, 21.6, 1.85],
        [28.6, 21.7, 1.64],
        [29.5, 21.6, 1.6],
        [30, 21.25, 0.93],
        [30.1, 20.9, 0.38],
    ]
)


def crest(x, phase):
    return (
        0.59 * np.sin(phase + x * 0.31)
        + 0.32 * np.sin(x * 0.59 - phase)
        + 0.0017 * x * x
    )


def seam(x, phase):
    return 1.15 * np.sin(x * 0.18 + phase) + 0.43 * np.cos(0.4 * x - phase)


def surface(slot):
    """Sample a continuous perimeter, duplicating the back seam for UVs."""
    phase = slot * 1.87 + 0.31
    zs = np.unique(np.round(np.r_[PROFILE[:, 0], np.arange(-29, 26, 1.2)], 3))
    u, t = np.meshgrid(np.linspace(0, 1, 81), zs)
    a = 2 * np.pi * u - np.pi
    ca, sa = np.cos(a), np.sin(a)
    # Rounded superellipse with broad flats where the fingers land.
    power = 3.25 + 1.6 * np.exp(-(((t - 1) / 13) ** 2))
    scale = (abs(ca) ** power + abs(sa) ** power) ** (-1 / power)
    xdir, ydir = ca * scale, sa * scale
    # Reparameterize the narrow hem so it carries an even row of stitches.
    pinch = np.clip((t - 16) / 10, 0, 1)
    xdir = xdir * (1 - pinch) + pinch * ca
    crease = np.exp(-(((t - 18) / 6) ** 2))
    foot = np.exp(-(((t + 23) / 5) ** 2))
    ripple = np.sin(11 * a + 0.17 * t + phase) + 0.49 * np.sin(
        19 * a - 0.22 * t + phase * 2
    )
    folds = crease * (0.73 * ripple + 0.41 * np.cos(7 * a - 0.16 * t))
    folds += foot * (0.64 * ripple - 0.54 * np.sin(0.96 * t + 4 * a))
    folds += 0.28 * np.sin(6 * a + phase + 0.13 * t) + 0.13 * np.sin(
        13 * a + phase + 0.32 * t
    )
    folds *= np.clip((28 - t) / 6, 0, 1) * np.clip((t + 30) / 3, 0, 1)
    radius = np.interp(t, PROFILE[:, 0], PROFILE[:, 1])
    depth = np.interp(t, PROFILE[:, 0], PROFILE[:, 2])
    # Side gussets and diagonal darts. The gripping zone remains flat.
    dart = np.exp(-(((abs(xdir) - 0.82) / 0.15) ** 2))
    corner = (np.cos(0.81 * t + 8 * abs(xdir) + phase) - 0.5) * dart
    center = np.exp(-((t / 14) ** 4)) * np.clip(1 - (abs(ydir) / 0.74) ** 4, 0, 1)
    x = xdir * (radius + folds * (1 - center))
    y = ydir * (depth + folds + corner * (0.68 + 0.44 * foot)) + pinch * seam(x, phase)
    y += 0.44 * np.sin(a * 3 + phase) * np.sin(t * 0.10) * np.clip((26 - t) / 12, 0, 1)
    z = (
        t
        + pinch * crest(x, phase)
        + np.clip((t + 30) / 5, 0, 1)
        * (1 - pinch)
        * (0.42 * np.sin(3 * a + phase) + 0.17 * ripple)
    )
    vertices = np.stack([x, y, z], axis=-1).reshape(-1, 3)
    uv = np.stack([u, (30.1 - t) / 60.1], axis=-1).reshape(-1, 2)
    cols = u.shape[1]
    lo = np.arange(len(vertices)).reshape(u.shape)[:-1, :-1].ravel()
    hi = lo + cols
    strips = [np.column_stack([lo, lo + 1, hi]), np.column_stack([hi, lo + 1, hi + 1])]
    # Flat cap fans. Keep the sewing face separate from the printing.
    faces = np.vstack(strips)
    for top in (False, True):
        ring = np.arange(cols - 1) + (u.size - cols if top else 0)
        if not top:
            ring = ring[::-1]
        center_v = vertices[ring].mean(axis=0)
        faces = np.vstack(
            [
                faces,
                np.column_stack(
                    [ring, np.roll(ring, -1), np.full_like(ring, len(vertices))]
                ),
            ]
        )
        vertices = np.vstack([vertices, center_v])
        uv = np.vstack([uv, [0.5, 0 if top else 1]])
    return vertices / 1000, uv, faces


@lru_cache(maxsize=5)
def mesh_data(slot):
    xyz, uv, faces = surface(slot)
    return {
        "vertex": " ".join(f"{v:.8f}" for v in xyz.ravel()),
        "texcoord": " ".join(f"{v:.6f}" for v in uv.ravel()),
        "face": " ".join(map(str, faces.ravel())),
    }


def materials(asset):
    for crop in ("wheat", "corn"):
        path = Path(__file__).resolve().parents[1] / "surfaces" / (crop + ".png")
        add(asset, "texture", name=crop, type="2d", file=path.as_posix())
        add(
            asset, "material", name=crop, texture=crop, specular=".028", shininess=".15"
        )


def packet(asset, body, slot, crop):
    name = f"cloth{slot}"
    add(asset, "mesh", name=name, smoothnormal="true", **mesh_data(slot))
    flags = {"group": "2", "contype": "0", "conaffinity": "0", "mass": "0"}
    add(
        body,
        "geom",
        name=name,
        type="mesh",
        mesh=name,
        material="wheat" if crop == "W" else "corn",
        **flags,
    )
    # Cross-stitches travel over the actual folded rim, front to back.
    phase = slot * 1.87 + 0.31
    for x in np.linspace(-18.6, 18.6, 12):
        y = seam(x, phase)
        z = crest(x, phase)
        endpoints = (
            np.array([x - 0.42, y - 1.48, 29.8 + z, x + 0.42, y + 1.48, 29.8 + z])
            / 1000
        )
        add(
            body,
            "geom",
            type="capsule",
            size=".00038",
            fromto=" ".join(map(str, endpoints)),
            rgba=".97 .86 .63 1",
            **flags,
        )

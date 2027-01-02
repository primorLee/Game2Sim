"""A sealed steel grain tin with crimped edges and a fluted twist lid."""

from functools import lru_cache
from pathlib import Path
from xml.etree.ElementTree import SubElement as add

import numpy as np


def surface():
    # Cross sections in mm. The widest walls match the flat contact faces.
    profile = np.array(
        [
            (-30, 20.7),
            (-29.8, 21.6),
            (-29.3, 22),
            (-28.1, 22),
            (-27.6, 21.4),
            (-26.1, 21.4),
            (-25.7, 22),
            (-24.9, 22),
            (-24.4, 21.5),
            (-21.8, 21.5),
            (-21.4, 22),
            (-18, 22),
            (0, 22),
            (17.4, 22),
            (18, 21.5),
            (20.1, 21.5),
            (20.6, 22),
            (21.4, 22),
            (21.9, 21.4),
            (22.9, 21.4),
            (23.2, 22),
            (24.6, 22),
            (25, 21.6),
            (25.2, 20.9),
            (25.2, 20),
            (24.5, 19.4),
            (24.5, 18.4),
        ]
    )
    u, z = np.meshgrid(np.linspace(0, 1, 97), profile[:, 0])
    a = 2 * np.pi * u - np.pi
    c, s = np.cos(a), np.sin(a)
    r = profile[:, 1:2] / (abs(c) ** 10 + abs(s) ** 10) ** 0.1
    vertices = np.stack([r * c, r * s, z], axis=-1).reshape(-1, 3)
    uv = np.stack([u, np.clip((25.2 - z) / 55.2, 0, 1)], axis=-1).reshape(-1, 2)
    cols = u.shape[1]
    lo = np.arange(u.size).reshape(u.shape)[:-1, :-1].ravel()
    hi = lo + cols
    faces = np.vstack(
        [np.column_stack([lo, lo + 1, hi]), np.column_stack([hi, lo + 1, hi + 1])]
    )
    for top in (False, True):
        ring = np.arange(cols - 1) + (u.size - cols if top else 0)
        if not top:
            ring = ring[::-1]
        faces = np.vstack(
            [
                faces,
                np.column_stack(
                    [ring, np.roll(ring, -1), np.full_like(ring, len(vertices))]
                ),
            ]
        )
        vertices = np.vstack([vertices, vertices[ring].mean(axis=0)])
        uv = np.vstack([uv, [0.5, 0 if top else 1]])
    return vertices / 1000, uv, faces


@lru_cache(maxsize=1)
def mesh_data():
    xyz, uv, faces = surface()
    return {
        "vertex": " ".join(f"{v:.8f}" for v in xyz.ravel()),
        "texcoord": " ".join(f"{v:.6f}" for v in uv.ravel()),
        "face": " ".join(map(str, faces.ravel())),
    }


def materials(asset):
    add(asset, "mesh", name="tin_shell", smoothnormal="true", **mesh_data())
    for name, rgba in [
        ("steel_lid", ".69 .69 .63 1"),
        ("tin_edge", ".41 .39 .33 1"),
        ("wheat_seal", ".64 .16 .065 1"),
        ("corn_seal", ".04 .31 .20 1"),
    ]:
        add(asset, "material", name=name, rgba=rgba, specular=".65", shininess=".48")
    for crop in ("wheat", "corn"):
        path = Path(__file__).resolve().parents[1] / "surfaces" / (crop + ".png")
        add(asset, "texture", name=crop, type="2d", file=path.as_posix())
        add(asset, "material", name=crop, texture=crop, specular=".22", shininess=".42")


def packet(body, slot, crop):
    name = "wheat" if crop == "W" else "corn"
    flags = {"group": "2", "contype": "0", "conaffinity": "0", "mass": "0"}
    add(
        body,
        "geom",
        name=f"tin{slot}",
        type="mesh",
        mesh="tin_shell",
        material=name,
        **flags,
    )
    for radius, height, depth, material in [
        (17.7, 25, 1, "tin_edge"),
        (16.8, 27.4, 1.9, "steel_lid"),
        (15.9, 29.3, 0.24, name + "_seal"),
        (14.3, 29.5, 0.25, "steel_lid"),
        (13.7, 29.7, 0.3, name + "_seal"),
    ]:
        add(
            body,
            "geom",
            type="cylinder",
            pos=f"0 0 {height * 0.001}",
            size=f"{radius * 0.001} {depth * 0.001}",
            material=material,
            **flags,
        )
    for a in np.arange(36) * np.pi / 18 + slot * 0.19:
        add(
            body,
            "geom",
            type="cylinder",
            pos=f"{0.0168 * np.cos(a)} {0.0168 * np.sin(a)} .0275",
            size=".00042 .00147",
            material="tin_edge",
            **flags,
        )

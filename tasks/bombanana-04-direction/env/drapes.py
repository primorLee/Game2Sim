"""Pleated curtains, suspended at the rod and bent by gravity and contact.

Seven short cloth bands form a passive joint chain. Each band uses a closed
two-sided strip for both collision and rendering. The folds are shallow so
the convex hull within a band does not bridge a deep pleat.
"""

from functools import lru_cache

import numpy as np

_BANDS = 7
_TOP = 1.05655
_LENGTH = 0.798
_PITCH = _LENGTH / _BANDS


def _values(x):
    return " ".join(f"{k:.7g}" for k in np.asarray(x).ravel())


def _width(t):
    # The gathering tape is sewn across the third band from the hem.
    return 0.274 - 0.151 * np.exp(-(((t - 0.30) / 0.19) ** 2)) - 0.04 * t


def _band(index):
    rows, cols = 7, 65
    v, u = np.mgrid[0 : 1 : complex(0, rows), -0.5 : 0.5 : complex(0, cols)]
    t = 1.0 - (index + 1 - v) / _BANDS
    gather = np.exp(-(((t - 0.30) / 0.19) ** 2))
    angle = (4.5 * (u + 0.5) + 0.06 * np.sin(7 * t + 3 * u) + 0.047 * np.cos(12 * u - 3 * t)) * 2 * np.pi
    # The narrow seam allowance prevents light from leaking at bent joints.
    z = _PITCH * (v - 1) + 0.0007 * (v - 0.5)
    z += 0.004 * np.sin(9.9 * u + 1.31) * (1 - t) ** 12
    x = _width(t) * u + 0.010 * np.sin(t * 2 * np.pi)
    y = (0.0039 * np.sin(angle) + 0.0007 * np.sin(angle * 1.78)) * (1 - 0.40 * gather)
    surface = np.stack((x, y, z), axis=-1)
    normal = np.cross(np.gradient(surface, axis=1), np.gradient(surface, axis=0))
    normal /= np.linalg.norm(normal, axis=-1)[..., None]
    vertices = np.concatenate([surface - [0, 0.0009, 0], surface + [0, 0.0009, 0]], axis=0)
    normals = np.concatenate((normal, -normal), axis=0)
    uv = np.tile(np.stack([u + 0.5, t], axis=-1), (2, 1, 1))
    n = rows * cols
    f = []
    for j in range(rows - 1):
        for i in range(cols - 1):
            a = j * cols + i
            b = a + 1
            c = b + cols
            d = a + cols
            f.extend((a, b, c, c, d, a, n + c, n + b, n + a, n + a, n + d, n + c))
    outline = (
        list(range(cols))
        + [i * cols + cols - 1 for i in range(1, rows)]
        + list(range(n - 2, n - cols - 1, -1))
        + [i * cols for i in range(rows - 2, 0, -1)]
    )
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        f.extend([b, a, a + n, a + n, b + n, b])
    faces = " ".join(map(str, f))
    return (
        f'<mesh name="gathered_{index}" inertia="shell" vertex="{_values(vertices)}" '
        f'normal="{_values(normals)}" texcoord="{_values(uv)}" face="{faces}"/>'
    )


@lru_cache(maxsize=1)
def panel_asset():
    return "".join(_band(i) for i in range(_BANDS))


def panel(xyz, spin, index):
    """One passive, rod-hung panel. The world body anchors only the top hinge."""
    output = []
    for i in range(_BANDS):
        key = f"curtain_{index}_{i}"
        pos = (0, 0, -_PITCH) if i else (xyz[0], xyz[1], xyz[2] + _TOP)
        orientation = "" if i else f' quat="{spin}"'
        # A 0.52 kg/m² folded fabric, with the strip's mass centered on
        # the hanging plane. This keeps the unloaded curtain in equilibrium.
        t = 1 - (i + 0.5) / _BANDS
        width = float(_width(t))
        mass = _PITCH * width * 0.52
        xx = mass * (_PITCH**2 + 0.008**2) / 12
        zz = mass * (width**2 + 0.008**2) / 12
        com = (0.010 * np.sin(t * 2 * np.pi), 0, -0.5 * _PITCH)
        output.extend(
            [
                f'<body name="{key}" pos="{_values(pos)}"{orientation}>',
                f'<joint name="{key}_bend" axis="1 0 0" type="hinge" '
                f'range="-.57 .57" damping=".014" stiffness=".155" armature=".000025"/>',
                f'<inertial mass="{mass:.8f}" pos="{_values(com)}" diaginertia="{_values((xx, mass * (_PITCH**2 + width**2) / 12, zz))}"/>',
                f'<geom type="mesh" mesh="gathered_{i}" name="{key}_cloth" material="van_blind" '
                'group="2" contype="1" conaffinity="1" friction=".66 .002 .0003" solref=".012 1"/>',
            ]
        )
    output.append("</body>" * _BANDS)
    return "".join(output)

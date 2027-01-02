"""A sewn, gathered window shade. Static dressing outside the working volume."""

from functools import lru_cache

import numpy as np


@lru_cache(maxsize=1)
def panel_asset():
    # Front and back are contiguous sheets with an undulating lower hem.
    rows, cols = 32, 65
    t, u = np.mgrid[0 : 1 : complex(0, rows), -0.5 : 0.5 : complex(0, cols)]
    gather = np.exp(-(((t - 0.30) / 0.17) ** 2))
    width = 0.274 - 0.174 * gather - 0.04 * t
    angle = (
        (4.5 * (u + 0.5) + 0.06 * np.sin(7 * t + 3 * u) + 0.047 * np.cos(12 * u - 3 * t))
        * 2
        * np.pi
    )
    z = 0.264 + 0.798 * t + 0.013 * np.sin(9.9 * u + 1.31) * (1 - t) ** 9 + 0.0025 * np.cos(angle)
    x = width * u + 0.012 * np.sin(t * 2 * np.pi) + 0.002 * np.sin(angle * 0.47)
    y = (0.021 * np.sin(angle) + 0.006 * np.sin(angle * 1.78)) * (
        1 - 0.50 * gather
    ) - 0.014 * np.sin(t * np.pi)
    surface = np.stack((x, y, z), axis=-1)
    du = np.gradient(surface, axis=1)
    dv = np.gradient(surface, axis=0)
    normal = np.cross(du, dv)
    normal /= np.linalg.norm(normal, axis=-1)[..., None]
    vertices = np.concatenate([surface, surface + [0, 0.0021, 0]], axis=0)
    normals = np.concatenate([normal, -normal], axis=0)
    uv = np.stack([u + 0.5, t], axis=-1)
    uv = np.concatenate((uv, uv), axis=0)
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

    def values(x):
        return " ".join(f"{k:.6f}" for k in x.ravel())

    faces = " ".join(map(str, f))
    return f'<mesh name="gathered" inertia="shell" vertex="{values(vertices)}" normal="{values(normals)}" texcoord="{values(uv)}" face="{faces}"/>'

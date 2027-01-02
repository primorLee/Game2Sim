"""A continuous skin for each cut, driven only by its measured flex positions."""

import numpy as np

from .cuts import PROFILES, RADIUS, SIGNS, SIZES, form
from .envelope import rounded
from .pipeline.mesh import grid, unit

TILE = 176
BORDER = 3
DENSITY = 26


def weights(xyz, half):
    return 0.125 * np.prod(1 + (xyz[:, None, :] / half) * SIGNS[None], axis=-1)


def field(name, u, v):
    """Cube patches on a round, asymmetric loin. Both texture and mesh use these coordinates."""
    kind = name[0]
    seed = (int(name[-1]) + (0 if kind == "B" else 3)) * 2.194
    result = []
    for axis in range(3):
        for side in (-1, 1):
            points = [None, None, None]
            points[axis] = np.full_like(u, side)
            points[(axis + 1) % 3] = u * side
            points[(axis + 2) % 3] = v
            result.append(np.stack(points, axis=-1))
    x, y, z = np.moveaxis(np.stack(result), -1, 0)
    power = 3.9 if kind == "L" else 3.0
    radius = (np.abs(x) ** power + np.abs(y) ** power + np.abs(z) ** power) ** (-1 / power)
    x, y, z = x * radius, y * radius, z * radius
    ripple = 0.014 * np.sin(13 * y + seed + 3 * z) * np.cos(
        9 * x - 4 * z + seed
    ) + 0.009 * np.sin(24 * y + 16 * x + 7 * z - seed) * np.cos(15 * z + 3 * x)
    # Keep the underside and the left and right grip faces close to measured contact.
    a = x * (1 + ripple - 0.022 * z**2 + 0.031 * y * np.sin(seed)) + 0.025 * y * z
    b = y * (1 + ripple - 0.021 * z**2 + 0.049 * x * np.cos(seed)) + 0.021 * (x * x - z)
    c = z * (
        1
        + (0.019 * np.sin(x * 5 + seed + 3 * y) + ripple) * (z + 1) * 0.7
        - 0.039 * (x * x + y * y)
    )
    back, front, diagonal, crown, edge, lean = PROFILES[name]
    top = np.maximum(z, 0)
    a *= 1 - 0.58 * np.where(y < 0, back, front) * y**2 - 0.3 * edge * top
    b += (0.62 * diagonal * x - 0.075 * x**2) * y**2
    c += (lean * (x + 0.65 * y) - 0.52 * crown * (x**2 + y**2)) * top
    return np.stack((a, b, c), axis=-1)


def patches(name, side=DENSITY):
    axes = np.linspace(-1, 1, side)
    points = field(name, *np.meshgrid(axes, axes)) * np.array(SIZES[name[0]]) * 0.5
    # Preserve small irregularities but fit most of the radial difference
    # to the rounded, tetrahedral rest envelope. Both meshes deform together.
    ray = unit(points.reshape(-1, 3))
    close = rounded(form(name), ray)
    if not np.all((close > 0.018) & (close < 0.060)):
        raise ValueError("Invalid contact envelope")
    # Bound the skin relief against the actual, asymmetric contact surface.
    delta = np.linalg.norm(points.reshape(-1, 3), axis=1) - close
    band = 0.00078 + 0.00122 * (1 - abs(ray[:, 0]) ** 5)
    relief = band * np.tanh(0.36 * delta / band)
    points = ((close + relief)[:, None] * ray).reshape(points.shape)
    # Finite differences across the patch. Reconcile normals along the common edges.
    dy, dx = np.gradient(points, axis=(1, 2))
    n = unit(np.cross(dx, dy)).reshape(-1, 3)
    vertices = points.reshape(-1, 3)
    _, unique = np.unique(np.rint(vertices * 1e7).astype(int), axis=0, return_inverse=True)
    buf = np.zeros((unique.max() + 1, 3))
    np.add.at(buf, unique, n)
    n = unit(buf[unique])
    axis = np.linspace(BORDER + 0.5, TILE - BORDER - 0.5, side) / TILE
    uv = np.stack(np.meshgrid(axis, axis), axis=-1).reshape(-1, 2)
    uv = np.concatenate([(uv + [j // 2, j % 2]) / [3, 2] for j in range(6)])
    faces = (grid(side, side)[None] + np.arange(6)[:, None, None] * side**2).reshape(-1, 3)
    return vertices, n, uv, faces


class Skin:
    """Recover the eight interpolation nodes from the 27 measured contact vertices.

    Apply the same trilinear field to the fine mesh and to two tangent vectors
    per vertex. Their cross product also captures local shear and compression.
    """

    def __init__(self, art, name):
        self.name = name
        self.frame = "@cut" + name
        self.mat = "flesh"
        v, n, self.uv, self.tri = patches(name)
        half = np.asarray(SIZES[name[0]]) / 2 - RADIUS
        coarse = weights(form(name), half)
        self.inverse = np.linalg.pinv(coarse)
        self.map = weights(v, half)
        a = np.zeros_like(n)
        a[:, 0] = 1
        a[np.abs(n[:, 0]) > 0.8] = [0, 1, 0]
        tangent = unit(np.cross(n, a))
        bitangent = np.cross(n, tangent)

        def grad(t):
            h = 1e-5
            return (weights(v + h * t, half) - weights(v - h * t, half)) / (2 * h)

        self.du = grad(tangent)
        self.dv = grad(bitangent)
        self.last = None
        self.current = None
        art.frame = self.frame
        art.add(self.mat, (v, n, self.uv, self.tri))
        art.frame = "world"

    def animate(self, camera, measured, stage):
        from .marbling import cut_material

        obj, mesh, cfg = camera.geometry[self.frame, self.mat]
        if self.current != stage:
            key = (self.name, stage)
            if key not in camera.materials:
                camera.materials[key] = cut_material(camera, self.name, stage)
            obj.set_material(camera.materials[key])
            self.current = stage
        if self.last is None or not np.array_equal(self.last, measured):
            nodes = self.inverse @ measured
            position = self.map @ nodes
            normal = unit(np.cross(self.du @ nodes, self.dv @ nodes))
            center = measured.mean(axis=0)
            camera.update_mesh(mesh, cfg, position - center, normal, self.uv, self.tri)
            obj.set_pose(center, np.eye(3).ravel())
            self.last = measured.copy()

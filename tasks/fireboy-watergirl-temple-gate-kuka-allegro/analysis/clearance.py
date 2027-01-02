"""Check the actual display meshes against their supports and the fixed architecture."""

import argparse
from functools import lru_cache
from itertools import pairwise

import numpy as np

from env.galleries import scans
from env.layout import SHELF, build
from env.shapes import shapes_in
from env.visuals import Temple

EPS = 1e-6


@lru_cache(maxsize=1)
def props():
    result = []
    for name, model, _ in scans():
        triangles = np.concatenate([v[f] for (v, f), _ in model])
        low, high = triangles.min(axis=1), triangles.max(axis=1)
        result.append((name, triangles, low, high))
    return result


class Structure:
    """Collect static geometry through the same scene builder used by the RTX view."""

    def __init__(self):
        self.solid = []
        self.names = set()

    def frame(self, *args):
        pass

    dome = panel = lamp = frame

    def model(self, path, model, at=(0, 0, 0)):
        if not path.startswith("/World/Plant/"):
            return
        for (vertices, faces), paint in model:
            if paint.stuff and ":" in paint.stuff:
                self.names.add(paint.stuff.partition(":")[0])
                continue
            placed = vertices + at
            if np.max(np.abs(placed[:, 1])) < SHELF:
                continue
            breaks = shapes_in(faces)
            for start, end in pairwise(breaks):
                triangles = placed[faces[start:end]]
                if np.max(np.abs(triangles[:, :, 1])) >= SHELF:
                    self.solid.append(triangles)


def overlap(low, high, a, b):
    return np.all((low < b + EPS) & (high > a - EPS), axis=-1)


def supported(vertices, surface, normal, plane):
    """A foot or back vertex must touch a triangle on the intended bearing face."""
    points = vertices[np.abs(vertices[:, normal] - plane) <= EPS]
    flat = surface[(np.abs(surface[:, :, normal] - plane) <= EPS).all(axis=1)]
    if not len(flat) or not len(points):
        return False
    corners = np.delete(flat, normal, axis=2)
    edges = np.roll(corners, -1, axis=1) - corners
    for point in np.delete(points, normal, axis=1):
        delta = point - corners
        cross = edges[:, :, 0] * delta[:, :, 1] - edges[:, :, 1] * delta[:, :, 0]
        if ((cross > 0).all(axis=1) | (cross < 0).all(axis=1)).any():
            return True
    return False


def survey(seed):
    scene = Structure()
    Temple(scene, build(seed), {})
    if scene.names != {item[0] for item in props()}:
        raise ValueError("different scan sets in the survey and the temple")
    lower = np.array([t.min(axis=(0, 1)) for t in scene.solid])
    upper = np.array([t.max(axis=(0, 1)) for t in scene.solid])
    for name, triangles, low, high in props():
        a, b = low.min(axis=0), high.max(axis=0)
        normal = 1 if name == "security_light" else 2
        plane = b[1] if normal == 1 and a[1] > 0 else a[normal]
        grounded = False
        for i in np.flatnonzero(overlap(lower, upper, a, b)):
            surface = scene.solid[i]
            depth = np.minimum(upper[i], b) - np.maximum(lower[i], a)
            if depth[normal] <= EPS:
                grounded |= supported(triangles.reshape(-1, 3), surface, normal, plane)
                continue
            # Conservative two-stage test. Even overlapping per-triangle
            # boxes away from the bearing plane require a closer inspection.
            candidate = overlap(low, high, lower[i], upper[i])
            if not candidate.any():
                continue
            l, h = surface.min(axis=1), surface.max(axis=1)
            for left, right in zip(low[candidate], high[candidate]):
                if overlap(l, h, left, right).any():
                    raise ValueError(
                        f"{seed}: {name} near {a} may intersect architecture at {lower[i]}"
                    )
        if not grounded:
            raise ValueError(f"{seed}: {name} near {a} has no bearing surface")
    return len(props())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--all", action="store_true", help="check the architecture in all 160 layouts"
    )
    args = parser.parse_args()
    seeds = range(160) if args.all else range(1)
    total = 0
    for seed in seeds:
        total += survey(seed)
        if (seed + 1) % 20 == 0:
            print(seed + 1, "layouts checked", flush=True)
    print(
        f"{len(seeds)} layouts, {total} supported placements, no unresolved overlaps."
    )

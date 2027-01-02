"""Distance in mm from sampled fruit-side hand contacts to skin triangles."""

import sys
from pathlib import Path

import mujoco as mj
import numpy as np


def distances(points, triangles):
    # A nearest vertex gives an upper bound. Discard triangles whose enclosing
    # sphere cannot contain anything closer than that particular vertex.
    p = np.asarray(points)
    center = triangles.mean(axis=1)
    radius = np.linalg.norm(triangles - center[:, None], axis=2).max(axis=1)
    distance = []
    for start in range(0, len(p), 64):
        x = p[start : start + 64]
        d = np.linalg.norm(x[:, None] - center, axis=2)
        bound = (d + radius).min(axis=1)
        i, j = np.where(d - radius <= bound[:, None] + 1e-9)
        tri = triangles[j]
        e = np.roll(tri, -1, axis=1) - tri
        normal = np.cross(e[:, 0], e[:, 1])
        norm = np.linalg.norm(normal, axis=1)
        normal /= np.maximum(1e-24, norm[:, None])
        u = x[i, None] - tri
        inside = (np.sum(np.cross(e, u) * normal[:, None], axis=2) >= 0).all(axis=1) & (
            norm > 1e-20
        )
        plane = np.abs(np.sum(normal * u[:, 0], axis=1))
        t = np.clip(
            np.sum(u * e, axis=2) / np.maximum(1e-24, np.sum(e * e, axis=2)), 0, 1
        )
        edge = np.linalg.norm(u - t[:, :, None] * e, axis=2).min(axis=1)
        best = np.full(len(x), np.inf)
        np.minimum.at(best, i, np.where(inside, plane, edge))
        distance.extend(best * 1000)
    return distance


def main():
    sys.path.insert(0, str(Path.cwd()))
    from env.layout import layout
    from env.sim import Sim

    sim = Sim(layout(6), visual=True)
    m, d = sim.m, sim.d
    hands = getattr(sim.fingers, "all", sim.fingers)
    skin = {}
    triangles = {}
    for i in range(5):
        mesh = m.mesh(f"tomato{i}").id
        (skin[i],) = np.flatnonzero(
            (m.geom_type == mj.mjtGeom.mjGEOM_MESH) & (m.geom_dataid == mesh)
        )
        f, v = m.mesh_faceadr[mesh], m.mesh_vertadr[mesh]
        triangles[i] = m.mesh_vert[
            v + m.mesh_face[f : f + m.mesh_facenum[mesh]]
        ].astype(float)
    points = [[] for _ in range(5)]
    with np.load("dataset/win-6.npz", allow_pickle=False) as archive:
        for pose in archive["qpos"]:
            d.qpos[:] = pose
            mj.mj_fwdPosition(m, d)
            for c in d.contact:
                for side, g in enumerate(c.geom):
                    if g in sim.fruit and m.geom_bodyid[c.geom[1 - side]] in hands:
                        i = sim.fruit[g]
                        k = skin[i]
                        world = c.pos + (side - 0.5) * c.dist * c.frame[:3]
                        points[i].append(
                            (world - d.geom_xpos[k]) @ d.geom_xmat[k].reshape(3, 3)
                        )
    gaps = np.concatenate([distances(points[i], triangles[i]) for i in range(5)])
    print(
        "contacts, >=3 mm, median/p95/max mm",
        len(gaps),
        int((gaps >= 3).sum()),
        np.percentile(gaps, [50, 95, 100]).round(3),
    )


if __name__ == "__main__":
    main()

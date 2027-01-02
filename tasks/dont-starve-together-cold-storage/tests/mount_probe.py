"""Measure the shoe in the actual render layers against the three static colliders."""

import json
from pathlib import Path
import sys

import numpy as np
from pxr import Gf, Usd, UsdGeom as G

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dressing import counter, pedestal
from env.mount import BASE_X, FLOOR, solids
from tests.test_mount import check_support


LAYERS = ("room", "arm", "wrist")


def measure():
    s = Usd.Stage.CreateInMemory()
    s.GetRootLayer().subLayerPaths = [str(ROOT / "assets" / (n + ".usdc")) for n in LAYERS]
    counter(s)
    pedestal(s)
    cache = G.BBoxCache(Usd.TimeCode.Default(), [G.Tokens.default_, G.Tokens.render])

    def bounds(prim):
        box = cache.ComputeWorldBound(prim).ComputeAlignedRange()
        return np.array([box.GetMin(), box.GetMax()])

    for name, xyz, size in solids():
        observed = bounds(s.GetPrimAtPath("/Stand/" + name))
        expected = xyz + np.array([-0.5, 0.5])[:, None] * np.array(size)
        np.testing.assert_allclose(observed, expected, rtol=0, atol=1e-6)
    bodies = {
        b.GetName().split("_", 1)[1]: b for b in s.GetPrimAtPath("/World/Bodies").GetChildren()
    }
    # A floor plank under the pedestal centre must reach the foundation plane.
    _, (cx, cy, _), _ = next(solids())
    tiles = [bounds(b) for b in bodies["world"].GetChildren()]
    if not any(
        min(cx - u[0], cy - u[1], v[0] - cx, v[1] - cy) >= 0 and abs(v[2] - FLOOR) < 1e-6
        for u, v in tiles
    ):
        raise ValueError("no floor at foundation")
    files = sorted((ROOT / "results/states").glob("*.npz"))
    shift = 0.0
    for file in files:
        with np.load(file, allow_pickle=False) as data:
            links = data["links"][:, list(data["link_names"]).index("link0")]
        shift = max(shift, float(np.linalg.norm(links[:, :3] - [BASE_X, 0, 0], axis=1).max()))
        np.testing.assert_allclose(links[:, 3:6], 0, atol=1e-6)
        np.testing.assert_allclose(abs(links[:, 6]), 1, atol=1e-6)
    if not files or shift > 1e-5:
        raise ValueError("missing recordings or displaced base")
    with np.load(ROOT / "results/states/win-12000.npz", allow_pickle=False) as data:
        p = data["links"][0, list(data["link_names"]).index("link0")]
    m = Gf.Matrix4d(1.0)
    m.SetRotate(Gf.Quatd(float(p[6]), *map(float, p[3:6])))
    m.SetTranslateOnly(Gf.Vec3d(*map(float, p[:3])))
    base = bodies["link0"]
    G.Xformable(base).MakeMatrixXform().Set(m)
    meshes = []
    for g in Usd.PrimRange(base):
        if g.IsA(G.Mesh):
            a = np.asarray(G.Xformable(g).ComputeLocalToWorldTransform(Usd.TimeCode.Default()))
            meshes.append(np.asarray(G.Mesh(g).GetPointsAttr().Get()) @ a[:3, :3] + a[3, :3])
    points = np.vstack(meshes)
    shoe = points[points[:, 2] <= points[:, 2].min() + 0.002]
    lo, hi = shoe.min(0), shoe.max(0)
    gap = check_support(list(solids()), lo, hi)
    return dict(
        base_x_m=BASE_X,
        floor_m=FLOOR,
        shoe_band_m=0.002,
        vertices=len(shoe),
        shoe_bounds_m=np.round([lo, hi], 8).tolist(),
        recordings=len(files),
        peak_base_shift_m=round(shift, 10),
        min_edge_clearance_m=round(float(gap), 8),
    )


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, sort_keys=True))

"""Read-only visibility diagnostic. Coordinates are measured from the top left.
Each target is a point on the workcell. A hit names the first robot visual mesh
blocking the sightline. This is not an RGB render or a physics test.
"""

import argparse
import gzip
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from pxr import Usd, UsdGeom
from scipy.spatial.transform import Rotation

from env.capture import select
from env.geometry import layout
from env.motion import HOME, frames, segment, tool
from env.rules import Game
from env.stage import ARM, ORES, build, pose

stage = Usd.Stage.CreateInMemory()


def getverts(p):
    cam = UsdGeom.XformCache()
    mat = np.array(cam.GetLocalToWorldTransform(p))
    pts = np.asarray(UsdGeom.Mesh(p).GetPointsAttr().Get())
    return np.einsum("ij,jk->ik", pts, mat[:3, :3]) + mat[3, :3]


def cam(view):
    path = ARM + "/panda_hand/wrist" if view == "wrist" else "/World/" + view
    c = UsdGeom.Camera.Get(stage, path).GetCamera(0)
    inv = np.array(c.transform.GetInverse())

    def project(p):
        v = np.einsum("ij,jk->ik", p, inv[:3, :3]) + inv[3, :3]
        return (
            np.array([0.5, 0.5])
            + [1, -1]
            * v[:, :2]
            * c.focalLength
            / [c.horizontalAperture, c.verticalAperture]
            / -v[:, 2:]
        )

    return project, np.array(c.transform)[3, :3]


def work(seed):
    q = HOME
    xy = layout(seed)[0]
    for target in [(*xy, 0.15), (*xy, 0.024), (*xy, 0.15), (0.48, 0.14, 0.15)]:
        seq = segment(q, target, 1.52)
        q = seq[-1]
    q = seq[len(seq) // 3]
    for name, pos, r in frames(q, 0.021):
        pose(
            stage.GetPrimAtPath(ARM + "/panda_" + name),
            pos,
            np.roll(Rotation.from_matrix(r).as_quat(), 1),
        )
    pose(stage.GetPrimAtPath(ORES[0]), tool(q)[0], (1, 0, 0, 0))


def triset(predicate):
    clouds = []
    names = []
    for p in Usd.PrimRange.Stage(stage, Usd.TraverseInstanceProxies()):
        if (
            predicate(str(p.GetPath()))
            and p.IsA(UsdGeom.Mesh)
            and UsdGeom.Mesh(p).ComputeVisibility() != "invisible"
            and UsdGeom.Mesh(p).ComputePurpose() == "default"
        ):
            x = getverts(p)
            mesh = UsdGeom.Mesh(p)
            arity = np.asarray(mesh.GetFaceVertexCountsAttr().Get())
            idx = np.asarray(mesh.GetFaceVertexIndicesAttr().Get())
            start = np.cumsum(arity) - arity
            for n in range(2, max(arity)):
                a = start[arity > n]
                clouds.append(x[idx[np.stack([a, a + n - 1, a + n], axis=1)]])
                names.extend([str(p.GetPath())] * len(a))
    return np.concatenate(clouds), np.array(names)


def ray(eye, target, cloud, names):
    a, b, c = cloud.transpose(1, 0, 2)
    u, v = b - a, c - a
    d = target - eye
    p = np.cross(d, v)
    normal = (u * p).sum(axis=1)
    normal[abs(normal) < 1e-15] = np.nan
    t = eye - a
    q = np.cross(t, u)
    f = (p * t).sum(axis=1) / normal
    g = (q * d).sum(axis=1) / normal
    h = (q * v).sum(axis=1) / normal
    mask = (f >= 0) & (g >= 0) & (f + g <= 1) & (h > 0) & (h < 1)
    if not mask.any():
        return "-"
    return names[mask][h[mask].argmin()].split("/")[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--frame", type=int)
    args = parser.parse_args()
    if args.trace:
        with gzip.open(args.trace, "rt") as stream:
            data = json.load(stream)
        index = args.frame if args.frame is not None else select(data["frames"])["work"]
        frame = data["frames"][index]
        print("Recorded frame", index, frame["action"])
        build(stage, data["seed"], SimpleNamespace(**frame["panel"]))
        for path, state in frame["bodies"].items():
            pose(stage.GetPrimAtPath(path), state[:3], state[3:])
    else:
        print("Estimated carry 0, kinematics only. Seed", args.seed)
        build(stage, args.seed, Game())
        work(args.seed)
    targets = {
        path.split("/")[-1]: list(
            stage.GetPrimAtPath(path).GetAttribute("xformOp:translate").Get()
        )
        for path in ORES
    }
    targets.update(
        display=[0.445, 0.28, 0.027],
        smelt=[0.35, 0.28, 0.054],
        press=[0.54, 0.28, 0.054],
        hopper=[0.48, 0.14, 0],
        ingots=[0.226, 0.16, 0.02],
        plates=[0.681, 0.158, 0.02],
    )
    cloud, names = triset(lambda k: k.startswith(ARM + "/"))
    blocked = []
    for view in ["work", "sensor", "wrist"]:
        fn, eye = cam(view)
        print(view, "eye", eye)
        for name, target in targets.items():
            uv = fn(np.asarray([target]))[0]
            status = (
                "out"
                if not ((uv >= 0) & (uv <= 1)).all()
                else ray(eye, np.asarray(target), cloud, names)
            )
            if status != "-" and (view == "sensor" or name == "Rock0"):
                blocked.append((view, name, status))
            print(f"  {name:<10} {uv[0]:6.3f} {uv[1]:6.3f}  {status}")

    if blocked:
        raise RuntimeError(f"Check camera visibility: {blocked}")


if __name__ == "__main__":
    main()

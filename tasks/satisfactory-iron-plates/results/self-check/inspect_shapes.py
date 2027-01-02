"""From one task folder, run python path/to/inspect_shapes.py [recording.json.gz].

Standard output contains one CSV row per shape at reset. Diagnostics on
standard error compare authored USD geometry and optional 20 Hz poses.
"""

import csv
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from pxr import Usd, UsdGeom, UsdShade
from pxr import UsdPhysics as P
from scipy.spatial import ConvexHull

sys.path.insert(0, str(Path.cwd()))
from env.rules import Game
from env.stage import GATES, KEYS, LINKS, ORES, build


def log(*args):
    print(*args, file=sys.stderr)


def attr(p, key):
    a = p.GetAttribute(key)
    return a.Get() if a else None


def dump(stage):
    prims = list(Usd.PrimRange.Stage(stage, Usd.TraverseInstanceProxies()))
    joints = {}
    for p in prims:
        if p.IsA(P.Joint):
            for target in P.Joint(p).GetBody1Rel().GetTargets():
                joints[target] = p
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        [
            "path",
            "type",
            "visible",
            "purpose",
            "collider",
            "approximation",
            "body",
            "kg",
            "kinematic",
            "static_mu",
            "dynamic_mu",
            "joint",
            "low",
            "high",
            "friction",
            "stiffness",
            "damping",
        ]
    )
    counts = Counter()
    for p in prims:
        if not p.IsA(UsdGeom.Gprim):
            continue
        img = UsdGeom.Imageable(p)
        purpose = img.ComputePurpose()
        visible = img.ComputeVisibility() != "invisible" and purpose in (
            "default",
            "render",
        )
        hit = (
            p.HasAPI(P.CollisionAPI)
            and P.CollisionAPI(p).GetCollisionEnabledAttr().Get()
        )
        material = UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial("physics")[0]
        body = p
        while body and not body.HasAPI(P.RigidBodyAPI):
            body = body.GetParent()
        fields = [
            p.GetPath(),
            p.GetTypeName(),
            int(visible),
            purpose,
            int(hit),
            attr(p, "physics:approximation"),
        ]
        fields += (
            [
                body.GetPath(),
                attr(body, "physics:mass"),
                attr(body, "physics:kinematicEnabled"),
            ]
            if body
            else ["fixed", None, None]
        )
        fields += [
            attr(material.GetPrim(), "physics:" + x + "Friction") if material else None
            for x in ("static", "dynamic")
        ]
        joint = joints.get(body.GetPath()) if body else None
        if joint:
            prefix = (
                "drive:"
                + ("linear" if joint.IsA(P.PrismaticJoint) else "angular")
                + ":physics:"
            )
            fields += [
                joint.GetPath(),
                attr(joint, "physics:lowerLimit"),
                attr(joint, "physics:upperLimit"),
                attr(joint, "physxJoint:jointFriction"),
                attr(joint, prefix + "stiffness"),
                attr(joint, prefix + "damping"),
            ]
        else:
            fields += [None] * 6
        w.writerow(fields)
        counts.update(
            shapes=1,
            visible=int(visible),
            colliders=int(hit),
            fixed_hits=int(hit and not body),
        )
    log(dict(counts))


def compare_ore(stage):
    # Compare support planes in the six axial directions and on a spherical grid.
    i = np.arange(512)
    theta = np.pi * (3 - np.sqrt(5)) * i
    z = 1 - 2 * (i + 0.5) / len(i)
    r = np.sqrt(1 - z * z)
    axes = np.vstack(
        [
            np.eye(3),
            -np.eye(3),
            np.column_stack([r * np.cos(theta), r * np.sin(theta), z]),
        ]
    )
    for path in ORES:
        meshes = [
            np.asarray(attr(stage.GetPrimAtPath(path + "/" + name), "points"))
            for name in ("Specimen", "Contact")
        ]
        vis, col = [np.einsum("ij,kj->ik", a, axes).max(axis=0) for a in meshes]
        hull = ConvexHull(meshes[1])
        gap = np.abs(vis - col) * 1000
        log(
            path,
            "max support delta mm",
            round(gap.max(), 4),
            "grip mm",
            gap[[1, 4]].tolist(),
            "hull cm3",
            round(hull.volume * 1e6, 2),
        )


def check_motion(path):
    with gzip.open(path, "rt") as f:
        trial = json.load(f)
    frames = trial["frames"]
    assert (
        trial["result"]["completed"] and trial["seed"] == 0 and trial["plan"] == "win"
    )
    log("frames", len(frames), "duration s", frames[-1]["t"])
    poses = {
        p: np.array([row["bodies"][p][:3] for row in frames])
        for p in frames[0]["bodies"]
    }
    for p in GATES.values():
        log(p, "x range mm", round(np.ptp(poses[p][:, 0]) * 1000, 2))
    for p in KEYS.values():
        log(p, "compression mm", round((0.046 - poses[p][:, 2].min()) * 1000, 2))
    for p in ORES:
        held = [j for j, f in enumerate(frames) if p in f["held"]]
        assert held
        for j in held:
            for finger in LINKS[-2:]:
                assert sorted([p, finger]) in frames[j]["contacts"]
        xy = poses[p][:, :2]
        above = (poses[p][:, 2] > 0.05) & (
            np.linalg.norm(xy - [0.48, 0.14], axis=1) > 0.06
        )
        delta = np.diff(poses[p], axis=0)
        far = np.where(np.linalg.norm(delta, axis=1) > 0.05)[0]
        assert np.all(np.linalg.norm(xy[far] - [0.48, 0.14], axis=1) < 0.075)
        assert np.all(delta[far, 2] < 0)
        assert np.min(poses[p][:, 2]) > -0.42
        log(
            p,
            "held samples",
            len(held),
            "raised away from hole without two contacts",
            len(set(np.where(above)[0]) - set(held)),
            "end z mm",
            round(poses[p][-1, 2] * 1000, 1),
            "max move mm",
            round(np.max(np.linalg.norm(np.diff(poses[p], axis=0), axis=1)) * 1000, 1),
        )


if __name__ == "__main__":
    scene = Usd.Stage.CreateInMemory()
    build(scene, 0, Game())
    dump(scene)
    compare_ore(scene)
    if len(sys.argv) > 1:
        check_motion(sys.argv[1])

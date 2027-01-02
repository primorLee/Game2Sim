"""Run in a task folder with its Isaac environment and complete assets.

python /path/to/audit_usd_objects.py > stage.log
grep '^USD ' stage.log | cut -c5- > stage.jsonl

Every composed prim, including instance proxies, gets a row. Visibility is
inherited USD visibility, before camera frustum, occlusion and purpose filters.
A separate collision prim often represents a whole family of visible prims.
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from env.temple_env import TempleEnv


def finite(v):
    if v is None or isinstance(v, (str, bool)):
        return v
    return float(v) if math.isfinite(v) else str(v)


def inspect():
    env = TempleEnv(0, render=True)
    world = env._world
    from pxr import Usd, UsdGeom, UsdPhysics, PhysxSchema

    masses = dict(zip(world.moving.prim_paths, world.moving.get_masses().flatten().tolist(), strict=True))
    for robot in world.robots:
        view = robot.arm.root_physx_view
        masses.update(zip(view.link_paths[0], view.get_masses()[0].tolist(), strict=True))

    stage = world.sim.stage
    bounds = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render", "proxy", "guide"])
    counts = Counter()
    kinds = Counter()
    missing = []
    for p in Usd.PrimRange.Stage(stage, Usd.TraverseInstanceProxies()):
        path = str(p.GetPath())
        img = UsdGeom.Imageable(p)
        shape = p.IsA(UsdGeom.Gprim)
        col = UsdPhysics.CollisionAPI(p)
        body = UsdPhysics.RigidBodyAPI(p)
        visible = str(img.ComputeVisibility()) if img else None
        purpose = str(img.ComputePurpose()) if img else None
        owner = p
        while owner and not owner.HasAPI(UsdPhysics.RigidBodyAPI):
            owner = owner.GetParent()
        key = str(owner.GetPath()) if owner else None
        schemas = [s for s in p.GetAppliedSchemas() if any(
            word in s.lower() for word in ("deform", "cloth", "softbody", "particle")
        )]
        row = dict(path=path, type=p.GetTypeName(), visibility=visible, purpose=purpose,
                   shape=shape, body=key, rigid=bool(body), kg=masses.get(key),
                   collisionEnabled=bool(col and col.GetCollisionEnabledAttr().Get()),
                   approximation=None, soft=schemas)
        counts["prims"] += 1
        if shape:
            counts["shapes"] += 1
            if visible != "invisible" and purpose in ("default", "render"):
                counts["visible_shapes"] += 1
            box = bounds.ComputeWorldBound(p).ComputeAlignedRange()
            if not box.IsEmpty():
                row["bounds_m"] = [[round(x, 6) for x in end] for end in (box.GetMin(), box.GetMax())]
        if col:
            hull = UsdPhysics.MeshCollisionAPI(p)
            row["approximation"] = str(hull.GetApproximationAttr().Get()) if hull else (
                "none" if p.IsA(UsdGeom.Mesh) else p.GetTypeName()
            )
            counts["colliders"] += 1
            if row["collisionEnabled"]:
                counts["enabled"] += 1
                kinds[row["approximation"]] += 1
        if body:
            row["kinematic"] = bool(body.GetKinematicEnabledAttr().Get())
            row["dynamicEnabled"] = bool(body.GetRigidBodyEnabledAttr().Get())
            row["noGravity"] = bool(PhysxSchema.PhysxRigidBodyAPI(p).GetDisableGravityAttr().Get())
            counts["rigid"] += 1
            counts["kinematic"] += int(row["kinematic"])
            if key not in masses:
                missing.append(key)
        if p.IsA(UsdPhysics.Joint):
            counts["joints"] += 1
            joint = UsdPhysics.Joint(p)
            row["joint"] = dict(
                bodies=[[str(t) for t in rel.GetTargets()] for rel in (joint.GetBody0Rel(), joint.GetBody1Rel())],
                enabled=joint.GetJointEnabledAttr().Get(),
                friction=finite(PhysxSchema.PhysxJointAPI(p).GetJointFrictionAttr().Get()),
                limits=[finite(p.GetAttribute("physics:" + k + "Limit").Get()) for k in ("lower", "upper")],
                drive={a.GetName(): finite(a.Get()) for a in p.GetAttributes()
                       if a.GetName().startswith(("drive:", "limit:"))},
            )
        counts["soft"] += bool(schemas)
        print("USD", json.dumps(row, separators=(",", ":"), allow_nan=False))
    print("SUMMARY", json.dumps(dict(counts=counts, enabled_by_type=kinds, missing_masses=missing)))
    if missing:
        raise ValueError("Rigid bodies without measured masses")


if __name__ == "__main__":
    inspect()

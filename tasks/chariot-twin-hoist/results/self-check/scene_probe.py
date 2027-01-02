"""Inventory the separate PhysX and camera stages for the same declared start.

Run with Isaac Sim Python in the chosen task folder. The camera pass needs RTX.
A visual mesh can be represented by several colliders, or by none at all.
Fixed geometry and joints have no dynamic mass. Joint limits use USD units.
"""
import argparse
import csv
import sys
from pathlib import Path


def dump(stage, mode, dest):
    from pxr import Usd, UsdGeom as G, UsdPhysics as P
    def attr(p, field):
        v = p.GetAttribute(field)
        return v.Get() if v and v.HasValue() else ""
    def bound(j, upper):
        for key in (("upperLimit", "maxDistance") if upper else ("lowerLimit", "minDistance")):
            val = attr(j, "physics:" + key)
            if val != "":
                return val
        return ""
    def name(p):
        return str(p.GetPath()) if p and not p.IsPseudoRoot() else ""
    def bodies(j, k):
        rel = j.GetRelationship("physics:body" + str(k))
        return ",".join(map(str, rel.GetTargets())) if rel else ""
    prims = list(Usd.PrimRange.Stage(stage, Usd.TraverseInstanceProxies()))
    # A cart has two incident lines. Keep each of the joint rows.
    joins = {}
    for j in prims:
        if j.IsA(P.Joint):
            joins.setdefault(bodies(j, 1), []).append(j)
    with dest.open("w", newline="", encoding="utf8") as out:
        wr = csv.writer(out, lineterminator="\n")
        wr.writerow(["stage", "path", "type", "visible", "contact", "body", "kg",
                     "joint", "lower", "upper", "joint_friction", "body0", "body1", "material", "mu_dynamic"])
        for p in prims:
            joint = p.IsA(P.Joint)
            shape = p.IsA(G.Gprim)
            if not (joint or shape or p.HasAPI(P.RigidBodyAPI) or p.HasAPI(P.CollisionAPI)):
                continue
            b = p
            while b and not b.IsPseudoRoot() and not b.HasAPI(P.RigidBodyAPI):
                b = b.GetParent()
            refs = joins.get(name(b), [])
            j = p if joint else (refs[0] if len(refs) == 1 else None)
            contact = p.HasAPI(P.CollisionAPI) and bool(attr(p, "physics:collisionEnabled"))
            vis = mode == "camera" and shape and G.Imageable(p).ComputeVisibility() != "invisible" and G.Imageable(p).ComputePurpose() != "guide"
            binding = p.GetRelationship("material:binding:physics")
            target = binding.GetTargets() if binding else []
            mat = stage.GetPrimAtPath(target[0]) if target else None
            wr.writerow([mode, name(p), p.GetTypeName(), int(vis), int(contact), name(b),
                         attr(b, "physics:mass") if name(b) else "", name(j) if j else ",".join(map(name, refs)),
                         bound(j, False) if j else "", bound(j, True) if j else "",
                         attr(j, "physxJoint:jointFriction") if j else "",
                         bodies(j, 0) if j else "", bodies(j, 1) if j else "",
                         name(mat), attr(mat, "physics:dynamicFriction") if mat else ""])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("physics", "camera"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    del sys.argv[1:]
    sys.path.insert(0, str(Path.cwd()))
    from env.layout import layout, DT
    s = layout(52000)
    if args.mode == "physics":
        from env.kit import boot
        boot()
        from env.stage import make
        dump(make(s, DT), args.mode, args.output)
    else:
        from capture import launch
        app = launch()
        try:
            from cameras import Cameras
            view = Cameras(app, {})
            view.arrange(s)
            dump(view.s, args.mode, args.output)
            view.close()
        finally:
            app.close()


if __name__ == "__main__":
    main()

"""List the contact stage. A visual-only companion uses the same dump().

Run in any one of the three task folders with the simulator's Python.
An empty friction cell means the value is not authored here.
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
    path=Path(sys.argv[1]).resolve()
    del sys.argv[1:]
    sys.path.insert(0, str(Path.cwd()))
    from env.kit import boot
    boot()
    from env.rules import layout
    if Path("env/stage.py").is_file():
        from env.stage import make
    else:
        from env.course import make
    stage=make(layout(12000))
    dump(stage, "physics", path)


if __name__ == "__main__":
    main()

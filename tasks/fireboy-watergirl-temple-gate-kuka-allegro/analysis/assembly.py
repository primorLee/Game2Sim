"""Inspect the unmodified KukaAllegro composition in Kit, before mounting.

Follow both fixed flange joints and each digit's revolute frames to check the
nominal grasp independently of the live controller and contact measurements.
"""

import argparse
import json
from math import degrees, pi, tan
from pathlib import Path

from analysis.audit import OUT, check
from env.allegro import CLOSE, CONTACT, DIGITS, OPEN, PAD_BEVEL, PAD_HALF, PADS, SLEEVES
from env.get_assets import kuka_path
from env.robot import ARM_MOUNT, HAND_TO_GRIP, JOINTS, posture
from env.rules import value

TABLE = OUT / "assembly.json"


def inspect():
    from env.isaac.app import launch

    launch()
    import numpy as np
    from pxr import Usd, UsdGeom, UsdPhysics

    from env.turns import matrix_of, turn_z

    source = Path(kuka_path())
    scene = Usd.Stage.Open(str(source))
    root = scene.GetDefaultPrim()
    check(str(root.GetPath()) == "/kuka", "unknown entry point")
    check(
        UsdGeom.GetStageMetersPerUnit(scene) == 1
        and UsdGeom.GetStageUpAxis(scene) == "Z",
        "stage frame",
    )
    layers = sorted(
        str(Path(layer.realPath).relative_to(source.parent))
        for layer in scene.GetUsedLayers()
        if layer.realPath
    )

    def transform(pos, rot):
        frame = np.eye(4)
        frame[:3, :3] = rot
        frame[:3, 3] = pos
        return frame

    def joint_frame(prim, index):
        pos = prim.GetAttribute("physics:localPos" + index).Get()
        rot = prim.GetAttribute("physics:localRot" + index).Get()
        return transform(pos, matrix_of([rot.GetReal(), *rot.GetImaginary()]))

    joints, links, shapes = {}, {}, {}
    for prim in Usd.PrimRange(root, Usd.TraverseInstanceProxies()):
        key = str(prim.GetPath())
        if prim.IsA(UsdPhysics.Joint):
            joint = UsdPhysics.Joint(prim)
            if key == "/kuka/root_joint":
                check(prim.IsA(UsdPhysics.FixedJoint), "expected fixed pedestal")
                continue
            parent, child = [
                str(rel.GetTargets()[0])
                for rel in (joint.GetBody0Rel(), joint.GetBody1Rel())
            ]
            links[child] = (parent, prim)
            if prim.IsA(UsdPhysics.RevoluteJoint):
                rev = UsdPhysics.RevoluteJoint(prim)
                check(rev.GetAxisAttr().Get() == "Z", key)
                joints[prim.GetName()] = {
                    "prim": key,
                    "parent": parent,
                    "child": child,
                    "degrees": [
                        round(attr.Get(), 6)
                        for attr in (rev.GetLowerLimitAttr(), rev.GetUpperLimitAttr())
                    ],
                }
        if prim.HasAPI(UsdPhysics.CollisionAPI):
            coll = UsdPhysics.CollisionAPI(prim)
            check(coll.GetCollisionEnabledAttr().Get(), key)
            data = {"shape": prim.GetTypeName()}
            frame = np.array(UsdGeom.Xformable(prim).GetLocalTransformation()).T
            scale = np.linalg.norm(frame[:3, :3], axis=0)
            if prim.IsA(UsdGeom.Capsule):
                cap = UsdGeom.Capsule(prim)
                data.update(
                    axis=cap.GetAxisAttr().Get(),
                    radius=cap.GetRadiusAttr().Get(),
                    height=cap.GetHeightAttr().Get(),
                    scale=scale.round(8).tolist(),
                )
            else:
                check(prim.IsA(UsdGeom.Cube), key)
                data["size_m"] = (
                    (scale * UsdGeom.Cube(prim).GetSizeAttr().Get()).round(8).tolist()
                )
            shapes[key] = data
    check(set(joints) == set(JOINTS[4:]) and len(shapes) == 22, "assembly changed")
    sample = posture(0, 0, 0, 0.863, CONTACT)
    angles = dict(zip(JOINTS[4:], sample[4:]))
    for grip in (OPEN, CONTACT, CLOSE):
        for name, q in zip(JOINTS[11:], grip):
            lo, hi = joints[name]["degrees"]
            check(lo < degrees(q) < hi, "digit limit " + name)

    def fk(child):
        if child == "/kuka/iiwa7_link_0":
            return transform((0, 0, ARM_MOUNT + sample[3]), np.eye(3))
        parent, prim = links[child]
        z = turn_z(angles.get(prim.GetName(), 0))
        return (
            fk(parent)
            @ joint_frame(prim, "0")
            @ transform((0, 0, 0), z)
            @ np.linalg.inv(joint_frame(prim, "1"))
        )

    centre = (fk("/kuka/ee_link/palm_link") @ [*HAND_TO_GRIP, 1])[:3]
    check(np.linalg.norm(centre - [0.552, 0, 0.863]) < 1e-5, "independent IK check")
    faces = {}
    facet = value("gem_waist") / 2 * tan(pi / 8)
    for digit, body, (at, rot), half in zip(DIGITS, PADS, SLEEVES, PAD_HALF):
        link = "/kuka/ee_link/" + body
        pad = fk(link) @ transform(at, matrix_of(rot))
        xyz = pad[:3, 3] - centre
        reach = abs(pad[0, :3]) @ half
        face = half[1] - PAD_BEVEL
        overlap = min(xyz[1] + face, facet) - max(xyz[1] - face, -facet)
        check(overlap > 0.0014, "no visible facet contact " + digit)
        edge = abs(xyz[0]) - reach
        check(abs(edge - value("gem_waist") / 2) < 1e-5, "pad clearance " + digit)
        check((xyz[0] < 0) == (digit == "thumb"), "opposition " + digit)
        check(
            {v["shape"] for k, v in shapes.items() if k.startswith(link + "/")}
            == {"Cube", "Capsule"},
            link,
        )
        faces[digit] = {
            "centre_mm": (1000 * xyz).round(4).tolist(),
            "inner_edge_mm": round(1000 * edge, 4),
            "flat_overlap_mm": round(1000 * overlap, 4),
        }
    return {
        "entry": str(root.GetPath()),
        "active_layers": layers,
        "joints": [joints[name] for name in JOINTS[4:]],
        "fixed": {
            str(p.GetPath()): [parent, child]
            for child, (parent, p) in links.items()
            if p.IsA(UsdPhysics.FixedJoint)
        },
        "colliders": shapes,
        "pad_fit": faces,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    measurements = inspect()
    if args.write:
        TABLE.parent.mkdir(exist_ok=True)
        TABLE.write_text(
            json.dumps(measurements, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    check(
        json.loads(TABLE.read_text(encoding="utf-8")) == measurements,
        "assembly survey differs",
    )
    print(
        "Verified 7 arm joints, 16 digit joints, 22 native colliders and 4 opposed sleeve faces."
    )


if __name__ == "__main__":
    main()

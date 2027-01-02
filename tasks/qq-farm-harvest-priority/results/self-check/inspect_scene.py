"""Print all MuJoCo geoms and their joint data. Run from the selected task."""

import argparse
import csv
import sys
from pathlib import Path

import mujoco as mj
import numpy as np


def inventory(model):
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        (
            "id",
            "name",
            "body",
            "shape",
            "visible",
            "contact",
            "mass_kg",
            "joint",
            "range",
            "friction_loss",
            "stiffness",
        )
    )
    for i in range(model.ngeom):
        geom = model.geom(i)
        b = model.geom_bodyid[i]
        body = model.body(b)
        fields = ["", "", "", ""]
        if model.body_jntnum[b]:
            joint = model.joint(model.body_jntadr[b])
            fields = [
                joint.name or mj.mjtJoint(joint.type[0]).name,
                str(joint.range) if joint.limited[0] else "free",
                model.dof_frictionloss[joint.dofadr[0]],
                joint.stiffness[0],
            ]
        rgba = geom.rgba
        if geom.matid[0] >= 0 and np.allclose(rgba, (0.5, 0.5, 0.5, 1)):
            rgba = model.mat_rgba[geom.matid[0]]
        out.writerow(
            (
                i,
                geom.name or f"geom{i}",
                body.name,
                mj.mjtGeom(geom.type[0]).name,
                int(rgba[3] > 0),
                int(bool(geom.contype[0] or geom.conaffinity[0])),
                model.body_mass[b],
                *fields,
            )
        )


def compare_extents(model):
    """Compare initial world-axis supports of skin meshes and fruit boxes."""
    d = mj.MjData(model)
    mj.mj_forward(model, d)
    for i in range(5):
        mesh = model.mesh(f"tomato{i}").id
        (g,) = np.flatnonzero(
            (model.geom_type == mj.mjtGeom.mjGEOM_MESH) & (model.geom_dataid == mesh)
        )
        start = model.mesh_vertadr[mesh]
        v = model.mesh_vert[start : start + model.mesh_vertnum[mesh]]
        skin = v @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]
        parts = [
            model.geom(f"{name}{i}").id
            for name in ("fruit", "north", "south", "east", "west")
        ]
        hi = (d.geom_xpos[parts] + model.geom_size[parts]).max(axis=0)
        lo = (d.geom_xpos[parts] - model.geom_size[parts]).min(axis=0)
        delta = np.r_[skin.max(axis=0) - hi, lo - skin.min(axis=0)]
        print(
            "crop",
            i,
            "skin minus box extent (+XYZ, -XYZ) mm",
            (1000 * delta).round(3),
            file=sys.stderr,
        )


def inspect_recording(model, path):
    with np.load(path, allow_pickle=False) as archive:
        poses, ticks = archive["qpos"], archive["tick"]
        np.testing.assert_array_equal(archive["qpos_addresses"], model.jnt_qposadr)
    state = mj.MjData(model)
    deepest = 0
    offender = None
    positions = []
    for tick, pose in zip(ticks, poses):
        state.qpos[:] = pose
        mj.mj_fwdPosition(model, state)
        positions.append([state.body(f"crop{i}").xpos.copy() for i in range(5)])
        for contact in state.contact:
            if contact.dist < deepest:
                deepest = contact.dist
                offender = (
                    int(tick),
                    [model.body(model.geom_bodyid[g]).name for g in contact.geom],
                )
    motion = np.linalg.norm(np.diff(positions, axis=0), axis=-1)
    print(
        len(poses),
        "poses, largest fruit displacement (m)",
        motion.max(),
        "deepest contact (m)",
        deepest,
        "tick and bodies",
        offender,
        file=sys.stderr,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=6)
    parser.add_argument("--recording", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(Path.cwd()))
    from env.layout import layout
    from env.scene import build

    model = build(layout(args.seed), True)
    inventory(model)
    compare_extents(model)
    if args.recording:
        inspect_recording(model, args.recording)


if __name__ == "__main__":
    main()

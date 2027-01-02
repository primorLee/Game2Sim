"""Check three-finger contact on the filmed poses and clearance of the visible USD meshes.

Run after analysis.pad_geometry. Uses the pinned robot and the two archived
seed-zero logs. No renderer or simulator stepping is involved.
"""

import argparse
import json
from bisect import bisect_left

import numpy as np
from scipy.spatial import ConvexHull

from analysis.audit import OUT, check, sequence
from analysis.pad_geometry import REPORT, SIGNS, check_patches, joint_poses, matrix
from analysis.release import sha256
from env.cameras import WRIST_EYE, WRIST_MOUNT
from env.fixtures import INDEX
from env.get_assets import jaco_path
from env.housing import lens_model, wrist_adapter
from env.metalwork import gate, gem
from env.recording import read
from env.render import Track
from env.rules import GEMS, ROBOTS
from env.shots import Edit

OUTPUT = OUT / "hand-clearance.json"


def vertices(model):
    return np.concatenate([part.mesh[0] for part in model])


def extreme_points(points):
    # Every maximum or minimum of a linear projection is attained on the hull.
    points = np.unique(points, axis=0)
    return points[ConvexHull(points).vertices]


def meshes(geometry):
    try:
        from pxr import Usd, UsdGeom
    except ImportError:
        from env.isaac.app import launch

        launch()
        from pxr import Usd, UsdGeom

    stage = Usd.Stage.Open(jaco_path())
    cache = UsdGeom.XformCache()
    parts = {}
    mounts = {}
    for body in stage.GetDefaultPrim().GetChildren():
        key = body.GetName().removeprefix("j2n7s300_")
        visuals = body.GetChild("visuals")
        if not visuals or key == "link_base":
            continue
        groups = []
        for prim in Usd.PrimRange(visuals, Usd.TraverseInstanceProxies()):
            if not prim.IsA(UsdGeom.Mesh):
                continue
            m, reset = cache.ComputeRelativeTransform(prim, body)
            check(not reset, "unexpected USD transform reset")
            transform = np.array(m).T
            points = np.asarray(UsdGeom.Mesh(prim).GetPointsAttr().Get(), dtype=float)
            groups.append(points @ transform[:3, :3].T + transform[:3, 3])
        xyz = np.concatenate(groups)
        parts[key] = extreme_points(xyz)
        if key.startswith("link_finger_tip_"):
            j = int(key[-1]) - 1
            offset, quat = geometry["shoes"][j]
            local = (xyz - offset) @ matrix(quat)
            # Original fingertip vertices must lie inside the rubber backing,
            # clear of its rounded edges. A detached pad fails this test.
            depth = (geometry["half_size"] - abs(local)).min(axis=1).max()
            check(depth > geometry["bevel"], f"tread {j + 1} lacks backing")
            mounts[key] = round(1000 * float(depth), 4)
    check(len(parts) == 13, "expected seven arm and six finger meshes")
    # Camera housing, mounting bracket and palm use the same link frame.
    camera = (
        vertices(lens_model()) @ WRIST_MOUNT.T + WRIST_EYE + 0.014 * WRIST_MOUNT[:, 2]
    )
    parts["link_7"] = extreme_points(
        np.vstack((parts["link_7"], vertices(wrist_adapter()), camera))
    )
    for j in range(3):
        parts[f"pad_{j + 1}"] = SIGNS * geometry["half_size"]
    check(len(mounts) == 3, "expected three fingertip mounts")
    return parts, mounts


def loaded(track, frames):
    """Each 24 fps sample must be bracketed by loaded state frames."""
    release = {e["gem"]: e["t"] for e in sequence(track.events, "gem_released")}
    poses, objects = [], []
    right = [track.times[bisect_left(track.times, f["t"])] for f in frames]
    for lift in sequence(track.events, "gem_lifted"):
        name = lift["gem"]
        i = GEMS.index(name)
        role = ROBOTS.index(lift["robot"])
        for frame, end in zip(frames, right):
            if lift["t"] <= frame["t"] and end < release.get(name, float("inf")):
                poses.append(frame["q"][role])
                objects.append(frame["bodies"][i])
    return np.array(poses), np.array(objects)


def separation(parts, q, bodies, geometry):
    """Find a separating plane for each original finger segment and the palm.

    Use the first loaded pose to select one quartz support plane per link.
    Keep it fixed in crystal coordinates and check every loaded pose against
    it. This proves a lower bound and does not require an exact distance query.
    """
    stone = vertices(gem(0))
    normals = ConvexHull(stone).equations[:, :3]
    extent = (normals @ stone.T).max(axis=1)
    rotation = matrix(bodies[:, 3:])
    margins = {}
    for name, (origin, axes) in joint_poses(q, geometry):
        if name != "link_7" and not name.startswith("link_finger"):
            continue
        points = parts[name]
        offset = origin - bodies[:, :3]
        first = (points @ axes[0].T + offset[0]) @ rotation[0]
        plane = ((normals @ first.T).min(axis=1) - extent).argmax()
        axis = rotation @ normals[plane]
        local = np.einsum("ni,nij->nj", axis, axes)
        lower = (local @ points.T).min(axis=1) + (axis * offset).sum(axis=1)
        margin = float(lower.min() - extent[plane])
        check(margin > 0, f"no separating plane for {name}")
        margins[name] = round(margin * 1000, 4)
    return margins


def blocked(track, frames, parts, geometry):
    """Lower bound on the gap along X from either robot to the front of Gate A."""
    panel = vertices(gate(track.layout["doors"]["gate_a"][2]))
    poses = np.array([f["bodies"][INDEX["gate_a"]] for f in frames])
    axis = matrix(poses[:, 3:])[:, 0, :]
    check(axis[:, 0].min() > 0, "inverted gate")
    near = poses[:, 0] + axis[:, 0] * panel[:, 0].min()
    near -= np.abs(axis[:, 1:]) @ np.max(abs(panel[:, 1:]), axis=0)
    margins = {}
    for i, role in enumerate(ROBOTS):
        q = np.array([f["q"][i] for f in frames])
        stone = np.array([f["bodies"][INDEX[GEMS[i]]] for f in frames])
        items = dict(joint_poses(q, geometry))
        items["crystal"] = (stone[:, :3], matrix(stone[:, 3:]))
        distances = {}
        for name, (origin, axes) in items.items():
            points = vertices(gem(i)) if name == "crystal" else parts[name]
            far = origin[:, 0] + (axes[:, 0] @ points.T).max(axis=1)
            distance = float((near - far).min())
            check(distance > 0, f"no positive Gate A clearance for {role}/{name}")
            distances[name] = round(1000 * distance, 4)
        margins[role] = distances
    return margins


def measure():
    geometry = json.loads(REPORT.read_text())["geometry"]
    parts, mounts = meshes(geometry)
    report = {
        "pad_geometry_sha256": sha256(REPORT),
        "mount_depth_mm": mounts,
    }
    for key in ("win", "lose"):
        path = OUT / "games" / (key + "-0.json.gz")
        track = Track(read(path))
        report[key + "_sha256"] = sha256(path)
        film = [track.sample(t) for t, _ in Edit(track).times(24)]
        for mode, frames in (("recording", track.frames), ("film", film)):
            q, stones = loaded(track, frames)
            proof = {
                "frames": len(frames),
                "loaded_samples": len(q),
                **check_patches(q, stones, geometry),
                "link_separation_mm": separation(parts, q, stones, geometry),
            }
            if key == "lose":
                proof["gate_min_x_gap_mm"] = blocked(track, frames, parts, geometry)
            report[f"{key}_{mode}"] = proof
            print(
                key,
                mode,
                len(q),
                "loaded specimens, peak visible deviation",
                max(proof["max_face_offset_mm"]),
                "mm.",
            )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    report = measure()
    if args.write:
        OUTPUT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    else:
        check(
            report == json.loads(OUTPUT.read_text()), "clearance measurements changed"
        )

"""Check three-finger contact on the filmed poses and clearance of the visible USD meshes.

Run after analysis.pad_geometry. Uses the pinned robot and the two archived
seed-zero logs. No renderer or simulator stepping is involved.
"""

import argparse
import csv
import json
from bisect import bisect_left
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from analysis.audit import OUT, TASK, check, file_name, sequence
from analysis.audit_media import FPS, wrist_windows
from analysis.pad_geometry import (
    REPORT,
    SIGNS,
    check_patches,
    joint_poses,
    matrix,
    spin,
)
from analysis.release import sha256
from env.cameras import EYE, HEAD_TURN, WRIST_EYE, WRIST_MOUNT
from env.fixtures import BASIN_Z, INDEX, LIP, PLINTH_Z
from env.get_assets import jaco_path
from env.housing import (
    _mast,
    head_model,
    lens_model,
    lift_model,
    neck_model,
    robot_model,
    wrist_adapter,
)
from env.layout import BASIN
from env.metalwork import gate, gem, reliquary
from env.recording import read
from env.render import Track
from env.robot import ARM_MOUNT, pads
from env.rules import BASINS, GEMS, ROBOTS, value
from env.shapes import join
from env.shots import Edit
from env.turns import turn_z

OUTPUT = OUT / "hand-clearance.json"


def vertices(model):
    return np.concatenate([part.mesh[0] for part in model])


def extreme_points(points):
    # Every maximum or minimum of a linear projection is attained on the hull.
    points = np.unique(points, axis=0)
    return points[ConvexHull(points).vertices]


def wrist_attachment(palm):
    """Check both interfaces of the rigid saddle between the palm and the stereo case."""
    saddle = wrist_adapter()[0].mesh[0]
    planes = ConvexHull(saddle).equations
    # The extruded saddle is convex. Look for original palm vertices inside it.
    depth = -(palm @ planes[:, :3].T + planes[:, 3]).max(axis=1).min()
    check(depth > 0, "wrist saddle detached from palm")

    # In camera coordinates the straight leg of the bent sheet starts at Z min.
    # Use the full rectangular end up to the first vertex of the bend.
    flange = lens_model()[4].mesh[0]
    start, bend = np.unique(flange[:, 2])[:2]
    end = flange[flange[:, 2] == start]
    check(len(end) == 4, "unexpected wrist flange")
    lower, upper = end.min(axis=0), end.max(axis=0)
    upper[2] = bend
    local = (saddle - WRIST_EYE) @ WRIST_MOUNT - (0, 0, 0.014)
    fit = np.minimum(local - lower, upper - local).min(axis=1).max()
    check(fit > 0, "wrist saddle detached from flange")
    return {
        "palm_in_saddle": round(float(depth) * 1000, 4),
        "saddle_in_flange": round(float(fit) * 1000, 4),
    }


def usd_visuals():
    """Return local-space triangles from the actual instanced visual meshes."""
    try:
        from pxr import Usd, UsdGeom
    except ImportError:
        from env.isaac.app import launch

        launch()
        from pxr import Usd, UsdGeom

    stage = Usd.Stage.Open(jaco_path())
    cache = UsdGeom.XformCache()
    parts = {}
    for body in stage.GetDefaultPrim().GetChildren():
        key = body.GetName().removeprefix("j2n7s300_")
        visuals = body.GetChild("visuals")
        if not visuals:
            continue
        groups = []
        for prim in Usd.PrimRange(visuals, Usd.TraverseInstanceProxies()):
            if not prim.IsA(UsdGeom.Mesh):
                continue
            m, reset = cache.ComputeRelativeTransform(prim, body)
            check(not reset, "unexpected USD transform reset")
            transform = np.array(m).T
            source = UsdGeom.Mesh(prim)
            points = np.asarray(source.GetPointsAttr().Get(), dtype=float)
            check(set(source.GetFaceVertexCountsAttr().Get()) == {3}, "USD triangles")
            faces = np.array(source.GetFaceVertexIndicesAttr().Get()).reshape(-1, 3)
            groups.append((points @ transform[:3, :3].T + transform[:3, 3], faces))
        parts[key] = join(*groups)
    check(
        len(parts) == 14 and "link_base" in parts,
        "expected pedestal, seven links and six fingers",
    )
    return parts


def camera_mesh():
    """Camera case and adapter in the palm coordinate frame."""
    xyz, faces = join(*(part.mesh for part in lens_model()))
    case = xyz @ WRIST_MOUNT.T + WRIST_EYE + 0.014 * WRIST_MOUNT[:, 2]
    return join((case, faces), *(part.mesh for part in wrist_adapter()))


def meshes(geometry):
    parts, mounts = {}, {}
    for key, (xyz, _) in usd_visuals().items():
        parts[key] = extreme_points(xyz)
        if key == "link_7":
            mounts.update(wrist_attachment(xyz))
        if key.startswith("link_finger_tip_"):
            j = int(key[-1]) - 1
            offset, quat = geometry["shoes"][j]
            local = (xyz - offset) @ matrix(quat)
            # Original fingertip vertices must lie inside the rubber backing,
            # clear of its rounded edges. A detached pad fails this test.
            depth = (geometry["half_size"] - abs(local)).min(axis=1).max()
            check(depth > geometry["bevel"], f"tread {j + 1} lacks backing")
            mounts[key] = round(1000 * float(depth), 4)
    parts["link_7"] = extreme_points(np.vstack((parts["link_7"], camera_mesh()[0])))
    for j in range(3):
        parts[f"pad_{j + 1}"] = SIGNS * geometry["half_size"]
    check(len(mounts) == 5, "expected three fingertips and two wrist mount interfaces")
    return parts, mounts


def chassis(parts):
    """Group the visible meshes by frame of attachment, including both sensor mounts."""
    yaw = turn_z(np.arctan2(-HEAD_TURN[1, 2], -HEAD_TURN[0, 2]))
    sensors = [
        extreme_points(vertices(_mast())),
        extreme_points(vertices(neck_model()) @ yaw.T + EYE),
        extreme_points(vertices(head_model()) @ HEAD_TURN.T + EYE),
    ]
    bases = [
        extreme_points(np.vstack([vertices(robot_model(i)), *sensors]))
        for i in range(len(ROBOTS))
    ]
    column = extreme_points(
        np.vstack([vertices(lift_model()), parts["link_base"] + (0, 0, ARM_MOUNT)])
    )
    return bases, sensors, column


def bounds(points, centre, axes):
    """World-axis intervals. Chunk the vertex projections for long timeout recordings."""
    box = np.empty((len(centre), 2, 3))
    for start in range(0, len(centre), 512):
        chunk = slice(start, start + 512)
        xyz = axes[chunk] @ points.T
        box[chunk, 0] = centre[chunk] + xyz.min(axis=2)
        box[chunk, 1] = centre[chunk] + xyz.max(axis=2)
    return box


def rig_clearance(frames, parts, geometry, hardware):
    """A positive interval gap on any axis certifies separation at that pose."""

    def gap(a, b):
        return np.maximum(a[:, 0] - b[:, 1], b[:, 0] - a[:, 1]).max(axis=1).min()

    bases, sensors, column = hardware
    robots, camera_gaps = [], []
    for i, base in enumerate(bases):
        q = np.array([f["q"][i] for f in frames])
        axes = spin(2, q[:, 2])
        origin = np.column_stack((q[:, :2], np.zeros(len(q))))
        mounts = [bounds(p, origin, axes) for p in sensors]
        body = bounds(base, origin, axes)
        origin[:, 2] = q[:, 3]
        boxes = [body, bounds(column, origin, axes)]
        for name, pose in joint_poses(q, geometry):
            link = bounds(parts[name], *pose)
            boxes.append(link)
            camera_gaps.extend(gap(link, m) for m in mounts)
        lower = np.minimum.reduce([b[:, 0] for b in boxes])
        upper = np.maximum.reduce([b[:, 1] for b in boxes])
        robots.append(np.stack((lower, upper), axis=1))
    pair = gap(*robots)
    check(min(pair, *camera_gaps) > 0, "robot or head-camera bounds overlap")
    return dict(
        between_robots_mm=round(1000 * float(pair), 3),
        arm_to_head_rig_mm=round(1000 * float(min(camera_gaps)), 3),
    )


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


def wrist_bounds(track, cameras, film, windows, parts, geometry):
    """Include approach and release. Project quartz and pad boxes into the native sensor.

    Framing tests camera bounds. See analysis.wrist_visibility for occlusion.
    Clearance uses the support planes and the tray aperture, including the bolt heads.
    """
    quartz = np.unique(vertices(gem(0)), axis=0)
    rim_top = vertices(reliquary(0))[:, 2].max()
    gaps, rest, borders, depths, rim = [], [], [], [], []
    count = 0
    for window in windows:
        i = GEMS.index(window["gem"])
        camera = cameras[window["camera"]]
        role = ROBOTS.index("jaco_" + window["camera"].removesuffix("_wrist"))
        frames = film[window["first_frame"] : window["last_frame"] + 1]
        count += len(frames)
        joints = np.array([f["q"][role] for f in frames])
        poses = dict(joint_poses(joints, geometry))
        origin, rotation = poses["link_7"]
        eye = origin + rotation @ camera["eye_m"]
        look = rotation @ camera["right_up_back_columns"]
        half = np.array([camera["width"], camera["height"]]) / 2
        focal = half[1] / np.tan(np.deg2rad(camera["vertical_fov_deg"]) / 2)
        body = np.array([f["bodies"][i] for f in frames])
        poses["quartz"] = (body[:, :3], matrix(body[:, 3:]))
        lift = window["event"] == "gem_lifted"
        support = PLINTH_Z if lift else BASIN_Z
        for name, (offset, axes) in poses.items():
            if name not in ("quartz", "link_7") and not name.startswith(
                ("link_finger", "pad")
            ):
                continue
            points = quartz if name == "quartz" else parts[name]
            xyz = offset[:, None, :] + points @ axes.transpose(0, 2, 1)
            bottom = xyz[:, :, 2].min(axis=1)
            if name == "quartz":
                check(bottom.min() >= support - 1e-4, "quartz below support")
                at_rest = bottom[:2] if lift else bottom[-4:]
                rest.append(abs(at_rest - support).max())
            else:
                gaps.append(bottom.min() - support)
            if not lift:
                # At each frame either the whole link clears the top of
                # the rim or its whole footprint fits inside the opening.
                centre = track.layout["stations"][BASINS[i]]
                side = BASIN - LIP - abs(xyz[:, :, :2] - centre).max(axis=(1, 2))
                rim.append(np.maximum(side, bottom - rim_top).min())
            if name == "quartz" or name.startswith("pad"):
                optical = (xyz - eye[:, None, :]) @ look
                depth = -optical[:, :, 2:]
                depths.append(depth.min())
                check(depth.min() > 0.010 and depth.max() < 100, "wrist depth clipping")
                projected = optical[:, :, :2] * focal / depth
                borders.append((half - abs(projected)).min())
    check(min(borders) > 0, "wrist crop")
    check(min(gaps) > 0 and (not rim or min(rim) > 0), "hand intersects fixture")
    check(max(rest) < 0.0001, "unsupported specimen")
    return dict(
        windows=len(windows),
        camera_frames=count,
        min_border_px=round(float(min(borders)), 3),
        min_depth_mm=round(float(min(depths)) * 1000, 3),
        hand_above_support_mm=round(float(min(gaps)) * 1000, 3),
        min_rim_clearance_mm=round(float(min(rim)) * 1000, 3) if rim else None,
        max_rest_offset_mm=round(float(max(rest)) * 1000, 5),
    )


def held_at_timeout(track, geometry):
    """Reconstruct the crystal foot in the moving hand at 20 Hz until timeout."""
    lifts = sequence(track.events, "gem_lifted")
    check(
        {e["gem"] for e in lifts} == set(GEMS[:2])
        and not sequence(track.events, "gem_released")
        and track.report["timed_out"],
        "unexpected blocked run",
    )
    for lift in lifts:
        i, role = GEMS.index(lift["gem"]), ROBOTS.index(lift["robot"])
        frames = [f for f in track.frames if f["t"] >= lift["t"]]
        check(
            all(lift["gem"] in f["three_finger"][lift["robot"]] for f in frames),
            "interrupted hold",
        )
        force = min(min(f["contacts"][i][pads(role)]) for f in frames)
        q = np.array([f["q"][role] for f in frames])
        foot = np.array([f["bodies"][i][:3] for f in frames])
        palm, rotation = dict(joint_poses(q, geometry))["link_7"]
        local = np.einsum("ij,ijk->ik", foot - palm, rotation)
        slip = np.linalg.norm(local - local[0], axis=1).max() * 1000
        check(slip < 3 and force > value("finger_contact"), "unstable hold")
        yield slip, force


def check_rushes(directory, geometry, parts, *, fine=False):
    """Check the stopped arms in all 16 local losses, including the long timeout."""
    ledger = "fine-controls.csv" if fine else "replay.csv"
    with (OUT / ledger).open(encoding="utf-8") as f:
        hashes = {
            int(r["seed"]): r["sha256"]
            for r in csv.DictReader(f)
            if r["condition"] == "lose"
        }
    check(set(hashes) == set(TASK["seeds"]), "incomplete rush receipts")
    gaps, surfaces, holds = [], [], []
    frames = samples = 0
    hz = 400 if fine else 200
    for seed, digest in hashes.items():
        path = directory / (f"lose-{seed}.json.gz" if fine else file_name("lose", seed))
        check(sha256(path) == digest, "unexpected rush recording")
        game = read(path)
        check(game["seed"] == seed and game["physics_dt"] == 1 / hz, "wrong rush")
        track = Track(game)
        holds.extend(held_at_timeout(track, geometry))
        q, stones = loaded(track, track.frames)
        frames += len(track.frames)
        samples += len(q)
        surfaces.append(check_patches(q, stones, geometry))
        separation(parts, q, stones, geometry)
        for role, bounds in blocked(track, track.frames, parts, geometry).items():
            gaps.extend((gap, seed, role, name) for name, gap in bounds.items())
    slips, forces = zip(*holds)
    print(
        f"{hz} Hz. At 20 Hz sampling, maximum slip {max(slips):.6f} mm, "
        f"weakest finger {min(forces):.3f} N."
    )
    gap, seed, role, name = min(gaps)
    print(
        f"{frames:,} rush frames. Minimum gate gap {gap} mm at seed {seed}, {role}/{name}."
    )
    offset = max(max(r["max_face_offset_mm"]) for r in surfaces)
    print(f"{samples:,} loaded specimens. Maximum face offset {offset} mm.")


def measure(rushes=None, fine_rushes=None):
    geometry = json.loads(REPORT.read_text())["geometry"]
    parts, mounts = meshes(geometry)
    hardware = chassis(parts)
    if rushes:
        check_rushes(rushes, geometry, parts)
    if fine_rushes:
        check_rushes(fine_rushes, geometry, parts, fine=True)
    report = {
        "pad_geometry_sha256": sha256(REPORT),
        "mount_depth_mm": mounts,
    }
    for key in ("win", "lose"):
        path = OUT / "games" / (key + "-0.json.gz")
        data = read(path)
        track = Track(data)
        report[key + "_sha256"] = sha256(path)
        edit = Edit(track)
        times = list(edit.times(FPS))
        film = [track.sample(t) for t, _ in times]
        windows = wrist_windows(track, edit, times)
        report[key + "_wrist"] = wrist_bounds(
            track, data["cameras"], film, windows, parts, geometry
        )
        for mode, frames in (("recording", track.frames), ("film", film)):
            q, stones = loaded(track, frames)
            proof = {
                "frames": len(frames),
                "rig_clearance": rig_clearance(frames, parts, geometry, hardware),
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
    parser.add_argument(
        "--rushes", type=Path, help="also check a folder of all 16 losses"
    )
    parser.add_argument(
        "--fine-rushes",
        type=Path,
        help="check the 400 Hz losses from analysis.fine_controls",
    )
    args = parser.parse_args()
    report = measure(args.rushes, args.fine_rushes)
    if args.write:
        OUTPUT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    else:
        check(
            report == json.loads(OUTPUT.read_text()), "clearance measurements changed"
        )

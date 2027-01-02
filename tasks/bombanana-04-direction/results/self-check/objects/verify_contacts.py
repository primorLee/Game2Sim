"""Approach the links on each over-limit ray using a sphere the size of A's probe.

The CSV inputs determine which assemblies need to be rescanned. The local and
whole-robot scans are independent. No trial is run or changed by these queries.
"""
import csv
from pathlib import Path
import sys

import mujoco as mj
import numpy as np

import verify_shapes as vs


def triangles(model, data, root, ids, physical):
    faces, indices = [], []
    for i in ids:
        local = vs.solid(model, i, physical)
        offset = data.geom_xpos[i] - data.xpos[root]
        world = local @ data.geom_xmat[i].reshape(3, 3).T
        faces.append(((world + offset) @ data.xmat[root].reshape(3, 3)) * 1000)
        indices.append(np.full(len(local), i, dtype=np.int32))
    return np.ascontiguousarray(np.vstack(faces).round(7)), np.concatenate(indices)


def measure(m, d, gauge, targets, origin, direction):
    """Signed sphere-to-collider distance in mm. Return the closest point on the collider."""
    # The box enclosing each geom is stored in its local coordinates.
    # Filter on the cylinder enclosing the entire approach line.
    rotations = d.geom_xmat[targets].reshape(-1, 3, 3)
    centers = d.geom_xpos[targets] + np.einsum("nij,nj->ni", rotations, m.geom_aabb[targets, :3])
    offsets = centers - origin
    radial = offsets - (offsets @ direction)[:, None] * direction
    radius = m.geom_size[gauge, 0]
    limits = np.linalg.norm(m.geom_aabb[targets, 3:], axis=1) + radius + .00001
    selected = targets[np.linalg.norm(radial, axis=1) <= limits]
    if not len(selected):
        return None
    start = np.max(offsets @ direction + limits) + .002
    end = np.min(offsets @ direction - limits) - .002
    t = start
    for _ in range(500):
        d.geom_xpos[gauge] = origin + t * direction
        delta, j = min((mj.mj_geomDistance(m, d, gauge, i, 10., None), i) for i in selected)
        if delta < .000005:
            segment = np.empty(6)
            mj.mj_geomDistance(m, d, gauge, j, 10., segment)
            return t * 1000, segment[3:], j, delta * 1000
        t -= delta * .85
        if t < end:
            return None
    raise RuntimeError("Sphere approach did not converge")


def visible_depth(nearest, triangles, p, axis, radius):
    """Independently approach the visible surfaces along the same ray, in mm."""
    k = abs(int(axis)) - 1
    direction = np.eye(3)[k] * np.sign(axis)
    subset = np.ones(len(triangles), bool)
    for j in range(3):
        if j == k:
            continue
        subset &= triangles[:, :, j].min(axis=1) <= p[j] + radius
        subset &= triangles[:, :, j].max(axis=1) >= p[j] - radius
    zone = np.ascontiguousarray(triangles[subset])
    if not len(zone):
        return None
    axial = (zone[:, :, k] - p[k]) * np.sign(axis)
    depth, end = axial.max() + radius + 2, axial.min() - radius - 2
    for _ in range(500):
        q = np.ascontiguousarray(p + direction * depth)
        gap = nearest(zone.ctypes.data, len(zone), q.ctypes.data) - radius
        if gap < .005:
            return depth
        depth -= .85 * gap
        if depth < end:
            return None
    raise RuntimeError("Visible surface approach did not converge")


def inspect(m, d, mode, row, f, nearest):
    root = int(row["root"])
    name = row["assembly"]
    pitch = float(row["pitch_mm"])
    if mode == "assembled":
        group = [i for i, (body, _) in enumerate(vs.groups(m)) if body.startswith(name[:2])]
    else:
        group = [i for i, key in enumerate(vs.groups(m)) if key == (name, root)]
    groups = mj.MjvOption().geomgroup
    visible = [i for i in group if groups[m.geom_group[i]] and m.geom_rgba[i, 3] > 0]
    active = np.array([i for i in group if vs.contact(m, i)])
    v, vi = triangles(m, d, root, visible, False)
    c, ci = triangles(m, d, root, active, True)
    # If a local gauge still exceeds 10 mm, restore all adjacent links at
    # reset and reapproach on the same ray in the local coordinate frame.
    full = [i for i, (body, _) in enumerate(vs.groups(m)) if body.startswith(name[:2])]
    active_full = np.array([i for i in full if vs.contact(m, i)])
    visible_full = [i for i in full if groups[m.geom_group[i]] and m.geom_rgba[i, 3] > 0]
    full_triangles = None
    rotation = d.xmat[root].reshape(3, 3)
    gauge = m.geom("fruit_0_bud").id
    assert gauge not in group
    radius = m.geom_size[gauge, 0] * 1000
    for label, source, target, ids in (("v2c", v, c, vi), ("c2v", c, v, ci)):
        if not int(row[label + "_over10"]):
            continue
        hits = vs.query(f, source, target, ids, pitch)
        suspect = hits[hits[:, 1] > 10.0001]
        assert len(suspect) == int(row[label + "_over10"])
        for g, gap, x, y, z, axis in suspect:
            p = np.array((x, y, z))
            point = d.xpos[root] + rotation @ (p * .001)
            direction = rotation[:, abs(int(axis)) - 1] * np.sign(axis)
            result = measure(m, d, gauge, active, point, direction)
            assert result is not None
            depth, contact, j, error = result
            position = np.ascontiguousarray((contact - d.xpos[root]) @ rotation * 1000)
            distance = nearest(v.ctypes.data, len(v), position.ctypes.data)
            visual = visible_depth(nearest, v, p, axis, radius)
            other = ["", ""]
            if mode == "shapes" and distance > 10.0001:
                if full_triangles is None:
                    full_triangles = triangles(m, d, root, visible_full, False)[0]
                other_result = measure(m, d, gauge, active_full, point, direction)
                assert other_result is not None
                _, other_contact, h, _ = other_result
                pos = np.ascontiguousarray((other_contact - d.xpos[root]) @ rotation * 1000)
                separation = nearest(full_triangles.ctypes.data, len(full_triangles), pos.ctypes.data)
                other = [m.geom(h).name, round(separation, 3)]
            yield [row["team"], mode, name, label, m.geom(int(g)).name, round(gap, 3),
                   " ".join(f"{u:.3f}" for u in p), int(axis), m.geom(j).name,
                   round(depth, 3), round(distance, 3), round(error, 4),
                   round(depth - visual, 3) if visual is not None else "miss", *other]


def main():
    f, nearest = vs.build(), vs.build(True)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("team scan assembly direction source_geom raw_gap_mm ray_origin_mm "
                     "approach_from first_collider sphere_offset_mm contact_to_visible_mm "
                     "solver_gap_mm axial_depth_delta_mm whole_first_collider whole_gap_mm".split())
    folder = Path(__file__).resolve().parent
    for task in sys.argv[1:]:
        team, m, d = vs.load(Path(task))
        tip_ids = [i for i in range(m.ngeom) if m.geom(i).name.startswith("A_tip_")]
        assert len(tip_ids) == 2
        mount = m.geom("probe_ferrule").id
        probe = m.geom("A_probe").id
        joins = [mj.mj_geomDistance(m, d, mount, i, 1., None) * 1000 for i in [probe, *tip_ids]]
        print(team, "signed mm from ferrule to probe and each A tip",
              *(round(v, 4) for v in joins), file=sys.stderr)
        assert max(joins) < 0
        # Reuse one sphere in disposable data, reducing it to the sensor tip
        # radius. Query this sphere directly, without stepping the model.
        gauge = m.geom("fruit_0_bud").id
        m.geom_size[gauge, 0] = m.geom("A_probe").size[0]
        assert abs(m.geom_size[gauge, 0] - .0025) < 1e-9
        for scan in ("assembled", "shapes"):
            with (folder / f"{scan}.csv").open() as stream:
                for row in csv.DictReader(stream):
                    if row["team"] != team or not row["assembly"].startswith(("A_", "B_", "C_")):
                        continue
                    if int(row["v2c_over10"]) + int(row["c2v_over10"]):
                        writer.writerows(inspect(m, d, scan, row, f, nearest))
                        sys.stdout.flush()


if __name__ == "__main__":
    main()

"""Compare visible and contact surfaces on the compiled seed-zero teams.

Usage: python -B verify_shapes.py tasks/bombanana-04-direction* > shapes.csv
Needs the task dependencies, surface.cpp and a C++17 compiler (c++).
"""
import argparse
import csv
import ctypes as ct
from hashlib import sha256
import importlib.util
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import mujoco as mj
import numpy as np

G = mj.mjtGeom


def load(path):
    team = json.loads((path / "task.json").read_text())["arm_model"]
    name = "disjoint_" + team
    spec = importlib.util.spec_from_file_location(name, path.resolve() / "env" / "__init__.py")
    sys.modules[name] = package = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(package)
    sim = importlib.import_module(name + ".runtime").Run(team, 0, "win", record=False)
    return team, sim.m, sim.d


def solid(m, g, collision):
    """Local triangles in metres. Mesh hull indices come from MuJoCo's compiled graph."""
    kind = G(m.geom_type[g])
    size = m.geom_size[g]
    if kind == G.mjGEOM_MESH:
        k = m.geom_dataid[g]
        v = m.mesh_vertadr[k]
        vertices = m.mesh_vert[v:v + m.mesh_vertnum[k]]
        if not collision:
            f = m.mesh_faceadr[k]
            return vertices[m.mesh_face[f:f + m.mesh_facenum[k]]]
        i = m.mesh_graphadr[k]
        assert i >= 0
        nv, nf = m.mesh_graph[i:i + 2]
        # Two sizes, vertex offsets, vertex ids, adjacency (one delimiter per
        # vertex, two entries per edge), then triangle vertex ids.
        j = i + 2 + nv * 3 + nf * 3
        faces = m.mesh_graph[j:j + 3 * nf].reshape(-1, 3)
        ids = m.mesh_graph[i + 2 + nv:i + 2 + 2 * nv]
        assert np.array_equal(np.unique(faces), np.sort(ids))
        assert 0 <= ids.min() <= ids.max() < len(vertices)
        return vertices[faces]
    if kind == G.mjGEOM_BOX:
        v = np.array(list(itertools.product((-1, 1), repeat=3))) * size
        quads = np.array([[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4],
                          [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]])
        return v[quads[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)]
    n = 64
    r, h = size[:2]
    if kind == G.mjGEOM_CYLINDER:
        radii, z = np.array([0, r, r, 0]), np.array([-h, -h, h, h])
    else:
        assert kind in (G.mjGEOM_SPHERE, G.mjGEOM_CAPSULE, G.mjGEOM_ELLIPSOID)
        a = np.linspace(0, np.pi/2, n//4+1)
        lat = np.r_[-a[::-1], a]
        radii = r*np.cos(lat)
        z = r*np.sin(lat)
        if kind == G.mjGEOM_CAPSULE:
            z += np.repeat([-h, h], len(a))
    t = 2*np.pi*np.arange(n)/n
    v = np.stack((np.outer(radii, np.cos(t)), np.outer(radii, np.sin(t)),
                  np.repeat(z[:, None], n, axis=1)), axis=-1)
    if kind == G.mjGEOM_ELLIPSOID:
        v *= size/r
    b = np.roll(v, 1, axis=1)
    return np.vstack([np.stack(seq, axis=2).reshape(-1, 3, 3) for seq in
                      [(v[:-1], v[1:], b[:-1]), (b[:-1], b[1:], v[1:])]])


def groups(m):
    """Restrict comparisons to one rigid assembly. Split world into local fixtures."""
    for g in range(m.ngeom):
        b = m.geom_bodyid[g]
        w = m.body_weldid[b]
        if b:
            root = w or b
            yield m.body(root).name, root
        else:
            name = m.geom(g).name
            x, y, z = m.geom_pos[g]
            if name.startswith("van_bench_") or name == "worktop":
                yield "bench", 0
            elif name == "riser" or (abs(y - .802) < .0001 and abs(z + .6181) < .0001):
                yield "riser", 0
            elif .33 <= x <= .45 and .18 <= abs(y) <= .36 and z > 0:
                yield "ledges", 0
            elif abs(x) < .27 and abs(y) < .2 and z >= 0:
                yield "deck_and_case", 0
            else:
                yield "fixed_other", 0


def contact(m, g):
    """Check bit compatibility and exclusions against a different robot's hand."""
    b = int(m.geom_bodyid[g])
    w = m.body_weldid[b]
    for h in (m.geom("A_probe").id, m.geom("cue_marker").id):
        c = int(m.geom_bodyid[h])
        v = m.body_weldid[c]
        if w == v or (min(b, c) << 16) + max(b, c) in m.exclude_signature:
            continue
        if w and v and (m.body_weldid[m.body_parentid[w]] == v or m.body_weldid[m.body_parentid[v]] == w):
            continue
        if m.geom_contype[g] & m.geom_conaffinity[h] or m.geom_contype[h] & m.geom_conaffinity[g]:
            return True
    return False


def build(nearest=False):
    with tempfile.TemporaryDirectory() as temp:
        lib = Path(temp) / "surface.so"
        subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "-O3", "-shared", "-fPIC",
                        str(Path(__file__).with_name("surface.cpp")), "-o", str(lib)], check=True)
        routines = ct.CDLL(str(lib))
        p, i = ct.c_void_p, ct.c_int
        if nearest:
            f = routines.distance_mm
            f.argtypes = [p, i, p]
            f.restype = ct.c_double
            return f
        f = routines.compare
        f.argtypes = [p, i, p, i, p, i, i, i, p, ct.c_double, p]
        f.restype = None
        return f


def query(f, source, target, ids, pitch):
    """Return samples in millimetres. Both sides of all three axes, no backface culling."""
    lo = source.min(axis=(0, 1))
    hi = source.max(axis=(0, 1))
    dims = np.maximum(1, np.ceil((hi-lo)/pitch).astype(int))
    base = .5 * (hi + lo - (dims-1)*pitch)
    result = []
    for z in range(3):
        nx, ny = dims[(z+1)%3], dims[(z+2)%3]
        out = np.full((2*nx*ny, 6), -1.)
        f(source.ctypes.data, len(source), target.ctypes.data, len(target),
          ids.ctypes.data, z, nx, ny, base.ctypes.data, pitch, out.ctypes.data)
        result.append(out[out[:, 0]>=0])
    return np.vstack(result)


def compare(f, m, d, root, geoms, visible, active, pitch, cache, end=None):
    def surface(collision):
        faces, indices = [], []
        for local, g in enumerate(geoms):
            if not (active[g] if collision else visible[g]):
                continue
            mesh = solid(m, g, collision)
            x = d.geom_xpos[g] - d.xpos[root]
            r = d.geom_xmat[g].reshape(3, 3)
            faces.append(((mesh @ r.T + x) @ d.xmat[root].reshape(3, 3))*1000)
            indices.append(np.full(len(mesh), local, dtype=np.int32))
        faces = np.ascontiguousarray(np.vstack(faces).round(7))
        faces[faces == 0] = 0.0  # Normalise signed zero for duplicate bodies.
        return faces, np.concatenate(indices)
    v, vi = surface(False)
    c, ci = surface(True)
    key = (pitch, end, *(sha256(x).digest() for x in (v, vi, c, ci)))
    if key not in cache:
        result = []
        for src, dst, ids in [(v, c, vi), (c, v, ci)]:
            a = query(f, src, dst, ids, pitch)
            if end is not None:
                a = a[a[:, 4] >= end]
            gaps = a[:, 1]
            i, maximum, x, y, z, axis = a[np.argmax(gaps)]
            result.append([len(a), len(np.unique(a[:, 0])), f"{np.percentile(gaps, 99):.3f}",
                           f"{maximum:.3f}", int(i), f"{x:.2f} {y:.2f} {z:.2f}",
                           int(np.count_nonzero(gaps>10.0001))])
        cache[key] = result
    for row in cache[key]:
        g = geoms[row[4]]
        yield [*row[:4], m.geom(g).name or f"#{g}", *row[5:]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="+", type=Path)
    parser.add_argument("--tips", action="store_true", help="supplemental checks on fingers, pads and wrist fittings")
    parser.add_argument("--assembled", action="store_true", help="supplemental reset-pose scan of whole robots")
    parser.add_argument("--pitch", type=float, default=1.5, help="nominal sample pitch in mm")
    args = parser.parse_args()
    assert args.pitch > 0 and not (args.assembled and args.tips)
    f, cache = build(), {}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("team assembly root shared_primitive shared_mesh visual_only contact_only pitch_mm".split()
                    + [f"{side}_{field}" for side in ("v2c", "c2v") for field in
                       ("samples","hit_geoms","p99_mm","max_mm","worst_geom","point_mm","over10")])
    for task in args.tasks:
        team, m, d = load(task)
        assert not m.npair and not np.any(m.geom_margin) and not np.any(m.geom_gap)
        assert np.all(m.mat_rgba[:, 3] == 1)
        visible = (mj.MjvOption().geomgroup[m.geom_group] > 0) & (m.geom_rgba[:, 3] > 0)
        active = np.array([contact(m, g) for g in range(m.ngeom)])
        assert np.array_equal(active, (m.geom_contype | m.geom_conaffinity) != 0)
        by_name = {}
        for g, key in enumerate(groups(m)):
            if args.tips:
                b = m.geom_bodyid[g]
                name, body = m.geom(g).name, m.body(b).name
                if body.startswith(("A_", "B_", "C_")) and (
                    body.endswith(("_left_finger", "_right_finger")) or "rubber_tip" in body):
                    key = (body, b)
                elif body.endswith("_robotiq") and (name.endswith(("shape_48", "shape_54"))
                        or "_tip_" in name or (m.geom_type[g] == G.mjGEOM_MESH
                        and m.mesh(m.geom_dataid[g]).name.endswith("_pad"))):
                    key = (body + "_pads", b)
                elif name in ("probe_ferrule", "A_probe", "cue_marker", "muteBadge", "B_tag_mount", "C_badge_mount") or name.startswith(("B_headgear_", "signal_", "C_torso_link_trim_")):
                    key = (name, b)
                else:
                    continue
            elif args.assembled:
                if not key[0].startswith(("A_", "B_", "C_")):
                    continue
                key = (key[0][0] + "_assembled", 0)
            by_name.setdefault(key, []).append(g)
        print(team, m.ngeom, "neither", np.flatnonzero(~visible & ~active), file=sys.stderr)
        for (label, root), geoms in by_name.items():
            v, c = visible[geoms], active[geoms]
            mesh = m.geom_type[geoms] == G.mjGEOM_MESH
            counts = [sum(v & c & ~mesh), sum(v & c & mesh), sum(v & ~c), sum(~v & c)]
            row = [team, label, root, *counts]
            if not any(counts[1:]):
                writer.writerow(row + [0] + [0, 0, 0, 0, "", "", 0]*2)
                continue
            if args.tips:
                pitch = min(args.pitch, .2)
            elif args.assembled:
                pitch = args.pitch
            elif label.startswith("curtain_"):
                pitch = min(args.pitch, .4)
            elif label.startswith("fruit_"):
                pitch = min(args.pitch, .2)
            elif label == "bench":
                pitch = max(args.pitch, 4.)
            else:
                fine = label.startswith(("fruit_", "plunger", "slide", "key_", "handle")) or any(
                    "tip" in m.geom(g).name for g in geoms)
                pitch = min(args.pitch, .5 if fine else 1.5)
            stats = compare(f, m, d, root, geoms, visible, active, pitch, cache)
            writer.writerow(row + [pitch] + sum(stats, []))
            if args.tips:
                # Distal band starts at the base of each named tip box in finger coordinates.
                ends = [m.geom_pos[g, 2]-m.geom_size[g, 2] for g in geoms if "_tip_" in m.geom(g).name]
                if ends:
                    stats = compare(f, m, d, root, geoms, visible, active, pitch, cache, min(ends)*1000)
                    writer.writerow([team, label+"_distal", root, *counts, pitch] + sum(stats, []))
            sys.stdout.flush()


if __name__ == "__main__":
    main()

"""Blender 4.5.3. Probe the exported display layer against contact dimensions.

Launch with --background --factory-startup --python-exit-code 1 --python
assets/check_surface.py. This checks ordinary working patches, not bevels
at extreme corners, robot meshes, structural trim or visual scenery.
"""

import bpy
import gzip
from math import sqrt
from mathutils.bvhtree import BVHTree
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
with TemporaryDirectory() as tmp:
    source = Path(tmp) / "hold.usdc"
    source.write_bytes(gzip.decompress((HERE / "hold.usdc.gz").read_bytes()))
    bpy.ops.wm.usd_import(filepath=str(source), import_materials=False)
bpy.context.view_layer.update()


def surface(key):
    parent = bpy.data.objects[key]
    points = []
    polygons = []
    for obj in parent.children_recursive:
        if obj.type != "MESH":
            continue
        rel = parent.matrix_world.inverted() @ obj.matrix_world
        shift = len(points)
        points.extend((rel @ v.co) for v in obj.data.vertices)
        polygons.extend(tuple(shift + v for v in p.vertices) for p in obj.data.polygons)
    if not points:
        raise ValueError("empty mesh " + key)
    return BVHTree.FromPolygons(points, polygons)


def measure(mesh, draw):
    delta = []
    for _ in range(1200):
        y, z, target = draw()
        p, normal, idx, distance = mesh.ray_cast((-0.50, y, z), (1.0, 0.0, 0.0), 1.0)
        if p is None:
            raise ValueError("missing display surface")
        delta.append(1000 * (target - p.x))
    delta.sort()
    return dict(
        count=len(delta),
        max_visual_miss_mm=round(max(0.0, -min(delta)), 5),
        max_trim_mm=round(max(0.0, max(delta)), 5),
        median_abs_mm=round(sorted(map(abs, delta))[600], 5),
        over_3mm=sum(abs(v) > 3.0 for v in delta),
        over_10mm=sum(abs(v) > 10 for v in delta),
    )


rng = Random(30071)


def board():
    # Both 625 x 227 x 47 mm planks. Inset to exclude end straps.
    return (rng.uniform(-0.248, 0.248), rng.uniform(-0.104, 0.104), -0.047 / 2)


def pad():
    return (
        rng.choice([-1, 1]) * rng.uniform(0.125, 0.293),
        rng.uniform(0.157, 0.223),
        -0.16 - 0.06 / 2,
    )


def peg():
    y = rng.choice([-1, 1]) * rng.uniform(0.326, 0.444)
    dz = rng.uniform(-0.018, 0.018)
    return y, 0.19 + dz, -0.16 - sqrt(0.026**2 - dz**2)


bucket = surface("pail")
rows = dict(
    near=measure(surface("near"), board),
    far=measure(surface("far"), board),
    pad=measure(bucket, pad),
    peg=measure(bucket, peg),
)
print("PROBES", json.dumps(rows))
(HERE.parent / "results" / "surface.json").write_text(json.dumps(rows, indent=2) + "\n")
if any(r["over_10mm"] for r in rows.values()):
    raise ValueError("contact and visible surface differ by over 10 mm")

"""Build the original bilge workshop and its moving assemblies in Blender 4.5."""

from pathlib import Path
import gzip
from tempfile import NamedTemporaryFile
from math import pi, sin, cos, radians, sqrt
from collections import defaultdict
from random import Random
import bpy
from mathutils import Euler, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
rng = Random(701)
colors = {}
parents = {}
geometry = defaultdict(lambda: [[], []])


def paint(name, c, metal=0.0, rough=0.53, emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emission:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emission
    m.diffuse_color = (*c, 1)
    colors[name] = m


for name, c, metal, rough in [
    ("oak", (0.52, 0.31, 0.16), 0, 0.61),
    ("deck", (0.26, 0.17, 0.12), 0, 0.46),
    ("timber", (0.37, 0.2, 0.125), 0, 0.53),
    ("beech", (0.34, 0.18, 0.075), 0, 0.66),
    ("tar", (0.017, 0.023, 0.025), 0.15, 0.78),
    ("ink", (0.009, 0.019, 0.024), 0.06, 0.43),
    ("brass", (0.68, 0.345, 0.081), 0.79, 0.29),
    ("bright", (0.91, 0.582, 0.191), 0.7, 0.26),
    ("bronze", (0.315, 0.138, 0.044), 0.69, 0.37),
    ("copper", (0.532, 0.187, 0.070), 0.72, 0.31),
    ("blue", (0.028, 0.182, 0.218), 0.36, 0.38),
    ("verdigris", (0.085, 0.285, 0.244), 0.48, 0.43),
    ("jade", (0.007, 0.083, 0.092), 0.36, 0.44),
    ("iron", (0.047, 0.065, 0.078), 0.67, 0.42),
    ("steel", (0.26, 0.32, 0.35), 0.86, 0.26),
    ("rope", (0.44, 0.279, 0.122), 0, 0.93),
    ("rust", (0.144, 0.052, 0.019), 0.2, 0.82),
    ("cream", (0.795, 0.715, 0.480), 0, 0.51),
    ("red", (0.64, 0.057, 0.01), 0.18, 0.40),
    ("amber", (0.95, 0.282, 0.017), 0.25, 0.42),
    ("ivory", (0.923, 0.850, 0.695), 0.02, 0.43),
    ("rubber", (0.026, 0.031, 0.033), 0, 0.53),
    ("bluegray", (0.097, 0.165, 0.174), 0.35, 0.45),
]:
    paint(name, c, metal, rough)
for name, c, e in [
    ("wick", (1.0, 0.52, 0.133), 9.0),
    ("glass", (1.0, 0.37, 0.068), 3.0),
    ("foam", (0.23, 0.76, 0.94), 1.1),
    ("signal", (0.1, 1.0, 0.47), 4.0),
    ("live", (1.0, 0.114, 0.015), 3.0),
    ("sky", (0.285, 0.60, 0.82), 2.8),
    ("shoal", (0.033, 0.21, 0.22), 1.3),
]:
    paint(name, c, emission=e)
scale = {"oak": 1.93, "deck": 1.90, "timber": 1.86}
for key, name in [
    ("oak", "wood_planks"),
    ("deck", "old_planks_02"),
    ("timber", "weathered_brown_planks"),
]:
    m = colors[key]
    nodes = m.node_tree.nodes
    links = m.node_tree.links
    base = nodes.get("Principled BSDF")
    for tag, slot in [("diff", "Base Color"), ("rough", "Roughness"), ("nor_gl", "Normal")]:
        tex = nodes.new("ShaderNodeTexImage")
        file = Path(__file__).resolve().parent / "textures" / f"{name}_{tag}_1k.jpg"
        tex.image = bpy.data.images.load(str(file))
        if tag != "diff":
            tex.image.colorspace_settings.name = "Non-Color"
        channel = tex.outputs["Color"]
        if tag == "nor_gl":
            normal = nodes.new("ShaderNodeNormalMap")
            links.new(channel, normal.inputs["Color"])
            channel = normal.outputs["Normal"]
        links.new(channel, base.inputs[slot])


def parent(name):
    global part
    part = name
    p = bpy.data.objects.new(name, None)
    scene.collection.objects.link(p)
    parents[name] = p


def element(pos, verts, faces, color, bevel=0.0, rot=None):
    v, f = geometry[(part, color, bevel)]
    start = len(v)
    if rot is not None:
        verts = [rot @ Vector(x) for x in verts]
    v.extend((pos[0] + x, pos[1] + y, pos[2] + z) for x, y, z in verts)
    f.extend(tuple(k + start for k in face) for face in faces)


def box(x, y, z, l, w, h, c, bevel=0.0, angle=0.0, rot=None):
    if angle:
        rot = Euler((0, 0, angle)).to_matrix()
    v = [
        (a * l / 2, b * w / 2, d * h / 2)
        for d in (-1, 1)
        for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    element((x, y, z), v, f, c, bevel, rot)


def rod(a, b, r, c, n=10):
    d = Vector(b) - Vector(a)
    mid = (Vector(a) + Vector(b)) * 0.5
    v = [
        (r * cos(2 * pi * j / n), r * sin(2 * pi * j / n), s * d.length * 0.5)
        for s in (-1, 1)
        for j in range(n)
    ]
    faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
    faces.extend((j, (j + 1) % n, n + (j + 1) % n, j + n) for j in range(n))
    element(mid, v, faces, c, rot=d.to_track_quat("Z", "Y").to_matrix())


def label(txt, pos, size, c, rot=(0.0, 0.0, -pi / 2)):
    curve = bpy.data.curves.new("stencil", "FONT")
    curve.body = txt
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = size
    curve.extrude = 0.0003
    curve.resolution_u = 3
    obj = bpy.data.objects.new("mark", curve)
    scene.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = rot
    obj.parent = parents[part]
    obj.data.materials.append(colors[c])
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    bpy.context.object.select_set(False)


def tube(path, r, c, n=8, loop=False):
    # Parallel-transport rings along a rope, a hose or a trim strip.
    pts = list(map(Vector, path))
    v, f = [], []
    h = None
    for i, p in enumerate(pts):
        a = pts[(i - 1) % len(pts)] if loop or i else pts[0]
        b = pts[(i + 1) % len(pts)] if loop or i + 1 < len(pts) else pts[-1]
        t = (b - a).normalized()
        if h is None:
            h = t.orthogonal()
        h = (h - h.dot(t) * t).normalized()
        g = t.cross(h)
        v.extend(
            tuple(p + r * (cos(2 * pi * j / n) * h + sin(2 * pi * j / n) * g)) for j in range(n)
        )
        if i or loop:
            u = ((i - 1) % len(pts)) * n
            q = i * n
            f.extend((u + j, u + (j + 1) % n, q + (j + 1) % n, q + j) for j in range(n))
    element((0, 0, 0), v, f, c)


def ring(center, R, r, c, axis=0, count=28, n=7):
    p = Vector(center)

    def point(a):
        d = Vector((0.0, 0.0, 0.0))
        d[(axis + 1) % 3] = R * cos(a)
        d[(axis + 2) % 3] = R * sin(a)
        return p + d

    tube([point(i * 2 * pi / count) for i in range(count)], r, c, n, True)


def face(t, x, y, z, h, c):
    label(t, (x, y, z), h, c, (pi / 2, 0, -pi / 2))


def disk(x, y, z, r, h, c, n=32):
    rod((x - h / 2, y, z), (x + h / 2, y, z), r, c, n)


def bolt(x, y, z, r=0.008, c="steel"):
    disk(x, y, z, r, 0.006, c, 6)


def brace(x, y, z, span, w, d, theta, c):
    box(x, y, z, d, span, w, c, min(0.003, w * 0.16), rot=Euler((theta, 0, 0)).to_matrix())


def gauge(x, y, z, size):
    disk(x + 0.01, y, z, size + 0.028, 0.046, "iron", 52)
    disk(x - 0.014, y, z, size + 0.015, 0.024, "brass", 52)
    disk(x - 0.029, y, z, size, 0.009, "cream", 52)
    ring((x - 0.036, y, z), size, 0.006, "bright", count=56)
    for i in range(21):
        a = radians(-116 + 11.6 * i)
        b = 0.09 if i % 5 else 0.18
        rod(
            (x - 0.035, y - size * (0.944 - b) * sin(a), z + size * (0.944 - b) * cos(a)),
            (x - 0.035, y - size * 0.944 * sin(a), z + size * 0.944 * cos(a)),
            0.0025 if i % 5 else 0.004,
            "ink" if i < 16 else "red",
            5,
        )
    disk(x - 0.049, y, z, 0.017, 0.012, "iron")
    bolt(x - 0.058, y, z, 0.010, "bright")


def lantern(x, y, z):
    # A hooded slatted cage, attached to a wall bracket.
    rod((x, y, z + 0.166), (x + 0.21, y, z + 0.166), 0.021, "iron", 12)
    rod((x, y, z + 0.012), (x, y, z + 0.166), 0.021, "brass", 12)
    rod((x, y, z - 0.086), (x, y, z + 0.086), 0.061, "wick", 16)
    for h, r in [(-0.112, 0.072), (-0.098, 0.083), (0.092, 0.086), (0.106, 0.080), (0.128, 0.05)]:
        rod((x, y, z + h - 0.009), (x, y, z + h + 0.009), r, "bronze", 20)
        ring((x, y, z + h), r, 0.004, "bright", 2)
    for j in range(8):
        dx, dy = 0.070 * cos(j * pi / 4), 0.070 * sin(j * pi / 4)
        rod((x + dx, y + dy, z - 0.105), (x + dx, y + dy, z + 0.104), 0.005, "brass", 6)


# All coordinates in metres, Z up. The deck, overhead and portlights are
# grouped separately so that every timeline can reuse this single stage.
for side in ("near", "far"):
    parent(side)
    # Actual scored plank is .625 x .227 x .047 and travels on two guides.
    box(0, 0, 0, 0.047, 0.625, 0.227, "oak", 0.005)
    for j in (-1, 1):
        box(-0.0245, j * 0.280, 0, 0.0038, 0.042, 0.224, "bronze", 0.002)
        box(-0.026, j * 0.280, 0, 0.002, 0.025, 0.221, "brass", 0.001)
        for h in (-0.081, 0.081):
            bolt(-0.027, j * 0.28, h, 0.009, "iron")
        for a in range(4):
            brace(-0.025, j * (0.156 + a * 0.021), 0.064, 0.042, 0.009, 0.002, j * 0.92, "cream")
            brace(-0.025, j * (0.156 + a * 0.021), -0.064, 0.042, 0.009, 0.002, j * 0.92, "cream")
        rod((0, j * 0.240, -0.008), (0.175, j * 0.240, -0.008), 0.017, "steel", 14)
    # Square centred brass repair patch, the wood is exposed at either grip.
    ring((-0.024, 0, 0), 0.060, 0.0025, "bronze", count=36)
    for u in (-1, 1):
        brace(-0.0255, 0, 0, 0.092, 0.016, 0.002, u * 0.67, "bronze")
    for i in range(17):
        a = rng.uniform(-0.23, 0.23)
        h = rng.uniform(-0.092, 0.092)
        box(-0.0237, a, h, 0.0005, rng.uniform(0.015, 0.067), 0.0008, "beech")

    parent(side + "Frame")
    box(0.214, 0, -0.17, 0.058, 0.848, 1.18, "timber", 0.011)
    box(0.171, 0, -0.10, 0.033, 0.731, 0.603, "iron", 0.012)
    box(0.151, 0, -0.08, 0.013, 0.659, 0.545, "jade", 0.006)
    for a in (-1, 1):
        y = a * 0.366
        box(0.101, y, -0.13, 0.121, 0.069, 0.628, "blue", 0.008)
        box(0.036, y, -0.13, 0.014, 0.033, 0.631, "brass", 0.004)
        box(0.095, y, 0, 0.139, 0.083, 0.197, "iron", 0.006)
        box(0.024, y, 0, 0.006, 0.064, 0.172, "bronze", 0.003)
        for z in (-0.34, -0.063, 0.063, 0.145):
            bolt(0.015, y, z, 0.011)
        disk(0.119, a * 0.24, -0.008, 0.036, 0.071, "iron")
        disk(0.086, a * 0.24, -0.008, 0.027, 0.015, "brass")
        box(0.088, y, -0.512, 0.132, 0.081, 0.164, "timber", 0.008)
        rod((0.125, a * 0.318, -0.39), (0.14, a * 0.318, -0.70), 0.028, "copper", 14)
        for h in (-0.42, -0.63):
            ring((0.13, a * 0.318, h), 0.029, 0.005, "brass", 2)
    box(0.146, 0, 0.257, 0.104, 0.848, 0.093, "timber", 0.006)
    box(0.147, 0, -0.430, 0.134, 0.835, 0.056, "timber", 0.007)
    box(0.103, 0, -0.611, 0.222, 0.769, 0.051, "iron", 0.006)
    for a in range(17):
        box(0.054, -0.336 + a * 0.042, -0.597, 0.163, 0.010, 0.034, "steel", 0.002)
    for a in (-1, 1):
        brace(0.189, a * 0.234, 0.428, 0.32, 0.069, 0.056, 0.78 * a, "beech")
    box(0.183, 0, 0.434, 0.125, 0.315, 0.334, "blue", 0.021)
    gauge(0.101, 0, 0.455, 0.117)
    face("INLET", 0.063, 0, 0.404, 0.025, "ink")
    box(0.082, 0.255, 0.243, 0.034, 0.198, 0.064, "jade", 0.003)
    face("01   /   A" if side == "near" else "02   /   B", 0.063, 0.255, 0.243, 0.038, "cream")
    box(0.082, -0.255, 0.243, 0.034, 0.215, 0.064, "bronze", 0.003)
    face("HOLD", 0.063, -0.255, 0.243, 0.036, "cream")
    for a in (-1, 1):
        disk(0.035, 0.355 * a, 0.245, 0.035, 0.03, "brass")
    # Irregular break in the lower hull, a real plank slides in front.
    for i in range(9):
        brace(
            0.125,
            -0.177 + 0.044 * i,
            -0.150 + rng.uniform(-0.035, 0.035),
            0.11,
            rng.uniform(0.021, 0.064),
            0.031,
            rng.uniform(-1.0, 0.3),
            "tar",
        )
    parent(side + "Needle")
    rod((0, 0, 0), (0, 0, 0.091), 0.0065, "red", 6)
    rod((0, 0, -0.019), (0, 0, 0.024), 0.009, "red", 6)
    parent(side + "Jet")
    # Scaled cosmetic streams below the gap. They have no collisions.
    for i in range(12):
        y = rng.uniform(-0.092, 0.092)
        x = rng.uniform(0.086, 0.155)
        path = []
        for j in range(10):
            f = j / 9
            path.append((0.143 - x * f, y * (1 + f * 0.34), -0.136 - 0.146 * f - 0.316 * f * f))
        tube(path, 0.005 + i % 4 * 0.0018, "foam" if i % 3 == 0 else "blue", 6)
    parent(side + "Spray")
    for i in range(23):
        x, y = rng.uniform(-0.005, 0.095), rng.uniform(-0.161, 0.161)
        z = rng.uniform(-0.531, -0.394)
        rod(
            (x, y, z),
            (x - 0.002, y, z - 0.008 - rng.random() * 0.027),
            0.001 + rng.random() * 0.003,
            "foam",
            6,
        )
    parent(side + "Leak")
    for a in (-1, 1):
        disk(0.017, a * 0.355, 0.245, 0.024, 0.016, "live", 16)
    parent(side + "Shut")
    for a in (-1, 1):
        disk(0.017, a * 0.355, 0.245, 0.024, 0.016, "signal", 16)

parent("pail")
box(0, 0, -0.097, 0.238, 0.23, 0.012, "copper", 0.004)
box(-0.114, 0, -0.033, 0.012, 0.228, 0.134, "blue", 0.004)
box(0.114, 0, -0.032, 0.012, 0.228, 0.149, "copper", 0.004, rot=Euler((0, 0.458, 0)).to_matrix())
rod((0.147, -0.117, 0.034), (0.147, 0.117, 0.034), 0.009, "bright", 18)
rod((-0.114, -0.117, 0.034), (-0.114, 0.117, 0.034), 0.008, "bright", 18)
for a in (-1, 1):
    box(0.016, a * 0.111, -0.032, 0.268, 0.013, 0.136, "blue", 0.004)
    box(0.016, a * 0.112, 0.032, 0.266, 0.017, 0.011, "brass", 0.003)
    for u in (-0.091, -0.055, 0.055, 0.098):
        rod((u, 0.117 * a, -0.063), (u, 0.122 * a, -0.063), 0.008, "brass", 9)
    rod((0, a * 0.106, 0), (0, a * 0.222, 0), 0.021, "brass", 24)
    box(-0.136, a * 0.126, 0.087, 0.024, 0.016, 0.217, "brass", 0.004)
    box(-0.066, a * 0.126, 0.005, 0.16, 0.016, 0.049, "bronze", 0.003)
    rod((-0.16, a * 0.104, 0.19), (-0.16, a * 0.464, 0.19), 0.026, "brass", 22)
    box(-0.16, a * 0.207, 0.19, 0.06, 0.215, 0.101, "amber", 0.014)
    for i in range(10):
        box(-0.1898, (0.124 + i * 0.018) * a, 0.19, 0.0018, 0.006, 0.070, "bronze", 0.0008)
    for j in range(8):
        ring((-0.16, a * (0.334 + 0.015 * j), 0.19), 0.026, 0.002, "iron", axis=1, count=17, n=5)
    ring((-0.16, a * 0.451, 0.19), 0.026, 0.004, "bright", axis=1)
    ring((-0.16, a * 0.109, 0.19), 0.026, 0.004, "bright", axis=1)
for a in (-1, 1):
    disk(-0.12, a * 0.082, -0.04, 0.008, 0.006, "bright", 8)

parent("mill")
# A pair of trunnions, stanchions, bearings, and an outboard drain.
for a in (-1, 1):
    y = a * 0.179
    box(0.077, y, -0.163, 0.047, 0.031, 0.287, "blue", 0.006)
    rod((0, y, 0.0), (0.077, y, -0.132), 0.025, "blue", 10)
    rod((0, y, 0.0), (-0.06, y, -0.159), 0.018, "steel", 10)
    box(-0.06, y, -0.232, 0.035, 0.033, 0.150, "iron", 0.004)
    rod((0, 0.149 * a, 0.0), (0, 0.209 * a, 0.0), 0.045, "blue", 24)
    ring((0, 0.213 * a, 0), 0.035, 0.008, "bright", axis=1)
    # Overhead dispenser hangs from a bracket behind the working envelope.
    box(0.303, 0.144 * a, 0.167, 0.047, 0.045, 0.981, "blue", 0.008)
    box(0.133, 0.144 * a, 0.643, 0.385, 0.043, 0.043, "brass", 0.005)
    rod((0.114, 0.144 * a, 0.630), (0.30, 0.144 * a, 0.411), 0.018, "copper", 14)
    for z in (-0.211, 0.137, 0.471):
        bolt(0.273, 0.144 * a, z, 0.011)
    for u in (-1, 1):
        rod((u * 0.076, a * 0.077, 0.285), (u * 0.076, a * 0.077, 0.638), 0.006, "brass", 9)
        rod((u * 0.076, a * 0.077, 0.568), (u * 0.076, a * 0.139, 0.643), 0.006, "brass", 9)
for i in range(4):
    x = 0.046 * (i - 1.5)
    for j in range(4):
        y = 0.046 * (j - 1.5)
        rod((x, y, 0.291), (x, y, 0.63), 0.0017, "steel", 6)
for h in (0.290, 0.365, 0.455, 0.545, 0.635):
    for a in (-1, 1):
        box(0, a * 0.080, h, 0.168, 0.008, 0.012, "iron", 0.0018)
        box(a * 0.080, 0, h, 0.008, 0.160, 0.012, "brass", 0.0018)
for j in range(3):
    for a in (-1, 1):
        box(0.11, 0.087 * a, 0.37 + j * 0.09, 0.38, 0.015, 0.022, "blue", 0.004)
    box(0.25, 0, 0.37 + j * 0.09, 0.045, 0.189, 0.052, "iron", 0.005)
box(0.018, 0, 0.698, 0.056, 0.374, 0.078, "jade", 0.008)
face("B A I L", -0.013, 0, 0.696, 0.048, "cream")
parent("collector")
box(0.14, 0, -0.386, 0.627, 0.491, 0.028, "iron", 0.004)
for y in (-0.228, 0.228):
    box(0.145, y, -0.292, 0.616, 0.023, 0.145, "blue", 0.004)
    box(0.145, y, -0.218, 0.616, 0.029, 0.012, "brass", 0.002)
for a in (-0.152, 0.442):
    box(a, 0, -0.288, 0.023, 0.48, 0.151, "blue", 0.004)
    box(a, 0, -0.213, 0.029, 0.48, 0.011, "bright", 0.002)
box(0.145, 0, -0.363, 0.616, 0.48, 0.020, "jade", 0.002)
for a in (-1, 1):
    box(0.137, 0.196 * a, -0.503, 0.47, 0.062, 0.212, "timber", 0.009)
    for i in range(4):
        bolt(-0.164, a * (0.054 + i * 0.046), -0.33, 0.010)
face("OUTBOARD", -0.164, 0, -0.276, 0.041, "ivory")
for i in range(3):
    parent("tray" + str(i))
    box(0, 0, 0, 0.156, 0.156, 0.008, "copper", 0.002)
    box(-0.078, 0, 0, 0.011, 0.160, 0.019, "bright", 0.0025)
parent("hull")
box(0.01, 0, -0.064, 5.59, 7.83, 0.08, "tar", 0.004)
# Long deck planks, their weathering runs down the length of the ship.
for j in range(25):
    x = (j - 12) * 0.19
    cut = rng.uniform(-1.16, 1.16)
    for a, b in [(-3.80, cut), (cut, 3.80)]:
        box(x, (b + a) / 2, -0.013, 0.187, b - a - 0.004, 0.026, "deck", 0.0026)
        for side in (-0.064, 0.064):
            for y in (a + 0.042, b - 0.042):
                rod((x + side, y, -0.002), (x + side, y, 0.0004), 0.005, "iron", 8)
# Cambered hull. Long windows pierce the upper planks.
for j in range(14):
    z = 0.094 + j * 0.185
    x = 1.955 + 0.079 * sin(min(z, 2.2) * pi / 2.2)
    openings = (
        [(-3.76, -2.68), (-1.92, -1.06), (-0.39, 0.39), (1.06, 1.92), (2.68, 3.76)]
        if j in (7, 8, 9)
        else [(-3.76, 3.76)]
    )
    for a, b in openings:
        box(x, (a + b) / 2, z, 0.062, b - a, 0.181, "timber", 0.004)
for j in range(5):
    y = 1.49 * (j - 2)
    box(1.909, y, 1.25, 0.114, 0.112, 2.59, "oak", 0.007)
    for z in (0.275, 1.046, 1.978, 2.31):
        box(1.90, y, z, 0.142, 0.138, 0.046, "bronze", 0.003)
        bolt(1.823, y, z, 0.011)
    box(0.0, y, 2.46, 4.17, 0.129, 0.13, "timber", 0.012)
    for a in (-1, 1):
        box(
            a * 1.65,
            y,
            2.161,
            1.035,
            0.116,
            0.102,
            "timber",
            0.005,
            rot=Euler((0, -a * 0.7, 0)).to_matrix(),
        )
for y in (-2.30, -0.725, 0.725, 2.30):
    for a in (-1, 1):
        box(1.944, y + 0.35 * a, 1.58, 0.15, 0.078, 0.694, "oak", 0.008)
        box(1.937, y, 1.57 + 0.276 * a, 0.159, 0.78, 0.083, "oak", 0.006)
        box(1.847, y, 1.57 + 0.273 * a, 0.019, 0.682, 0.022, "brass", 0.002)
        for z in (1.33, 1.81):
            bolt(1.865, y + 0.35 * a, z, 0.009)
    for dy in (-0.17, 0.0, 0.17):
        box(1.95, y + dy, 1.58, 0.039, 0.022, 0.486, "bronze", 0.003)
    box(1.951, y, 1.58, 0.037, 0.667, 0.025, "bronze", 0.003)
for z in (0.15, 1.084, 2.11):
    box(1.94, 0, z, 0.16, 7.59, 0.135, "oak", 0.009)
    box(1.85, 0, z + 0.038, 0.022, 7.59, 0.016, "brass", 0.002)
for y in (-1.968, 1.968):
    lantern(1.644, y, 1.479)
for y in (-3.60, 3.60):
    box(0, y, 1.23, 5.2, 0.089, 2.57, "timber", 0.013)
    for x in (-1.6, -0.98, 0.05, 1.31, 1.91):
        box(x, y * 0.98, 1.23, 0.128, 0.108, 2.52, "oak", 0.005)
for j in range(22):
    box((j - 11) * 0.21, 0, 2.571, 0.207, 7.80, 0.043, "deck", 0.005)

# An ocean at the sill line. Three receding sets of wavelets and a
# wind-swept headland make the horizon legible from the centre aisle.
parent("outside")
paint("air", (0.093, 0.295, 0.596), rough=0.9, emission=1.03)
paint("cloud", (0.468, 0.684, 0.774), rough=1.0, emission=0.88)
paint("surf", (0.12, 0.35, 0.42), rough=0.3, emission=0.48)
paint("deep", (0.006, 0.094, 0.188), metal=0.12, rough=0.264, emission=0.38)
paint("swell", (0.013, 0.155, 0.228), metal=0.12, rough=0.232, emission=0.37)
paint("headland", (0.029, 0.109, 0.155), rough=1.0, emission=0.36)
paint("mist", (0.052, 0.171, 0.238), rough=1.0, emission=0.46)
paint("palm", (0.014, 0.090, 0.054), rough=0.92)
box(29.0, 0, 7.2, 0.12, 92, 29, "air")
for j in range(14):
    y = rng.uniform(-34.0, 34.0)
    z = rng.uniform(2.8, 10.4)
    for i in range(4):
        box(
            28.0 - i * 0.2,
            y + i * 1.22,
            z + 0.21 * sin(i),
            0.26,
            rng.uniform(2.7, 7.0),
            rng.uniform(0.27, 0.66),
            "cloud",
            0.123,
        )
for k in range(2):
    prev = None
    for j in range(78):
        y = j * 0.78 - 30
        h = 1.18 + max(
            0.0,
            (0.46 + 0.36 * k) * sin(y * 0.49 + k)
            + 1.75 * sin(y * 0.825 + 3 * k)
            + 0.35 * cos(2.91 * y)
            + rng.uniform(-0.32, 0.32),
        )
        h += 0.87 if k else 0.0
        x = 17.71 + 6 * k
        if prev is not None:
            element(
                (0.0, 0.0, 0.0),
                [(x, y - 0.78, 0.30), (x, y, 0.30), (x, y, h), (x, y - 0.78, prev)],
                [(3, 2, 1, 0)],
                "mist" if k else "headland",
            )
        prev = h
for y0 in (-8.7, 6.38):
    for i in range(9):
        x, y = 8.6 + rng.random() * 0.45, y0 + rng.uniform(-1.28, 1.28)
        box(
            x,
            y,
            1.098,
            1.68,
            1.51,
            rng.uniform(0.90, 1.5),
            "headland",
            0.28,
            rot=Euler((rng.uniform(-0.35, 0.35), rng.random() * 0.16, 0)).to_matrix(),
        )
    for i in range(3):
        x, y = 8.78, y0 + i * 0.65 - 0.62
        side = (-1) ** i
        top = (x, y + 0.297 * side, 3.44 - i * 0.33)
        tube([(x, y, 1.45), (x, y, 2.07), (x, y + 0.076 * side, 2.37), top], 0.045, "rust")
        for j in range(10):
            a = 2 * pi * j / 10
            pts = []
            for k in range(5):
                h = 0.218 * k
                w = 0.138 * sin(pi * k / 4.0)
                for u in (-w, w):
                    pts.append(
                        (
                            h * cos(a) - u * sin(a),
                            h * sin(a) + u * cos(a),
                            h * 0.54 - h * h * 0.75 + 0.026 * (j % 3),
                        )
                    )
            faces = [(2 * u, 2 * u + 1, 2 * u + 3, 2 * u + 2) for u in range(4)]
            element(top, pts, faces + [tuple(reversed(f)) for f in faces], "palm")
# Standing rigging runs up from the rail outside each port.
for y in (-2.68, -1.04, 1.04, 2.68):
    for d in (-1, 1):
        rod((2.303, y, 1.03), (2.558, y + d * 0.722, 4.82), 0.012, "rope", 8)
    for i in range(4):
        rod((2.295, y, 1.08 + 0.065 * i), (2.313, y, 1.141 + 0.065 * i), 0.032, "iron")
parent("ocean")


def wave(x, y):
    return (
        1.428
        + 0.060 * sin(4.2 * x + 0.9 * y)
        + 0.045 * sin(2.6 * x - 2.11 * y)
        + 0.02 * sin(6.1 * x + 4.6 * y)
    )


for i in range(47):
    for j in range(63):
        x = 2.061 + i * 0.353
        y = -20 + j * 0.67
        corners = [(x, y), (x + 0.353, y), (x + 0.353, y + 0.67), (x, y + 0.67)]
        v = [(a, b, wave(a, b)) for a, b in corners]
        element(
            (0, 0, 0),
            v,
            [(0, 1, 2), (2, 3, 0)],
            "swell" if sum(p[2] for p in v) > 5.716 else "deep",
        )
for i in range(200):
    x, y = rng.uniform(2.6, 12.0), rng.uniform(-12.0, 12.0)
    L = rng.uniform(0.19, 1.1)
    tube(
        [(x, y + a * L / 4, wave(x, y + a * L / 4) + 0.019) for a in range(5)],
        rng.uniform(0.009, 0.022),
        "surf",
        5,
    )

# Recess the tank behind the work line. It is a gauge driven by the flood
# counter. There is no solver fluid or invisible obstacle on the floor.
paint("bilge", (0.003, 0.183, 0.331), metal=0.23, rough=0.25, emission=0.38)
paint("crest", (0.072, 0.740, 0.94), metal=0.05, rough=0.225, emission=0.80)
paint("seam", (0.009, 0.031, 0.037), rough=0.56)
paint("linen", (0.407, 0.319, 0.185), rough=0.84)
paint("coir", (0.229, 0.137, 0.062), rough=0.9)
paint("charred", (0.155, 0.062, 0.029), rough=0.60)
paint("stave", (0.232, 0.088, 0.032), rough=0.59)
parent("tank")
box(0.044, 0, 0.466, 0.093, 0.533, 1.074, "timber", 0.008)
box(-0.017, 0, 0.460, 0.043, 0.476, 0.991, "brass", 0.014)
box(-0.038, 0, 0.460, 0.018, 0.452, 0.976, "seam", 0.012)
box(-0.053, 0, 0.466, 0.026, 0.301, 0.875, "ink", 0.006)
for a in (-1, 1):
    box(-0.076, 0.159 * a, 0.466, 0.033, 0.022, 0.880, "copper", 0.004)
    for z in (0.039, 0.90):
        bolt(-0.099, 0.199 * a, z, 0.013, "bronze")
    rod((0.0, 0.193 * a, -0.137), (0.0, 0.193 * a, 1.07), 0.026, "copper", 12)
    for z in (-0.10, 0.02, 1.02):
        ring((0, 0.193 * a, z), 0.027, 0.006, "brass", axis=2)
box(-0.046, 0, 1.008, 0.056, 0.337, 0.097, "jade", 0.007)
face("B I L G E", -0.076, 0, 1.009, 0.055, "cream")
for i in range(37):
    z = 0.069 + i * 0.022
    c = "live" if i == 36 else "signal" if i == 8 else "cream"
    for a in (-1, 1):
        box(
            -0.098,
            0.127 * a,
            z,
            0.004,
            0.042 if i % 4 == 0 else 0.022,
            0.0055 if i % 4 == 0 else 0.0025,
            c,
        )
    if i % 4 == 0:
        face(str(i), -0.103, 0.192, z, 0.033, c)
    if i in (36, 8):
        box(-0.098, 0, z, 0.004, 0.214, 0.003, c)
        face("MAX" if i == 36 else "OK", -0.105, -0.193, z, 0.027, c)
for y in (-0.071, 0.0, 0.071):
    box(-0.093, y, 0.468, 0.003, 0.003, 0.838, "bronze")
parent("column")
box(-0.074, 0, 0.396, 0.024, 0.286, 0.792, "bilge")
parent("floatLine")
box(-0.091, 0, 0, 0.011, 0.294, 0.012, "crest", 0.002)
for i in range(10):
    x, y = -0.084, rng.uniform(-0.135, 0.135)
    disk(x, y, -rng.uniform(0.014, 0.05), rng.uniform(0.0025, 0.006), 0.006, "foam", 7)
parent("hullDetails")


def barrel(x, y, z=0.001, r=0.243, h=0.696):
    # Each stave tapers, with five iron hoops around the widest part.
    N = 18
    for i in range(N):
        vs = []
        for j in range(5):
            d = r * (0.867 + 0.133 * sin(pi * j / 4))
            for a in ((i + 0.01) * 2 * pi / N, (i + 0.99) * 2 * pi / N):
                vs.append((d * cos(a), d * sin(a), j * h / 4))
        element(
            (x, y, z),
            vs,
            [(k, k + 1, k + 3, k + 2) for k in range(0, 8, 2)],
            ("stave", "charred", "beech")[(i * i + i // 5) % 3],
        )
    for t in (0.045, 0.206, 0.51, 0.786, 0.95):
        d = r * (0.866 + 0.136 * sin(t * pi))
        rod((x, y, z + t * h - 0.014), (x, y, z + t * h + 0.014), d + 0.005, "iron", N)
        for u in (-0.014, 0.014):
            ring((x, y, z + t * h + u), d + 0.003, 0.003, "bronze", 2, N, 5)
    rod((x, y, z + h - 0.013), (x, y, z + h - 0.005), r * 0.853, "timber", N)
    rod((x - 0.046, y, z + h - 0.007), (x - 0.046, y, z + h + 0.003), r * 0.086, "brass", 11)
    for j in range(-2, 3):
        width = sqrt((0.837 * r) ** 2 - (0.286 * j * r) ** 2)
        rod(
            (x + j * r * 0.286, y - width, z + h - 0.005),
            (x + j * r * 0.286, y + width, z + h - 0.005),
            0.0015,
            "charred",
            4,
        )


def hank(x, y, z):
    rod((x - 0.02, y, z), (x + 0.128, y, z), 0.023, "iron", 12)
    disk(x - 0.017, y, z, 0.033, 0.014, "bronze", 12)
    for i in range(5):
        tube(
            [
                (
                    x + 0.015 + 0.014 * i,
                    y + (0.115 + 0.008 * i) * cos(t),
                    z - 0.24 + (0.252 + i * 0.003) * sin(t) + 0.004 * cos(3 * t),
                )
                for t in [j * 2 * pi / 34 for j in range(34)]
            ],
            0.011,
            "rope" if i % 2 else "coir",
            7,
            True,
        )
    tube(
        [
            (x + 0.039, y + 0.007, z + 0.006),
            (x - 0.008, y + 0.104, z - 0.27),
            (x - 0.017, y - 0.073, z - 0.57),
            (x - 0.081, y - 0.085, z - 0.81),
        ],
        0.011,
        "rope",
    )


for a in (-1, 1):
    # Keep the passage clear at the ends of the scored course.
    y = 3.225 * a
    barrel(0.974, y)
    barrel(1.442, 3.17 * a, r=0.203, h=0.59)
    barrel(1.625, 2.727 * a, r=0.19, h=0.499)
    for t in range(5):
        ring((1.446, 3.17 * a, 0.591 + t * 0.019), 0.139 - t * 0.008, 0.012, "rope", 2, 27, 6)
    hank(1.604, 2.914 * a, 1.713)
    hank(1.633, 1.034 * a, 1.698)
    for x in (-0.19, 0.348):
        box(x, 3.482 * a, 1.245, 0.096, 0.125, 2.411, "timber", 0.004)
    for i in range(11):
        rod(
            (-0.169, 3.437 * a, 0.147 + i * 0.203),
            (0.346, 3.437 * a, 0.147 + i * 0.203),
            0.028,
            "beech",
        )
        for x in (-0.16, 0.30):
            rod(
                (x, 3.437 * a, 0.147 + i * 0.203),
                (x + 0.034, 3.437 * a, 0.147 + i * 0.203),
                0.03,
                "bronze",
                7,
            )
    for z in (0.094, 1.011, 2.104):
        box(0.0, 3.495 * a, z, 4.6, 0.103, 0.118, "oak", 0.009)
    # A raised diagonal knee and a belaying line along the ceiling.
    rod((0.66, 3.438 * a, 1.014), (1.67, 3.438 * a, 2.024), 0.061, "oak", 7)
    for x in (1.07, 1.135):
        tube(
            [(x, a * (0.064 + 3.29 * t / 26), 2.432 - 0.346 * sin(pi * t / 26)) for t in range(27)],
            0.018,
            "rope",
            8,
        )
    for j in range(5):
        dt = (j + 0.5) / 5.0
        x, y, z = 1.10, a * (0.064 + 3.29 * dt), 2.432 - 0.346 * sin(pi * dt)
        ring((x, y, z), 0.047, 0.008, "bronze", 1, 15, 5)
        disk(x, y, z - 0.052, 0.036, 0.045, "beech", 12)
        bolt(x - 0.026, y, z - 0.052)
    for x in (-1.06, 0.648):
        lantern(x, 3.312 * a, 1.745)
    for j in range(8):
        # Drain grating on the hull side of the passage.
        y = (0.192 + j * 0.414) * a
        box(1.796, y, 0.015, 0.307, 0.402, 0.03, "iron", 0.006)
        for i in range(8):
            box(1.796, y + (i - 3.5) * 0.047, 0.029, 0.237, 0.028, 0.005, "ink", 0.002)
# Two smooth runs of copper pipe between the repair stands.
for z in (0.088, 0.184):
    rod((1.696, -3.42, z), (1.696, 3.42, z), 0.027, "copper", 12)
    for i in range(13):
        y = 0.465 * (i - 6)
        rod((1.696, y - 0.019, z), (1.696, y + 0.019, z), 0.033, "brass", 10)


# Finish the opposite side as well, visible past the mechanism on pours.
for j in range(14):
    z = 0.094 + j * 0.185
    box(-2.572 - 0.032 * sin(z * pi / 2.45), 0, z, 0.088, 7.45, 0.183, "timber", 0.004)
box(-2.51, 0, -0.013, 0.269, 7.76, 0.026, "deck", 0.002)
box(-2.51, 0, 2.566, 0.289, 7.76, 0.046, "deck", 0.004)
for j in range(9):
    y = (j - 4) * 0.829
    box(-2.496, y, 1.282, 0.123, 0.111, 2.58, "oak", 0.008)
    for z in (0.198, 0.957, 1.923, 2.32):
        box(-2.496, y, z, 0.139, 0.122, 0.062, "bronze", 0.004)
        bolt(-2.421, y, z, 0.011, "steel")
for z in (0.182, 1.092, 2.014):
    box(-2.488, 0, z, 0.103, 7.23, 0.096, "oak", 0.008)
    box(-2.421, 0, z + 0.018, 0.019, 7.23, 0.015, "brass", 0.002)
for y in (-2.036, -0.407, 0.407, 2.036):
    for i in range(5):
        box(-2.444, y, 0.405 + i * 0.089, 0.091, 0.68, 0.074, "beech", 0.003)
        box(-2.39, y, 0.403 + i * 0.089, 0.02, 0.685, 0.028, "bronze", 0.003)
    ring((-2.422, y, 1.487), 0.164, 0.018, "brass")
    disk(-2.471, y, 1.487, 0.168, 0.07, "jade", 36)
    disk(-2.432, y, 1.487, 0.145, 0.012, "shoal", 36)
    for side in (-1, 1):
        brace(-2.413, y, 1.487, 0.312, 0.021, 0.023, side * 0.823, "copper")
for y in (-2.77, 2.77):
    barrel(-2.032, y, r=0.256, h=0.68)
    barrel(-1.68, y + 0.357 * (1 if y > 0 else -1), r=0.181, h=0.54)


def save_scene(filename, root, scale, smooth=()):
    for (group, c, r), (verts, faces) in geometry.items():
        mesh = bpy.data.meshes.new(group + "Geo")
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        if c in scale:
            uv = mesh.uv_layers.new(name="st")
            w = scale[c]
            for f in mesh.polygons:
                n = f.normal
                i, j = max(((1, 2), (0, 2), (0, 1)), key=lambda p: abs(n[3 - p[0] - p[1]]))
                for k in f.loop_indices:
                    co = mesh.vertices[mesh.loops[k].vertex_index].co
                    uv.data[k].uv = (co[i] / w, co[j] / w)
        if group in smooth:
            for face in mesh.polygons:
                face.use_smooth = True
        obj = bpy.data.objects.new(c + "_finish", mesh)
        scene.collection.objects.link(obj)
        obj.parent = parents[group]
        obj.data.materials.append(colors[c])
        if r:
            bevel = obj.modifiers.new("Fillet", "BEVEL")
            bevel.width = r
            bevel.segments = 2
            bevel.harden_normals = True
            obj.modifiers.new("Normals", "WEIGHTED_NORMAL")
    out = Path(filename)
    bpy.ops.wm.usd_export(
        filepath=str(out),
        export_animation=False,
        export_materials=True,
        generate_preview_surface=True,
        export_textures=False,
        relative_paths=True,
        root_prim_path="/" + root,
    )
    print("BLENDER_ASSET", out, len(scene.objects), out.stat().st_size)


folder = Path(__file__).resolve().parent
with NamedTemporaryFile(dir=folder, suffix=".usdc") as file:
    save_scene(file.name, "Hold", scale)
    (folder / "hold.usdc.gz").write_bytes(gzip.compress(Path(file.name).read_bytes(), mtime=0))

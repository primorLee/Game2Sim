"""Original hardware meshes only. Export once with Blender 4.5.3 in background."""

from pathlib import Path
import sys, gzip, random

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from env.model import PX, SHOE, LABEL, DEX3
from env.layout import X, Y, EYE, PICK, PAD, GATE, SLOTS, GEM, ROWS, tray, fixed, layout
from tempfile import NamedTemporaryFile
from math import pi, sin, cos
from collections import defaultdict
import bpy
from mathutils import Euler, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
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


def box(x, y, z, length, w, h, c, bevel=0.0, angle=0.0, rot=None):
    if angle:
        rot = Euler((0, 0, angle)).to_matrix()
    v = [
        (a * length / 2, b * w / 2, d * h / 2)
        for d in (-1, 1)
        for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    f = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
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


def ring(x, y, z, r, t, c, n=24, axis="Z", arc=2 * pi):
    def pt(q):
        a = r * cos(q)
        b = r * sin(q)
        return {"X": (x, y + a, z + b), "Y": (x + a, y, z + b), "Z": (x + a, y + b, z)}[
            axis
        ]

    for j in range(n):
        rod(pt(arc * j / n), pt(arc * (j + 1) / n), t, c, 7)


def line(points, r, c, n=8):
    for a, b in zip(points, points[1:]):
        rod(a, b, r, c, n)


def post(x, y, z, r, h, c, n=16):
    rod((x, y, z), (x, y, z + h), r, c, n)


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
                i, j = max(
                    ((1, 2), (0, 2), (0, 1)), key=lambda p: abs(n[3 - p[0] - p[1]])
                )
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
    out = Path(__file__).resolve().parent / filename
    bpy.ops.wm.usd_export(
        filepath=str(out),
        export_animation=False,
        export_materials=True,
        generate_preview_surface=True,
        export_textures=False,
        relative_paths=True,
        root_prim_path="/" + root,
    )


for name, props in {
    "alum": ((0.414, 0.447, 0.441), 0.76, 0.286),
    "gun": ((0.066, 0.080, 0.083), 0.73, 0.31),
    "nail": ((0.236, 0.248, 0.226), 0.81, 0.25),
    "black": ((0.012, 0.019, 0.023), 0.41, 0.44),
    "steel": ((0.58, 0.639, 0.667), 0.89, 0.226),
    "rubber": ((0.011, 0.012, 0.014), 0.014, 0.62),
    "gold": ((0.93, 0.48, 0.026), 0.22, 0.283),
    "signal": ((0.779, 0.039, 0.010), 0.164, 0.25),
    "cream": ((0.804, 0.746, 0.581), 0.08, 0.32),
    "porcelain": ((0.859, 0.893, 0.88), 0.18, 0.26),
    "glass": ((0.046, 0.114, 0.148), 0.62, 0.155),
    "laser": ((0.091, 0.804, 0.680), 0.1, 0.24, 2.3),
    "red": ((0.961, 0.061, 0.017), 0.12, 0.20, 2.6),
    "light": ((1.0, 0.753, 0.347), 0.03, 0.24, 3.8),
    "orange": ((1.0, 0.328, 0.018), 0.14, 0.25, 1.2),
}.items():
    paint(name, *props)


def face(side=1):
    return (pi / 2, 0, side * pi / 2)


def journal(x, y, z, w, r, c, n=24):
    rod((x - w / 2, y, z), (x + w / 2, y, z), r, c, n)


def wheel():
    parent("tire")
    journal(0, 0, 0, 0.079, 0.0759, "rubber", 104)
    for i in range(16):
        a = 2 * pi * i / 16
        box(
            0,
            0.073 * cos(a),
            0.073 * sin(a),
            0.074,
            0.005,
            0.018,
            "rubber",
            0.0013,
            rot=Euler((a, 0, 0)).to_matrix()
            @ Euler((0, 0.095 * (-1) ** i, 0)).to_matrix(),
        )
    for (tag, color, _), (verts, _) in geometry.items():
        if tag != "tire" or color != "rubber":
            continue
        for k, (x, y, z) in enumerate(verts):
            ratio = 0.0759 / max(0.0759, (y * y + z * z) ** 0.5)
            verts[k] = x, ratio * y, ratio * z
    for side in (-1, 1):
        journal(0.040 * side, 0, 0, 0.003, 0.059, "gun")
        journal(0.042 * side, 0, 0, 0.002, 0.048, "nail")
        journal(0.044 * side, 0, 0, 0.004, 0.026, "black")
        journal(0.048 * side, 0, 0, 0.004, 0.014, "alum")
        for j in range(6):
            a = j * pi / 3
            journal(
                0.0445 * side, 0.035 * cos(a), 0.035 * sin(a), 0.005, 0.0035, "steel", 6
            )
        box(0.046 * side, 0.041, 0, 0.001, 0.02, 0.008, "gold")


MOUNT = 0.412 - 0.0759
MAST = (PX, 0.0)


def mobile():
    parent("chassis")
    box(0, 0, 0.044, 0.422, 0.797, 0.084, "black", 0.012)
    box(0, 0, 0.121, 0.766, 0.944, 0.071, "black", 0.012)
    box(0, 0, 0.151, 0.793, 0.96, 0.049, "gold", 0.011)
    box(0, 0, 0.181, 0.782, 0.951, 0.023, "gun", 0.008)
    box(0, 0, 0.193, 0.727, 0.871, 0.005, "alum", 0.0024)
    box(0, 0, 0.222, 0.58, 0.58, 0.055, "black", 0.009)
    box(0, 0, 0.248, 0.585, 0.585, 0.011, "gun", 0.005)
    cx, cy = MAST
    box(cx, cy, 0.2685, 0.208, 0.208, 0.030, "black", 0.004)
    box(cx, cy, 0.293, 0.197, 0.197, 0.019, "nail", 0.002)
    box(cx, cy, 0.3073, 0.208, 0.208, 0.0096, "black", 0.002)
    box(cx + SHOE, cy, MOUNT - 0.012, 0.302, 0.270, 0.024, "steel", 0.002)
    for sx in (-1, 1):
        for sy in (-1, 1):
            post(
                cx + SHOE + 0.136 * sx,
                cy + 0.118 * sy,
                MOUNT,
                0.009,
                0.002,
                "black",
                18,
            )
            post(
                cx + SHOE + 0.136 * sx,
                cy + 0.118 * sy,
                MOUNT + 0.002,
                0.007,
                0.004,
                "nail",
                6,
            )
    box(-0.148, -0.074, 0.256, 0.159, 0.212, 0.007, "nail", 0.003)
    box(-0.148, -0.074, 0.26, 0.141, 0.191, 0.002, "black")
    label("FIELD", (-0.148, -0.11, 0.2614), 0.031, "cream")
    label("UNIT", (-0.148, -0.035, 0.2614), 0.028, "gold")
    for i in range(3):
        post(
            -0.173,
            0.069 + 0.026 * i,
            0.254,
            0.006,
            0.005,
            ("laser", "laser", "orange")[i],
        )
    post(-0.164, 0.199, 0.254, 0.048, 0.018, "gold")
    post(-0.164, 0.199, 0.272, 0.018, 0.017, "gun")
    post(-0.164, 0.199, 0.289, 0.035, 0.029, "signal", 32)
    for x in (-0.276, 0.276):
        for y in (-0.272, -0.152, 0, 0.152, 0.272):
            post(x, y, 0.252, 0.005, 0.004, "nail", 6)
    for sg in (-1, 1):
        box(sg * 0.376, 0, 0.112, 0.04, 0.399, 0.052, "black", 0.007)
        box(sg * 0.398, 0, 0.121, 0.004, 0.35, 0.03, "gun", 0.001)
        box(sg * 0.397, 0, 0.158, 0.002, 0.296, 0.033, "black")
        label("RIDGEBACK  /  R4", (sg * 0.3984, 0, 0.158), 0.022, "porcelain", face(sg))
        for i in range(-7, 8):
            box(sg * 0.4004, 0.021 * i, 0.121, 0.001, 0.006, 0.021, "black")
        for y in (-0.387, -0.302, 0.302, 0.387):
            box(sg * 0.396, y, 0.151, 0.003, 0.058, 0.024, "black", 0.001)
            box(sg * 0.3978, y, 0.151, 0.001, 0.049, 0.012, "laser")
        for sx in (-1, 1):
            box(sx * 0.299, 0.479 * sg, 0.145, 0.139, 0.008, 0.052, "black", 0.003)
            box(
                sx * 0.299,
                0.4835 * sg,
                0.145,
                0.107,
                0.002,
                0.023,
                "light" if sg == 1 else "red",
            )
            box(sx * 0.352, 0.35 * sg, 0.194, 0.047, 0.161, 0.009, "gun", 0.004)
            for j in (-0.062, -0.025, 0.025, 0.062):
                post(sx * 0.352, 0.35 * sg + j, 0.198, 0.004, 0.003, "alum", 6)
        box(0, sg * 0.46, 0.142, 0.44, 0.045, 0.081, "black", 0.009)
        box(0, sg * 0.479, 0.134, 0.182, 0.009, 0.049, "nail", 0.004)
        label(
            "M  /  27",
            (0, sg * 0.484, 0.134),
            0.039,
            "cream",
            (pi / 2, 0, pi if sg == 1 else 0),
        )
        for x in (-0.206, 0.206):
            ring(x, sg * 0.432, 0.191, 0.035, 0.009, "black", 16, "X", pi)
        for x in (-0.114, 0.114):
            post(x, sg * 0.397, 0.194, 0.014, 0.012, "steel")
        for j in range(6):
            box(
                -0.263,
                sg * (0.298 + j * 0.023),
                0.198,
                0.088,
                0.011,
                0.005,
                "black",
                0.002,
            )
        box(0.11, 0.377 * sg, 0.202, 0.185, 0.111, 0.015, "black", 0.006)
        box(0.11, 0.377 * sg, 0.210, 0.166, 0.092, 0.003, "glass")
        for i in range(6):
            box(
                0.044 + 0.026 * i,
                0.377 * sg,
                0.212,
                0.012,
                0.041,
                0.0009,
                "laser" if i < 5 else "gun",
            )
    line(
        [(-0.09, -0.07, 0.266), (-0.09, -0.065, 0.301), (cx - 0.101, cy, 0.293)],
        0.007,
        "rubber",
    )
    wheel()


# Bronze fittings, blackened steel, trees of ore and two measured surface scans.
for key, c, m, r, e in [
    ("brass", (0.68, 0.31, 0.056), 0.78, 0.245, 0),
    ("metal", (0.328, 0.379, 0.418), 0.84, 0.28, 0),
    ("copper", (0.428, 0.126, 0.038), 0.56, 0.35, 0),
    ("blue", (0.008, 0.118, 0.142), 0.43, 0.31, 0),
    ("tyre", (0.011, 0.016, 0.020), 0.06, 0.57, 0),
    ("stamp", (0.86, 0.635, 0.3), 0.38, 0.31, 0),
    ("bone", (0.88, 0.87, 0.70), 0.19, 0.33, 0.20),
    ("basalt", (0.080, 0.089, 0.118), 0.0, 0.8, 0),
    ("stone", (0.087, 0.119, 0.157), 0.08, 0.72, 0),
    ("deck", (0.464, 0.234, 0.082), 0.03, 0.5, 0),
    ("brown", (0.24, 0.098, 0.045), 0.06, 0.58, 0),
    ("spring", (0.022, 0.73, 0.81), 0.05, 0.24, 1.27),
    ("pilot", (0.98, 0.274, 0.035), 0.021, 0.27, 2.51),
    ("bulb", (1.0, 0.509, 0.16), 0.0, 0.33, 7.9),
    ("ice", (0.027, 0.407, 0.537), 0.56, 0.175, 0.21),
    ("crystal", (0.006, 0.567, 0.56), 0.43, 0.104, 0.51),
    ("vein", (0.004, 0.129, 0.154), 0.45, 0.174, 0.23),
    ("indigo", (0.055, 0.091, 0.21), 0.46, 0.198, 0.31),
    ("lagoon", (0.009, 0.166, 0.251), 0.41, 0.18, 0.84),
    ("ember", (0.99, 0.097, 0.008), 0.0, 0.31, 1.09),
]:
    paint(key, c, m, r, e)

scale = {"basalt": 1.97, "deck": 1.17}
for key, name in [("basalt", "rock_face_03"), ("deck", "old_planks_02")]:
    m = colors[key]
    nodes = m.node_tree.nodes
    links = m.node_tree.links
    base = nodes.get("Principled BSDF")
    for tag, slot in [
        ("diff", "Base Color"),
        ("rough", "Roughness"),
        ("nor_gl", "Normal"),
    ]:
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


rng = random.Random(2553)
u = rng.uniform


def bolt(x, y, z, r=0.004):
    journal(x, y, z, 0.002, r * 1.35, "black", 12)
    journal(x + 0.0013, y, z, 0.003, r, "metal", 6)


def hanger(j):
    col = ("spring", "pilot")[j]
    parent("grip" + str(j))
    body = "blue" if not j else "copper"
    box(0, 0, 0, 0.074, 0.042, 0.064, body, 0.002)
    for s in (-1, 1):
        box(0, s * 0.02072, 0, 0.061, 0.00065, 0.054, "tyre", 0.00023)
        for k in range(-3, 4):
            box(0.006 * k, s * 0.0211, 0, 0.0025, 0.0004, 0.037, "rubber", 0.00012)
        box(0.035 * s, 0, 0.027, 0.0035, 0.0424, 0.005, "brass", 0.0006)
    box(0.037, 0, 0.001, 0.001, 0.035, 0.039, "black", 0.0004)
    box(0.0378, 0, 0.020, 0.001, 0.036, 0.0025, col, 0.0003)
    label("mm", (0.0381, 0, -0.011), 0.007, "bone", face())
    for k in (-0.014, 0.014):
        bolt(0.0374, k, -0.023, 0.0021)
    post(0, 0, -0.033, 0.010, 0.002, "brass", 24)
    post(0, 0, -0.041, 0.006, 0.009, "metal", 20)


def cart():
    parent("cart")
    for name, p, d in tray():
        box(*p, *d, "blue" if name.startswith("edge") else "gun", 0.002)
    for side in (-1, 1):
        box(
            0.0355 * side,
            0,
            0.0152,
            0.074,
            0.81,
            0.012,
            "nail",
            rot=Euler((0, -0.270 * side, 0)).to_matrix(),
        )
        for y in (-0.499, 0.499):
            box(0, y, 0.012, 0.141, 0.135, 0.003, "deck", 0.0007)
            for u0 in (-0.056, 0.056):
                box(0, y + u0, 0.014, 0.139, 0.007, 0.003, "brass", 0.0008)
        box(side * 0.0795, 0, 0.056, 0.010, 0.834, 0.005, "stamp", 0.001)
        box(side * 0.082, 0, 0.004, 0.008, 0.834, 0.008, "brass", 0.001)
        box(side * 0.074, 0, -0.021, 0.008, 1.24, 0.012, "copper", 0.001)
        for y in (-0.401, 0.0, 0.401):
            box(side * 0.0845, y, 0.026, 0.005, 0.022, 0.066, "brass", 0.001)
            if side > 0:
                for h in (0.008, 0.046):
                    bolt(0.087, y, h, 0.0037)
    for k, (name, y) in enumerate(zip(("I", "II"), SLOTS)):
        box(0.085, y, 0.027, 0.002, 0.191, 0.035, "black", 0.0006)
        col = ("spring", "pilot")[k]
        label("ORE    /    0" + str(k + 1), (0.0864, y, 0.027), 0.021, "bone", face())
        for j in (-1, 1):
            for n in range(3):
                yy = y + j * (0.121 + n * 0.019)
                box(
                    0.0846,
                    yy,
                    0.027,
                    0.002,
                    0.006,
                    0.024,
                    col,
                    0.00035,
                    rot=Euler((j * 0.402, 0, 0)).to_matrix(),
                )
            bolt(0.085, y + 0.093 * j, 0.027, 0.003)
    for i, y in enumerate(ROWS):
        c = ("spring", "pilot")[i]
        journal(0, y, 0, 0.159, 0.060, "tyre", 48)
        for a in (-1, 1):
            journal(a * 0.079, y, 0, 0.003, 0.054, "brass", 40)
            journal(a * 0.081, y, 0, 0.003, 0.047, "gun", 40)
            journal(a * 0.083, y, 0, 0.002, 0.042, "black", 36)
            for j in range(10):
                ang = j * 2 * pi / 10
                box(
                    0.084 * a,
                    y + 0.028 * cos(ang),
                    0.028 * sin(ang),
                    0.004,
                    0.034,
                    0.004,
                    "brass",
                    0.0006,
                    rot=Euler((ang, 0, 0)).to_matrix(),
                )
                if a == 1:
                    bolt(0.0817, y + 0.050 * cos(ang), 0.050 * sin(ang), 0.0023)
            journal(0.085 * a, y, 0, 0.005, 0.019, "steel", 24)
            journal(0.088 * a, y, 0, 0.003, 0.015, "brass", 20)
            journal(0.090 * a, y, 0, 0.002, 0.009, c, 16)
        post(0, y, 0.055, 0.016, 0.005, "nail", 16)
        post(0, y, 0.059, 0.009, 0.005, "brass", 16)
        for x0 in (-0.035, 0.035):
            post(x0, y, 0.052, 0.006, 0.005, "black", 12)
    for i in (0, 1):
        hanger(i)


def saddle():
    seed = layout(0)
    for name in ("start", "exit"):
        parent(name)
        col = "spring" if name == "start" else "pilot"
        for key, p, d in fixed(seed):
            if not key.startswith(name):
                continue
            x, y, z = p
            if name == "exit":
                y -= 0.001 * seed["targets"][-1]
            sub = key[len(name) + 1 :]
            c = (
                "metal"
                if sub.startswith(("fork", "neck", "post"))
                else "black"
                if sub == "shoe"
                else "blue"
            )
            box(x, y, z, *d, c, 0.0011 if "fork" in sub or "neck" in sub else 0.0032)
        for j, yy in enumerate(ROWS):
            y = yy
            box(0.789, y, -0.046, 0.009, 0.191, 0.055, "brass", 0.001)
            box(0.801, y, 0.031, 0.006, 0.19, 0.049, "black", 0.001)
            box(0.805, y, 0.048, 0.003, 0.18, 0.004, col, 0.0008)
            label(
                ("PICK" if name == "start" else "EXIT")
                + "   /   "
                + ("L" if j == 0 else "R"),
                (0.805, y, 0.025),
                0.027,
                "cream",
                face(),
            )
            for x1 in (-0.163, 0.163):
                for h in (0.086, 0.427):
                    box(X + x1, y, h, 0.037, 0.046, 0.03, "brass", 0.002)
                box(X + x1 + 0.016, y, 0.252, 0.002, 0.030, 0.242, "black", 0.001)
                box(X + x1 + 0.017, y, 0.265, 0.002, 0.006, 0.178, col, 0.0006)
            for dy in (-0.074, 0.074):
                bolt(0.804, y + dy, 0.021)
                bolt(0.794, y + dy, -0.044)
            for side in (-1, 1):
                box(
                    X + 0.091,
                    y + side * 0.063,
                    0.121,
                    0.005,
                    0.049,
                    0.07,
                    "copper",
                    0.002,
                )
                bolt(X + 0.094, y + side * 0.066, 0.120, 0.007)
            for dy in (-0.092, 0.092):
                rod((0.324, y + dy, -0.219), (0.741, y + dy, -0.086), 0.019, "nail", 8)
                journal(0.687, y + dy, 0.110, 0.008, 0.008, col)


def dispenser(j):
    col = ("spring", "pilot")[j]
    parent("gate" + str(j))
    box(0, 0, 0, 0.080, 0.23, 0.012, "metal", 0.0013)
    box(0.04, 0, 0, 0.002, 0.219, 0.008, col, 0.0007)
    rod((-0.154, 0, 0), (-0.034, 0, 0), 0.005, "steel")
    parent("machine" + str(j))
    base = layout(0)
    ref = base["targets"][j] * 0.001 + SLOTS[j]
    for key, p, d in fixed(base):
        if not key.startswith("bin" + str(j)):
            continue
        x, y, z = p
        part = key[4:]
        m = (
            "brass"
            if part.startswith("bar")
            else "blue"
            if part in ("jack", "hood")
            else "gun"
            if "wall" in part
            else "metal"
        )
        box(x - X, y - ref, z - GATE, *d, m, 0.0015)
    box(-0.198, 0, -0.009, 0.068, 0.214, 0.044, "copper", 0.004)
    box(-0.169, 0, -0.006, 0.020, 0.027, 0.026, "nail", 0.001)
    box(0.047, 0, 0.137, 0.003, 0.206, 0.022, "black", 0.001)
    box(0.049, 0, 0.14, 0.002, 0.16, 0.004, col, 0.0006)
    # The upper timing drum and its two hanging clevises.
    box(-0.078, 0, 0.195, 0.208, 0.214, 0.084, "gun", 0.006)
    for side in (-1, 1):
        box(-0.076, side * 0.105, 0.195, 0.204, 0.027, 0.084, "copper", 0.005)
        post(-0.104, side * 0.087, 0.222, 0.027, 0.045, "brass")
        post(-0.104, side * 0.087, 0.266, 0.009, 1.320, "tyre", 12)
        for h in (0.295, 0.313, 0.331, 1.559):
            post(-0.104, side * 0.087, h, 0.014, 0.009, "metal")
        bolt(0.048, 0.108 * side, 0.138, 0.005)
    box(-0.104, 0, 1.574, 0.126, 0.249, 0.028, "brass", 0.002)
    box(0.026, 0, 0.192, 0.006, 0.171, 0.066, "brass", 0.002)
    box(0.030, 0, 0.192, 0.004, 0.162, 0.058, "black", 0.001)
    label(("A" if j == 0 else "B"), (0.033, -0.059, 0.192), 0.041, col, face())
    label("mm", (0.033, 0.062, 0.192), 0.016, "cream", face())
    for k in range(3):
        y = (k - 1) * 0.070
        box(0.034, y, 0.066, 0.004, 0.054, 0.028, "black", 0.002)
        label(str(j * 3 + k + 1), (0.0365, y, 0.067), 0.022, "cream", face())
        for side in (-1, 1):
            bolt(0.0363, y + 0.024 * side, 0.067, 0.002)
        post(-0.017, y, 0.103, 0.010, 0.018, col)
        journal(0.03, y, 0.114, 0.006, 0.004, col)
    for y in (-0.115, 0.115):
        box(0.030, y, 0.061, 0.011, 0.014, 0.118, "brass", 0.002)
    for k in range(6):
        box(-0.177 + 0.021 * k, 0.124, 0.136, 0.008, 0.003, 0.016, "stamp", 0.001)


def quartz(x, y, z, r, h, lean, twist, mat):
    n = 6
    v = []
    for rr, q in ((1.0, 0), (1.0, 0.74), (0.78, 0.82)):
        for k in range(n):
            a = 2 * pi * k / n
            v.append((rr * r * cos(a), rr * r * sin(a), h * q))
    v.append((0.13 * r, 0.07 * r, h))
    fs = [tuple(reversed(range(n)))]
    for j in range(n):
        k = (j + 1) % n
        fs.extend(
            (
                (j, k, k + n, j + n),
                (n + j, n + k, k + 2 * n, j + 2 * n),
                (2 * n + j, 2 * n + k, n * 3),
            )
        )
    element((x, y, z), v, fs, mat, 0.0, Euler((lean, 0.08, twist)).to_matrix())


def boulder(x, y, z, r, ry, h, m="basalt"):
    n = 8
    theta = u(-pi, pi)
    v = []
    for s, zz in ((0.8, -1), (1.0, -0.17), (0.88, 0.63), (0.45, 1)):
        for k in range(n):
            a = 2 * pi * k / n + theta + u(-0.11, 0.11)
            length = s * u(0.77, 1.21)
            v.append(
                (r * length * cos(a), ry * length * sin(a), h * (zz + u(-0.12, 0.12)))
            )
    f = [tuple(reversed(range(n))), tuple(range(3 * n, 4 * n))]
    for j in range(3):
        for k in range(n):
            a = k + j * n
            b = (k + 1) % n + j * n
            f.extend(((a, b, b + n), (a, b + n, a + n)))
    element((x, y, z), v, f, m)


def lantern(x, y, z):
    post(x, y, z, 0.062, 0.032, "black")
    post(x, y, z + 0.029, 0.056, 0.018, "brass")
    post(x, y, z + 0.047, 0.040, 0.122, "bulb")
    for k in range(6):
        a = k * pi / 3
        post(x + 0.05 * cos(a), y + 0.05 * sin(a), z + 0.044, 0.004, 0.131, "gun", 6)
    post(x, y, z + 0.168, 0.060, 0.016, "metal")
    post(x, y, z + 0.182, 0.045, 0.023, "brass")
    post(x, y, z + 0.202, 0.022, 0.020, "gun")
    ring(x, y, z + 0.232, 0.023, 0.004, "brass", 14, "X")


def trestle():
    parent("runway")
    # Flush bearings under both wheel paths. Bevels stay outside the tyre contact strips.
    box(0, 0, -0.078, 0.838, 11.0, 0.084, "black", 0.006)
    for j in range(50):
        y = -5.39 + 0.22 * j
        box(0, y, -0.019, 0.829, 0.219, 0.038, "deck", 0.0013)
        for x in (-0.365, 0.365):
            post(x, y, -0.0006, 0.006, 0.001, "nail", 8)
        if j % 2 == 0:
            box(0, y, -0.141, 0.934, 0.092, 0.084, "brown", 0.004)
            for x in (-0.421, 0.421):
                box(x, y, -0.146, 0.071, 0.098, 0.085, "gun", 0.004)
    for side in (-1, 1):
        for x in (0.234, 0.317):
            box(side * x, 0, -0.00025, 0.009, 11.0, 0.0005, "metal")
        box(0.408 * side, 0, -0.052, 0.022, 11.0, 0.105, "blue", 0.003)
        box(0.417 * side, 0, -0.033, 0.004, 11.0, 0.013, "brass")
        box(0.411 * side, 0, -0.192, 0.079, 11.0, 0.091, "gun", 0.004)
        box(0.411 * side, 0, -0.24, 0.095, 11.0, 0.01, "copper", 0.002)
        for j in range(26):
            y = -5.38 + 0.43 * j
            bolt(0.425 * side, y, -0.047, 0.006)
            box(0.425 * side, y, -0.071, 0.006, 0.086, 0.009, "spring", 0.001)
    for i in range(-4, 5):
        y = i * 1.205
        for x in (-0.326, 0.326):
            box(x, y, -1.335, 0.126, 0.162, 2.26, "gun", 0.012)
            for h in (-0.308, -0.737, -1.883):
                box(x, y, h, 0.169, 0.205, 0.069, "copper", 0.004)
            if i < 4:
                rod((x, y, -0.355), (x, y + 1.205, -1.856), 0.047, "metal", 8)
                rod((x, y, -1.856), (x, y + 1.205, -0.355), 0.047, "nail", 8)
        box(0.0, y, -0.238, 0.844, 0.213, 0.075, "black", 0.004)
    for side in (-1, 1):
        box(0.511, 0, 2.94, 0.27, 11, 0.086, "gun", 0.004)
        box(0.51 + side * 0.083, 0, 2.85, 0.066, 11, 0.125, "metal", 0.005)
        box(0.51 + side * 0.083, 0, 2.79, 0.092, 11, 0.022, "black", 0.003)
    box(0.512, 0, 2.966, 0.365, 11, 0.066, "copper", 0.005)


def arch(y):
    x = -0.891
    box(x, y, 0.312, 0.156, 0.16, 5.74, "deck", 0.007)
    box(x + 0.087, y, 0.37, 0.034, 0.107, 4.967, "copper", 0.004)
    for z in (-0.11, 0.276, 1.15, 2.316, 2.827):
        box(x, y, z, 0.237, 0.221, 0.129, "gun", 0.005)
        box(x + 0.122, y, z, 0.018, 0.192, 0.080, "brass", 0.002)
        for d in (-1, 1):
            bolt(x + 0.137, y + 0.059 * d, z, 0.013)
    box(0.005, y, 3.088, 2.14, 0.204, 0.171, "deck", 0.011)
    rod((x, y, 1.672), (0.32, y, 3.035), 0.083, "nail", 8)
    box(-0.69, y, 0.716, 0.369, 0.186, 0.044, "gun", 0.004)
    rod((x, y, 0.456), (-0.56, y, 0.699), 0.019, "brass", 8)
    lantern(-0.598, y, 0.738)
    rod((x, y, -0.621), (-0.336, y, -0.249), 0.054, "nail", 8)
    for j in range(3):
        box(
            x + 0.086,
            y,
            0.331 + 0.068 * j,
            0.019,
            0.14,
            0.031,
            "gold",
            0.002,
            rot=Euler((-0.4, 0, 0)).to_matrix(),
        )


def gallery():
    parent("rocks")
    # Grain follows each surface. Fresh fractures stand out against the deep pilasters.
    for level in range(6):
        for j in range(13):
            x = -2.72 + u(-0.23, 0.15)
            y = -7.0 + j * 1.17 + u(-0.23, 0.23)
            z = -2.50 + 1.326 * level
            boulder(x, y, z, u(0.56, 0.96), u(0.85, 1.29), u(0.97, 1.42))
    box(-3.92, 0, 1.0, 1.16, 17.0, 9.99, "stone")
    for j in range(27):
        y = -6.5 + 0.5 * j
        boulder(
            -1.73 + u(-0.21, 0.19),
            y,
            -0.33 + u(-0.25, 0.25),
            0.61,
            0.611,
            u(0.35, 0.78),
        )
    for j in range(-7, 8):
        y = j * 0.893 + u(-0.230, 0.23)
        for k in range(4):
            boulder(
                -1.394 + u(-0.215, 0.23),
                y + u(-0.4, 0.4),
                0.019,
                0.265,
                0.33,
                u(0.16, 0.31),
            )
        for k in range(8):
            size = u(0.28, 1.35) if k > 2 else u(1.0, 1.819)
            quartz(
                -1.487 + u(-0.15, 0.21),
                y + u(-0.18, 0.18),
                -0.089,
                0.084 * size,
                0.922 * size,
                u(-0.57, 0.57),
                u(0.0, pi),
                rng.choice(("vein", "ice", "indigo", "crystal", "vein")),
            )
    for y in (-5.84, 5.84):
        for k in range(12):
            boulder(
                -2.2 + k * 0.475,
                y + 0.61 * (1 if y > 0 else -1),
                0.0,
                0.736,
                0.680,
                2.4,
            )
    box(0, 0, -2.455, 8, 13, 0.068, "lagoon")
    for j in range(76):
        x = u(-0.67, 2.44)
        y = u(-5.67, 5.67)
        boulder(x, y, -2.32, 0.348, 0.318, u(0.18, 0.54))
        if j % 3:
            for _ in range(3):
                quartz(
                    x + u(-0.135, 0.135),
                    y + u(-0.14, 0.14),
                    -2.13,
                    0.078,
                    u(0.34, 1.04),
                    u(-0.4, 0.44),
                    u(0.0, pi),
                    rng.choice(("indigo", "ice", "vein", "crystal")),
                )
    parent("beams")
    for j in range(-3, 4):
        yy = j * 1.694 + 0.15
        arch(yy)
        if j == 3:
            continue
        for h in (1.675, 1.818):
            line(
                [
                    (-0.792, yy + i * 1.694 / 16, h - 0.282 * sin(pi * i / 16))
                    for i in range(17)
                ],
                0.012,
                "black",
                8,
            )
        for h in (-0.062, 0.52):
            box(-0.931, yy + 0.847, h, 0.069, 1.70, 0.12, "deck", 0.007)
        for h in (0.511, 0.675):
            rod((-0.943, yy, h), (-0.943, yy + 1.694, h), 0.022, "copper")
        for dx in (-1, 1):
            dr = 0.071 * dx
            ring(-0.775, yy + 0.07 * dx, 1.675, 0.051, 0.011, "brass", 17, "X")
    for i in (-1, 1):
        box(-0.987, i * 5.46, 0.67, 0.26, 0.198, 3.55, "deck", 0.016)
    # Staggered switch-backs of the original service cable overhead.
    for h in (1.23, 2.31):
        rod((-1.137, -6.0, h), (-1.137, 6.0, h), 0.016, "black")
    # Longitudinal rail carries both variable-position dispenser carriages.
    box(0.513, 0, 2.959, 0.043, 11.27, 0.114, "metal", 0.004)
    for h in (2.905, 2.995):
        box(0.513, 0, h, 0.131, 11.27, 0.017, "gun", 0.003)
    for j in range(33):
        y = -5.47 + j * 0.341
        boulder(-1.08, y, -0.186, 0.135, 0.274, 0.173)
        if j % 2:
            quartz(
                -1.047,
                y,
                -0.096,
                0.035,
                u(0.105, 0.341),
                u(-0.44, 0.44),
                u(-0.6, 0.6),
                "ice",
            )


cart()
saddle()
for j in (0, 1):
    dispenser(j)
trestle()
gallery()

folder = Path(__file__).resolve().parent
mobile()
with NamedTemporaryFile(dir=folder, suffix=".usdc") as file:
    save_scene(file.name, "Mine", scale)
    (folder / "mine.usdc.gz").write_bytes(
        gzip.compress(Path(file.name).read_bytes(), mtime=0)
    )
    print("BUILT", LABEL, len(parents), len(scene.objects))

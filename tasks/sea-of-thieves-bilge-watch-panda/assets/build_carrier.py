"""Original hardware meshes only. Export once with Blender 4.5.3 in background."""

from pathlib import Path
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
        return {"X": (x, y + a, z + b), "Y": (x + a, y, z + b), "Z": (x + a, y + b, z)}[axis]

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
    journal(0, 0, 0, 0.079, 0.074, "rubber", 40)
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
            rot=Euler((a, 0, 0.095 * (-1) ** i)).to_matrix(),
        )
    for side in (-1, 1):
        journal(0.040 * side, 0, 0, 0.003, 0.059, "gun")
        journal(0.042 * side, 0, 0, 0.002, 0.048, "nail")
        journal(0.044 * side, 0, 0, 0.004, 0.026, "black")
        journal(0.048 * side, 0, 0, 0.004, 0.014, "alum")
        for j in range(6):
            a = j * pi / 3
            journal(0.0445 * side, 0.035 * cos(a), 0.035 * sin(a), 0.005, 0.0035, "steel", 6)
        box(0.046 * side, 0.041, 0, 0.001, 0.02, 0.008, "gold")


MOUNT = 0.577 - 0.0759
MAST = (0.0, 0.103)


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
    box(cx, cy, 0.269, 0.195, 0.195, 0.031, "gun", 0.005)
    box(cx, cy, (0.284 + MOUNT - 0.035) / 2, 0.163, 0.163, MOUNT - 0.319, "alum", 0.007)
    for side in (-1, 1):
        for a in (-0.065, 0.065):
            box(
                cx + a,
                cy + side * 0.082,
                (0.284 + MOUNT - 0.035) / 2,
                0.009,
                0.006,
                MOUNT - 0.323,
                "black",
                0.001,
            )
            box(
                cx + side * 0.082,
                cy + a,
                (0.284 + MOUNT - 0.035) / 2,
                0.006,
                0.009,
                MOUNT - 0.323,
                "black",
                0.001,
            )
        box(cx + side * 0.082, cy, (0.284 + MOUNT - 0.035) / 2, 0.004, 0.054, 0.084, "gold", 0.001)
    # The chassis is drawn with a -90 degree yaw. Offset along its local Y.
    box(cx, cy, MOUNT - .0295, .195, .195, .011, "gun", .002)
    box(cx, cy - .040, MOUNT - .012, .250, .280, .024, "nail", .003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            post(cx + .109*sx, cy - .040 + .123*sy, MOUNT, .010, .002, "black", 24)
            post(cx + .109*sx, cy - .040 + .123*sy, MOUNT + .002, .0075, .005, "steel", 6)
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
    line([(-0.09, -0.07, 0.266), (-0.09, -0.065, 0.301), (cx - 0.09, cy, 0.339)], 0.007, "rubber")
    wheel()


mobile()
save_scene("carrier.usdc", "Carrier", {})

"""Shared Cycles geometry and material primitives. Scene lengths are metres."""

import random
from math import cos, pi, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

TASK = Path(__file__).resolve().parents[1]
DOWNLOADS = TASK / "downloads"
CACHE = TASK / "preview" / "cache"
scene = bpy.context.scene
rng = random.Random(78)
uniform = rng.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def node(mat, kind):
    return mat.node_tree.nodes.new("ShaderNode" + kind)


def link(mat, a, b):
    mat.node_tree.links.new(a, b)


def shader(mat):
    return mat.node_tree.nodes.get("Principled BSDF")


def material(name, color, rough=0.48, metal=0, glow=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bs = shader(mat)
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if glow:
        bs.inputs["Emission Color"].default_value = (*color, 1)
        bs.inputs["Emission Strength"].default_value = glow
    return mat


def gradient(mat, fac, stops):
    ramp = node(mat, "ValToRGB")
    elems = ramp.color_ramp.elements
    for i, (where, rgb) in enumerate(stops):
        element = elems[i] if i < 2 else elems.new(where)
        element.position = where
        element.color = (*rgb, 1)
    link(mat, fac, ramp.inputs[0])
    return ramp.outputs[0]


def noise(mat, scale, detail=4, distortion=0, coords=None):
    tex = node(mat, "TexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = detail
    tex.inputs["Distortion"].default_value = distortion
    if coords is None:
        coords = node(mat, "TexCoord").outputs["Object"]
    link(mat, coords, tex.inputs["Vector"])
    return tex.outputs[0]


def bump(mat, height, strength=0.27, distance=0.0014):
    b = node(mat, "Bump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    link(mat, height, b.inputs["Height"])
    link(mat, b.outputs[0], shader(mat).inputs["Normal"])


def mottled(name, low, high, scale=18, metal=0, rough=0.52, grain=150):
    mat = material(name, low, rough, metal)
    col = gradient(mat, noise(mat, scale, 5), [(0.24, low), (0.74, high)])
    link(mat, col, shader(mat).inputs["Base Color"])
    bump(mat, noise(mat, grain), 0.32, 0.0012)
    return mat


def scan(name, asset, scale, tint=(1, 1, 1), metal=0, relief=0.35):
    mat = material(name, (0.2, 0.2, 0.2), metal=metal)
    bs = shader(mat)
    xyz = node(mat, "TexCoord").outputs["Object"]
    mapping = node(mat, "Mapping")
    mapping.inputs["Scale"].default_value = scale
    link(mat, xyz, mapping.inputs[0])
    # Map in object space so grain follows each board and the bevels match.
    for channel in ("Diffuse", "Rough", "nor_gl"):
        tex = node(mat, "TexImage")
        tex.image = bpy.data.images.load(
            str(DOWNLOADS / asset / (channel + ".jpg")), check_existing=True
        )
        tex.projection = "BOX"
        tex.projection_blend = 0.18
        link(mat, mapping.outputs["Vector"], tex.inputs["Vector"])
        if channel == "Diffuse":
            mix = node(mat, "MixRGB")
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1
            mix.inputs[2].default_value = (*tint, 1)
            link(mat, tex.outputs[0], mix.inputs[1])
            link(mat, mix.outputs[0], bs.inputs["Base Color"])
        elif channel == "Rough":
            tex.image.colorspace_settings.name = "Non-Color"
            link(mat, tex.outputs[0], bs.inputs["Roughness"])
        else:
            tex.image.colorspace_settings.name = "Non-Color"
            split = node(mat, "SeparateXYZ")
            link(mat, tex.outputs[0], split.inputs[0])
            # Convert the scan gradients to a small object-space relief on box projections.
            bump(mat, split.outputs[0], relief, 0.0012)
    return mat


def obj(name, data, mat=None):
    o = bpy.data.objects.new(name, data)
    scene.collection.objects.link(o)
    if mat:
        o.data.materials.append(mat)
    return o


def mesh(name, vertices, faces, mat, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    return obj(name, data, mat)


def bevel(o, width, segments=3):
    if width:
        mod = o.modifiers.new("Edge radius", "BEVEL")
        mod.width = width
        mod.segments = segments
        mod.harden_normals = True
        mod.limit_method = "ANGLE"
        norm = o.modifiers.new("Face normals", "WEIGHTED_NORMAL")
        norm.keep_sharp = True
    return o


def box(name, loc, dims, mat, r=0.002, rot=None):
    x, y, z = [a * 0.5 for a in dims]
    verts = [
        (-x, -y, -z),
        (x, -y, -z),
        (x, y, -z),
        (-x, y, -z),
        (-x, -y, z),
        (x, -y, z),
        (x, y, z),
        (-x, y, z),
    ]
    faces = [
        (3, 2, 1, 0),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    o = mesh(name, verts, faces, mat)
    o.location = loc
    if rot:
        o.rotation_euler = rot
    return bevel(o, r)


def lathe(name, loc, profile, mat, n=32, smooth=True):
    verts = []
    faces = []
    for radius, z in profile:
        for j in range(n):
            a = 2 * pi * j / n
            verts.append((cos(a) * radius, sin(a) * radius, z))
    for i in range(len(profile) - 1):
        for j in range(n):
            a = i * n + j
            b = i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.extend(
        [tuple(range(n - 1, -1, -1)), tuple(range(len(verts) - n, len(verts)))]
    )
    o = mesh(name, verts, faces, mat, smooth)
    o.location = loc
    return o


def rod(name, start, end, r, mat, n=16, edge=0):
    delta = Vector(end) - Vector(start)
    h = delta.length / 2
    o = lathe(name, (Vector(end) + Vector(start)) / 2, [(r, -h), (r, h)], mat, n, False)
    o.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
    return bevel(o, edge, 2)


def beam(name, a, b, width, depth, mat, r=0.003):
    d = Vector(b) - Vector(a)
    o = box(name, (Vector(a) + Vector(b)) / 2, (width, depth, d.length), mat, r)
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    return o


def stone(name, loc, radii, mat, irregular=0.12, res=2, smooth=False):
    data = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=res, radius=1)
    for v in bm.verts:
        v.co = tuple(
            a * b * uniform(1 - irregular, 1 + irregular) for a, b in zip(v.co, radii)
        )
    bm.to_mesh(data)
    bm.free()
    o = obj(name, data, mat)
    o.location = loc
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    return o


def tube(name, pts, r, mat, closed=False):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = r
    data.bevel_resolution = 2
    data.use_fill_caps = True
    s = data.splines.new("POLY")
    s.points.add(len(pts) - 1)
    for p, xyz in zip(s.points, pts):
        p.co = (*xyz[:3], 1)
        if len(xyz) == 4:
            p.radius = xyz[3]
    s.use_cyclic_u = closed
    return obj(name, data, mat)


def ring(loc, rx, ry, r, mat, rot=(0, 0, 0), name="Hoop"):
    pts = [(rx * cos(a * 2 * pi / 40), ry * sin(a * 2 * pi / 40), 0) for a in range(40)]
    o = tube(name, pts, r, mat, True)
    o.location = loc
    o.rotation_euler = rot
    return o


def light(name, location, power, color, radius, target=None):
    data = bpy.data.lights.new(name, "AREA" if target else "POINT")
    data.energy = power
    data.color = color
    o = obj(name, data)
    o.location = location
    if target:
        data.shape = "DISK"
        data.size = radius
        o.rotation_euler = (
            (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
        )
    else:
        data.shadow_soft_size = radius
    return o


wood = scan("Hand-hewn oak", "medieval_wood", (1.05, 1.35, 1.2), (0.75, 0.6, 0.48))
plank = scan("Weathered timber", "rough_wood", (0.85, 0.9, 0.9), (0.78, 0.64, 0.5))
board = scan(
    "Oiled butcher block", "wood_table_worn", (1.45, 1.45, 1.45), (1.25, 1.0, 0.7)
)
granite = scan("Hewn stone", "dark_rock", (2, 2, 2), (0.84, 0.86, 0.9), relief=0.5)
bark = scan("Birch", "bark_brown_02", (2.5, 2.5, 1.5))
flagstone = scan(
    "Stone floor", "monastery_stone_floor", (0.48, 0.48, 0.48), (0.42, 0.46, 0.48)
)
iron = mottled(
    "Forged iron", (0.012, 0.017, 0.022), (0.126, 0.112, 0.09), 9, 0.74, 0.38, 230
)
burnished = mottled(
    "Polished edges", (0.044, 0.043, 0.043), (0.27, 0.245, 0.20), 20, 0.78, 0.34
)
brass = mottled("Brass", (0.23, 0.104, 0.029), (0.74, 0.418, 0.11), 25, 0.78, 0.31)
copper = mottled(
    "Beaten copper", (0.16, 0.049, 0.021), (0.58, 0.21, 0.065), 18, 0.81, 0.32
)
ash = mottled("Cinders", (0.0015, 0.001, 0.001), (0.045, 0.032, 0.026), 84, 0.04, 0.83)
rope = mottled("Braided linen", (0.14, 0.065, 0.024), (0.48, 0.255, 0.114), 188)
ceramic = mottled(
    "Glazed blue stoneware", (0.008, 0.032, 0.046), (0.07, 0.214, 0.24), 13, 0.06, 0.23
)
cream = mottled("Fired clay", (0.14, 0.066, 0.032), (0.53, 0.31, 0.15), 25, rough=0.28)
black = material("Charcoal", (0.005, 0.005, 0.005))

"""Fractured iron ore. A common radial surface drives contact and appearance."""

from functools import lru_cache

import numpy as np
from PIL import Image
from pxr import Sdf, UsdGeom, UsdShade
from scipy.ndimage import map_coordinates
from scipy.spatial import ConvexHull

from env.assets import ROOT


def noise(p, scale, seed):
    lattice = np.random.default_rng(seed).normal(size=(32, 32, 32))
    return map_coordinates(
        lattice, np.moveaxis(p * scale, -1, 0), order=1, mode="grid-wrap"
    )


def field(direction, i):
    """Plane cuts in a 48 x 42 x 50 mm envelope, with opposed grip faces."""
    rng = np.random.default_rng(3956 + i)
    # The upper fracture angle, lateral extent and grain vary independently.
    width = [1, 0.91, 1, 0.94, 1, 0.86][i]
    height = [0.84, 1, 0.76, 0.93, 0.82, 1][i]
    scaled = direction * np.array((width, 1.0, 1.0))
    a, b, c = np.moveaxis(scaled, -1, 0)
    inverse = np.maximum.reduce((abs(a) / width, abs(b), -c, c / height))
    for k in range(17):
        axis = rng.normal(size=3)
        axis /= np.linalg.norm(axis)
        reach = rng.uniform(0.92, 1.17)
        # Keep the pinch belt and a small bearing patch at the foot.
        reach = max(
            reach,
            0.43 * abs(axis[0]) + 0.43 * abs(axis[2]) + abs(axis[1]),
            0.43 * (abs(axis[0]) + abs(axis[1])) - axis[2],
        )
        inverse = np.maximum(inverse, (np.einsum("...i,i->...", scaled, axis)) / reach)
    tilt = (-0.43, 0.52, 0.56, -0.56, 0.3, -0.32)[i]
    inverse = np.maximum(
        inverse, (c + tilt * a + rng.uniform(-0.28, 0.28) * b) / (height * 0.76)
    )
    raw = scaled / inverse[..., None]
    x, y, z = np.moveaxis(raw, -1, 0)
    grip = (
        np.clip((np.abs(y) - 0.87) * 12, 0, 1)
        * np.clip((0.65 - np.abs(z)) * 6, 0, 1)
        * np.clip((0.63 - np.abs(x)) * 6, 0, 1)
    )
    foot = np.clip((-z - 0.85) * 10, 0, 1)
    rough = (
        0.025 * noise(raw, 3, 41 + i)
        + 0.027 * noise(raw, 7, 189 + i)
        + 0.016 * noise(raw, 18, 538 + i)
        + 0.008 * noise(raw, 45, 97 + i)
    )
    fracture = np.abs(
        x * 0.64 + z * 0.56 - y * 0.38 + 0.23 * noise(raw, 2, 709 + i) - 0.19
    )
    chip = 0.115 * np.maximum(0.0, 1 - fracture / 0.13) * np.maximum(0, z + 0.37)
    radius = 1 + (1 - np.maximum(grip, foot)) * (rough - 0.018 - chip)
    return np.clip(raw * radius[..., None], -1, 1) * [0.024, 0.021, 0.025]


def dirs(u, v):
    theta = 2 * np.pi * u
    phi = (v - 0.5) * np.pi
    return np.stack(
        [np.cos(theta) * np.cos(phi), np.sin(theta) * np.cos(phi), np.sin(phi)], axis=-1
    )


def bake(i):
    """Continuous mineral deposits sampled in 3D, including across the UV seam."""
    target = ROOT / "iron-v3" / f"ore{i}.png"
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    v, u = np.mgrid[0:512, 0:1024]
    p = dirs((u + 0.5) / 1024, 1 - (v + 0.5) / 512)
    grain = noise(p, 120, 17 + i)
    fissure = (
        noise(p, 4, 309 + i)
        + 0.47 * noise(p, 13, 351 + i)
        + 0.19 * noise(p, 29, 937 + i)
    )
    stone = (
        noise(p, 8, 47 + i)
        + 0.47 * noise(p, 27, 87 + i)
        + 0.38 * noise(p, 56, 82 + i)
        + 0.29 * grain
    )
    rust = np.clip(
        (fissure + stone * 0.28 + [0.03, -0.19, 0.23, 0.12, -0.25, 0.06][i]) * 1.8, 0, 1
    )
    host = np.array([0.082, 0.076, 0.073]) * (1 + stone[..., None] * 0.38)
    oxidized = np.array([0.34, 0.092, 0.027]) * (1 + stone[..., None] * 0.43)
    rock = host + (oxidized - host) * rust[..., None]
    # Local inclusions run along short broken cracks.
    vein = np.maximum(0.0, 1 - abs(fissure - 0.67) * 13) * np.clip(stone * 2, 0, 1)
    color = rock + vein[..., None] * [0.24, 0.18, 0.12]
    color *= np.clip(0.85 + grain * 0.24, 0.10, 1.8)[..., None]
    color += np.maximum(0.0, grain - 1.32)[..., None] * 0.25
    pixels = np.clip(255 * np.power(np.maximum(color, 0), 1 / 2.2), 0, 255).astype(
        np.uint8
    )
    tmp = target.with_suffix(".tmp")
    Image.fromarray(pixels).save(tmp, format="PNG")
    tmp.replace(target)
    return target


@lru_cache(maxsize=6)
def specimen(i):
    # A shared pole and periodic vertex indexing keep the surface watertight.
    n = 96
    m = 48
    v, u = np.mgrid[1:m, :n]
    ring = dirs(u.ravel() / n, v.ravel() / m)
    points = field(np.vstack(([0, 0, -1], ring, [0, 0, 1])), i)
    a = np.arange(n * (m - 1)).reshape(m - 1, n) + 1
    b = np.roll(a, -1, axis=1)
    polar = np.stack((np.zeros(n, dtype=int), b[0], a[0]), axis=1)
    low = np.stack((a[:-1], b[:-1], a[1:]), axis=2).reshape(-1, 3)
    high = np.stack((b[:-1], b[1:], a[1:]), axis=2).reshape(-1, 3)
    north = np.stack((a[-1], b[-1], np.full(n, len(points) - 1)), axis=1)
    faces = np.vstack((polar, low, high, north))
    e, f, g = points[faces].transpose(1, 0, 2)
    normals = np.zeros_like(points)
    fn = np.cross(f - e, g - e)
    for k in range(3):
        np.add.at(normals, faces[:, k], fn)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    st = np.vstack(([0, 0], np.stack((u.ravel() / n, v.ravel() / m), axis=1), [0, 1]))[
        faces
    ]
    seam = np.ptp(st[:, :, 0], axis=1) > 0.5
    st[:, :, 0] += seam[:, None] & (st[:, :, 0] < 0.5)
    st[:n, 0, 0] = st[:n, 1:, 0].mean(axis=1)
    st[-n:, 2, 0] = st[-n:, :2, 0].mean(axis=1)
    return points, faces, normals, st


def add_ore(stage, parent_path, i):
    points, faces, normals, st = specimen(i)
    mesh = UsdGeom.Mesh.Define(stage, parent_path + "/Specimen")
    mesh.CreatePointsAttr(points.astype(np.float32))
    mesh.CreateFaceVertexCountsAttr([3] * len(faces))
    mesh.CreateFaceVertexIndicesAttr(faces.ravel().astype(np.int32))
    mesh.CreateSubdivisionSchemeAttr("none")
    mesh.CreateNormalsAttr(normals.astype(np.float32))
    mesh.SetNormalsInterpolation("vertex")
    uv = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar(
        "st", Sdf.ValueTypeNames.TexCoord2fArray, "faceVarying"
    )
    uv.Set(st.reshape(-1, 2).astype(np.float32))
    path = f"/World/PanelLooks/Ore{i}"
    material = UsdShade.Material.Define(stage, path)
    shader = UsdShade.Shader.Define(stage, path + "/Surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(0.39)
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.64)
    reader = UsdShade.Shader.Define(stage, path + "/UV")
    reader.CreateIdAttr("UsdPrimvarReader_float2")
    reader.CreateInput("varname", Sdf.ValueTypeNames.Token).Set("st")
    tex = UsdShade.Shader.Define(stage, path + "/Minerals")
    tex.CreateIdAttr("UsdUVTexture")
    tex.CreateInput("file", Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath(str(bake(i))))
    tex.CreateInput("sourceColorSpace", Sdf.ValueTypeNames.Token).Set("sRGB")
    tex.CreateInput("wrapS", Sdf.ValueTypeNames.Token).Set("repeat")
    tex.CreateInput("st", Sdf.ValueTypeNames.Float2).ConnectToSource(
        reader.CreateOutput("result", Sdf.ValueTypeNames.Float2)
    )
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).ConnectToSource(
        tex.CreateOutput("rgb", Sdf.ValueTypeNames.Float3)
    )
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)
    return points


@lru_cache(maxsize=6)
def contact_points(i):
    """Greedily bound the PhysX mesh to 124 vertices and 244 triangles."""
    p = specimen(i)[0]

    # The resting and gripping planes must be preserved exactly.
    hull = ConvexHull(p)
    pool = p[hull.vertices]
    keep = set()
    for ax, sgn in ((1, 1), (1, -1), (2, -1), (0, 1), (0, -1), (2, 1)):
        k = pool[:, ax] * sgn
        keep.update(np.where(k >= k.max() - 1.0e-9)[0])
    while len(keep) < 124:
        trial = ConvexHull(pool[sorted(keep)])
        d = (
            np.einsum("ik,jk->ij", pool, trial.equations[:, :3]) + trial.equations[:, 3]
        ).max(axis=1)
        if d.max() < 0.00015:
            break
        keep.add(int(d.argmax()))
    return pool[sorted(keep)]

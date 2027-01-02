"""Rebuild link parameters and USD geometry from a pinned arm and Franka Hand.
Run in a separate checkout using the sources and versions listed in ASSETS.md.
"""

import gzip, hashlib, json, sys, shutil
from pathlib import Path
import mujoco as mj
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from pxr import Usd, UsdGeom as G, UsdShade as S, Sdf, Gf, Vt

ROOT = Path(__file__).resolve().parent
REV = "75baad4273c9baa79bbafd158a96098831a96b3a"
sys.path.insert(0, str(ROOT.parent))
from env.model import ik, use_parallel

use_parallel()

KIND = "gen3"
FIRST = (0.385, 0.1, 0.336)


def rot(q):
    return Rotation.from_quat(np.roll(q, -1))


def quat(r):
    return np.roll(r.as_quat(), 1).tolist()


def geometry(m, i):
    j = int(m.geom_dataid[i])
    start = m.mesh_vertadr[j]
    vertices = m.mesh_vert[start : start + m.mesh_vertnum[j]]
    k = m.mesh_faceadr[j]
    faces = m.mesh_face[k : k + m.mesh_facenum[j]]
    return rot(m.geom_quat[i]).apply(vertices) + m.geom_pos[i], faces


def simplify(points):
    # Support vertices on a deterministic direction set. Convex collision
    # proxies stay inside the source mesh's hull.
    i = np.arange(384) + 0.5
    z = 1.0 - 2 * i / len(i)
    r = np.sqrt(1 - z * z)
    u = i * 2.399963229728653
    axes = np.vstack(
        (np.column_stack((r * np.sin(u), r * np.cos(u), z)), np.eye(3), -np.eye(3))
    )
    v = points[np.unique((points @ axes.T).argmax(axis=0))]
    hull = ConvexHull(v)
    f = hull.simplices.copy()
    a, b, c = v[f].transpose(1, 0, 2)
    flip = (np.cross(b - a, c - a) * hull.equations[:, :3]).sum(1) < 0
    f[flip] = f[flip][:, ::-1]
    return dict(
        kind="hull",
        xyz=[0] * 3,
        quat=[1, 0, 0, 0],
        vertices=v.round(7).tolist(),
        faces=f.tolist(),
    )


def export(arm, panda):
    kin = KIND == "gen3"
    model = mj.MjModel.from_xml_path(str(arm))
    finger = mj.MjModel.from_xml_path(str(panda))
    q = ik(FIRST)
    data = mj.MjData(model)
    data.qpos[:] = q
    mj.mj_forward(model, data)
    assert model.njnt == 7 and model.nbody == 9
    site = Rotation.from_matrix(data.site_xmat[0].reshape((3, 3)))
    flange = site * Rotation.from_euler("z", np.pi)
    check = data.site_xpos[0] + flange.apply([0, 0, 0.1034])
    print("home", q, "tool", check, "orientation", quat(flange))
    expected = np.asarray(FIRST) - np.array([BASE_X, 0, 0])
    assert np.allclose(check, expected, atol=2e-6)
    assert np.allclose(flange.as_matrix(), np.diag([1, -1, -1]), atol=1.0e-6)
    out = dict(
        revision=REV,
        xml_sha256=hashlib.sha256(arm.read_bytes()).hexdigest(),
        hand_sha256=hashlib.sha256(panda.read_bytes()).hexdigest(),
        model=KIND,
        home=[*q, 0.04, 0.04],
        links={},
    )
    stage = Usd.Stage.CreateInMemory()
    G.SetStageMetersPerUnit(stage, 1.0)
    G.SetStageUpAxis(stage, "Z")
    G.Xform.Define(stage, "/World/Bodies")
    colors = {}

    def mat(rgb):
        rgb = tuple(map(float, rgb))
        if rgb in colors:
            return colors[rgb]
        p = "/World/Materials/finish" + str(len(colors))
        material = S.Material.Define(stage, p)
        sh = S.Shader.Define(stage, p + "/standard")
        sh.CreateIdAttr("UsdPreviewSurface")
        sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb))
        sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(0.24)
        sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.34)
        material.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
        colors[rgb] = material
        return material

    hand_names = ("hand", "left_finger", "right_finger")
    for number, name in enumerate([f"link{i}" for i in range(8)] + list(hand_names)):
        m = finger if number >= 8 else model
        idx = m.body(name).id if m is finger else number + 1
        body = m.body(idx)
        offset = body.pos.copy()
        ori = rot(body.quat)
        parent = (
            ""
            if number == 0
            else (
                ["link7", "hand", "hand"][number - 8]
                if m is finger
                else f"link{number - 1}"
            )
        )
        if name == "hand":
            offset = model.site_pos[0]
            ori = rot(model.site_quat[0]) * Rotation.from_euler("z", np.pi)
        if m is finger:
            b = out["links"][parent]
            par = rot(b["quat"])
            orient = par * ori
            xyz = np.asarray(b["xyz"]) + par.apply(offset)
            if name != "hand":
                xyz += orient.apply([0, 0.04, 0])
        else:
            xyz = data.xpos[idx]
            orient = rot(data.xquat[idx])
        item = dict(
            parent=parent,
            source=body.name,
            offset=offset.tolist(),
            orientation=quat(ori),
            xyz=xyz.tolist(),
            quat=quat(orient),
            mass=float(body.mass[0]),
            center=body.ipos.tolist(),
            inertia=body.inertia.tolist(),
            principal=body.iquat.tolist(),
            shapes=[],
        )
        if body.jntnum[0]:
            j = m.joint(int(body.jntadr[0]))
            assert not j.pos.any()
            limits = j.range.tolist() if j.limited[0] else [-2 * np.pi, 2 * np.pi]
            item.update(
                joint=j.name if m is finger else f"joint{number}",
                limits=limits,
                axis=j.axis.tolist(),
            )
        out["links"][name] = item
        path = "/World/Bodies/b" + str(number + 1) + "_" + name
        G.Xform.Define(stage, path)
        for i in np.where(m.geom_bodyid == idx)[0]:
            g = m.geom(i)
            if g.contype[0] or g.conaffinity[0]:
                shape = dict(xyz=g.pos.tolist(), quat=g.quat.tolist())
                if g.type[0] == mj.mjtGeom.mjGEOM_BOX:
                    shape.update(kind="box", size=(2 * g.size).tolist())
                elif g.type[0] == mj.mjtGeom.mjGEOM_SPHERE:
                    shape.update(kind="sphere", radius=float(g.size[0]))
                else:
                    assert g.type[0] == mj.mjtGeom.mjGEOM_MESH
                    pts, faces = geometry(m, i)
                    if m is finger:
                        shape.update(
                            kind="hull",
                            vertices=m.mesh_vert[
                                m.mesh_vertadr[g.dataid[0]] : m.mesh_vertadr[
                                    g.dataid[0]
                                ]
                                + len(pts)
                            ]
                            .astype(float)
                            .round(7)
                            .tolist(),
                            faces=faces.tolist(),
                        )
                    else:
                        shape = simplify(pts)
                item["shapes"].append(shape)
                continue
            pts, faces = geometry(m, i)
            node = G.Mesh.Define(stage, path + "/piece" + str(i))
            node.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts.astype(np.float32)))
            node.CreateFaceVertexCountsAttr(
                Vt.IntArray.FromNumpy(np.full(len(faces), 3, dtype=np.int32))
            )
            node.CreateFaceVertexIndicesAttr(
                Vt.IntArray.FromNumpy(faces.astype(np.int32).ravel())
            )
            node.CreateSubdivisionSchemeAttr("none")
            node.CreateDoubleSidedAttr(True)
            normals = np.zeros_like(pts)
            a, b, c = pts[faces].transpose(1, 0, 2)
            dirs = np.cross(b - a, c - a)
            for j in range(3):
                np.add.at(normals, faces[:, j], dirs)
            normals /= np.maximum(1e-10, np.linalg.norm(normals, axis=1, keepdims=True))
            node.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(normals.astype(np.float32)))
            node.SetNormalsInterpolation(G.Tokens.vertex)
            if m is model and kin:
                rgb = (0.16, 0.195, 0.22) if number in (0, 7) else (0.70, 0.76, 0.79)
            else:
                rgb = (
                    m.mat_rgba[g.matid[0], :3] if g.matid[0] >= 0 else g.rgba[:3]
                ) ** 1.9
            S.MaterialBindingAPI.Apply(node.GetPrim()).Bind(mat(rgb))
    print(
        "moving links",
        len(out["links"]),
        "masses",
        [d["mass"] for d in out["links"].values()],
    )
    (ROOT / "model.json.gz").write_bytes(
        gzip.compress(
            json.dumps(out, separators=(",", ":"), allow_nan=False).encode(), mtime=0
        )
    )
    stage.GetRootLayer().Export(str(ROOT / "robot.usdc"))
    shutil.copyfile(arm.parent / "LICENSE", ROOT / "ARM-LICENSE.txt")
    shutil.copyfile(panda.parent / "LICENSE", ROOT / "PANDA-LICENSE.txt")


BASE_X = 0.0
if __name__ == "__main__":
    export(Path(sys.argv[1]), Path(sys.argv[2]))

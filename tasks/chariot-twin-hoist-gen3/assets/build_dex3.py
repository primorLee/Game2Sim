"""Convert the pinned Unitree right hand and add the mechanical adapter and pads."""

import gzip, hashlib, json, shutil
from xml.etree import ElementTree as ET
from pathlib import Path
from scipy.spatial.transform import Rotation as Rot
from scipy.spatial import ConvexHull
import sys
import numpy as np


def stl(p):
    with open(p, "rb") as f:
        f.seek(80)
        n = int.from_bytes(f.read(4), "little")
        raw = np.fromfile(f, dtype=[("data", "<f4", (12,)), ("attr", "<u2")], count=n)
        assert len(raw) == n and not f.read(1)
    pts, idx = np.unique(raw["data"][:, 3:].reshape(-1, 3), axis=0, return_inverse=True)
    return pts.astype(float), idx.reshape(-1, 3)


def vec(t):
    return np.fromstring(t, sep=" ")


def pieces(folder):
    root = ET.parse(Path(folder) / "dex.urdf")
    palm = {}
    for j in root.findall("joint"):
        key = j.get("name")
        if not key.startswith("right_hand"):
            continue
        link = j.find("child").get("link")
        parent = j.find("parent").get("link")
        offset = vec(j.find("origin").get("xyz"))
        assert not vec(j.find("origin").get("rpy")).any()
        lu = root.find(f"link[@name='{link}']")
        mass = float(lu.find("inertial/mass").get("value"))
        com = vec(lu.find("inertial/origin").get("xyz"))
        t = lu.find("inertial/inertia")
        I = np.array(
            [
                [float(t.get("i" + "".join(sorted((a, b))))) for b in "xyz"]
                for a in "xyz"
            ]
        )
        pts, faces = stl(Path(folder) / "meshes" / (link + ".STL"))
        hull = ConvexHull(pts)
        name = link[11:-5]
        body = dict(
            offset=offset,
            link=link,
            mass=mass,
            center=com,
            inertia=I,
            p=pts,
            faces=faces,
            v=pts[hull.vertices],
        )
        if j.get("type") != "fixed":
            axis = vec(j.find("axis").get("xyz"))
            body.update(
                axis=axis,
                parent=parent[11:-5],
                **{
                    n: float(j.find("limit").get(n))
                    for n in ("lower", "upper", "effort", "velocity")
                },
            )
        palm[name] = body
    return palm


def frames(part, q):
    all_poses = {"palm": (np.zeros(3), np.eye(3))}
    for d, x in zip(list(part)[1:], q):
        b = part[d]
        p, r = all_poses[b["parent"]]
        all_poses[d] = (
            p + r @ b["offset"],
            r @ Rot.from_rotvec(b["axis"] * x).as_matrix(),
        )
    return all_poses


def verts(part, q):
    return {d: part[d]["v"] @ r.T + p for d, (p, r) in frames(part, q).items()}


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from env.hand import targets, MID, ROLL, STANDOFF, PARTS, PAD, CENTRE, TCP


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


def principal(parts):
    m = sum(x[0] for x in parts)
    c = sum(x[0] * x[1] for x in parts) / m
    t = np.zeros((3, 3))
    for w, r, I in parts:
        d = r - c
        t += I + w * (np.dot(d, d) * np.eye(3) - np.outer(d, d))
    D, P = np.linalg.eigh(t)
    if np.linalg.det(P) < 0:
        P[:, 0] *= -1
    assert min(D) > 0 and D[0] + D[1] >= D[2] - 1e-9
    return dict(mass=m, center=c.tolist(), inertia=D.tolist(), principal=quat(P))


def quat(R):
    return np.roll(Rot.from_matrix(R).as_quat(), 1).tolist()


def compile_model(src):
    part = pieces(src)
    assert list(part) == ["palm", *PARTS]
    raw = frames(part, targets(0.080))
    s, c = np.sin(ROLL), np.cos(ROLL)
    rot = np.array([[0.0, 0.0, -1.0], [-s, c, 0.0], [c, s, 0.0]])
    tr = np.array([0.0, MID, STANDOFF])
    flip = np.diag([1.0, -1.0, -1.0])
    assets = {}
    out = {}
    for name, info in part.items():
        palm = name == "palm"
        link = "hand" if palm else info["link"]
        R, d = (rot, tr) if palm else (np.eye(3), np.zeros(3))
        points = info["p"] @ R.T + d
        self_mass = [(info["mass"], R @ info["center"] + d, R @ info["inertia"] @ R.T)]
        b = out[link] = dict(source=info["link"], shapes=[simplify(points)])
        assets[link] = (points, info["faces"])

        def box(pos, size, mass):
            pos, size = np.asarray(pos), np.asarray(size)
            b["shapes"].append(
                dict(
                    kind="box", size=size.tolist(), xyz=pos.tolist(), quat=[1, 0, 0, 0]
                )
            )
            self_mass.append((mass, pos, np.diag(mass / 12 * (sum(size**2) - size**2))))

        if palm:
            # Rigid bridge and two clevis plates. Coordinates in the downward tool frame.
            box([0.0, 0.020, 0.004], [0.056, 0.078, 0.008], 0.058)
            for sign in (-1, 1):
                box([0.024 * sign, 0.040, 0.019], [0.007, 0.028, 0.024], 0.011)
        else:
            par = info["parent"]
            p, r = raw[name]
            base = par == "palm"
            b.update(
                parent="hand" if base else part[par]["link"],
                joint=link.replace("_link", "_joint"),
                xyz=(flip @ (rot @ p + tr)).tolist(),
                quat=quat(flip @ rot @ r),
                offset=(rot @ info["offset"] + tr if base else info["offset"]).tolist(),
                orientation=quat(rot) if base else [1.0, 0.0, 0.0, 0.0],
                axis=info["axis"].tolist(),
                limits=[info["lower"], info["upper"]],
                velocity=info["velocity"],
                effort=info["effort"],
            )
            if name in ("index_1", "middle_1"):
                box(
                    [CENTRE, PAD - 0.0045, -0.0075 if name == "index_1" else 0.0075],
                    [0.025, 0.009, 0.025],
                    0.006,
                )
            if name == "thumb_2":
                box([PAD - 0.0045, CENTRE, 0.0], [0.009, 0.025, 0.034], 0.008)
        b.update(principal(self_mass))
    meta = dict(
        links=out,
        urdf_sha256=hashlib.sha256((src / "dex.urdf").read_bytes()).hexdigest(),
    )
    (HERE / "dex3.json.gz").write_bytes(
        gzip.compress(
            json.dumps(meta, separators=(",", ":"), allow_nan=False).encode(), mtime=0
        )
    )
    shutil.copyfile(src / "LICENSE", HERE / "DEX3-LICENSE.txt")
    print(len(out), "links", sum(x["mass"] for x in out.values()), "kg", TCP, "m")
    return assets, out


def display(assets, links):
    import fast_simplification as fs
    from pxr import Usd, UsdShade, Sdf, Gf, UsdGeom as G, Vt

    stage = Usd.Stage.CreateInMemory()
    G.SetStageUpAxis(stage, "Z")
    G.SetStageMetersPerUnit(stage, 1.0)
    # One small overlay. Suppress the old display parts, retain all moving arm links.
    for name in ("b9_hand", "b10_left_finger", "b11_right_finger"):
        stage.OverridePrim("/World/Bodies/" + name).SetActive(False)

    def paint(name, base, rough, metal):
        path = "/World/DexFinish/" + name
        mat = UsdShade.Material.Define(stage, path)
        shader = UsdShade.Shader.Define(stage, path + "/material")
        shader.CreateIdAttr("UsdPreviewSurface")
        for label, t, val in (
            ("diffuseColor", Sdf.ValueTypeNames.Color3f, Gf.Vec3f(*base)),
            ("roughness", Sdf.ValueTypeNames.Float, rough),
            ("metallic", Sdf.ValueTypeNames.Float, metal),
        ):
            shader.CreateInput(label, t).Set(val)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        return mat

    black = paint("black", (0.031, 0.042, 0.052), 0.29, 0.36)
    ivory = paint("shell", (0.68, 0.72, 0.76), 0.34, 0.31)
    metal = paint("machined", (0.18, 0.26, 0.30), 0.25, 0.69)
    rubber = paint("pads", (0.95, 0.294, 0.036), 0.55, 0.03)
    groove = paint("ribs", (0.46, 0.117, 0.023), 0.55, 0.02)

    def bind(node, mat):
        UsdShade.MaterialBindingAPI.Apply(node.GetPrim()).Bind(mat)

    for i, (name, (pts, faces)) in enumerate(assets.items()):
        route = "/World/Bodies/d" + str(i) + "_" + name
        G.Xform.Define(stage, route)
        mesh = G.Mesh.Define(stage, route + "/shell")
        if len(faces) > 3000:
            pts, faces = fs.simplify(
                pts, faces.astype("i4"), target_count=7000 if i == 0 else 3000
            )
        mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts.astype("f4")))
        mesh.CreateFaceVertexCountsAttr(
            Vt.IntArray.FromNumpy(np.full(len(faces), 3, dtype="i4"))
        )
        mesh.CreateFaceVertexIndicesAttr(
            Vt.IntArray.FromNumpy(faces.astype("i4").ravel())
        )
        mesh.CreateSubdivisionSchemeAttr("none")
        mesh.CreateDoubleSidedAttr(True)
        normal = np.zeros_like(pts)
        a, b, c = pts[faces].transpose(1, 0, 2)
        area = np.cross(b - a, c - a)
        for j in range(3):
            np.add.at(normal, faces[:, j], area)
        normal /= np.maximum(1e-10, np.linalg.norm(normal, axis=1, keepdims=True))
        mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(normal.astype("f4")))
        mesh.SetNormalsInterpolation(G.Tokens.vertex)
        bind(mesh, black if i == 0 or name.endswith("_0_link") else ivory)

        def plate(sub, pos, size, mat):
            p = G.Cube.Define(stage, route + "/" + sub)
            p.CreateSizeAttr(1.0)
            p.AddTranslateOp().Set(Gf.Vec3d(*pos))
            p.AddScaleOp().Set(Gf.Vec3f(*size))
            bind(p, mat)

        for j, shape in enumerate(links[name]["shapes"][1:]):
            plate(
                "plate" + str(j),
                shape["xyz"],
                shape["size"],
                metal if i == 0 else rubber,
            )
            if i:
                # The 0.06 mm dark stripes indicate the inboard contact face.
                u, v = (0, 1) if "thumb" in name else (1, 0)
                for n in range(5):
                    centre = shape["xyz"].copy()
                    size = shape["size"].copy()
                    centre[u] = PAD
                    centre[v] += (n - 2) * 0.004
                    size[u], size[v] = 0.00006, 0.0007
                    plate("rib" + str(n), centre, size, groove)
    stage.GetRootLayer().Export(str(HERE / "dex3.usdc"))


if __name__ == "__main__":
    result = compile_model(Path(sys.argv[1]))
    display(*result)

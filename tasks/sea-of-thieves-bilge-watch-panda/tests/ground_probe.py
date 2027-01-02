"""Measure support mesh clearance in replay, without advancing the simulator."""

from pathlib import Path
import hashlib
import json


def sole(path, prim):
    import numpy as np
    from pxr import Usd, UsdGeom, Gf
    from scipy.spatial import ConvexHull

    s = Usd.Stage.Open(str(path))
    base = s.GetPrimAtPath(prim)
    UsdGeom.Xformable(base).MakeMatrixXform().Set(Gf.Matrix4d(1))
    points = []
    for item in Usd.PrimRange(base):
        if not item.IsA(UsdGeom.Mesh):
            continue
        M = np.asarray(
            UsdGeom.Xformable(item).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
        )
        points.append(
            np.asarray(UsdGeom.Mesh(item).GetPointsAttr().Get()) @ M[:3, :3] + M[3, :3]
        )
    xyz = np.vstack(points)
    return xyz[ConvexHull(xyz).vertices]


def series(task):
    import numpy as np
    from scipy.spatial.transform import Rotation

    t = Path(task)
    wheeled = (t / "assets/carrier.usdc").exists()
    names = (
        ["wheel" + str(i) for i in range(4)]
        if wheeled
        else ["left_ankle_roll_link", "right_ankle_roll_link"]
    )
    if wheeled:
        wheel = sole(t / "assets/carrier.usdc", "/Carrier/tire")
        feet = [wheel] * 4
    else:
        feet = [sole(t / "assets/display.usdc", "/Robot/" + n) for n in names]
    stats = []
    for file in sorted((t / "results/states").glob("*.npz")):
        d = np.load(file, allow_pickle=False)
        keys = list(d["names"])
        links = np.concatenate(
            [
                np.cumsum(d[k], axis=0, dtype=np.int16) / scale
                for k, scale in [("xyz", 5000.0), ("xyzw", 32000.0)]
            ],
            axis=-1,
        )
        idx = d["frames"]
        loads = d["foot_Ns"][idx, : len(names)] / 0.02
        sec = d["step"][idx] * json.loads(str(d["report"]))["events"][0]["dt_s"]
        if len(idx) != len(links):
            raise ValueError(f"wrong pose count in {file}")
        heights = []
        for col, (mesh, name) in enumerate(zip(feet, names)):
            p = links[:, keys.index(name)]
            if wheeled:
                # Match the wheel mesh basis and encoder sign in the renderer.
                R = (
                    Rotation.from_quat(links[:, keys.index("chassis"), 3:])
                    * Rotation.from_euler("z", -np.pi / 2)
                    * Rotation.from_euler("x", -d["rotor"][idx, col])
                )
            else:
                R = Rotation.from_quat(p[:, 3:])
            bottom = (R.as_matrix()[:, 2, :] @ mesh.T).min(1) + p[:, 2]
            heights.append(1000 * bottom)
        d.close()
        heights = np.array(heights).T
        for i, (a, q) in enumerate(zip(heights, loads)):
            stats.append(
                (
                    float(min(a)),
                    float(a[np.argmax(q)]),
                    float(max(q)),
                    float(sec[i]),
                    file.stem,
                    int(i),
                )
            )
    z = np.array([row[0] for row in stats])
    h = np.array([row[1] for row in stats if row[2] >= 100.0])
    return dict(
        input_sha256=inputs(t),
        percentiles=[0, 1, 50, 99, 100],
        files=len(set(row[4] for row in stats)),
        frames=len(stats),
        lowest_mesh_mm=np.round(np.percentile(z, [0, 1, 50, 99, 100]), 4).tolist(),
        loaded_at_least_100N=len(h),
        loaded_mesh_mm=np.round(np.percentile(h, [0, 1, 50, 99, 100]), 4).tolist(),
        lowest=stats[int(np.argmin(z))],
        highest=stats[int(np.argmax(z))],
        above_5mm=int((z > 5).sum()),
        below_minus_5mm=int((z < -5).sum()),
    )


def inputs(task):
    """Hash each input in sorted order, with its path relative to this task."""
    h = hashlib.sha256()
    root = task / "assets"
    mesh = root / (
        "carrier.usdc" if (root / "carrier.usdc").is_file() else "display.usdc"
    )
    for p in [mesh, *sorted((task / "results/states").glob("*.npz"))]:
        h.update(p.relative_to(task).as_posix().encode() + b"\x00")
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


if __name__ == "__main__":
    print(json.dumps(series(Path(__file__).resolve().parents[1]), indent=2))

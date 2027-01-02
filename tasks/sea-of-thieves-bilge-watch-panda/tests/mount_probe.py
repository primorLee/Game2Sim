"""Compare the rendered mounting plane with the moving root in archived poses."""

from pathlib import Path

if __package__:
    from .mount_record import inputs_digest, validate
else:
    from mount_record import inputs_digest, validate
import json
import gzip
import tempfile
import numpy as np
from pxr import Gf, Usd, UsdGeom
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
HEIGHT = 0.5011
TOL = 0.00045


def vertices(prim):
    parts = []
    for child in Usd.PrimRange(prim):
        if not child.IsA(UsdGeom.Mesh):
            continue
        transform = UsdGeom.Xformable(child)
        m = np.asarray(transform.ComputeLocalToWorldTransform(Usd.TimeCode.Default()))
        xyz = np.asarray(UsdGeom.Mesh(child).GetPointsAttr().Get())
        parts.append(xyz @ m[:3, :3] + m[3, :3])
    return np.vstack(parts)


def foot(src):
    stage = Usd.Stage.Open(str(src))
    link = next(
        b
        for b in stage.GetPrimAtPath("/World/Bodies").GetChildren()
        if b.GetName().endswith("_link0")
    )
    UsdGeom.Xformable(link).MakeMatrixXform().Set(Gf.Matrix4d(1))
    xyz = vertices(link)
    bottom = xyz[:, 2].min()
    return xyz[xyz[:, 2] <= bottom + 0.002], bottom


def measure():
    stage = Usd.Stage.Open(str(ASSETS / "carrier.usdc"))
    points = vertices(stage.GetPrimAtPath("/Carrier/chassis"))
    points = Rotation.from_euler("z", -90, degrees=True).apply(points)
    # Select the flat bearing plane. Screw heads above it must never count as support.
    top = points[abs(points[:, 2] - HEIGHT) < 0.000001]
    hull = ConvexHull(top[:, :2])
    edges = hull.equations
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "arm.usdc"
        path.write_bytes(gzip.decompress((ASSETS / "arm.usdc.gz").read_bytes()))
        shoe, lowest = foot(path)
    distance = -np.max((shoe[:, :2] + [0.103, 0]) @ edges[:, :2].T + edges[:, 2])
    offset = 0.0
    yaw = 0.0
    frames = 0
    recordings = sorted((ROOT / "results/states").glob("*.npz"))
    for file in recordings:
        with np.load(file, allow_pickle=False) as data:
            names = list(data["names"])
            xyz = np.cumsum(data["xyz"], axis=0, dtype=np.int16) / 5000.0
            xyzw = np.cumsum(data["xyzw"], axis=0, dtype=np.int16) / 32000.0
            links = np.concatenate([xyz, xyzw], axis=-1)
        chassis = links[:, names.index("chassis")]
        base = links[:, names.index("link0")]
        local = Rotation.from_quat(chassis[:, 3:]).inv()
        xyz = local.apply(base[:, :3] - chassis[:, :3])
        offset = max(
            offset, float(np.linalg.norm(xyz - [0.103, 0, HEIGHT], axis=1).max())
        )
        angle = local * Rotation.from_quat(base[:, 3:])
        yaw = max(yaw, float(angle.magnitude().max()))
        frames += len(base)
    # A rotation by theta moves any vertex at radius r by at most r*theta.
    shift = offset + yaw * np.linalg.norm(shoe, axis=1).max()
    margin = float(distance - shift)
    validate(abs(lowest) + shift, margin, frames, TOL)
    return dict(
        archives=len(recordings),
        inputs_sha256=inputs_digest(),
        frames=frames,
        plate_m=HEIGHT,
        nominal_edge_mm=round(float(distance) * 1000, 4),
        min_clearance_bound_mm=round(margin * 1000, 4),
        max_origin_error_mm=round(offset * 1000, 6),
        max_angle_rad=round(yaw, 8),
        vertical_tolerance_mm=1000 * TOL,
    )


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, sort_keys=True))

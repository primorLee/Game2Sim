"""Measure the actual render vertices at both interfaces in the assembly."""

from pathlib import Path
import gzip, tempfile, sys, os, json, hashlib
import numpy as np
from pxr import Gf, Usd, UsdGeom as G

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from env.model import LABEL, SHOE, PZ, PX, MODEL
from playback import read


def stage(src, cache):
    path = ROOT / "assets" / (src + ".usdc")
    if not path.exists():
        path = Path(cache) / (src + ".usdc")
        path.write_bytes(
            gzip.decompress((ROOT / "assets" / (src + ".usdc.gz")).read_bytes())
        )
    return Usd.Stage.Open(str(path))


def pieces(prim):
    for p in Usd.PrimRange(prim):
        if not p.IsA(G.Mesh):
            continue
        x = np.asarray(
            G.Xformable(p).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
        )
        yield (
            p.GetName(),
            np.asarray(G.Mesh(p).GetPointsAttr().Get()) @ x[:3, :3] + x[3, :3],
        )


def shape():
    with tempfile.TemporaryDirectory() as cache:
        carrier = stage("mine", cache)
        ch = list(pieces(carrier.GetPrimAtPath("/Mine/chassis")))
        roll = np.vstack([v for k, v in pieces(carrier.GetPrimAtPath("/Mine/tire"))])
        arm = stage("arm" if MODEL == "panda.json.gz" else "robot", cache)
        base = next(
            p
            for p in arm.GetPrimAtPath("/World/Bodies").GetChildren()
            if p.GetName().endswith("_link0")
        )
        G.Xformable(base).MakeMatrixXform().Set(Gf.Matrix4d(1))
        foot = np.vstack([v for k, v in pieces(base)])
    return ch, foot, roll


def verify(where):
    ch, foot, wheel = shape()
    planes = []
    for _, cloud in ch:
        face = cloud[abs(cloud[:, 2] - (PZ - 0.0759)) < 1e-6]
        if len(face) == 4 and np.allclose(
            np.ptp(face[:, :2], axis=0), (0.298, 0.266), atol=0.00015
        ):
            planes.append(face)
    if len(planes) != 1:
        raise ValueError("missing bearing face")
    plate = planes[0]
    lo = plate[:, :2].min(axis=0)
    hi = plate[:, :2].max(axis=0)
    if not np.allclose((hi + lo) / 2, (PX + SHOE, 0), atol=1e-6):
        raise ValueError("plate centre")
    z = float(foot[:, 2].min())
    shoe = foot[foot[:, 2] <= z + 0.002]
    footprint = shoe[:, :2] + [PX, 0]
    margin = float(min((footprint - lo).min(), (hi - footprint).min()))
    wheel_r = np.linalg.norm(wheel[:, 1:], axis=1)
    if abs(wheel_r.max() - 0.0759) > 0.00001:
        raise ValueError("tire radius")
    # Largest angular gap on the rubber bounds contact error for any roll angle.
    cyl = wheel[wheel_r > 0.075899]
    theta = np.sort(np.arctan2(cyl[:, 2], cyl[:, 1]))
    widest = np.diff(np.r_[theta, theta[0] + 2 * np.pi]).max()
    sag = 0.0759 - float(0.075899 * np.cos(widest / 2))
    gap = road = 0.0
    seen = loaded = count = bad = 0
    tracks = sorted(Path(where).glob("*.npz"))
    if not tracks:
        raise ValueError("no tracks")
    for path in tracks:
        data = read(path)
        names = list(data["names"])
        links = data["links"].astype(float)
        chassis = links[:, :, names.index("chassis")].reshape(-1, 7)
        root = links[:, :, names.index("link0")].reshape(-1, 7)

        def unit(a):
            q = a[:, 3:]
            return q / np.linalg.norm(q, axis=1, keepdims=True)

        u = unit(chassis)
        w = unit(root)
        t = np.array([PX, 0, PZ - 0.0759])
        v = 2 * np.cross(u[:, :3], t)
        actual = root[:, :3] - chassis[:, :3]
        expected = t + u[:, 3:] * v + np.cross(u[:, :3], v)
        err = np.linalg.norm(actual - expected, axis=1)
        angle = 2 * np.arccos(np.clip(abs((w * u).sum(axis=1)), 0.0, 1.0))
        gap = max(gap, float(np.max(err + angle * np.linalg.norm(shoe, axis=1).max())))
        seen += len(root)
        hubs = links[:, :, [names.index("wheel" + str(i)) for i in range(4)]].reshape(
            -1, 7
        )
        u = unit(hubs)
        tilt = abs(2 * (u[:, 0] * u[:, 2] - u[:, 1] * u[:, 3]))
        delta = (
            abs(hubs[:, 2] - 0.0759)
            + tilt * 0.050
            + 0.0759 * (1 - np.sqrt(np.maximum(0, 1 - tilt**2)))
        )
        road = max(road, float(delta.max()) + sag + 1e-6)
        loads = data["wheel_N"][1:].astype(float)
        loaded += int((loads > 1).sum())
        count += loads.size
        bad += int((np.sum(loads, axis=-1) < 100).sum())
    if (
        bad
        or not loaded
        or gap + abs(z) > 0.00045
        or margin - gap < 0.001
        or road > 0.0008
    ):
        raise ValueError(
            dict(bad=bad, loaded=loaded, gap=gap, margin=margin, road=road)
        )
    digest = hashlib.sha256()
    for name in (
        "mine.usdc.gz",
        "arm.usdc.gz" if MODEL == "panda.json.gz" else "robot.usdc",
    ):
        digest.update((ROOT / "assets" / name).read_bytes())
    return dict(
        model=LABEL,
        render_sha256=digest.hexdigest(),
        archives=len(tracks),
        arm_frames=seen,
        measured_plane_mm=round(float(plate[:, 2].mean()) * 1e3, 5),
        contact_vertices=len(shoe),
        foot_offset_bound_mm=round(1000 * (gap + abs(z)), 4),
        foot_margin_min_mm=round(1e3 * (margin - gap), 4),
        tire_road_bound_mm=round(road * 1e3, 4),
        wheel_samples=count,
        loaded_wheel_samples=loaded,
        low_support_frames=bad,
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("where", type=Path, nargs="?", default=ROOT / "results/states")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    summary = verify(args.where)
    out = json.dumps(summary, indent=2, allow_nan=False) + "\n"
    if args.write:
        (ROOT / "results/mount.json").write_text(out)
    print(out)

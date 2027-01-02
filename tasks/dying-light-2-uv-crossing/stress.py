"""Controller calibration and an unpowered negative control, outside scored trials."""

from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from env.kit import boot, stop


def calibrate(folder):
    from env.trial import Crossing
    import numpy as np

    c = Crossing(100, off=["dark_decay"], record=folder / "calibration.npz")
    snapshots = []

    def mark(label):
        state = c.read()
        keys = ["seconds", "x", "y", "heading"]
        snapshots.append(
            dict(
                phase=label,
                **{k: round(state[k], 6) for k in keys},
                height_m=round(float(c.p[2]), 6),
                speed_mps=round(float(np.linalg.norm(c.v[:2])), 6),
            )
        )

    def plan(body, points):
        body.wait(3.0)
        mark("stand")
        body.command(0.65, 0.0, 0.0, 2.0)
        mark("walk")
        body.command(0.0, 0.0, 0.20, 2.0)
        mark("turn")
        body.command(0.0, 0.0, -0.20, 2.0)
        mark("return")
        body.curl(0.80, 0.15, 0.5)
        mark("curl")
        body.curl(0.35, 0.35, 0.5)
        body.wait(2.0)
        mark("brake")

    result = c.play(plan)
    with np.load(folder / "calibration.npz", allow_pickle=False) as log:
        t = log["t"]
        standing = (t > 1.0) & (t <= 3.0)
        loads = log["feet"][standing].mean(axis=0)
        q = log["q"][:, 29:]
        action = float(abs(q[round(9.5 * 50)] - q[0]).max())
    if len(snapshots) != 6 or result["notes"] != "stopped":
        raise ValueError("Incomplete calibration")
    return dict(
        snapshots=snapshots,
        mean_load_N=[round(float(x), 4) for x in loads],
        finger_excursion_rad=round(action, 5),
    )


def coast():
    """Cancel each PD term. The declaration and limits of the body stay fixed."""
    import numpy as np
    from env.body import Body
    from env.course import make
    from env.rules import layout

    b = Body(make(layout(100)))
    t = None
    try:
        for i in range(1000):
            b.step(b.q + b.dq * b.kd / b.kp)
            if abs(b.buf).max() > 1e-4:
                raise ValueError("residual motor torque")
            p, v, w, g = b.sense()
            if t is None and (p[2] < 0.52 or g[2] > -0.60):
                t = round(b.n * 0.002, 4)
        if t is None or not np.isfinite(p).all():
            raise ValueError("unpowered control")
        return dict(first_fall_s=t, torso_after_2s_m=round(float(p[2]), 6))
    finally:
        b.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("recordings/stress"))
    a = p.parse_args()
    a.out.mkdir(exist_ok=True, parents=True)
    try:
        boot()
        report = dict(powered=calibrate(a.out), unpowered=coast())
        (a.out / "stress.json").write_text(json.dumps(report, indent=2) + "\n")
        print("STRESS_DONE", json.dumps(report), flush=True)
    finally:
        stop()

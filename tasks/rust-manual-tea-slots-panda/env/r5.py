"""Load the existing robot assets without editing the benchmark installation."""

import os
import sys
from functools import lru_cache
from math import acos, atan2, hypot, pi
from pathlib import Path

from env.bootstrap import DEFAULT, verify


@lru_cache(maxsize=1)
def bench_path():
    base = Path(os.environ.get("PHYS_LADDER", DEFAULT)).resolve()
    if not base.exists():
        raise FileNotFoundError("Run python env/bootstrap.py before playing.")
    verify(base)
    return base


@lru_cache(maxsize=1)
def kin():
    base = bench_path()
    sys.path.insert(0, str(base / "src"))
    from robot_tasks.robots.kinematics import R5Kinematics
    from robot_tasks.robots.profile import load_robot_profile

    return R5Kinematics(
        load_robot_profile(base / "configs/robots/r5_video_20261015.toml")
    )


@lru_cache(maxsize=512)
def ik(x, y, z):
    """Top-down branch for the R5a, checked by the actual Bench FK chain before use."""
    import numpy as np

    k = kin()
    yaw = atan2(y, x)
    a, b = 0.264, hypot(0.245, 0.060)
    dx, dz = hypot(x, y) - 0.020, z + 0.2392 - 0.1035
    r = hypot(dx, dz)
    q2 = pi - atan2(dz, dx) - acos((a * a + r * r - b * b) / (2 * a * r))
    q3 = acos((a * a + b * b - r * r) / (2 * a * b)) - atan2(0.060, 0.245)
    q = np.array((yaw, q2, q3, q2 - q3 - pi / 2, 0.0, yaw))
    # Compensate tiny lateral offsets and the rounded frame rotations in the URDF.
    R = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])

    def f(q):
        mat = k._forward_transform(q)
        return np.r_[mat[:3, 3] - [x, y, z], 0.12 * (mat[:3, :3] - R).ravel()]

    if np.linalg.norm(f(q)) > 0.0001:
        raise ValueError(("unexpected R5a frame or profile", q, f(q)))
    if np.any(q < k.lower) or np.any(q > k.upper):
        raise ValueError(("out of range", q))
    return q

"""Panda kinematics in metres, joint targets in radians. No simulator writes."""

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from env.geometry import DT

HOME = np.array([0, -0.35, 0, -2.25, 0, 1.9, np.pi / 4])
LIMITS = np.array(
    [
        [-2.8973, 2.8973],
        [-1.7628, 1.7628],
        [-2.8973, 2.8973],
        [-3.0718, -0.0698],
        [-2.8973, 2.8973],
        [-0.0175, 3.7525],
        [-2.8973, 2.8973],
    ]
)
SPEED = np.array([2.175] * 4 + [2.61] * 3)
OFFSETS = np.array(
    [
        [0, 0, 0.333],
        [0, 0, 0],
        [0, -0.316, 0],
        [0.0825, 0, 0],
        [-0.0825, 0.384, 0],
        [0, 0, 0],
        [0.088, 0, 0],
    ]
)
BASE = Rotation.from_euler(
    "x", np.array([0, -1, 1, 1, -1, 1, 1])[:, None] * np.pi / 2
).as_matrix()
FLANGE = Rotation.from_euler("z", -np.pi / 4).as_matrix()
DOWN = np.diag([1.0, -1.0, -1.0])
TCP = 0.1034


def frames(q, opening=0.04):
    pos, rot = np.zeros(3), np.eye(3)
    yield "link0", pos, rot
    for i, (xyz, dR) in enumerate(
        zip(OFFSETS, BASE @ Rotation.from_euler("z", q[:, None]).as_matrix())
    ):
        pos, rot = pos + rot @ xyz, rot @ dR
        yield "link" + str(i + 1), pos, rot
    pos, rot = pos + 0.107 * rot[:, 2], rot @ FLANGE
    yield "hand", pos, rot
    for name, s in [("leftfinger", 1), ("rightfinger", -1)]:
        yield name, pos + rot @ np.array([0, s * opening, 0.0584]), rot


def tool(q):
    _, p, r = list(frames(q))[-3]
    return p + TCP * r[:, 2], r


def solve(xyz, last):
    """Continuation keeps the redundant elbow near its previous solution."""

    def residual(q):
        p, r = tool(q)
        return np.r_[p - xyz, 0.2 * (r - DOWN).ravel(), 0.002 * (q - last)]

    fit = least_squares(residual, last, bounds=tuple(LIMITS.T), gtol=1e-8, max_nfev=45)
    if np.linalg.norm(fit.fun[:12]) > 0.00035:
        raise ValueError(f"Unreachable tool target {xyz}, residual {fit.fun[:3]}")
    return fit.x


def segment(start, goal, seconds):
    # Short Cartesian chords keep vertical descents straight at the fingers.
    p, _ = tool(start)
    n = max(1, int(np.ceil(np.linalg.norm(goal - p) / 0.035)))
    knots = [start]
    for target in np.linspace(p, goal, n + 1)[1:]:
        knots.append(solve(target, knots[-1]))
    fastest = np.max(np.abs(np.diff(knots, axis=0)) / SPEED) * n * 1.6
    count = int(np.ceil(max(seconds, fastest) / DT))
    t = np.arange(1, count + 1) / count
    u = n * t * t * (3 - 2 * t)
    a = np.minimum(u.astype(int), n - 1)
    knots = np.asarray(knots)
    return knots[a] + (knots[a + 1] - knots[a]) * (u - a)[:, None]


def measured(poses):
    """Infer actual articulation coordinates from the measured link chain."""
    rotations = Rotation.from_quat([p[4:] + [p[3]] for p in poses]).as_matrix()
    relative = (
        np.swapaxes(BASE, 1, 2) @ np.swapaxes(rotations[:7], 1, 2) @ rotations[1:8]
    )
    q = np.arctan2(relative[:, 1, 0], relative[:, 0, 0])
    if q[5] < -1:
        q[5] += 2 * np.pi
    fingers = [
        s * float(rotations[8, :, 1] @ np.subtract(p[:3], poses[8][:3]))
        for s, p in zip((1, -1), poses[-2:])
    ]
    return [*q, *fingers]

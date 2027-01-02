"""Kinematics of the published UR10e USD. Angles in radians, positions in metres."""

import math

import numpy as np
from scipy.spatial.transform import Rotation

from env.geometry import DT

# Offsets and rotations from the six USD revolute joints in parent-link coordinates.
HEIGHT, UPPER, LOWER, SIDE, BEND, TIP = (
    0.1807,
    0.6127,
    0.57155,
    0.17415,
    0.11985,
    0.11655,
)
LIMITS = np.radians([[-360, 360], [-360, 360], [-180, 180]] + [[-360, 360]] * 3)
SPEED = np.radians([120, 120, 180, 180, 180, 180])
TCP = 0.1034
MOUNT = 0.018
NAMES = (
    "base_link",
    "shoulder_link",
    "upper_arm_link",
    "forearm_link",
    "wrist_1_link",
    "wrist_2_link",
    "wrist_3_link",
)
OFFSETS = np.array(
    [
        [0, 0, HEIGHT],
        [0, 0, 0],
        [-UPPER, 0, 0],
        [-LOWER, 0, SIDE],
        [0, -BEND, 0],
        [0, TIP, 0],
    ]
)
BASE = Rotation.from_euler(
    "x", np.array([0, 1, 0, 0, 1, -1])[:, None] * np.pi / 2
).as_matrix()
BASE[0] = Rotation.from_euler("z", np.pi).as_matrix()


def frames(q, opening=0.04):
    pos, rot = np.zeros(3), np.eye(3)
    yield NAMES[0], pos, rot
    turn = BASE @ Rotation.from_euler("z", q[:, None]).as_matrix()
    for name, xyz, dR in zip(NAMES[1:], OFFSETS, turn):
        pos, rot = pos + rot @ xyz, rot @ dR
        yield name, pos, rot
    pos = pos + MOUNT * rot[:, 2]
    yield "tool/panda_hand", pos, rot
    for name, s in [("leftfinger", 1), ("rightfinger", -1)]:
        yield "tool/panda_" + name, pos + rot @ np.array([0, s * opening, 0.0584]), rot


def tool(q):
    _, p, r = list(frames(q))[-3]
    return p + TCP * r[:, 2], r


def solve(xyz):
    """Downward wrist, positive elbow. Resolve wrist offset before the planar triangle."""
    x, y, z = xyz
    r2 = x * x + y * y - SIDE**2
    if r2 <= 0:
        raise ValueError(f"Inside wrist offset at {xyz}")
    radial = math.sqrt(r2)
    yaw = math.atan2(y, x) - math.atan2(SIDE, radial)
    reach = radial + BEND
    height = z + TCP + MOUNT + TIP - HEIGHT
    cosine = (reach**2 + height**2 - UPPER**2 - LOWER**2) / (2 * UPPER * LOWER)
    if abs(cosine) > 1:
        raise ValueError(f"Unreachable wrist at {xyz}")
    elbow = math.acos(cosine)
    lift = -math.atan2(height, reach) - math.atan2(
        LOWER * math.sin(elbow), UPPER + LOWER * cosine
    )
    half = math.pi / 2
    q = np.array([yaw, lift, elbow, half - lift - elbow, half, half + yaw])
    if (q < LIMITS[:, 0]).any() or (q > LIMITS[:, 1]).any():
        raise ValueError(f"Outside joint limits at {xyz}")
    return q


HOME = solve((0.39, -0.07, 0.25))


def segment(start, goal, seconds):
    """Sample short Cartesian chords, then stretch all joints to obey speed limits."""
    p, _ = tool(start)
    n = max(1, int(np.ceil(np.linalg.norm(goal - p) / 0.01)))
    knots = [start, *(solve(target) for target in np.linspace(p, goal, n + 1)[1:])]
    fastest = np.max(np.abs(np.diff(knots, axis=0)) / SPEED) * n * 1.6
    count = int(np.ceil(max(seconds, fastest) / DT))
    t = np.arange(1, count + 1) / count
    u = n * t * t * (3 - 2 * t)
    a = np.minimum(u.astype(int), n - 1)
    knots = np.asarray(knots)
    return knots[a] + (knots[a + 1] - knots[a]) * (u - a)[:, None]


def measured(poses):
    """Read six revolute joint angles and two finger offsets from measured poses."""
    rotations = Rotation.from_quat([p[4:] + [p[3]] for p in poses]).as_matrix()
    relative = (
        np.swapaxes(BASE, 1, 2) @ np.swapaxes(rotations[:6], 1, 2) @ rotations[1:7]
    )
    q = np.arctan2(relative[:, 1, 0], relative[:, 0, 0])
    fingers = [
        s * float(rotations[7, :, 1] @ np.subtract(p[:3], poses[7][:3]))
        for s, p in zip((1, -1), poses[-2:])
    ]
    return [*q, *fingers]

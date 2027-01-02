"""The Franka arm's geometry and its straight-line motions. Needs no simulator.

Poses are in the robot base frame: x forward, y left, z up from the floor. All of them are for an
arm whose lift is down.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from haul.turns import turn_between, turned_by

CONTROL_S = 0.01

ARM_MOUNT = 0.35  # height of the arm's own base when the lift is down: it reaches the floor
LIFT = 0.0, 0.30  # how far the column can raise the arm
LIFT_SPEED = 0.25  # m/s
HAND_TO_GRIP = 0.1034  # from the hand frame to the middle between the fingertips

SPEED = 0.5  # m/s
ACCELERATION = 2.5  # m/s^2
TURN_SPEED = 2.5  # rad/s
TURN_ACCELERATION = 12.0  # rad/s^2
JOINT_SPEED = np.array([2.0, 2.0, 2.0, 2.0, 2.4, 2.4, 2.4])  # a little under the arm's limits

# How the robot carries things: the hand points down, 40 cm in front of it and 85 cm high.
READY = np.array([0.0, -0.49, 0.0, -2.11, 0.0, 1.62, 0.785])

LOWEST = np.array([-2.8973, -1.7628, -2.8973, -3.0718, -2.8973, -0.0175, -2.8973]) + 0.02
HIGHEST = np.array([2.8973, 1.7628, 2.8973, -0.0698, 2.8973, 3.7525, 2.8973]) - 0.02

# Franka's published link geometry: offset along x, offset along z and twist about x, per joint.
LINK_X = np.array([0.0, 0.0, 0.0, 0.0825, -0.0825, 0.0, 0.088])
LINK_Z = np.array([0.333, 0.0, 0.316, 0.0, 0.384, 0.0, 0.0])
TWIST_COS = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
TWIST_SIN = np.array([0.0, -1.0, 1.0, 1.0, -1.0, 1.0, 1.0])
FLANGE = 0.107  # from the last joint to the flange; the hand is turned by -45 degrees on it

_HALF = np.sqrt(0.5)
_GRIP = np.array(
    [
        [_HALF, _HALF, 0, 0],
        [-_HALF, _HALF, 0, 0],
        [0, 0, 1, FLANGE + HAND_TO_GRIP],
        [0, 0, 0, 1],
    ]
)

# A motion that eases in and out reaches this multiple of its mean speed and acceleration.
PEAK_SPEED = 1.875
PEAK_ACCELERATION = 5.7735


@dataclass(frozen=True)
class Path:
    joints: np.ndarray  # one row for every control step
    speeds: np.ndarray
    points: np.ndarray  # where the grip point should be
    share: np.ndarray  # how much of the way is done, from 0 to 1
    complete: bool  # False if the target is out of reach and the path stops short


def joint_frames(joints: np.ndarray) -> np.ndarray:
    """4x4 frames of the seven joints and of the grip point, for one or many sets of angles."""
    c, s = np.cos(joints), np.sin(joints)
    link = np.zeros((*c.shape, 4, 4))
    link[..., 0, 0], link[..., 0, 1], link[..., 0, 3] = c, -s, LINK_X
    link[..., 1, 0], link[..., 1, 1] = s * TWIST_COS, c * TWIST_COS
    link[..., 1, 2], link[..., 1, 3] = -TWIST_SIN, -LINK_Z * TWIST_SIN
    link[..., 2, 0], link[..., 2, 1] = s * TWIST_SIN, c * TWIST_SIN
    link[..., 2, 2], link[..., 2, 3] = TWIST_COS, LINK_Z * TWIST_COS
    link[..., 3, 3] = 1
    link[..., 0, 2, 3] += ARM_MOUNT
    frames = np.empty((*c.shape[:-1], 8, 4, 4))
    frames[..., 0, :, :] = link[..., 0, :, :]
    for i in range(1, 7):
        np.matmul(frames[..., i - 1, :, :], link[..., i, :, :], out=frames[..., i, :, :])
    np.matmul(frames[..., 6, :, :], _GRIP, out=frames[..., 7, :, :])
    return frames


def grip_pose(joints: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Position and orientation of the grip point."""
    grip = joint_frames(joints)[..., 7, :, :]
    return grip[..., :3, 3], grip[..., :3, :3]


def straight(
    joints: np.ndarray, position: np.ndarray, matrix: np.ndarray, speed=SPEED, least_s=0.0
) -> Path:
    """Move the grip point along a straight line while turning evenly. The whole way takes at
    least `least_s` seconds."""
    start, facing = grip_pose(joints)
    shift, turn = np.asarray(position, dtype=float) - start, turn_between(facing, matrix)
    length, angle = float(np.linalg.norm(shift)), float(np.linalg.norm(turn))
    count = max(1, int(np.ceil(max(length / 0.01, angle / 0.04))))
    rows = [np.asarray(joints, dtype=float)]
    for k in range(1, count + 1):
        q = _solve(rows[-1], start + shift * k / count, turned_by(turn * k / count, facing))
        if q is None or np.max(np.abs(q - rows[-1])) > 0.35:
            break
        rows.append(q)
    done = (len(rows) - 1) / count
    if len(rows) == 1:
        return Path(np.empty((0, 7)), np.empty((0, 7)), np.empty((0, 3)), np.empty(0), False)
    length, angle = length * done, angle * done
    seconds = max(
        PEAK_SPEED * length / speed,
        np.sqrt(PEAK_ACCELERATION * length / ACCELERATION),
        PEAK_SPEED * angle / TURN_SPEED,
        np.sqrt(PEAK_ACCELERATION * angle / TURN_ACCELERATION),
        least_s * done,
    )
    return _timed(np.array(rows), seconds, done)


def swing(joints: np.ndarray, target: np.ndarray) -> Path:
    """Move every joint evenly to its target, wherever that takes the hand."""
    share = np.linspace(0, 1, 40)[:, None]
    return through(joints + (target - joints) * share)


def through(rows: np.ndarray) -> Path:
    """Move through many sets of joint angles, one after the other."""
    return _timed(np.asarray(rows), 0.3, 1.0)


def _solve(joints, position, matrix, rounds=30):
    """Joint angles for a pose near `joints`, or None if there are none."""
    q = joints.copy()
    for _ in range(rounds):
        frames = joint_frames(q)
        at = frames[7, :3, 3]
        error = np.concatenate([position - at, turn_between(frames[7, :3, :3], matrix)])
        if np.linalg.norm(error[:3]) < 5e-4 and np.linalg.norm(error[3:]) < 3e-3:
            return q
        axes = frames[:7, :3, 2]
        j = np.vstack([np.cross(axes, at - frames[:7, :3, 3]).T, axes.T])
        inverse = j.T @ np.linalg.inv(j @ j.T + 1e-5 * np.eye(6))
        step = inverse @ error
        step += (np.eye(7) - inverse @ j) @ (0.05 * (READY - q))
        q = np.clip(q + np.clip(step, -0.3, 0.3), LOWEST, HIGHEST)
    return None


def _timed(rows: np.ndarray, seconds: float, done: float) -> Path:
    knots = np.linspace(0, 1, len(rows))
    steepest = np.max(np.abs(np.diff(rows, axis=0)), axis=0) * (len(rows) - 1)
    seconds = max(seconds, float(np.max(PEAK_SPEED * steepest / JOINT_SPEED)))
    steps = max(1, int(np.ceil(seconds / CONTROL_S)))
    t = np.arange(steps + 1) / steps
    share = t**3 * (10 - 15 * t + 6 * t**2)  # no speed or acceleration at either end
    path = np.column_stack([np.interp(share, knots, rows[:, j]) for j in range(7)])
    return Path(
        joints=path[1:],
        speeds=np.diff(path, axis=0) / CONTROL_S,
        points=grip_pose(path[1:])[0],
        share=share[1:] * done,
        complete=done == 1.0,
    )

"""Calibrated views independent of EGL. Lengths in metres and vertical FOV in degrees."""

import numpy as np

VIEWS = ("player", "robot", "wrist")


def poses(positions, quaternions):
    m = np.tile(np.eye(4, dtype="f4"), (32, 1, 1))
    n = len(positions)
    w, x, y, z = np.asarray(quaternions).T
    m[:n, :3, :3] = np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    ).transpose(2, 0, 1)
    m[:n, :3, 3] = positions
    return m


def camera_pose(name, models):
    """Position, target, up vector, vertical field of view in degrees, aperture."""
    up = [0, 0, 1]
    if name == "robot":
        return ([0.894, -0.01, 0.899], [0.49, -0.017, 0.04], up, 42, 0.0)
    if name == "wrist":
        hand = models[9]
        mount = hand @ [-0.089, 0, 0.041, 1]
        at = hand @ [0.002, 0, 0.142, 1]
        return (mount[:3], at[:3], -hand[:3, 0], 77, 0.0)
    if name == "player":
        return ([0.98, -0.025, 1.26], [0.41, -0.008, 0.064], up, 40, 0.0)
    if name == "overview":
        return ([1.27, -0.86, 0.94], [0.277, 0.005, 0.24], up, 48, 2.8)
    if name == "goods":
        return ([0.77, -0.353, 0.357], [0.433, -0.196, 0.063], up, 40, 13.0)
    if name == "action":
        at = (models[9] @ [0, 0, 0.103, 1])[:3]
        return (at + [0.44, 0.16, 0.226], at + [0, 0, 0.018], up, 37, 10.0)
    raise ValueError(f"unknown camera {name}")


def cameras(xpos, xquat):
    m = poses(xpos, xquat)
    result = []
    for name in VIEWS:
        eye, at, up, fov, _ = camera_pose(name, m)
        result.append([*eye, *at, *up, fov])
    return result

"""Rigid camera mounts, using Kit optical coordinates. Based on Game2Sim (Apache-2.0)."""

import numpy as np

from env.robot import HAND, root

EYE = np.array([-0.10, 0.19, 1.45])
WRIST_EYE = np.array([-0.099, 0.004, -0.104])


def looking(eye, target) -> np.ndarray:
    """Orientation of a camera or light at `eye`: right, up and backwards as columns."""
    back = np.subtract(eye, target).astype(float)
    back /= np.linalg.norm(back)
    right = np.cross([0, 0, 1], back)
    right /= np.linalg.norm(right)
    return np.column_stack([right, np.cross(back, right), back])


HEAD_TURN = looking(EYE, (0.56, 0.036, 1.014))
HEAD_EYE = EYE - 0.060 * HEAD_TURN[:, 0]  # left stereo lens
WRIST_TURN = looking(WRIST_EYE, (0, 0, -0.188))
# Rotate the casing around the optical axis. Its support faces the palm.
WRIST_MOUNT = WRIST_TURN @ np.diag((-1.0, -1.0, 1.0))


def overview(layout):
    return (12.34, -8.8, 36.8), (12.40, 0.06, 0.38), 24.25


def rig(name, layout):
    """USD camera path, position and rotation in its parent, vertical angle in degrees."""
    if name == "overview":
        at, target, fov = overview(layout)
        return "/World/Overview", at, looking(at, target), fov
    role, view = name.rsplit("_", 1)
    if role not in ("fire", "water") or view not in ("head", "wrist"):
        raise KeyError(name)
    parent = root("jaco_" + role)
    if view == "head":
        return parent + "/base/HeadCamera", HEAD_EYE, HEAD_TURN, 63.0
    return parent + f"/arm/{HAND}/WristCamera", WRIST_EYE, WRIST_TURN, 73.0


def calibration(cameras, layout):
    """The same rig description is used by live RGB, the movie and the log."""
    result = {}
    for name, (width, height) in cameras.items():
        path, eye, turn, vfov = rig(name, layout)
        result[name] = {
            "width": width,
            "height": height,
            "vertical_fov_deg": vfov,
            "parent": path.rsplit("/", 1)[0],
            "eye_m": list(eye),
            "right_up_back_columns": turn.tolist(),
        }
    return result

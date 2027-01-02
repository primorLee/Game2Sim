"""Rigid camera mounts, using Kit optical coordinates. Based on Game2Sim (Apache-2.0)."""

import numpy as np

from env.robot import HAND_TO_GRIP, PITCH, root

EYE = np.array([-0.10, 0.19, 1.45])


def looking(eye, target) -> np.ndarray:
    """Orientation of a camera or light at `eye`: right, up and backwards as columns."""
    back = np.subtract(eye, target).astype(float)
    back /= np.linalg.norm(back)
    right = np.cross([0, 0, 1], back)
    right /= np.linalg.norm(right)
    return np.column_stack([right, np.cross(back, right), back])


HEAD_TURN = looking(EYE, (0.56, 0.036, 1.014))
HEAD_EYE = EYE - 0.060 * HEAD_TURN[:, 0]  # left stereo lens
# Specify the sightline once at the nominal downward pose, then express the
# fixed extrinsics in the palm link frame. A side view keeps the crystal
# between thumb and fingertips while leaving the tray floor in view.
_c, _s = np.cos(PITCH), np.sin(PITCH)
_PALM = np.array([[_c, 0, -_s], [0, -1, 0], [-_s, 0, -_c]])
_OFFSET = np.array([-0.087, -0.147, 0.108])
WRIST_EYE = HAND_TO_GRIP + _PALM.T @ _OFFSET
WRIST_TURN = _PALM.T @ looking(_OFFSET, (0.010, 0, 0.012))
WRIST_MOUNT = WRIST_TURN @ np.diag((-1.0, -1.0, 1.0))
LENS_CENTRE = WRIST_EYE + 0.014 * WRIST_MOUNT[:, 2]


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
    parent = root("kuka_" + role)
    if view == "head":
        return parent + "/base/HeadCamera", HEAD_EYE, HEAD_TURN, 63.0
    return parent + "/arm/ee_link/palm_link/WristCamera", WRIST_EYE, WRIST_TURN, 55.0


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

"""Rigid camera mounts, using Kit optical coordinates. Based on Game2Sim (Apache-2.0)."""

import numpy as np

EYE = np.array([-0.175, 0.298, 1.456])
WRIST_EYE = np.array([-0.078, 0.0, 0.053])


def looking(eye, target) -> np.ndarray:
    """Orientation of a camera or light at `eye`: right, up and backwards as columns."""
    back = np.subtract(eye, target).astype(float)
    back /= np.linalg.norm(back)
    right = np.cross([0, 0, 1], back)
    right /= np.linalg.norm(right)
    return np.column_stack([right, np.cross(back, right), back])


HEAD_TURN = looking(EYE, (0.91, -0.020, 0.93))
HEAD_EYE = EYE - 0.060 * HEAD_TURN[:, 0]  # left stereo lens
WRIST_TURN = looking(WRIST_EYE, (0, 0, 0.116))
# Sensor axes follow the chips' mounting in the bracket. In a down grasp the
# table edge nearest the base is the bottom of the wrist image.
WRIST_OPTICAL = WRIST_TURN @ np.diag([-1.0, -1.0, 1.0])

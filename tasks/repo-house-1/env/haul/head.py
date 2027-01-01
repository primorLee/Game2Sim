"""The robot's two cameras: one on a mast, which can turn, and one on its hand."""

from __future__ import annotations

import math

import numpy as np

EYE = np.array([-0.10, 0.19, 1.45])  # from the base on the floor: beside the arm, above its elbow
HEAD_VIEW = 58.0  # degrees from the upper to the lower edge of the picture
WRIST_VIEW = 68.0

TURNS_AT = 2.5  # rad/s, to the side and up or down
SIDE = math.radians(170)
UP, DOWN = math.radians(30), math.radians(80)
REST = (0.0, math.radians(28))  # straight ahead, and down to where the hand is


def looking(eye, target) -> np.ndarray:
    """Orientation of a camera or light at `eye`: right, up and backwards as columns."""
    back = np.subtract(eye, target).astype(float)
    back /= np.linalg.norm(back)
    right = np.cross([0, 0, 1], back)
    right /= np.linalg.norm(right)
    return np.column_stack([right, np.cross(back, right), back])


# The camera on the hand, seen from the hand itself. It leans a little towards the fingertips.
WRIST_EYE = np.array([0.075, 0.0, 0.016])
WRIST_TURN = looking((math.sin(math.radians(8)), 0.0, -math.cos(math.radians(8))), (0, 0, 0))


class Head:
    def __init__(self):
        self.angles = self._goal = REST  # to the left, and down

    def turn(self, side: float = REST[0], down: float = REST[1]) -> None:
        """Start turning; it takes a moment."""
        self._goal = (max(-SIDE, min(SIDE, side)), max(-UP, min(DOWN, down)))

    def look_at(self, point) -> None:
        """A place as seen from the base."""
        x, y, z = np.asarray(point, dtype=float) - EYE
        self.turn(math.atan2(y, x), math.atan2(-z, math.hypot(x, y)))

    @property
    def turning(self) -> bool:
        return self.angles != self._goal

    def step(self, seconds: float) -> None:
        most = TURNS_AT * seconds
        self.angles = tuple(
            now + max(-most, min(most, goal - now)) if abs(goal - now) > 1e-9 else goal
            for now, goal in zip(self.angles, self._goal)
        )

    @property
    def matrix(self) -> np.ndarray:
        """The camera's right, up and backwards, seen from the base."""
        side, down = self.angles
        flat = math.cos(down)
        return looking((0, 0, 0), (flat * math.cos(side), flat * math.sin(side), -math.sin(down)))

"""Where the cameras stand that look at the house from outside, and where a point appears in their
pictures. Needs no simulator."""

from __future__ import annotations

import math

import numpy as np

from haul.head import looking
from haul.house import ROOM, House
from haul.turns import Pose, turn_z

FOLLOW_ANGLE = 52  # degrees, from top to bottom
ABOVE_ANGLE = 30
FREE_ANGLE = 56
EYE, TARGET = (-1.55, 0.95, 2.35), (0.55, -0.05, 0.62)  # of the camera that follows, seen from the robot
FAR, AROUND = math.hypot(EYE[0], EYE[1]), math.atan2(EYE[1], EYE[0])


def follow_view(place) -> tuple[np.ndarray, np.ndarray]:
    """Eye and orientation of the camera that follows a robot at x, y and turn."""
    base = Pose(np.array([place[0], place[1], 0.0]), turn_z(place[2]))
    eye, target = base.points_out([EYE, TARGET])
    return eye, looking(eye, target)


def turned_view(place, change) -> tuple[np.ndarray, np.ndarray]:
    """The same for a camera that has left its place behind the robot. `change` says how far: the way
    around the robot, the distance from it, the height, and where it looks, along the axes of the house."""
    x, y, turn = (float(v) for v in place[:3])
    around, far = turn + AROUND + change[0], FAR + change[1]
    eye = np.array([x + far * math.cos(around), y + far * math.sin(around), EYE[2] + change[2]])
    c, s = math.cos(turn), math.sin(turn)
    target = np.array([x + c * TARGET[0] - s * TARGET[1], y + s * TARGET[0] + c * TARGET[1], TARGET[2]])
    return eye, looking(eye, target + np.asarray(change[3:6]))


def in_view(points, eye: np.ndarray, turn: np.ndarray, size: tuple[int, int], angle: float = FOLLOW_ANGLE) -> np.ndarray:
    """Pixels of points in the house in a picture, and their distances as a third column. What is
    behind the camera has a distance below zero. Without an angle it is the camera that follows the robot."""
    right, up, back = ((np.atleast_2d(points) - eye) @ turn).T
    per = size[1] / 2 / math.tan(math.radians(angle / 2))
    far = np.where(np.abs(back) < 1e-6, 1e-6, -back)
    return np.column_stack([size[0] / 2 + per * right / far, size[1] / 2 - per * up / far, -back])


def above_view(house: House, shape: float) -> tuple[np.ndarray, float]:
    """The middle of a house, and how many metres of its floor the camera above it sees from the
    middle of the picture to its upper edge. `shape` is the picture's width by its height."""
    cells = np.array(list(house.rooms), dtype=float) * ROOM
    low, high = cells.min(axis=0) - ROOM / 2, cells.max(axis=0) + ROOM / 2
    size = high - low
    return (low + high) / 2, max(size[1], size[0] / shape) / 2 * 1.06


def in_above_view(points, house: House, size: tuple[int, int]) -> np.ndarray:
    """Pixels of points on the floor."""
    middle, half = above_view(house, size[0] / size[1])
    away = (np.atleast_2d(points)[:, :2] - middle) * size[1] / 2 / half
    return np.column_stack([size[0] / 2 + away[:, 0], size[1] / 2 - away[:, 1]])


def calm(places: np.ndarray, times: np.ndarray, seconds: float = 0.7) -> np.ndarray:
    """A robot's places without its quick turns, for a camera that follows it."""
    step = float(np.median(np.diff(times)))
    reach = round(3 * seconds / step)
    weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) * step / seconds) ** 2)
    padded = np.pad(places, ((reach, reach), (0, 0)), mode="edge")
    return np.column_stack(
        [np.convolve(padded[:, k], weights / weights.sum(), mode="valid") for k in range(places.shape[1])]
    )

"""Small helpers for orientations. Quaternions are wxyz, matrices are 3x3."""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np


class Pose(NamedTuple):
    """A point and an orientation, both seen from some frame. Can be used as a frame itself."""

    at: np.ndarray
    turn: np.ndarray

    def out(self, inside: Pose) -> Pose:
        """What is given in this frame, seen from where this pose is given."""
        return Pose(self.at + self.turn @ inside.at, self.turn @ inside.turn)

    def into(self, outside: Pose) -> Pose:
        """What is given beside this pose, seen from the frame that it is."""
        return Pose(self.turn.T @ (outside.at - self.at), self.turn.T @ outside.turn)

    def points_out(self, points) -> np.ndarray:
        """The same as `out` for bare points: one, or a row for each."""
        return self.at + np.asarray(points, dtype=float) @ self.turn.T

    def points_into(self, points) -> np.ndarray:
        return (np.asarray(points, dtype=float) - self.at) @ self.turn

    def row(self) -> np.ndarray:
        return np.array([*self.at, *quat_of(self.turn)])

    @staticmethod
    def of(row) -> Pose:
        return Pose(np.array(row[:3], dtype=float), matrix_of(row[3:]))


def turn_z(yaw: float) -> np.ndarray:
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def matrix_of(quat) -> np.ndarray:
    w, x, y, z = np.asarray(quat, dtype=float) / np.linalg.norm(quat)
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
            [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
            [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
        ]
    )


def quat_of(matrix: np.ndarray) -> np.ndarray:
    m = np.asarray(matrix, dtype=float)
    # The largest of the four squared components is safe to divide by.
    squares = np.array(
        [
            1 + m[0, 0] + m[1, 1] + m[2, 2],
            1 + m[0, 0] - m[1, 1] - m[2, 2],
            1 - m[0, 0] + m[1, 1] - m[2, 2],
            1 - m[0, 0] - m[1, 1] + m[2, 2],
        ]
    )
    k = int(np.argmax(squares))
    a, b, c = m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]
    d, e, f = m[0, 1] + m[1, 0], m[0, 2] + m[2, 0], m[1, 2] + m[2, 1]
    w, x, y, z = squares
    row = ((w, a, b, c), (a, x, d, e), (b, d, y, f), (c, e, f, z))[k]
    q = np.array(row) / (2 * math.sqrt(squares[k]))
    return q if q[0] >= 0 else -q


def turn_between(start: np.ndarray, end: np.ndarray) -> np.ndarray:
    """Rotation vector that takes one orientation to another."""
    w, *axis = quat_of(end @ start.T)
    length = float(np.linalg.norm(axis))
    if length < 1e-12:
        return np.zeros(3)
    return np.array(axis) / length * 2 * math.atan2(length, w)


def turned_by(turn: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    """The orientation after a rotation vector has been applied to it."""
    angle = float(np.linalg.norm(turn))
    if angle < 1e-12:
        return np.array(matrix, dtype=float)
    axis = np.asarray(turn, dtype=float) / angle * math.sin(angle / 2)
    return matrix_of([math.cos(angle / 2), *axis]) @ matrix


def yaw_of(matrix: np.ndarray) -> float:
    return math.atan2(matrix[1, 0], matrix[0, 0])

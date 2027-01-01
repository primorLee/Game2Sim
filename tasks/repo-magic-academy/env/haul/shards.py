"""The pieces of a thing that broke, and how they fly. This is for the eye only: physics and rules
know nothing of them, and nobody can trip over them. Needs no simulator.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from haul.shapes import Box, Mesh, Model, Part, Skin
from haul.turns import Pose, quat_of, turned_by

GRAVITY = 9.81
STEP_S = 0.004
LONGEST_S = 2.5  # after this everything lies still


class Shard:
    """One piece. Its model is seen from its own middle, with the thin side along z."""

    def __init__(self, model: Model, middle: Pose):
        self.model, self.middle = model, middle
        low = min(part.mesh[0][:, 2].min() for part in model)
        self.half = max(float(-low), 0.001)


def break_up(model: Model, count: int = 26, seed: int = 0) -> list[Shard]:
    """Cut a model into pieces: everything goes to the closest of some points on its surface."""
    rng = np.random.default_rng([seed, 41])
    skins = [isinstance(mesh, Skin) for mesh, _ in model]
    corners = [np.asarray(mesh[0], dtype=float)[np.asarray(mesh[1])] for mesh, _ in model]
    colours = np.concatenate([np.full(len(c), number) for number, c in enumerate(corners)])
    if any(skins):  # where photographs lie, and which way it faces, goes along with every corner
        more = [np.hstack([mesh.uv, mesh.normals])[np.asarray(mesh[1])] if skin else np.zeros((len(c), 3, 5)) for (mesh, _), skin, c in zip(model, skins, corners)]
        whole = np.concatenate([np.dstack([c, m]) for c, m in zip(corners, more)])
        corners = whole[:, :, :3]
    else:
        whole = corners = np.concatenate(corners)
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1)
    # Points on it that are far from each other, but not too evenly
    points: list[np.ndarray] = []
    while len(points) < count:
        some = corners[rng.choice(len(corners), size=6, p=area / area.sum())]
        some = np.einsum("ij,ijk->ik", rng.dirichlet((1, 1, 1), size=6), some)
        apart = [min((np.linalg.norm(p - q) for q in points), default=0.0) for p in some]
        points.append(some[int(np.argmax(apart))])
    pieces = []
    for k, point in enumerate(points):
        mine, colour = whole, colours
        for other in sorted((p for j, p in enumerate(points) if j != k), key=lambda p: np.linalg.norm(p - point)):
            mine, colour = _clip(mine, colour, other - point, float((other - point) @ (other + point)) / 2)
        if not len(mine):
            continue
        cloud = mine[:, :, :3].reshape(-1, 3)
        middle = (cloud.min(axis=0) + cloud.max(axis=0)) / 2
        axes = np.linalg.svd(cloud - cloud.mean(axis=0), full_matrices=False)[2].T
        if np.linalg.det(axes) < 0:
            axes[:, 1] *= -1
        parts = [_piece(mine[colour == c], middle, axes, model[c].colour, skins[c]) for c in np.unique(colour)]
        pieces.append(Shard(parts, Pose(middle, axes)))
    return pieces


def _piece(corners: np.ndarray, middle: np.ndarray, axes: np.ndarray, colour, skin: bool) -> Part:
    points = (corners[:, :, :3] - middle) @ axes
    if not skin:
        return Part(_mesh(points), colour)
    rows = corners.reshape(-1, corners.shape[2])
    normals = rows[:, 5:] @ axes
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    faces = np.arange(len(rows)).reshape(-1, 3)
    return Part(Skin(points.reshape(-1, 3), faces, rows[:, 3:5], normals), colour._replace(lay="own"))


def _mesh(corners: np.ndarray) -> Mesh:
    """Triangles, with the corners that they share joined."""
    points, faces = np.unique(corners.reshape(-1, 3).round(6), axis=0, return_inverse=True)
    return points, faces.reshape(-1, 3)


def _clip(corners: np.ndarray, colours: np.ndarray, normal: np.ndarray, most: float) -> tuple[np.ndarray, np.ndarray]:
    """What is left of triangles where a point times `normal` is at most `most`. What else is known
    of the corners, in further columns, is cut with them."""
    beyond = corners[:, :, :3] @ normal - most
    inside = beyond <= 0
    count = inside.sum(axis=1)
    kept, theirs = [corners[count == 3]], [colours[count == 3]]
    for number in (1, 2):
        rows = np.flatnonzero(count == number)
        if not len(rows):
            continue
        # Begin at the corner that is alone on its side of the cut.
        first = (inside[rows] if number == 1 else ~inside[rows]).argmax(axis=1)
        a, b, c = (corners[rows, (first + k) % 3] for k in range(3))
        da, db, dc = (beyond[rows, (first + k) % 3][:, None] for k in range(3))
        ab, ac = a + (b - a) * da / (da - db), a + (c - a) * da / (da - dc)
        some = [(a, ab, ac)] if number == 1 else [(ab, b, c), (ab, c, ac)]
        for triangle in some:
            kept.append(np.stack(triangle, axis=1))
            theirs.append(colours[rows])
    return np.concatenate(kept), np.concatenate(theirs)


# ---------------------------------------------------------------- flying


def surface(x: float, y: float, below: float, boxes: Sequence[Box]) -> float:
    """How high the ground, or whatever stands on it, is under a point."""
    height = 0.0
    for half, center, yaw in boxes:
        top = center[2] + half[2]
        if height < top <= below + 0.02:
            dx, dy = x - center[0], y - center[1]
            c, s = math.cos(yaw), math.sin(yaw)
            if abs(c * dx + s * dy) < half[0] and abs(c * dy - s * dx) < half[1]:
                height = top
    return height


def _inside(at: np.ndarray, boxes: Sequence[Box]) -> bool:
    for half, center, yaw in boxes:
        if abs(at[2] - center[2]) < half[2]:
            dx, dy = at[0] - center[0], at[1] - center[1]
            c, s = math.cos(yaw), math.sin(yaw)
            if abs(c * dx + s * dy) < half[0] and abs(c * dy - s * dx) < half[1]:
                return True
    return False


def fly(pieces: Sequence[Shard], thing: Pose, speed, boxes: Sequence[Box], seed: int = 0) -> np.ndarray:
    """Where all pieces are after every STEP_S, until they lie still: steps, pieces, and then
    position and wxyz orientation. `thing` is where it broke and `speed` how fast it moved then."""
    rng = np.random.default_rng([seed, 43])
    near = [b for b in boxes if math.hypot(b.center[0] - thing.at[0], b.center[1] - thing.at[1]) < 2.5 + max(b.half[:2])]
    steps = round(LONGEST_S / STEP_S)
    ways = np.zeros((steps + 1, len(pieces), 7))
    middle = thing.points_out(np.mean([p.middle.at for p in pieces], axis=0))
    for k, piece in enumerate(pieces):
        start = thing.out(piece.middle)
        at, turn = start.at.copy(), start.turn.copy()
        away = (at - middle) * (1, 1, 0)
        away = away / max(float(np.linalg.norm(away)), 1e-6)
        speeds = 0.5 * np.asarray(speed, dtype=float) * (1, 1, 0)
        speeds = speeds + away * rng.uniform(0.25, 1.25) + (*rng.normal(0, 0.18, 2), rng.uniform(0.3, 1.5))
        spin = rng.normal(0, 9.0, 3)
        rests = False
        ways[0, k] = start.row()
        for step in range(1, steps + 1):
            if not rests:
                speeds[2] -= GRAVITY * STEP_S
                there = at + speeds * STEP_S
                ground = surface(there[0], there[1], at[2], near)
                if there[2] - piece.half < ground:  # it lands
                    there[2] = ground + piece.half
                    speeds = speeds * (0.45, 0.45, -0.28)
                    spin = spin * 0.45
                    if speeds[2] < 0.25:
                        speeds[2] = 0.0
                        if np.linalg.norm(speeds) < 0.12:
                            rests = True
                elif _inside(there, near):  # it hits something from the side
                    speeds = speeds * (-0.3, -0.3, 1.0)
                    there = np.array([at[0], at[1], there[2]])
                at = there
                turn = turned_by(spin * STEP_S, turn)
            if rests or at[2] - piece.half < ground + 0.012:  # and lies down on its flat side
                up = turn[:, 2] if turn[2, 2] > 0 else -turn[:, 2]
                turn = turned_by(np.cross(up, (0, 0, 1.0)) * 0.10, turn)
            ways[step, k, :3] = at
            ways[step, k, 3:] = quat_of(turn)
    return ways


def at_time(ways: np.ndarray, seconds: float) -> np.ndarray:
    return ways[min(max(round(seconds / STEP_S), 0), len(ways) - 1)]

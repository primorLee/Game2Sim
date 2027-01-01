# Adapted from Game2Sim repo-arctic-station (Apache-2.0).
"""What machines are put together from: bent tubes and wires, sheet metal, aluminium profiles, screws and washers. All of it is for the eye only, never for physics. Needs no simulator.

Lengths are metres and angles of covers are degrees. Things that stand on z = 0, such as a screw, are
brought to where they belong with `put`.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from env.shapes import Mesh, moved, tube, turned

# ---------------------------------------------------------------- lines


def bent(points, bends=0.0, steps: int = 4) -> np.ndarray:
    """A line with its corners rounded off, all with the same radius or each with its own."""
    p = np.asarray(points, dtype=float)
    found = [p[0]]
    for before, at, after, radius in zip(
        p, p[1:], p[2:], np.broadcast_to(np.asarray(bends, dtype=float), max(len(p) - 2, 0))
    ):
        a, b = before - at, after - at
        shorter = min(np.linalg.norm(a), np.linalg.norm(b))
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        half = math.acos(float(np.clip(a @ b, -1, 1))) / 2
        reach = min(radius / math.tan(half), 0.499 * shorter)  # from the corner back to where the bend begins
        if half > 1.55 or reach < 1e-6:
            found.append(at)
            continue
        middle = at + (a + b) / np.linalg.norm(a + b) * reach / math.cos(half)
        start, end, turn = at + a * reach - middle, at + b * reach - middle, math.pi - 2 * half
        found += [
            middle + (start * math.sin(turn * (1 - t)) + end * math.sin(turn * t)) / math.sin(turn)
            for t in np.linspace(0, 1, steps + 1)
        ]
    return np.array([*found, p[-1]])


def hanging(points, steps: int = 6) -> np.ndarray:
    """A smooth line through places, as a cable takes it."""
    p = np.asarray(points, dtype=float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, steps, endpoint=False)[:, None]
    found = [
        b + (c - a) * t / 2 + (2 * a - 5 * b + 4 * c - d) * t**2 / 2 + (3 * b - a - 3 * c + d) * t**3 / 2
        for a, b, c, d in zip(p, p[1:], p[2:], p[3:])
    ]
    return np.vstack([*found, p[-2:-1]])


def slotted(
    half: float, slots: Sequence[float], wide: float = 0.008, deep: float = 0.009, corner: float = 0.003
) -> np.ndarray:
    """The outline of a square aluminium profile, seen from its end, with grooves at these places of each side."""
    edge = 0.0012
    groove = (
        (0, -wide / 2 - edge),
        (edge, -wide / 2),
        (deep, -wide / 2),
        (deep, wide / 2),
        (edge, wide / 2),
        (0, wide / 2 + edge),
    )
    side = [(half - back, at + off) for at in slots for back, off in groove]
    side += [
        (half - corner + corner * math.cos(a), half - corner + corner * math.sin(a))
        for a in np.linspace(0, math.pi / 2, 4)
    ]
    return np.vstack([np.array(side) @ np.array([[c, s], [-s, c]]) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1))])


# ---------------------------------------------------------------- tubes and sheets


def pipe(points, radius: float, bends=0.0, sides: int = 10, steps: int = 4, closed: bool = False) -> Mesh:
    """A tube, a wire or a cable along a line. A closed one is joined in the middle of its first side."""
    p = np.asarray(points, dtype=float)
    if closed:
        middle = (p[0] + p[1]) / 2
        p = np.vstack([middle, p[1:], p[:1], middle])
    return tube(bent(p, bends, steps), radius, sides)


def sheet(grid, thick: float) -> Mesh:
    """Sheet metal through the middle of its thickness: rows x columns of places."""
    g = np.asarray(grid, dtype=float)
    rows, columns = g.shape[:2]
    out = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1))
    out *= thick / 2 / np.linalg.norm(out, axis=2, keepdims=True)
    at, n = np.arange(rows * columns).reshape(rows, columns), rows * columns
    a, b, c, d = at[:-1, :-1].ravel(), at[1:, :-1].ravel(), at[1:, 1:].ravel(), at[:-1, 1:].ravel()
    rim = np.concatenate([at[:-1, 0], at[-1, :-1], at[:0:-1, -1], at[0, :0:-1]])
    after = np.roll(rim, -1)
    faces = (
        (a, b, c),
        (a, c, d),
        (a + n, c + n, b + n),
        (a + n, d + n, c + n),
        (rim, rim + n, after + n),
        (rim, after + n, after),
    )
    return np.concatenate([(g + out).reshape(-1, 3), (g - out).reshape(-1, 3)]), np.concatenate(
        [np.column_stack(f) for f in faces]
    )


def folded(path, low, high, thick: float) -> Mesh:
    """A strip of sheet metal: how it is folded, seen along x, as places (y, z), and from where to where
    it goes along x at each of these."""
    p = np.asarray(path, dtype=float)
    return sheet([np.column_stack([np.broadcast_to(x, len(p)), p]) for x in (low, high)], thick)


def swept(rings) -> Mesh:
    """A skin over rings of equally many places, one behind the other and closed at both ends. Seen from the
    next ring each runs counter-clockwise."""
    v = np.asarray(rings, dtype=float)
    count, n = v.shape[:2]
    a = np.arange(n)
    b, last = (a + 1) % n, (count - 1) * n
    faces = [
        np.column_stack(t)
        for k in range(0, last, n)
        for t in ((k + a, k + b, k + n + b), (k + a, k + n + b, k + n + a))
    ]
    faces += [
        np.column_stack([np.full(n, count * n), b, a]),
        np.column_stack([np.full(n, count * n + 1), last + a, last + b]),
    ]
    return np.vstack([v.reshape(-1, 3), v[0].mean(axis=0), v[-1].mean(axis=0)]), np.concatenate(faces)


# ---------------------------------------------------------------- small parts


def put(mesh: Mesh, at, out) -> Mesh:
    """What stands on z = 0, brought to a place where its upper side looks along `out`."""
    x, y, z = np.asarray(out, dtype=float) / np.linalg.norm(out)
    return moved(mesh, at, math.atan2(y, x), math.acos(z))


def screw(radius: float, high: float, sides: int = 14) -> Mesh:
    """The head of a screw, with the hole for its key."""
    hole = 0.52 * radius
    return turned(
        [
            (0, 0),
            (radius, 0),
            (radius, 0.65 * high),
            (0.86 * radius, high),
            (hole, high),
            (0.95 * hole, 0.3 * high),
            (0, 0.3 * high),
        ],
        sides,
    )


def washer(radius: float, high: float = 0.001) -> Mesh:
    return turned([(0, 0), (radius, 0), (radius, high), (0, high)], 18)

# Adapted from Game2Sim repo-arctic-station (Apache-2.0).
"""What machines are put together from: bent tubes and wires, sheet metal, aluminium profiles, screws and
castors. All of it is for the eye only, never for physics. Needs no simulator.

Lengths are metres and angles of covers are degrees. Things that stand on z = 0, such as a screw, are
brought to where they belong with `put`.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence

import numpy as np

from env.paint import Paint
from env.shapes import Mesh, Model, Part, join, moved, rounded_block, tube, turned

# ---------------------------------------------------------------- lines


def bent(points, bends=0.0, steps: int = 4) -> np.ndarray:
    """A line with its corners rounded off, all with the same radius or each with its own."""
    p = np.asarray(points, dtype=float)
    found = [p[0]]
    for before, at, after, radius in zip(
        p,
        p[1:],
        p[2:],
        np.broadcast_to(np.asarray(bends, dtype=float), max(len(p) - 2, 0)),
    ):
        a, b = before - at, after - at
        shorter = min(np.linalg.norm(a), np.linalg.norm(b))
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        half = math.acos(float(np.clip(a @ b, -1, 1))) / 2
        reach = min(
            radius / math.tan(half), 0.499 * shorter
        )  # from the corner back to where the bend begins
        if half > 1.55 or reach < 1e-6:
            found.append(at)
            continue
        middle = at + (a + b) / np.linalg.norm(a + b) * reach / math.cos(half)
        start, end, turn = (
            at + a * reach - middle,
            at + b * reach - middle,
            math.pi - 2 * half,
        )
        found += [
            middle
            + (start * math.sin(turn * (1 - t)) + end * math.sin(turn * t))
            / math.sin(turn)
            for t in np.linspace(0, 1, steps + 1)
        ]
    return np.array([*found, p[-1]])


def finer(points, step: float) -> np.ndarray:
    """The same line with more points on it, no further apart than this."""
    p = np.asarray(points, dtype=float)
    parts = [
        np.linspace(
            a, b, max(1, math.ceil(np.linalg.norm(b - a) / step)), endpoint=False
        )
        for a, b in itertools.pairwise(p)
    ]
    return np.vstack([*parts, p[-1:]])


def hanging(points, steps: int = 6) -> np.ndarray:
    """A smooth line through places, as a cable takes it."""
    p = np.asarray(points, dtype=float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, steps, endpoint=False)[:, None]
    found = [
        b
        + (c - a) * t / 2
        + (2 * a - 5 * b + 4 * c - d) * t**2 / 2
        + (3 * b - a - 3 * c + d) * t**3 / 2
        for a, b, c, d in zip(p, p[1:], p[2:], p[3:])
    ]
    return np.vstack([*found, p[-2:-1]])


def around(x: float, y: float, z: float) -> list[tuple[float, float, float]]:
    """The corners of a level rectangle."""
    return [(x, -y, z), (x, y, z), (-x, y, z), (-x, -y, z)]


def slotted(
    half: float,
    slots: Sequence[float],
    wide: float = 0.008,
    deep: float = 0.009,
    corner: float = 0.003,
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
    return np.vstack(
        [
            np.array(side) @ np.array([[c, s], [-s, c]])
            for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1))
        ]
    )


# ---------------------------------------------------------------- tubes and sheets


def pipe(
    points,
    radius: float,
    bends=0.0,
    sides: int = 10,
    steps: int = 4,
    closed: bool = False,
) -> Mesh:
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
    a, b, c, d = (
        at[:-1, :-1].ravel(),
        at[1:, :-1].ravel(),
        at[1:, 1:].ravel(),
        at[:-1, 1:].ravel(),
    )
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
    return np.concatenate(
        [(g + out).reshape(-1, 3), (g - out).reshape(-1, 3)]
    ), np.concatenate([np.column_stack(f) for f in faces])


def folded(path, low, high, thick: float) -> Mesh:
    """A strip of sheet metal: how it is folded, seen along x, as places (y, z), and from where to where
    it goes along x at each of these."""
    p = np.asarray(path, dtype=float)
    return sheet(
        [np.column_stack([np.broadcast_to(x, len(p)), p]) for x in (low, high)], thick
    )


def cover(path, first: float, last: float, thick: float) -> Mesh:
    """Sheet metal bent around the z axis from one angle to another, through places (radius, height)."""
    turns = np.radians(np.linspace(first, last, max(2, round((last - first) / 4) + 1)))
    return sheet(
        [[(r * math.cos(a), r * math.sin(a), z) for r, z in path] for a in turns], thick
    )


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
    return np.vstack(
        [v.reshape(-1, 3), v[0].mean(axis=0), v[-1].mean(axis=0)]
    ), np.concatenate(faces)


# How wide the plain letters of machines are, for a height of 1, and their strokes: places, and how round the corners are
STROKES = {
    " ": (0.30, ()),
    "A": (
        0.70,
        (
            ([(0, 0), (0.35, 1)], 0),
            ([(0.35, 1), (0.70, 0)], 0),
            ([(0.12, 0.30), (0.58, 0.30)], 0),
        ),
    ),
    "C": (0.60, (([(0.6, 1), (0, 1), (0, 0), (0.6, 0)], 0.22),)),
    "E": (
        0.60,
        (([(0.6, 1), (0, 1), (0, 0), (0.6, 0)], 0), ([(0, 0.5), (0.46, 0.5)], 0)),
    ),
    "F": (0.60, (([(0.6, 1), (0, 1), (0, 0)], 0), ([(0, 0.5), (0.46, 0.5)], 0))),
    "B": (
        0.62,
        (
            ([(0, 0), (0, 1)], 0),
            ([(0, 1), (0.58, 1), (0.58, 0.5), (0, 0.5)], 0.22),
            ([(0, 0.5), (0.62, 0.5), (0.62, 0), (0, 0)], 0.23),
        ),
    ),
    "H": (
        0.62,
        (
            ([(0, 0), (0, 1)], 0),
            ([(0.62, 0), (0.62, 1)], 0),
            ([(0, 0.5), (0.62, 0.5)], 0),
        ),
    ),
    "L": (0.50, (([(0, 1), (0, 0)], 0), ([(-0.08, 0), (0.50, 0)], 0))),
    "U": (0.62, (([(0, 1), (0, 0), (0.62, 0), (0.62, 1)], 0.30),)),
    "0": (
        0.58,
        (([(0.29, 0), (0.58, 0), (0.58, 1), (0, 1), (0, 0), (0.29, 0)], 0.28),),
    ),
    "2": (
        0.56,
        (
            ([(0, 0.70), (0, 1), (0.56, 1), (0.56, 0.55), (0, 0)], (0.27, 0.27, 0.2)),
            ([(-0.06, 0), (0.58, 0)], 0),
        ),
    ),
}


def lettering(words: str, high: float, place, thick: float = 0.16) -> list[Mesh]:
    """Thin letters, as cut from foil. `place` says where a point of the writing lies, given how far it is to
    the right of its middle and above its lower edge."""
    found, x = [], -sum(STROKES[c][0] + 0.26 for c in words) / 2 + 0.13
    for c in words:
        wide, strokes = STROKES[c]
        for line, round_by in strokes:
            p = finer(bent(line, round_by, 6), 0.1)
            along = np.gradient(p, axis=0)
            side = (
                np.column_stack([-along[:, 1], along[:, 0]])
                * thick
                / 2
                / np.linalg.norm(along, axis=1, keepdims=True)
            )
            found.append(
                sheet(
                    [
                        [
                            place((x + q[0]) * high, q[1] * high)
                            for q in (at - off, at + off)
                        ]
                        for at, off in zip(p, side)
                    ],
                    0.0003,
                )
            )
        x += wide + 0.26
    return found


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


def nut(radius: float, high: float) -> Mesh:
    """A nut with the end of its bolt."""
    return join(
        turned(
            [
                (0, 0),
                (radius, 0),
                (radius, 0.8 * high),
                (0.86 * radius, high),
                (0, high),
            ],
            6,
        ),
        turned(
            [
                (0, 0.5 * high),
                (0.52 * radius, 0.5 * high),
                (0.52 * radius, 1.3 * high),
                (0.42 * radius, 1.45 * high),
                (0, 1.45 * high),
            ],
            12,
        ),
    )


def washer(radius: float, high: float = 0.001) -> Mesh:
    return turned([(0, 0), (radius, 0), (radius, high), (0, high)], 18)


def castor(
    wheel: float,
    high: float,
    tyre: Paint,
    hub: Paint,
    steel: Paint,
    wide: float = 0.026,
    trail: float = 0.025,
) -> Model:
    """A castor, seen from the floor below its wheel, which trails `trail` behind the pivot. `high` is where
    its plate is screwed on."""
    half, leg, top, end = wide / 2, wide / 2 + 0.0045, high - 0.021, 0.012
    tread = [
        (0.72, -1),
        (0.92, -1),
        (0.985, -0.7),
        (1, -0.3),
        (1, 0.3),
        (0.985, 0.7),
        (0.92, 1),
        (0.72, 1),
    ]
    web = [
        (0.15, -1.1),
        (0.27, -1.1),
        (0.31, -0.35),
        (0.58, -0.35),
        (0.65, -0.86),
        (0.73, -0.86),
        (0.73, 0.86),
        (0.65, 0.86),
        (0.58, 0.35),
        (0.31, 0.35),
        (0.27, 1.1),
        (0.15, 1.1),
    ]

    def rolling(profile, sides: int) -> Mesh:
        return moved(
            turned([(r * wheel, z * half) for r, z in profile], sides),
            (0, 0, wheel),
            0,
            0,
            math.pi / 2,
        )

    path = finer(
        bent([(-leg, wheel - end), (-leg, top), (leg, top), (leg, wheel - end)], 0.006),
        0.004,
    )
    up = np.clip((path[:, 1] - wheel) / (top - wheel), 0, 1)
    round_end = np.sqrt(
        np.maximum(end**2 - np.minimum(path[:, 1] - wheel, 0) ** 2, 1e-7)
    )
    fork = folded(
        path,
        up * (trail - 0.025) - (1 - up) * round_end,
        up * (trail + 0.023) + (1 - up) * round_end,
        0.0025,
    )
    race = turned(
        [
            (0, top),
            (0.021, top),
            (0.026, top + 0.004),
            (0.026, high - 0.010),
            (0.021, high - 0.004),
            (0, high - 0.004),
        ],
        24,
    )
    plate = rounded_block((0.037, 0.030, 0.0015), 0.005, (trail, 0, high - 0.0015))
    bolts = [
        put(nut(0.0055, 0.004), (trail + x, y, high - 0.003), (0, 0, -1))
        for x in (-0.028, 0.028)
        for y in (-0.021, 0.021)
    ]
    axle = (
        put(screw(0.0075, 0.005), (0, leg + 0.0012, wheel), (0, 1, 0)),
        put(nut(0.0075, 0.005), (0, -leg - 0.0012, wheel), (0, -1, 0)),
    )
    return [
        Part(rolling(tread, 36), tyre),
        Part(rolling(web, 28), hub),
        Part(join(fork, moved(race, (trail, 0, 0)), plate, *bolts, *axle), steel),
    ]

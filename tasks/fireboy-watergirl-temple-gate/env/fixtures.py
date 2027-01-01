"""Common mechanical dimensions, in metres. Origins are on the floor except hinges."""

from math import cos, pi, sin

from env.layout import HALF, LENGTH, PLATE, yard
from env.rules import GATES, GEMS, PLATES, value

PLINTH_Z = 0.805
BASIN_Z = 0.725
LIP = 0.026
RIM_H = 0.052
SHELF_Z = 0.328
GEM_H = 0.097
GRIP_Z = 0.058
CRATE_H = 0.43
PIVOT_Z = 0.915
LEVER_R = 0.142
ROLLER_R = 0.026
LEVER_START = -pi / 4
GATE_H = 1.85
GATE_HALF = 0.084
TRAVEL = value("button_travel")
TOP = 0.310
BODIES = (*GEMS, "stone_crate", *PLATES, "temple_lever", "handle", *GATES)
INDEX = {k: i for i, k in enumerate(BODIES)}


def handle_at(pivot, angle=LEVER_START):
    x, y = pivot
    return x - LEVER_R * cos(angle), y, PIVOT_Z - LEVER_R * sin(angle)


def floor_pieces(layout):
    """A slab with eight wells milled through it. Cover only the canals with a load-bearing grate."""
    holes = [
        *layout["pools"].values(),
        *(yard(layout["stations"][p], PLATE + 0.002) for p in PLATES),
    ]
    xs = sorted({0.0, LENGTH, *(v for r in holes for v in r[:2])})
    for a, b in zip(xs, xs[1:]):  # noqa: RUF007 - Python 3.9 scans
        strips = sorted((c, d) for x, u, c, d in holes if x <= a and b <= u)
        y = -HALF
        for c, d in strips:
            if c > y:
                yield a, b, y, c
            y = max(y, d)
        if y < HALF:
            yield a, b, y, HALF

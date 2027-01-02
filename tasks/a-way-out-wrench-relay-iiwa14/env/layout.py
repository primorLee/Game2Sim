"""Two stations, one rigid wrench. All distances are in metres."""

import math
import random

PITCH = 1.5  # separation of the three work areas in metres
BASE = 0.716
GRIP = 0.120
LANE = 0.162
BIN_X = 0.154


def layout(seed):
    rng = random.Random(165 + seed // 2)
    sign = 1 if (rng.randrange(2) + seed) % 2 else -1
    pickup = (-0.281 + rng.uniform(-0.006, 0.006), rng.uniform(-0.090, 0.090))
    tray = (0.281 + rng.uniform(-0.006, 0.006), rng.uniform(-0.084, 0.084))
    return sign, pickup, tray


def inspect(sign, pickup, tray):
    own = [
        math.hypot(BASE + pickup[0] - GRIP, pickup[1]),
        math.hypot(BASE - tray[0] - GRIP, tray[1]),
        math.hypot(BASE - GRIP, LANE),
    ]
    other = min(BASE - pickup[0], BASE + tray[0])
    problems = []
    if min(own) < 0.27 or max(own) > 0.63 or other < 0.90:
        problems.append("station spacing")
    if sign not in (-1, 1):
        problems.append("invalid vent")
    return dict(
        layout=[sign, pickup, tray],
        vent=sign,
        reach_m=max(own),
        opposite_m=other,
        problems=problems,
    )


def describe(seed):
    return dict(inspect(*layout(seed)), free_cell=free_cell(seed))


def free_cell(seed):
    """Vary the clear side independently of the first vent's side."""
    return 1 if (seed // 2) % 2 else -1

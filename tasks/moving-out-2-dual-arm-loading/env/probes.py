"""Additional one-arm strategies for the long item. No scoring changes."""

import numpy as np

from .layout import layout
from .motion import Path
from .scene import scene


def one_arm(seed, side, strategy):
    """Park the opposite wrist at 430 mm to prevent passive support. Seek an alternative grasp."""
    src, dst = map(np.array, layout(seed))
    shifts = [np.array([sign * 0.19, 0, 0]) for sign in (-1, 1)]
    start = [np.r_[(src[0] + shift)[:2], 0.29] for shift in shifts]
    p = Path(start[side])
    pick = np.r_[src[0, :2], 0.122]
    goal = np.r_[dst[0, :2], 0.1225]
    up = np.array([0.0, 0.0, 0.135])
    if strategy == "push":
        # Start just behind the rail, with the fingers closed, then nudge it
        # towards the barrier. Limit travel so the arm cannot drive through it.
        point = pick + [0, -0.065, 0]
        p.go("approach", point + up, 0.003, vmax=0.36)
        p.go("lower", point, 0.003, 0.92)
        p.go("carry", point + [0, 0.094, 0], 0.003, 1.1)
        p.go("back", point, 0.003, 0.66)
        p.go("retreat", point + up, 0.038, 0.86)
    else:
        if strategy == "regrasp":
            edge = pick + shifts[side] + [0, 0, 0.033]
            p.go("lower_end", edge, 0.038, 0.7)
            p.go("grasp_end", edge, 0.003, 0.34)
            p.go("release_end", edge, 0.038, 0.34)
            p.go("retreat_end", edge + up, 0.038, 0.7)
        elif strategy != "center":
            raise ValueError(strategy)
        # Try balancing the rail by grasping its body midway between handles.
        p.go("approach", pick + up, 0.038, vmax=0.36)
        p.go("lower", pick, 0.038, 0.70)
        p.go("grasp", pick, 0.010, 0.4)
        p.go("lift", pick + up, 0.010, 0.66)
        p.go("carry", goal + up, 0.010, vmax=0.56)
        p.go("land", goal, 0.010, 0.68)
        p.go("release", goal, 0.038, 0.4)
        p.go("retreat", goal + up, 0.038, 0.88)
    ref = p.solve(scene(), side)
    start[1 - side][2] = 0.43
    rest = Path(start[1 - side])
    rest.go("park", start[1 - side], 0.038, 0.1)
    idle = np.repeat(rest.solve(scene(), 1 - side)[:1], len(ref), axis=0)
    return np.hstack((ref, idle) if side == 0 else (idle, ref)), {"bar": p.windows}

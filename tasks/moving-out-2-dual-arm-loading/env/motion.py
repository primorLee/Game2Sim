"""Time-parameterized motion primitives. Only the 16 servo targets leave this module."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .layout import DT, ITEMS, layout
from .scene import ik, scene


def ticks(s):
    return round(s / DT)


def duration(delta, vmax=0.56):
    return int(np.ceil(max(0.44, 1.875 * np.linalg.norm(delta) / vmax) / 0.02)) * 10


@dataclass(frozen=True)
class Request:
    mode: str = "stagger"
    offset: float = 2.8
    held: bool = False
    solo: int = -1
    open_grip: int = -1
    reverse: bool = False
    overhead: bool = False
    feedback: object = None


class Path:
    def __init__(self, origin):
        self.nodes = [np.r_[origin, 0.038]]
        self.windows = {}

    def go(self, name, point, width, seconds=None, vmax=0.56):
        origin = self.nodes[-1]
        n = ticks(seconds) if seconds else duration(point - origin[:3], vmax)
        k = len(self.nodes) - 1
        self.windows[name] = (k, k + n)
        t = np.arange(1, n + 1) / n
        blend = t**3 * (10 + t * (-15 + 6 * t))
        self.nodes.extend(origin + blend[:, None] * (np.r_[point, width] - origin))

    def solve(self, m, i):
        x = np.asarray(self.nodes)
        t = np.arange(0, len(x), 10)
        assert t[-1] == len(x) - 1
        q = ik(m, i, x[t, :3])
        # Cubic Hermite interpolation between 50 Hz IK samples with rest endpoints.
        slope = np.gradient(q, axis=0)
        slope[[0, -1]] = 0
        j = np.arange(len(x))
        i = np.minimum(j // 10, len(t) - 2)
        u = (j / 10 - i)[:, None]
        delta = q[i + 1] - q[i]
        b = 3 * delta - 2 * slope[i] - slope[i + 1]
        a = -2 * delta + slope[i] + slope[i + 1]
        ref = q[i] + u * (slope[i] + u * (b + u * a))
        dq = (slope[i] + u * (2 * b + 3 * a * u)) / (10 * DT)
        if np.max(abs(dq)) > 2.175:
            raise ValueError(
                (
                    "reference speed",
                    np.max(abs(dq), 0),
                    int(np.argmax(abs(dq)) // 7) * DT,
                )
            )
        return np.c_[ref + 0.1 * dq, x[:, -1]]


def arm_path(m, arm, src, dst, overhead=False):
    side = 2 * arm - 1
    shift = np.array([side * 0.190, 0.0, 0.0])
    start = np.r_[(src[0] + shift)[:2], 0.29]
    path = Path(start)
    parts = []
    for j in (0, 1 + arm, 3 + arm):
        offset = shift if not j else np.zeros(3)
        height = 0.143 if j else 0.155
        a = np.r_[(src[j] + offset)[:2], height]
        b = np.r_[(dst[j] + offset)[:2], height + 0.0005]
        up = np.array([0.0, 0.0, 0.135])
        begin = len(path.nodes) - 1
        path.windows = {}
        if j:
            path.go("approach", a + up, 0.038, vmax=0.65)
        path.go("lower", a, 0.038, 0.64)
        path.go("grasp", a, 0.003, 0.32)
        path.go("lift", a + up, 0.003, 0.66)
        if j and not overhead:
            path.go(
                "inbound", np.array([0.018 * side, -0.076, 0.206]), 0.003, vmax=0.49
            )
            path.go("throat", np.array([0.018 * side, 0.076, 0.206]), 0.003, 0.68)
            path.go("outbound", b + up, 0.003, vmax=0.49)
        else:
            path.go("carry", b + up, 0.003)
        path.go("land", b, 0.003, 0.68)
        path.go("release", b, 0.038, 0.32)
        path.go("retreat", b + up, 0.038, 0.54)
        parts.append((j, begin, len(path.nodes) - 1, path.windows))
    return path.solve(m, arm), parts


@lru_cache(maxsize=4)
def routes(seed, overhead=False):
    src, dst = map(np.asarray, layout(seed))
    return [arm_path(scene(), i, src, dst, overhead) for i in range(2)]


def schedule(seed, request):
    """Interleave whole transfers without changing a single target in either arm."""
    ref = routes(seed, request.overhead)
    rail = ref[0][1][0][2]
    assert rail == ref[1][1][0][2]
    starts = [rail, rail]
    first = int(request.reverse)
    if request.mode == "serial":
        starts[1 - first] = len(ref[first][0]) - 1
    elif request.mode == "stagger":
        starts[1 - first] += ticks(request.offset)
    elif request.mode != "idle":
        raise ValueError(request.mode)
    spans = {}
    seq = []
    for i, (u, parts) in enumerate(ref):
        v = np.vstack(
            [
                u[:rail],
                np.repeat(u[rail : rail + 1], starts[i] - rail, axis=0),
                u[rail:],
            ]
        )
        if request.mode == "idle" or request.solo == 1 - i:
            v[:] = u[0]
        if request.open_grip == i:
            v[:, 7] = 0.038
        for j, a, b, phases in parts:
            shift = starts[i] - rail if j else 0
            spans[ITEMS[j]] = {
                key: (x + shift, y + shift) for key, (x, y) in phases.items()
            }
            if request.held and j == 4:
                # A shortcut: enter with the box and keep it aloft in the gripper.
                stop = phases["land"][0] + shift
                v[stop:] = v[stop]
        seq.append(v)
    length = max(map(len, seq))
    return np.hstack(
        [np.pad(v, ((0, length - len(v)), (0, 0)), mode="edge") for v in seq]
    ), spans

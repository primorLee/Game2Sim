"""Time-parameterized motion primitives. Each rover receives 8 servo targets and a planar path."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .arm import MODEL, SPEED
from .layout import DT, GRIP, ITEMS, LIP, START, X, Z, layout
from .scene import ik, scene


def ticks(s):
    return round(s / DT)


def duration(delta, vmax=0.56):
    return int(np.ceil(max(0.44, 1.875 * np.linalg.norm(delta) / vmax) / 0.02)) * 10


@dataclass(frozen=True)
class Request:
    mode: str = "stagger"
    offset: float = 2.4
    held: bool = False
    solo: int = -1
    open_grip: int = -1
    reverse: bool = False
    park: bool = False
    skip_push: bool = False
    left: tuple | None = None
    right: tuple | None = None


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
        if np.any(np.max(abs(dq), axis=0) > SPEED[MODEL]):
            raise ValueError(
                (
                    "reference speed",
                    np.max(abs(dq), 0),
                    int(np.argmax(abs(dq)) // 7) * DT,
                )
            )
        return np.c_[ref + 0.1 * dq, x[:, -1]]


def travel_time(distance):
    # 1.1 s acceleration and braking ramps with smooth velocity transitions.
    return max(2.4, np.ceil((abs(distance) / 0.74 + 1.1) * 50) / 50)


def travel(y0, y1, n):
    ramp = ticks(1.1)
    j = np.arange(n + 1)
    u = np.minimum(np.minimum(j, n - j) / ramp, 1.0)
    s = np.where(u < 1, ramp * (u**3 - 0.5 * u**4), np.minimum(j, n - j) - 0.5 * ramp)
    s = s / (n - ramp)
    return y0 + (y1 - y0) * np.where(j > n / 2, 1 - s, s)


def smooth(u):
    t = np.clip(u, 0, 1)
    return t * t * t * (10 + t * (-15 + 6 * t))


def route(m, i, src, dst, orders=None):
    side = 2 * i - 1

    def hand(x, h):
        return np.array([x, START, h])

    top = Z + 0.141
    init = hand(src[0][0] + side * GRIP, top + 0.160)
    path = Path(init)
    robot = [(side * X, src[0][1])]
    parts = {}

    def go(name, pose, width, seconds, dest=None):
        if name in ("align", "lower", "lift", "land", "clear", "tuck"):
            seconds = np.ceil(seconds * 1.48 * 50) / 50
        path.go(name, pose, width, seconds)
        n = ticks(seconds)
        x, y = robot[-1]
        if dest is None:
            robot.extend([(x, y)] * n)
            return
        end_x, end_y = dest
        yy = travel(y, end_y, n)[1:]
        # Squeeze into the central shelf lane only after clearing the pickup bench.
        phase = smooth((yy + 0.68) / 1.68)
        if end_y < y:
            phase = 1 - phase
        robot.extend(zip(x + (end_x - x) * phase, yy))

    for j in (0, 1 + i, 3 + i) if orders is None else orders:
        x, y, _ = src[j]
        u, v, _ = dst[j]
        if j == 0:
            advance = v - LIP
            v = LIP
        start = len(robot) - 1
        path.windows = {}
        if j:
            at = hand(x, top - 0.018)
            high = at + [0, 0, 0.263]
            rest = hand(side * (X - 0.41), top + 0.206)
            go("return", rest, 0.038, travel_time(robot[-1][1] - y), (side * X, y))
            go("align", high, 0.038, 0.92)
        else:
            at = hand(init[0], top)
            high = init
            go("settle", init, 0.038, 0.32)
        go("lower", at, 0.038, 1.06 if j else 0.78)
        go("grasp", at, 0.003, 0.36)
        go("lift", high, 0.003, 1.1 if j else 0.80)
        go("drive", high, 0.003, travel_time(v - y), (side * X + u - x, v))
        go("land", at + [0, 0, 0.0006], 0.003, 1.08 if j else 0.82)
        go("release", at + [0, 0, 0.0006], 0.038, 0.38)
        go("clear", high, 0.038, 1.04 if j else 0.86)
        if not j:
            # Set down on the unscored lip. Narrow the gap clear of the load, reach behind
            # its outside corners, then push both sides with the bases stopped.
            back = at + [side * 0.052, -0.207, -0.059]
            go("line_up", back + [0, 0, 0.25], 0.027, 1.20)
            go("brace", back, 0.027, 1.42)
            go("push", back + [0, advance + 0.023, 0], 0.027, 2.48)
            go("withdraw", back + [0, advance - 0.067, 0], 0.027, 0.72)
            go("raise", high, 0.038, 1.26)
        go("tuck", hand(side * (X - 0.41), top + 0.206), 0.038, 0.98)
        parts[len(parts) if orders is not None else j] = (
            start,
            len(robot) - 1,
            path.windows,
        )
    a = np.array(robot) - [side * X, START]
    return np.c_[path.solve(m, i), a, np.gradient(a, DT, axis=0)], parts


@lru_cache(maxsize=2)
def routes(seed):
    src, dst = layout(seed)
    return [route(scene(), i, src, dst) for i in range(2)]


def schedule(seed, request):
    if request.left is not None or request.right is not None:
        return dispatch(seed, request.left, request.right)
    plans = routes(seed)
    shared = plans[0][1][0][1]
    assert shared == plans[1][1][0][1]
    delays = [0, 0]
    first = int(request.reverse)
    if request.mode == "serial":
        delays[1 - first] = len(plans[first][0]) - 1 - shared
    elif request.mode == "stagger":
        delays[1 - first] = ticks(request.offset)
    elif request.mode != "idle":
        raise ValueError(request.mode)
    actions = []
    events = {}
    for i, (ref, parts) in enumerate(plans):
        v = np.vstack(
            [
                ref[:shared],
                np.repeat(ref[shared : shared + 1], delays[i], axis=0),
                ref[shared:],
            ]
        )
        idle = request.mode == "idle" or request.solo == 1 - i
        for j, (_, _, phases) in parts.items():
            shift = delays[i] if j else 0
            if idle:
                continue
            if j == 0 and request.skip_push:
                # Both trajectories must hold even though there is only one event stream.
                a, b = phases["line_up"][0], phases["raise"][1]
                v[a:b] = v[a]
            if i == 1 and j == 0 and request.solo != 1:
                continue
            for kind, (a, b) in phases.items():
                if (
                    request.skip_push
                    and j == 0
                    and kind in ("line_up", "brace", "push", "withdraw", "raise")
                ):
                    continue
                if request.held and j == 4 and kind in ("release", "clear", "tuck"):
                    continue
                if request.held and j == 4 and kind == "land":
                    v[a + shift :] = v[a + shift]
                    kind = "hold"
                events.setdefault(a + shift, []).append((ITEMS[j], kind))
        if idle:
            v[:] = ref[0]
        if request.park:
            v[:, 8:] = np.r_[ref[0, 8:10], 0, 0]
        if request.open_grip == i:
            v[:, 7] = 0.038
        actions.append(v)
    n = max(map(len, actions))
    return (
        np.hstack([np.pad(v, ((0, n - len(v)), (0, 0)), mode="edge") for v in actions]),
        events,
        plans[0][1][0][2]["drive"],
        delays,
    )


def dispatch(seed, left, right):
    """Two player-written queues. No strategy, synchronization or reward logic here.

    A tool issues exactly one continuous stretch of servo references. Tool
    preconditions depend on the robot pose, never on the result of an action.
    A failed pickup therefore does not stop the drive or award a delivery.
    """
    src, dst = layout(seed)
    events = {}
    tracks = []
    witness = None
    for i, queue in enumerate((left, right)):
        if not isinstance(queue, (tuple, list)) or len(queue) > 24:
            raise ValueError("Supply two queues of at most 24 commands")
        bins = {ITEMS[j]: j for j in (1 + i, 3 + i)}
        order = [0] + [bins[c] for c in queue if c in bins]
        if len(order) > 6:
            raise ValueError("At most five carton trips per side")
        ref, parts = route(scene(), i, src, dst, order)
        first = parts[0][2]
        pick = first["line_up"][0]
        fold = first["tuck"][0]
        at = elapsed = nbox = 0
        state = "home"
        pieces = []
        for c in queue:
            if isinstance(c, (int, float)) and 0 <= c <= 175:
                n = ticks(c)
                if elapsed + n > ticks(350):
                    raise ValueError("Queue too long")
                pieces.append(np.repeat(ref[at : at + 1], n, axis=0))
                elapsed += n
                continue
            if c == "carry" and state == "home":
                lo, hi, phases, j = 0, pick, first, 0
                state = "lip"
                if witness is None:
                    witness = i, tuple(elapsed + x for x in first["drive"])
            elif c == "slide" and state == "lip":
                lo, hi, phases, j = pick, fold, first, 0
                state = "clear"
            elif c == "fold" and state in ("lip", "clear"):
                lo, hi, phases, j = fold, parts[0][1], first, 0
                state = "travel"
            elif c in bins and state == "travel":
                nbox += 1
                lo, hi, phases = parts[nbox]
                j = bins[c]
            else:
                raise ValueError((i, state, c))
            for name, (a, _) in phases.items():
                if lo <= a < hi and (j or i == witness[0]):
                    events.setdefault(elapsed + a - lo, []).append((ITEMS[j], name))
            pieces.append(ref[lo:hi])
            elapsed += hi - lo
            at = hi
        tracks.append(np.vstack([*pieces, ref[at : at + 1]]))
    end = max(map(len, tracks))
    out = np.hstack(
        [np.pad(v, ((0, end - len(v)), (0, 0)), mode="edge") for v in tracks]
    )
    return out, events, witness[1] if witness else (0, 0), [0, 0]

"""Where the robot can stand and how it gets there. Knows the whole house; needs no simulator."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator, Sequence

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from haul.arm import CONTROL_S
from haul.house import ROOM, Cell, House, pits, solids
from haul.robot import CLOSEST, RADIUS
from haul.shapes import Box, gaps, outline

STEP = 0.10  # of the grid, in metres
HEAD_HIGH = 1.55  # what hangs higher than this is in nobody's way
EASY = 0.62  # with this much room a hand that sticks out in front touches nothing
BACKS_OFF = 0.28, 0.68  # at least and at most, before it draws in an arm that is out


class Ways:
    def __init__(self, house: House):
        self.house = house
        holes = [Box(((x1 - x0) / 2, (y1 - y0) / 2, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, 0.0)) for (x0, y0), (x1, y1), _ in pits(house)]
        self.boxes = outline([b for b in solids(house) if b.center[2] - b.half[2] < HEAD_HIGH] + holes)
        self._taller: dict[float, list[Box]] = {}
        cells = np.array(list(house.rooms), dtype=float) * ROOM
        self._low = cells.min(axis=0) - ROOM / 2
        size = np.round((cells.max(axis=0) + ROOM / 2 - self._low) / STEP).astype(int) + 1
        grid = np.stack(np.meshgrid(*(np.arange(n) for n in size), indexing="ij"), axis=-1)
        self._points = self._low + grid.reshape(-1, 2) * STEP
        self._size = size
        inside = np.array([house.room_at(p) is not None for p in self._points])
        self._free = np.where(inside, gaps(self._points, self.boxes), 0.0).reshape(size)

    def free(self, points, others: Sequence[Box] = ()) -> np.ndarray:
        """How far each point is from everything solid."""
        return gaps(points, [*self.boxes, *others])

    def taller(self, high: float) -> list[Box]:
        """What stands in the house and reaches higher than that."""
        if high not in self._taller:
            boxes = [b for b in solids(self.house) if b.center[2] - b.half[2] < HEAD_HIGH]
            self._taller[high] = outline([b for b in boxes if b.center[2] + b.half[2] > high])
        return self._taller[high]

    def back_off(self, start, back, others: Sequence[Box] = (), fine: Callable[[np.ndarray], bool] = lambda place: True) -> np.ndarray:
        """Where to go straight to, in the direction `back`, with a hand that is out over furniture.
        What it holds would be dragged against the furniture when the arm is drawn in, and swung
        against what stands beside it when the robot turns. So this is the first place with EASY
        room, or else the one with the most, and nothing on the way there is too close. If there is
        such a place that is `fine`, it is that one."""
        far = np.linspace(0, BACKS_OFF[1], 18)
        way = np.asarray(start, dtype=float) + far[:, None] * back
        room = self.free(way, others)
        shut = np.flatnonzero(room < min(CLOSEST, room[0]) - 0.001)
        last = shut[0] - 1 if len(shut) else len(far) - 1
        stops = [i for i in range(last + 1) if far[i] > BACKS_OFF[0] - 0.001] or [last]
        order = [i for i in stops if room[i] >= EASY][:1] + sorted(stops, key=lambda i: -room[i])
        return way[next((i for i in order if fine(way[i])), order[0])]

    def reach(self, start, others: Sequence[Box] = ()) -> Reach:
        """All ways for the robot alone from one place. They keep away from things where they can."""
        free = self._free
        if others:
            free = np.minimum(free, gaps(self._points, others).reshape(self._size))
        return Reach(self._low, free, np.asarray(start[:2], dtype=float))

    def route(self, start, goal, others: Sequence[Box] = ()) -> np.ndarray | None:
        """A way as points from start to goal, or None."""
        return self.reach(start, others).way(goal)

    def rooms_between(self, start: Cell, goal: Cell) -> list[Cell]:
        """The shortest way through the doorways, both ends included."""
        came, todo = {start: start}, [start]
        for cell in todo:
            for other in self.house.rooms[cell].doors.values():
                if other not in came:
                    came[other] = cell
                    todo.append(other)
        cells = [goal]
        while cells[-1] != start:
            cells.append(came[cells[-1]])
        return cells[::-1]


class Reach:
    """What can be reached from one place, and how far it is."""

    def __init__(self, low: np.ndarray, free: np.ndarray, start: np.ndarray):
        self._low, self._free, self._start = low, free, start
        first = self._cell(start)
        allowed = free >= CLOSEST
        # Where the robot stands now it may be closer to things than it would drive past them.
        near = tuple(slice(max(c - 2, 0), c + 3) for c in first)
        allowed[near] |= free[near] >= RADIUS - 0.02
        allowed[first] = True
        price = 1 + 6 * np.clip((EASY - free) / (EASY - CLOSEST), 0, None)
        index = np.arange(free.size).reshape(free.shape)
        rows, columns, costs = [], [], []
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            here = (slice(None, -dx or None), slice(max(-dy, 0), -dy if dy > 0 else None))
            there = (slice(dx, None), slice(max(dy, 0), dy if dy < 0 else None))
            both = allowed[here] & allowed[there]
            cost = (math.hypot(dx, dy) * STEP * (price[here] + price[there]) / 2)[both]
            rows += [index[here][both], index[there][both]]
            columns += [index[there][both], index[here][both]]
            costs += [cost, cost]
        graph = csr_matrix(
            (np.concatenate(costs), (np.concatenate(rows), np.concatenate(columns))),
            shape=(free.size, free.size),
        )
        self._first = int(index[first])
        cost, self._came = dijkstra(graph, indices=self._first, return_predecessors=True)
        self._cost = cost.reshape(free.shape)

    @property
    def leads_away(self) -> bool:
        """Whether the robot can drive off at all from where it is."""
        return int(np.isfinite(self._cost).sum()) > 25  # the cells right around it

    def cost(self, goal) -> float:
        """Metres, counted higher where it is narrow. Infinite if there is no way."""
        return self._last(goal)[0]

    def way(self, goal) -> np.ndarray | None:
        cost, cell = self._last(goal)
        if not math.isfinite(cost):
            return None
        nodes = [int(np.ravel_multi_index(cell, self._free.shape))]
        while nodes[-1] != self._first:
            nodes.append(int(self._came[nodes[-1]]))
        cells = np.column_stack(np.unravel_index(nodes[::-1], self._free.shape))
        points = np.vstack([self._start, self._low + cells[1:] * STEP, np.asarray(goal[:2], dtype=float)])
        return self._shorter(points)

    def _last(self, goal) -> tuple[float, tuple[int, int]]:
        """The cell from which to go straight to a goal, which may be close to things itself."""
        goal = np.asarray(goal[:2], dtype=float)
        x, y = self._cell(goal)
        best = math.inf, (x, y)
        for i in range(max(x - 2, 0), min(x + 3, self._free.shape[0])):
            for j in range(max(y - 2, 0), min(y + 3, self._free.shape[1])):
                far = float(np.linalg.norm(self._low + np.array([i, j]) * STEP - goal))
                best = min(best, (float(self._cost[i, j]) + 1.5 * far, (i, j)))
        return best

    def _shorter(self, points: np.ndarray) -> np.ndarray:
        """Leave out corners where a straight line has as much room."""
        room = self._room(points)
        kept, i = [0], 0
        while i < len(points) - 1:
            for j in range(len(points) - 1, i + 1, -1):
                count = max(2, math.ceil(np.linalg.norm(points[j] - points[i]) / 0.05))
                line = points[i] + (points[j] - points[i]) * np.linspace(0, 1, count)[:, None]
                if self._room(line).min() >= min(EASY, room[i : j + 1].min()) - 0.01:
                    break
            else:
                j = i + 1
            kept.append(j)
            i = j
        return points[kept]

    def _room(self, points: np.ndarray) -> np.ndarray:
        return map_coordinates(self._free, ((points - self._low) / STEP).T, order=1, mode="nearest")

    def _cell(self, point) -> tuple[int, int]:
        cell = np.round((np.asarray(point, dtype=float) - self._low) / STEP).astype(int)
        return tuple(int(c) for c in np.clip(cell, 0, np.array(self._free.shape) - 1))


# ---------------------------------------------------------------- driving along a way

Place = tuple[np.ndarray, np.ndarray]  # x, y and turn, and the speeds of the three
BRAKE = 1.5  # rad/s^2, with which a turn ends
SWERVE = 0.8  # m/s^2 sideways in a corner. With 2.0 the base already falls more than 6 cm behind what it is
# told in sharp corners, and then believes to be held up
CORNER = 0.15  # metres over which a change of direction counts as one corner


def _slower_in_corners(corners: np.ndarray, far: np.ndarray, steps: np.ndarray, acceleration: float) -> np.ndarray:
    """How far along and how fast after every control step, if no corner is taken too fast. Ways
    without a sharp corner stay as they are."""
    if len(corners) < 3:
        return steps
    look = np.unwrap(np.arctan2(*np.diff(corners, axis=0).T[::-1]))
    fine = np.linspace(0, far[-1], max(2, math.ceil(far[-1] / 0.01) + 1))
    turned = np.interp(fine, far[1:-1], np.cumsum(np.diff(look)), left=0.0)
    bend = np.abs(np.interp(fine + CORNER / 2, fine, turned) - np.interp(fine - CORNER / 2, fine, turned)) / CORNER
    fastest = SWERVE / np.maximum(bend, 1e-6)  # its square
    for order in (1, -1):  # and slow down early enough, and get faster not at once
        reached = fastest[::order]
        for i in range(1, len(reached)):
            reached[i] = min(reached[i], reached[i - 1] + 2 * acceleration * 0.01)
    late = np.maximum(steps[:, 1] / np.sqrt(np.interp(steps[:, 0], fine, fastest)), 1)
    if late.max() <= 1:
        return steps
    times = np.cumsum(late) * CONTROL_S
    now = np.arange(1, math.ceil(times[-1] / CONTROL_S) + 1) * CONTROL_S
    gone = np.interp(now, np.append(0, times), np.append(0, steps[:, 0]))
    return np.column_stack([gone, np.diff(gone, prepend=0) / CONTROL_S])


def along(points: np.ndarray, start_turn: float, end_turn: float, speed: float, spin: float, acceleration: float) -> Iterator[Place]:
    """Places for every control step along a way, without a stop at its corners. The robot looks
    where it goes, and near the end to where it is meant to look."""
    from haul.body import glide

    corners = np.asarray(points, dtype=float)
    for _ in range(3):  # cut the corners a little
        if len(corners) < 3:
            break
        a, b = corners[:-1], corners[1:]
        long = np.linalg.norm(b - a, axis=1)[:, None]
        cut = np.minimum(0.25, 0.22 / np.maximum(long, 1e-6))
        inner = np.stack([a + (b - a) * cut, b - (b - a) * cut], axis=1).reshape(-1, 2)
        corners = np.vstack([corners[:1], inner[1:-1], corners[-1:]])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(corners, axis=0), axis=1))])
    keep = np.concatenate([[True], np.diff(far) > 1e-9])
    corners, far = corners[keep], far[keep]
    if far[-1] < 1e-6:
        return
    steps = _slower_in_corners(corners, far, np.array(list(glide(far[-1], speed, acceleration))), acceleration)
    at = np.column_stack([np.interp(steps[:, 0], far, corners[:, k]) for k in (0, 1)])
    ahead = np.column_stack([np.interp(steps[:, 0] + 0.35, far, corners[:, k]) for k in (0, 1)])
    turn, rate = start_turn, 0.0
    before = np.array([*corners[0], start_turn])
    for (gone, _), here, next_ in zip(steps, at, ahead):
        left = far[-1] - gone
        if left < 0.8 or np.linalg.norm(next_ - here) < 1e-3:
            wanted = end_turn
        else:
            wanted = math.atan2(next_[1] - here[1], next_[0] - here[0])
        off = math.remainder(wanted - turn, math.tau)
        goal_rate = max(-spin, min(spin, 2.5 * off))
        rate += max(-3.0 * CONTROL_S, min(3.0 * CONTROL_S, goal_rate - rate))
        turn += rate * CONTROL_S
        now = np.array([*here, turn])
        yield now, (now - before) / CONTROL_S
        before = now
    # Finish the turn on the spot. It goes on as fast as the robot turns already: a jerk here would
    # shake what hangs in the fingers out of them.
    off = math.remainder(end_turn - turn, math.tau)
    while abs(off) > 1e-4 or abs(rate) > BRAKE * CONTROL_S:
        goal_rate = math.copysign(min(0.7 * spin, math.sqrt(2 * BRAKE * abs(off))), off)
        rate += max(-3.0 * CONTROL_S, min(3.0 * CONTROL_S, goal_rate - rate))
        turn += rate * CONTROL_S
        off = math.remainder(end_turn - turn, math.tau)
        yield np.array([*corners[-1], turn]), np.array([0, 0, rate])
    yield np.array([*corners[-1], turn + off]), np.zeros(3)

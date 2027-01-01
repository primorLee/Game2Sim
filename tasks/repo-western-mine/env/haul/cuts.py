"""Decides which moments of a recorded game a film shows, how fast, and from where.

    python -m haul.cuts ../recordings/win --speed 8 --out ../recordings/win_cuts.json
    python -m haul.cuts ../recordings/lose --mishaps --speed 4 --replays 3 --out ../recordings/lose_cuts.json
    python -m haul.cuts ../recordings/long --mishaps --speed 30 --turns 300 --runs 12 --out ../recordings/long_cuts.json

With --mishaps the film hurries through the game, slows down whenever something goes wrong, and
shows that once more from nearby in slow motion. It also slows down a little when a press takes what
was brought, and at the end. The film is seen through the eyes of the robot, so it goes slower
wherever the robot turns or drives quickly. Needs no simulator.
"""

from __future__ import annotations

import argparse
import json
import math
from functools import cached_property
from pathlib import Path
from typing import NamedTuple

import numpy as np

from haul.game import FELL
from haul.head import looking
from haul.house import CUT, House, solids
from haul.places import Moment, house_of, lively, moments
from haul.robot import RADIUS
from haul.rules import ONE_BUMP_S
from haul.shapes import Box
from haul.turns import Pose, turn_z, yaw_of
from haul.views import AROUND, EYE, FAR, TARGET, calm, follow_view, in_view, turned_view

RATE = 30  # pictures a second
BEFORE_S, AFTER_S = 2.2, 1.6  # shown at their real speed around a mishap
SLOW = 0.3
SLOW_BEFORE_S, SLOW_AFTER_S = 0.75, 0.95
WORTH_A_REPLAY = 40.0  # dollars
UNHARMED = 2  # of the things that fell or tipped over and lost nothing so many are shown slowly
PRESS_BEFORE_S, PRESS_AFTER_S, PRESS_SPEED = 3.4, 1.6, 2.0  # around the moment when a press takes the goods
HURT_AGAIN = 2  # so many of the times that the robot was hurt are shown slowly, those that cost most
SAY_AGAIN_S = 15.0  # a caption is not repeated any sooner, in seconds of the game
GONE = "broken", "fallen"  # after these a thing is lost for good
TURNS = 150.0  # degrees; so far at most turns what the robot sees in a second of the film
RUNS = 5.0  # m; so far at most the robot drives in a second of the film
SLOWS, QUICKENS = 9.0, 6.0  # by so much at most the film's speed falls or rises in a second of the game
SEEN_TO = 7.0  # m from the robot; the camera does not turn to what is farther away
SAME_STAND_S = 4.0  # seconds of the game; what comes so soon after something else is seen from the same place
SOFT = 13  # pictures; so softly the camera leaves its place behind the robot and returns to it


class Mishap(NamedTuple):
    time: float
    row: int  # the valuable
    what: str  # hit, broken, fallen into a pit, dropped or knocked over
    dollars: float


class Trouble(NamedTuple):
    """Something that happened to the robot itself."""

    time: float
    health: float  # that it cost
    by: str


class Record:
    """A game that was recorded, with its house."""

    def __init__(self, path: Path):
        path = Path(path)
        self.results = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        with np.load(path.with_suffix(".npz")) as rows:
            self.rows = {name: rows[name] for name in rows}
        self.times = self.rows["time"]  # they stop when the game is over
        self.count = int(np.searchsorted(self.times, self.times[-1])) + 1
        self.house: House = house_of(self.results["seed"])
        self.names = [v.kind.name for v in self.house.valuables]

    def at(self, time: float) -> int:
        """The row that belongs to a time."""
        i = int(np.searchsorted(self.times[: self.count], time - 1e-6))
        return min(i, self.count - 1)

    def place(self, row: int, time: float) -> np.ndarray:
        return self.rows["poses"][self.at(time)][row][:3].astype(float)

    def now(self, i: int) -> dict[str, dict]:
        """What the perils told in a row, by their names."""
        told: dict[str, dict] = {}
        for name, values in self.rows.items():
            peril, dot, key = name.rpartition(".")
            if dot:
                told.setdefault(peril, {})[key] = values[i]
        return told

    def mishaps(self) -> list[Mishap]:
        """What went wrong, in order. A bump is known when it is over; here it counts from when it
        began. What is pressed or leaves the house is known at once."""
        events = [e for e in self.results["events"] if e["what"] in ("bump", "broken", "crushed")]
        found: list[Mishap] = []
        for e in events:
            at_once = e["what"] == "crushed" or e["note"] not in ("", "light", "medium", "heavy")
            how = "hit" if e["what"] == "bump" else "fallen" if e["note"] == FELL else "broken"
            row, time = int(e["row"]), e["time"] - (0 if at_once else ONE_BUMP_S)
            last = next((m for m in reversed(found) if m.row == row and time - m.time < 0.02), None)
            if last and e["what"] == "broken":
                found[found.index(last)] = last._replace(what=how, dollars=last.dollars + e["dollars"])
            else:
                found.append(Mishap(time, row, how, e["dollars"]))
        found += [m for m in self._harmless() if all(m.row != f.row or abs(m.time - f.time) > 1.5 for f in found)]
        return sorted(found)

    def troubles(self) -> list[Trouble]:
        """What happened to the robot, in order. A fall into a hole ends the game."""
        found = [Trouble(e["time"], e["dollars"], e["note"]) for e in self.results["events"] if e["what"] == "hurt"]
        if self.results.get("outcome") == "fell":
            found.append(Trouble(float(self.times[self.count - 1]), 0.0, "hole"))
        return found

    def moments(self) -> list[tuple[float, Moment]]:
        """What a film says about this house, and when."""
        return [(e["time"], moment) for e, moment in self._told]

    @cached_property
    def _told(self) -> list[tuple[dict, Moment]]:
        known, found = moments(), []
        for e in self.results["events"]:
            moment = known.get(e["what"])
            before = [other["time"] for other, m in found if m is moment]
            if moment and len(before) < moment.most and (not before or e["time"] - before[-1] > SAY_AGAIN_S):
                found.append((e, moment))
        return found

    def sights(self) -> list[tuple[float, float, int]]:
        """What is to be seen beside the robot while a film speaks of it: from when, until when, and its row."""
        found: list[tuple[float, float, int]] = []
        for e, moment in self._told:
            row = int(e["row"]) if e["row"] >= 0 else self._row(moment.sees, e["time"])
            if row is None:
                continue
            begin, end = e["time"] - moment.before, e["time"] + moment.after
            if found and found[-1][2] == row and begin - found[-1][1] < SAME_STAND_S:
                found[-1] = found[-1][0], max(end, found[-1][1]), row
            else:
                found.append((begin, end, row))
        return found

    def _row(self, name: str, time: float) -> int | None:
        """The row of a body or a thing with that name, of several the one nearest to the robot."""
        first = len(self.names) + 1 + len(self.house.buttons) + len(self.house.switches)
        named = [*enumerate(self.names), *enumerate((body.name for body in self.house.loose), first)]
        rows = [row for row, other in named if name and other.startswith(name)]
        x, y = self.rows["robot"][self.at(time)][:2]
        return min(rows, key=lambda row: math.hypot(*(self.place(row, time)[:2] - (x, y))), default=None)

    @cached_property
    def behind(self) -> np.ndarray:
        """The robot's places for the camera that follows it."""
        return calm(self.rows["robot"][: self.count, :3].astype(float), self.times[: self.count])

    @cached_property
    def stands(self) -> list[Stand]:
        fixed = solids(self.house)
        return [stand for begin, end, row in self.sights() if (stand := _stand(self, begin, end, row, fixed))]

    def _harmless(self) -> list[Mishap]:
        """What fell or tipped over and lost nothing."""
        rows, step = self.rows, float(np.median(np.diff(self.times[: self.count])))
        ahead = max(1, round(0.7 / step))
        poses, held = rows["poses"][: self.count], rows["held"][: self.count]
        found, moves = [], lively()
        for row in range(len(self.names)):
            if self.names[row] in moves:  # it does that by itself
                continue
            near = np.abs(poses[:, row, 0]) < 40
            height = np.where(near, poses[:, row, 2], np.nan)
            fell = np.zeros(self.count)
            fell[:-ahead] = height[:-ahead] - height[ahead:]
            inside = rows["in_cart"][: self.count, row]
            down = np.flatnonzero((np.nan_to_num(fell) > 0.18) & (held != row) & ~inside)
            last = -math.inf
            for i in down:
                time = float(self.times[i])
                if time - last > 3.0 and not inside[min(i + ahead, self.count - 1)]:
                    after = height[i : i + 2 * ahead]
                    lands = i + int(np.argmax(after < np.nanmin(after) + 0.01))
                    found.append(Mishap(float(self.times[lands]), row, "dropped", 0.0))
                last = time
            up = 1 - 2 * (poses[:, row, 4] ** 2 + poses[:, row, 5] ** 2)
            tipped = np.flatnonzero((up[:-1] >= 0.5) & (up[1:] < 0.5) & near[1:] & (held[1:] != row) & ~inside[1:])
            for i in tipped:
                time = float(self.times[i])
                if all(m.row != row or abs(m.time - time) > 3.0 for m in found):
                    found.append(Mishap(time, row, "knocked over", 0.0))
        return found


# ---------------------------------------------------------------- where the camera of a replay stands


def replay_view(record: Record, mishap: Mishap, fixed: list[Box]) -> tuple[np.ndarray, np.ndarray]:
    """Eye and orientation for a close look at a mishap, past walls, furniture, robot and cart."""
    start = record.place(mishap.row, mishap.time - 0.45)
    end = record.place(mishap.row, mishap.time - 0.01)
    if np.abs(end[0]) > 40:
        end = start
    height = record.house.valuables[mishap.row].kind.height
    target = (start + end) / 2 + (0, 0, height / 2)
    travel = float(np.linalg.norm(end - start))
    i = record.at(mishap.time)
    x, y, turn = record.rows["robot"][i][:3].astype(float)
    robot = Pose(np.array([x, y, 0.0]), turn_z(turn))
    cart = Pose.of(record.rows["poses"][i][len(record.names)].astype(float))
    cx, cy, _ = cart.points_out((-0.10, 0, 0))
    blocks = [
        *(b for b in fixed if math.hypot(b.center[0] - target[0], b.center[1] - target[1]) < 3 + max(b.half[:2])),
        Box((RADIUS, RADIUS, 0.22), (x, y, 0.22), turn),
        Box((0.12, 0.12, 0.75), (x, y, 0.75), turn),
        Box((0.42, 0.25, 0.36), (cx, cy, 0.36), yaw_of(cart.turn)),
    ]
    hand = robot.points_out((0.45, 0.0, 1.05))
    toward = math.atan2(target[1] - y, target[0] - x)
    best, view = -math.inf, None
    for lift in np.radians((22, 32, 42, 54, 66)):
        for around in np.arange(24) * math.tau / 24:
            far = 1.05 + 0.62 * travel
            away = np.array([math.cos(lift) * math.cos(around), math.cos(lift) * math.sin(around), math.sin(lift)])
            eye = target + far * away
            hidden = sum(_blocked(eye, p, blocks) for p in (start + (0, 0, height / 2), end + (0, 0, height / 2), target))
            hidden += 0.4 * _blocked(eye, hand, blocks[:-3])
            side = abs(math.sin(around - toward))  # from the side both hand and thing can be seen
            behind = math.cos(around - toward)  # opposite of the robot
            score = -4 * hidden + 1.1 * side + 0.35 * behind - 0.9 * abs(lift - math.radians(34))
            if score > best:
                best, view = score, (eye, looking(eye, target))
    return view


def trouble_view(record: Record, trouble: Trouble, fixed: list[Box]) -> tuple[np.ndarray, np.ndarray]:
    """The same for something that happened to the robot. Whatever is close to it is in the picture, too."""
    i = record.at(trouble.time)
    x, y, _ = record.rows["robot"][i][:3].astype(float)
    others = record.rows["poses"][i][len(record.names) + 1 + len(record.house.buttons) + len(record.house.switches) :, :2]
    near = [p for p in others.astype(float) if 0.3 < math.hypot(p[0] - x, p[1] - y) < 2.5]
    ax, ay = min(near, key=lambda p: math.hypot(p[0] - x, p[1] - y)) if near else record.rows["robot"][record.at(trouble.time - 0.6)][:2].astype(float)
    target = np.array([(x + ax) / 2, (y + ay) / 2, 0.75])
    line = math.atan2(ay - y, ax - x)
    blocks = [b for b in fixed if math.hypot(b.center[0] - x, b.center[1] - y) < 4 + max(b.half[:2])]
    best, view = -math.inf, None
    for lift in np.radians((20, 30, 40, 52, 64)):
        for around in np.arange(24) * math.tau / 24:
            away = np.array([math.cos(lift) * math.cos(around), math.cos(lift) * math.sin(around), math.sin(lift)])
            eye = target + 3.0 * away
            hidden = sum(_blocked(eye, np.array(p), blocks) for p in ((x, y, 1.1), (x, y, 0.4), (ax, ay, 1.1)))
            score = -4 * hidden + 1.1 * abs(math.sin(around - line)) - 0.9 * abs(lift - math.radians(30))
            if score > best:
                best, view = score, (eye, looking(eye, target))
    return view


# ---------------------------------------------------------------- where the camera goes for what the film speaks of


class Stand(NamedTuple):
    """For a while the camera is not behind the robot, but where something else can be seen beside it."""

    begin: float
    end: float
    row: int  # of what it shows
    around: float  # the direction from the robot to the camera, in the house
    far: float  # m from the robot
    high: float


def _pair_target(robot: np.ndarray, thing: np.ndarray) -> np.ndarray:
    """Where a camera looks that shows both: a point between them, not far from the robot."""
    way = thing[:2] - robot[:2]
    share = min(0.42, 1.7 / max(math.hypot(*way), 1e-6))
    return np.array([*(robot[:2] + share * way), 0.75])


def _stand(record: Record, begin: float, end: float, row: int, fixed: list[Box]) -> Stand | None:
    """The place from which the robot and the thing can be seen best during that time. None if the
    camera behind the robot shows them as well, or if the thing is too far away."""
    pairs, times = [], []
    for time in np.linspace(max(begin, 0.0), end, 9):
        robot, thing = record.behind[record.at(time)], record.place(row, time)
        if math.hypot(*(thing[:2] - robot[:2])) < SEEN_TO:
            pairs.append((robot, thing + (0, 0, 0.25 if row < len(record.names) else 0.7)))
            times.append(float(time))
    if len(pairs) < 3:
        return None
    size = 1280, 800

    def seen(robot, thing, eye, turn) -> float:
        """What is wrong with a view, as far as the picture's edges go."""
        points = np.array([(*robot[:2], 1.5), (*robot[:2], 0.05), thing])
        across, down, far = in_view(points, eye, turn, size).T
        out = np.max([80 - across, across - size[0] + 80, 60 - down, down - size[1] + 60, 0 * down], axis=0) / 300
        out = np.where(far < 0.3, 1.0, np.minimum(out, 1.0))
        return float(1.5 * out.sum() + 0.8 * max(0.0, 1 - abs(across[2] - across[0]) / 150))

    def hidden(robot, thing, eye) -> float:
        near = [b for b in fixed if min(math.dist(b.center[:2], robot[:2]), math.dist(b.center[:2], thing[:2])) < 3 + max(b.half[:2])]
        body = [Box((RADIUS, RADIUS, 0.22), (*robot[:2], 0.22), robot[2]), Box((0.12, 0.12, 0.75), (*robot[:2], 0.75), robot[2])]
        ways = _blocked(eye, np.array([*robot[:2], 1.2]), near) + 0.5 * _blocked(eye, np.array([*robot[:2], 0.45]), near)
        return 2.0 * (ways + _blocked(eye, thing, [*near, *body]))

    def views(around, far, high):
        for robot, thing in pairs:
            eye = np.array([robot[0] + far * math.cos(around), robot[1] + far * math.sin(around), high])
            yield robot, thing, eye, looking(eye, _pair_target(robot, thing))

    choices = []
    for around in np.arange(24) * math.tau / 24:
        for far, high in ((1.75, 2.3), (2.3, 2.4), (2.9, 2.6), (3.5, 2.9)):
            cost = sum(seen(*view) for view in views(around, far, high)) / len(pairs) + 0.12 * far
            swings = [abs(math.remainder(around - robot[2] - AROUND, math.tau)) for robot, _ in pairs]
            choices.append((cost + 0.4 * sum(swings) / len(swings) / math.pi, around, far, high))
    choices = sorted(choices)[:24]
    best = min((c[0] + sum(hidden(*v[:3]) for v in views(*c[1:])) / len(pairs), *c[1:]) for c in choices)
    usual = [(robot, thing, *follow_view(robot)) for robot, thing in pairs]
    if best[0] > sum(seen(*v) + hidden(*v[:3]) for v in usual) / len(pairs) + 0.12 * FAR - 0.15:
        return None
    return Stand(times[0], times[-1], row, *(float(v) for v in best[1:]))


def _changes(record: Record, times: np.ndarray, places: np.ndarray) -> np.ndarray:
    """How far the camera is from its place behind the robot in each picture, see turned_view."""
    changes = np.zeros((len(times), 6))
    for stand in record.stands:
        inside = np.flatnonzero((times >= stand.begin) & (times <= stand.end))
        if not len(inside):
            continue
        rows = np.arange(max(inside[0] - round(1.6 * SOFT), 0), min(inside[-1] + round(0.6 * SOFT), len(times) - 1) + 1)
        around = stand.around - places[rows, 2] - AROUND
        changes[rows, 0] = around - math.tau * np.round(np.median(around) / math.tau)
        changes[rows, 1:3] = stand.far - FAR, stand.high - EYE[2]
        thing = None
        for k in rows:
            now = record.place(stand.row, times[k])
            thing = now if thing is None or np.abs(now[:2]).max() < 40 else thing  # broken things are far away
            c, s = math.cos(places[k, 2]), math.sin(places[k, 2])
            usual = places[k, 0] + c * TARGET[0] - s * TARGET[1], places[k, 1] + s * TARGET[0] + c * TARGET[1], TARGET[2]
            changes[k, 3:] = _pair_target(places[k], thing) - usual
    reach = 3 * SOFT
    weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) / SOFT) ** 2)
    padded = np.pad(changes, ((reach, reach), (0, 0)), mode="edge")
    return np.column_stack([np.convolve(padded[:, k], weights / weights.sum(), mode="valid") for k in range(6)])


def _blocked(eye: np.ndarray, point: np.ndarray, boxes: list[Box]) -> float:
    """The share of the way that lies inside of something. Walls above CUT are not drawn."""
    ways = np.linspace(0, 0.93, 60)[:, None]
    points = eye + (point - eye) * ways
    inside = np.zeros(len(points), dtype=bool)
    for half, center, yaw in boxes:
        c, s = math.cos(yaw), math.sin(yaw)
        dx, dy = points[:, 0] - center[0], points[:, 1] - center[1]
        flat = (np.abs(c * dx + s * dy) < half[0] + 0.02) & (np.abs(c * dy - s * dx) < half[1] + 0.02)
        top = center[2] + half[2]
        top = CUT if top > 2.0 else top
        inside |= flat & (points[:, 2] < top) & (points[:, 2] > center[2] - half[2])
    return float(min(inside.sum() / 6, 1.0))


# ---------------------------------------------------------------- the film


def plain(record: Record, speed: float) -> list[dict]:
    """The whole game at one speed, from the camera that follows the robot."""
    times = np.arange(0, record.times[record.count - 1], speed / RATE)
    return _followed(record, [(float(t), speed) for t in times])


def to_replay(mishaps: list[Mishap], most: int | None = None) -> list[Mishap]:
    """The ones that are shown once more: what broke, and then what cost most. Some that went well are
    among them, too. One thing that hits something twice in a moment is shown once."""
    found: list[Mishap] = []
    for m in mishaps:
        last = next((f for f in reversed(found) if f.row == m.row and m.time - f.time < 1.2), None)
        if last is None and (m.dollars >= WORTH_A_REPLAY or m.what in ("dropped", *GONE)):
            found.append(m)
        elif last is not None and m.what in GONE and last.what not in GONE:
            found[found.index(last)] = m
    well = [m for m in found if not m.dollars][:UNHARMED]
    badly = sorted((m for m in found if m.dollars), key=lambda m: (m.what not in GONE, -m.dollars))
    return sorted([*badly[:most], *well])


def _pace(record: Record, fast: float, slow: list[tuple[float, float, float]], turns: float, runs: float) -> np.ndarray:
    """How fast the film goes at each row of the game: at the speeds in `slow` from one time to
    another, and else as fast as one can still follow what the robot sees."""
    times, robot, head = (record.rows[name][: record.count].astype(float) for name in ("time", "robot", "head"))
    step = np.maximum(np.diff(times), 1e-6)
    turned = np.hypot(np.diff(np.unwrap(robot[:, 2]) + head[:, 0]), np.diff(head[:, 1])) / step
    driven = np.hypot(np.diff(robot[:, 0]), np.diff(robot[:, 1])) / step
    pace = np.full(len(times), float(fast))
    pace[:-1] = np.minimum(fast, np.minimum(math.radians(turns) / np.maximum(turned, 1e-6), runs / np.maximum(driven, 1e-6)))
    for begin, until, speed in slow:
        within = (times >= begin) & (times < until)
        pace[within] = np.minimum(pace[within], speed)
    for i in range(len(step) - 1, -1, -1):
        pace[i] = min(pace[i], pace[i + 1] + SLOWS * step[i])
    for i in range(len(step)):
        pace[i + 1] = min(pace[i + 1], pace[i] + QUICKENS * step[i])
    return pace


def around_mishaps(
    record: Record, fast: float, most: int | None = None, turns: float = TURNS, runs: float = RUNS
) -> tuple[list[dict], list[Mishap]]:
    """Fast where nothing happens, and slow where something does. At most so many losses are shown
    once more, if that is said."""
    mishaps, troubles, end = record.mishaps(), record.troubles(), float(record.times[record.count - 1])
    again, fixed = to_replay(mishaps, most), solids(record.house)
    again += sorted((t for t in troubles if t.health), key=lambda t: -t.health)[:HURT_AGAIN]
    # The rest passes quickly, but for the first ones of what fell or tipped over and lost nothing.
    calmly = {*again, *[m for m in mishaps if not m.dollars][:UNHARMED]}
    calmly |= set(troubles)
    groups: list[list[Mishap | Trouble]] = []
    for m in sorted([*mishaps, *troubles], key=lambda m: m.time):
        if m not in calmly:
            continue
        if groups and m.time - groups[-1][-1].time < BEFORE_S + 0.6:
            groups[-1].append(m)
        else:
            groups.append([m])
    slow = [(group[0].time - BEFORE_S, group[-1].time + AFTER_S, 1.0) for group in groups]
    pressed = {e["time"] for e in record.results["events"] if e["what"] == "delivered"} | {end}
    slow += [(time - PRESS_BEFORE_S, time + PRESS_AFTER_S, PRESS_SPEED) for time in pressed]
    slow += [(time - moment.before, time + moment.after, moment.speed) for time, moment in record.moments()]
    pace = _pace(record, fast, slow, turns, runs)
    frames: list[dict] = []
    now = 0.0
    for group in [*groups, None]:
        stop = group[-1].time + AFTER_S if group else end
        moments = []
        while now < min(stop, end):
            speed = float(pace[record.at(now)])
            moments.append((now, speed))
            now += speed / RATE
        frames += _followed(record, moments)
        for m in group or ():
            if m not in again:
                continue
            eye, turn = (replay_view if isinstance(m, Mishap) else trouble_view)(record, m, fixed)
            times = np.arange(m.time - SLOW_BEFORE_S, min(m.time + SLOW_AFTER_S, end), SLOW / RATE)
            view = [round(float(v), 5) for v in (*eye, *turn.ravel())]
            frames += [{"time": round(float(t), 4), "speed": SLOW, "view": view, "replay": 1} for t in times if t >= 0]
    return frames, mishaps


def _followed(record: Record, moments: list[tuple[float, float]]) -> list[dict]:
    if not moments:
        return []
    times = np.array([time for time, _ in moments])
    places = record.behind[[record.at(time) for time in times]]
    frames = []
    for (time, speed), place, change in zip(moments, places, _changes(record, times, places)):
        eye, turn = turned_view(place, change) if change.any() else follow_view(place)
        view = [round(float(v), 5) for v in (*eye, *turn.ravel())]
        frames.append({"time": round(time, 4), "speed": round(speed, 3), "view": view, "replay": 0})
    return frames


def main() -> None:
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("record", type=Path)
    options.add_argument("--speed", type=float, default=2.0)
    options.add_argument("--mishaps", action="store_true")
    options.add_argument("--replays", type=int, help="at most so many losses in slow motion")
    options.add_argument("--turns", type=float, default=TURNS, help="degrees that the picture turns in a second of the film, at most")
    options.add_argument("--runs", type=float, default=RUNS, help="metres that the robot drives in a second of the film, at most")
    options.add_argument("--out", type=Path, required=True)
    chosen = options.parse_args()
    record = Record(chosen.record)
    if chosen.mishaps:
        frames, mishaps = around_mishaps(record, chosen.speed, chosen.replays, chosen.turns, chosen.runs)
        again = to_replay(mishaps, chosen.replays)
        for m in mishaps:
            print(f"{m.time:7.2f} s  {m.what:12s} {record.names[m.row]:14s} ${m.dollars:.0f}{'  replay' if m in again else ''}")
        for t in record.troubles():
            print(f"{t.time:7.2f} s  the robot lost {t.health:.0f} health by {t.by}")
        for time, moment in record.moments():
            print(f"{time:7.2f} s  says: {moment.line}")
        for stand in record.stands:
            print(f"{stand.begin:7.2f} s  the camera turns to row {stand.row} until {stand.end:.1f} s, {math.degrees(stand.around):.0f} degrees, {stand.far:.1f} m away")
    else:
        frames, mishaps = plain(record, chosen.speed), []
    chosen.out.parent.mkdir(parents=True, exist_ok=True)
    chosen.out.write_text(json.dumps({"rate": RATE, "frames": frames, "mishaps": [m._asdict() for m in mishaps]}))
    print(f"{len(frames)} pictures, {len(frames) / RATE:.0f} s, {sum(f['replay'] for f in frames)} of them in slow motion")


if __name__ == "__main__":
    main()

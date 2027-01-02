"""One game in the simulator, with its rules, its robot and a record of it all."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

import numpy as np

from haul.arm import CONTROL_S, HAND_TO_GRIP
from haul.body import Body
from haul.cart import BAR, BEHIND, LENGTH
from haul.game import Game, State
from haul.head import EYE, HEAD_VIEW, WRIST_EYE, WRIST_TURN, WRIST_VIEW
from haul.house import Cell, solids
from haul.perils import DRIVES, WHEELS, Noise, Sight, noises_of
from haul.places import can_be_off, house_of, perils_of
from haul.robot import RADIUS
from haul.seen import View
from haul.shapes import Box, bounds
from haul.turns import Pose, turn_z, yaw_of

HELD_N = 2.0  # both fingers have to press a thing so hard for it to count as held
RECORD_EVERY = 5  # control steps, which makes 20 pictures a second


class Haul:
    """There can be only one per process. `sizes` names the cameras that are needed, with the
    width and height of their pictures: head, wrist, follow and above."""

    def __init__(
        self,
        seed: int = 0,
        sizes: Mapping[str, tuple[int, int]] = {},
        luck: int = 0,
        record_every: int = RECORD_EVERY,
        off: Iterable[str] = (),
    ):
        """The README says what the seed changes. `off` names rules that do not count in this game, see
        haul.places.can_be_off."""
        from haul.isaac.world import World

        self._record_every = record_every

        self.seed, self.off = seed, frozenset(off)
        if unknown := self.off - set(can_be_off()):
            raise ValueError(f"no such rule: {', '.join(sorted(unknown))}. These can be off: {', '.join(can_be_off())}")
        self.house = house_of(seed)
        self.perils = perils_of(self.house)
        self.world = World(self.house, sizes, self.perils)
        self.game = Game(self.house, luck, self.off)
        self.noises: list[Noise] = []  # that were made in the last control step
        self.watch: Callable[[], None] | None = None  # called after every control step
        self._heard = 0  # so many of the game's events
        self._ways = self._sight = None
        self._loose_boxes = [_around(loose) for loose in self.house.loose]
        self.count = len(self.house.valuables)
        self._wheeled = [row for row, v in enumerate(self.house.valuables) if v.kind.bar]
        self.doing = ""  # what the player is about to do, for the record only
        self.been: set[Cell] = set()  # the rooms that the robot has been in
        self.grasps = self.grasped = 0  # how often the hand has closed, and had something after it
        self.cart_left = Pose(np.array([*self.house.cart[:2], 0.0]), turn_z(self.house.cart[2]))
        self._rows: list[dict] = []
        self._ticks = 0
        self._felt = np.zeros(self.count)  # the strongest jolts since the last row
        self._look()
        names = [path.rsplit("/", 1)[1] for path in (*self.world.things, *self.world.others)]
        self.start = {"robot": np.round(self.robot, 4).tolist(), **{name: np.round(pose, 4).tolist() for name, pose in zip(names, self.poses)}}
        self.body = Body(self.world.sim.robot, self._tick)
        for peril in self.perils:
            peril.begin(self)

    # ---------------------------------------------------------------- time

    def _tick(self) -> None:
        sim = self.world.sim
        if not self.game.outcome:
            for peril in self.perils:
                peril.act(self, CONTROL_S)
        sim.step()
        self._look()
        jolts = sim.jolts.take()
        self._felt = np.maximum(self._felt, jolts)
        state = State(self.poses[: self.count], jolts, self.squeezed, self.cart, self.world.pressed(), self.robot[:2])
        places = self.poses[: self.count, :3].copy()
        gone = self.game.tick(CONTROL_S, state)
        if self.perils:
            self._listen(places)
            if not self.game.outcome:
                for peril in self.perils:
                    gone = [*gone, *peril.judge(self, CONTROL_S)]
        if gone:
            self.world.take_away(gone)
            self._look()
        if self._ticks % self._record_every == 0:
            self._rows.append(
                {
                    "time": self.game.time,
                    "poses": self.poses.astype(np.float32),
                    "robot": self.robot.astype(np.float32),
                    "head": np.array(self.body.head.angles if hasattr(self, "body") else (0, 0)),
                    "worth": self.game.worth.copy(),
                    "in_cart": self.game.in_cart & self.game.there,
                    "delivered": self.game.delivered,
                    "stages": list(self.game.stages),
                    "press": np.array(self.game.press()),
                    "held": -1 if self.held is None else self.held,
                    "doing": self.doing,
                    "jolts": self._felt.astype(np.float32),
                    "health": self.game.health,
                    "now": self.now(),
                }
            )
            self._felt = np.zeros(self.count)
        self._ticks += 1
        if self.watch:
            self.watch()

    def _listen(self, places: np.ndarray) -> None:
        """What could be heard in this control step."""
        self.noises = noises_of(self.game.events[self._heard :], places)
        self._heard = len(self.game.events)
        if np.linalg.norm(self.world.sim.robot.speeds()[:2]) > DRIVES:
            self.noises.append(Noise(self.robot[:2].copy(), WHEELS, "wheels"))

    def now(self) -> dict[str, dict]:
        """How the perils look, by their names."""
        return {peril.name: told for peril in self.perils if (told := peril.now())}

    def _look(self) -> None:
        sim = self.world.sim
        self.poses = sim.poses()
        if self.perils:
            self.speeds = sim.speeds()
        self.robot = sim.robot.state()
        self.cart = Pose.of(self.poses[self.world.cart_row])
        self.squeezed = sim.squeezed().min(axis=1) > HELD_N
        if (cell := self.cell) is not None:
            self.been.add(cell)
        if hasattr(self, "body") and self.holds_cart:
            self.cart_left = self.cart  # where a player knows it to be

    # ---------------------------------------------------------------- what is where

    def thing(self, row: int) -> Pose:
        return Pose.of(self.poses[row])

    @property
    def ways(self):
        """Where one can go in this house."""
        if self._ways is None:
            from haul.ways import Ways

            self._ways = Ways(self.house)
        return self._ways

    @property
    def sight(self) -> Sight:
        """What one can see in it past walls and furniture."""
        if self._sight is None:
            self._sight = Sight(solids(self.house))
        return self._sight

    @property
    def held(self) -> int | None:
        """The valuable that the hand holds."""
        rows = np.flatnonzero(self.squeezed & self.game.there)
        return int(rows[0]) if len(rows) else None

    @property
    def cell(self) -> Cell | None:
        """The room that the robot is in."""
        return self.house.room_at(self.robot[:2])

    def on_map(self) -> set[Cell]:
        """The rooms where the robot can be sent: where it has been, and what is right behind the
        doorways of these."""
        return self.been | {other for cell in self.been for other in self.house.rooms[cell].doors.values()}

    @property
    def fingers_apart(self) -> float:
        return float(self.robot[11:].sum())

    @property
    def grips(self) -> bool:
        """Whether the fingers are closed around something, whatever it is."""
        return self.fingers_apart > 0.003 and self.body.fingers < self.fingers_apart / 2 - 0.004

    @property
    def holds_cart(self) -> bool:
        """Whether the fingers are closed around the bar of the cart."""
        return self.grips and self._at_bar(self.cart, BAR)

    @property
    def at_bar(self) -> int | None:
        """The row of what the hand holds by its bar, to push it: that of the cart, or of a big thing."""
        if not self.grips:
            return None
        if self._at_bar(self.cart, BAR):
            return self.world.cart_row
        rows = [row for row in self._wheeled if self.game.there[row] and self._at_bar(self.thing(row), self.house.valuables[row].kind.bar)]
        return rows[0] if rows else None

    def _at_bar(self, thing: Pose, bar) -> bool:
        ahead, side, up = thing.points_into(self.world.sim.robot.grip().at) - np.asarray(bar)
        # Below the bar there is room for the fingers up to the palm.
        return abs(ahead) < 0.02 and abs(side) < 0.03 and -0.05 < up < 0.025

    def ahead_of_bar(self, row: int) -> tuple[float, float]:
        """From the middle of a robot that holds a thing by its bar: how far it is to the middle of the
        thing, and to the point around which both turn on the spot. With the cart that is the middle
        between its front and the robot's own back. Something big turns around its own middle: only then
        does that take no more than the wrist can do."""
        if row != self.world.cart_row:
            return (BEHIND - float(self.house.valuables[row].kind.bar[0]),) * 2
        middle = BEHIND - float(BAR[0])
        return middle, (middle + LENGTH / 2 - RADIUS) / 2

    def count_grasp(self) -> None:
        """The hand has closed, and been raised if it does not hold the cart."""
        self.grasps += 1
        self.grasped += self.held is not None or self.at_bar is not None

    def on_the_floor(self, but: int | None = None) -> list[Box]:
        """What stands or lies around on the floor, except for one valuable and for the one in the hand,
        and except for the cart."""
        boxes = self.loose_boxes()
        for row in np.flatnonzero(self.game.there & ~self.game.in_cart):
            thing, kind = self.thing(row), self.house.valuables[row].kind
            if kind.castors and row not in (but, self.held):
                boxes.append(_box_at(thing, *_middle_and_half(kind.model)))
                continue
            foot, middle, top = (thing.points_out((0, 0, share * kind.height)) for share in (0, 0.5, 1))
            if row in (but, self.held) or min(foot[2], top[2]) > 0.2:
                continue
            stands = thing.turn[2, 2] > 0.97
            size, (x, y, _) = (kind.radius, foot) if stands else (kind.reach, middle)
            boxes.append(Box((size, size, 0.1), (x, y, 0.1)))
        return boxes

    def loose_boxes(self) -> list[Box]:
        """The bodies that are worth nothing, where they are on the floor or not far above it."""
        rows = self.world.loose_rows
        boxes = [_box_at(self.thing(rows[loose.name]), *box) for loose, box in zip(self.house.loose, self._loose_boxes)]
        return [b for b in boxes if b.center[2] - b.half[2] < 0.30 and b.center[2] + b.half[2] > 0.02]

    def cart_box(self) -> Box:
        """What the cart takes up on the floor, with its handle."""
        x, y, _ = self.cart.points_out((-0.13, 0, 0))
        return Box((0.445, 0.245, 0.5), (x, y, 0.5), yaw_of(self.cart.turn))

    # ---------------------------------------------------------------- pictures

    def see(self, *names: str, frames: int = 8) -> dict[str, View]:
        """What the robot's cameras see now: head and wrist, if nothing else is said."""
        names = names or ("head", "wrist")
        x, y, turn = self.robot[:3]
        base, grip, head = Pose(np.array([x, y, 0.0]), turn_z(turn)), self.world.sim.robot.grip(), self.body.head
        hand = Pose(grip.at - grip.turn[:, 2] * HAND_TO_GRIP, grip.turn)
        cameras = {
            "head": (base.out(Pose(EYE, head.matrix)), HEAD_VIEW),
            "wrist": (hand.out(Pose(WRIST_EYE, WRIST_TURN)), WRIST_VIEW),
        }
        self.world.dress(self.robot, head.matrix, self.game.stages, self.game.press(), now=self.now())
        pictures = self.world.pictures(*names, frames=frames)
        return {name: View(pictures[name], self.world.sim.depth(name), *cameras[name]) for name in names}

    # ---------------------------------------------------------------- what remains of it

    def save(self, path: Path, **more) -> dict:
        """Everything that is needed to show the game again, and its results."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = self._rows
        doings = sorted({r["doing"] for r in rows})
        told = {f"{name}.{key}": np.array([r["now"][name][key] for r in rows]) for name, first in rows[0]["now"].items() for key in first}
        # To a hundredth of a millimetre. What only trembles then stands still, and the file is a sixth as large.
        told |= {k: np.round(np.array([r[k] for r in rows]), 5) + 0.0 for k in ("poses", "robot", "jolts")}
        np.savez_compressed(
            path.with_suffix(".npz"),
            stages=np.array([r["stages"] for r in rows]),
            doing=np.array([doings.index(r["doing"]) for r in rows], dtype=np.int16),
            doings=np.array(doings),
            **told,
            **{k: np.array([r[k] for r in rows]) for k in ("time", "head", "worth", "in_cart", "delivered", "press", "held", "health")},
        )
        results = {
            "seed": self.seed,
            "rules_off": sorted(self.off),
            **self.game.results(),
            **more,
            "start": self.start,
            "events": [e._asdict() for e in self.game.events],
            "valuables": [
                {"name": v.kind.name, "worth": v.worth, "left": round(float(left), 1), "room": list(v.room)}
                for v, left in zip(self.house.valuables, self.game.worth)
            ],
        }
        path.with_suffix(".json").write_text(json.dumps(results, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
        return results


def _middle_and_half(model) -> tuple[np.ndarray, np.ndarray]:
    low, high = bounds(model)
    return (low + high) / 2, (high - low) / 2


def _around(loose) -> tuple[np.ndarray, np.ndarray]:
    """The middle and half the size of all that is solid of a loose body, as seen from it."""
    points = [np.asarray(s.center) + sign * np.asarray(s.half) if isinstance(s, Box) else np.asarray(s[0]) for s in loose.solids for sign in (1, -1)]
    points = np.vstack([np.atleast_2d(p) for p in points])
    return (points.min(axis=0) + points.max(axis=0)) / 2, (points.max(axis=0) - points.min(axis=0)) / 2


def _box_at(thing: Pose, middle: np.ndarray, half: np.ndarray) -> Box:
    return Box(tuple(half), tuple(thing.points_out(middle)), yaw_of(thing.turn))

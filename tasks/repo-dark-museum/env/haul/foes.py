"""Monsters. Each one is a heavy body on a drive of its own that physics moves: walls and furniture
stop it, and it pushes what is in its way as far as its strength goes. Only its senses and what it
wants are rules. How fast they are, how far they see and how hard they hit is our own.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from haul.body import OPEN
from haul.house import Loose
from haul.perils import Noise, Peril, turned_to
from haul.shapes import Model, cylinder
from haul.turns import matrix_of, yaw_of

QUICKLY = 0.12  # seconds in which a drive makes up for most of what is lacking in speed
CHEST = 0.95  # metres; who sees this part of the robot sees the robot
STANDING = "z rx ry"  # a body that cannot tip over


class Foe(Peril):
    """A body that walks. What it wants is up to the kinds of monsters in haul.places."""

    mass, radius, high = 45.0, 0.25, 1.55
    strength = 380.0  # N
    walks, runs = 0.35, 0.60  # m/s
    eye = 1.40  # metres
    sees, wide = 9.0, math.radians(65)  # how far, and to each side

    def __init__(self, name: str, at: Sequence[float], yaw: float = 0.0):
        self.name = name
        self._first = (float(at[0]), float(at[1]), 0.004), yaw
        self.stunned = 0.0  # seconds that are left

    def looks(self) -> Model:
        """Standing on z = 0 and looking along x."""
        raise NotImplementedError

    def loose(self) -> list[Loose]:
        at, yaw = self._first
        body = cylinder(self.radius, self.high / 2 - 0.01, (0, 0, self.high / 2), 20)
        return [Loose(self.name, self.mass, (body,), self.looks(), at, yaw, STANDING)]

    def begin(self, env) -> None:
        self.row = env.world.loose_rows[self.name]
        self._way: np.ndarray | None = None
        self._goal: np.ndarray | None = None
        self._plan_at = -math.inf

    # ---------------------------------------------------------------- where it is and what it senses

    def place(self, env) -> np.ndarray:
        """x and y."""
        return env.poses[self.row][:2].astype(float)

    def facing(self, env) -> float:
        return yaw_of(matrix_of(env.poses[self.row][3:]))

    def far(self, env) -> float:
        """From its middle to that of the robot."""
        return float(np.linalg.norm(env.robot[:2] - self.place(env)))

    def sees_robot(self, env, wide: float | None = None) -> bool:
        here, there = self.place(env), env.robot[:2]
        if self.far(env) > self.sees:
            return False
        off = math.remainder(turned_to(here, there) - self.facing(env), math.tau)
        if abs(off) > (self.wide if wide is None else wide) and self.far(env) > 0.9:
            return False
        return env.sight.free((*here, self.eye), (*there, CHEST))

    def hears(self, env) -> Noise | None:
        """The loudest of what has just made a noise, if it is close enough."""
        here = self.place(env)
        near = [(n.far - float(np.linalg.norm(n.at - here)), n) for n in env.noises]
        near = [pair for pair in near if pair[0] > 0]
        return max(near, key=lambda pair: pair[0])[1] if near else None

    # ---------------------------------------------------------------- moving

    def drive(self, env, velocity=(0.0, 0.0), look: float | None = None) -> None:
        """Push itself until it goes so fast, and turn until it looks there."""
        speed = env.speeds[self.row]
        push = self.mass * (np.asarray(velocity, dtype=float) - speed[:2]) / QUICKLY
        push *= min(1.0, self.strength / max(float(np.linalg.norm(push)), 1e-9))
        off = 0.0 if look is None else math.remainder(look - self.facing(env), math.tau)
        spin = max(-3.0, min(3.0, 4.0 * off))
        turning = 0.5 * self.mass * self.radius**2 * (spin - speed[5]) / QUICKLY
        env.world.sim.push(self.row, (*push, 0.0), (0.0, 0.0, max(-60.0, min(60.0, turning))))

    def walk_to(self, env, goal, speed: float, look: float | None = None) -> bool:
        """Go to a place, around what stands in the way. Returns whether it is there."""
        here, goal = self.place(env), np.asarray(goal, dtype=float)[:2]
        if np.linalg.norm(goal - here) < 0.20:
            self.drive(env, look=look)
            return True
        time = env.game.time
        if self._way is None or time >= self._plan_at or np.linalg.norm(goal - self._goal) > 0.4:
            self._goal, self._plan_at = goal.copy(), time + 2.0
            way = env.ways.route(here, goal)
            self._way = np.array([goal]) if way is None else way[1:]
        while len(self._way) > 1 and np.linalg.norm(self._way[0] - here) < 0.18:
            self._way = self._way[1:]
        way = self._way[0] - here
        far = float(np.linalg.norm(way))
        self.drive(env, way / max(far, 1e-9) * min(speed, 3 * far + 0.1), turned_to(here, self._way[0]) if look is None else look)
        return False

    # ---------------------------------------------------------------- what it does to the robot

    def hits(self, env, health: float, push: float = 900.0) -> None:
        """A blow: the robot loses health, is pushed, and its hand opens."""
        way = env.robot[:2] - self.place(env)
        way = way / max(float(np.linalg.norm(way)), 1e-6)
        env.world.sim.push_robot((*(push * way), 0.0), 0.06)
        env.body.fingers = OPEN
        env.game.hurt(health, self.name)

    def stun(self, seconds: float) -> None:
        self.stunned = max(self.stunned, seconds)

    def rests(self, env, seconds: float) -> bool:
        """Whether it is stunned. Then nothing drives it."""
        if self.stunned <= 0:
            return False
        self.stunned -= seconds
        self.drive(env)
        return True

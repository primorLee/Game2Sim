"""One running trial: the scene, the robot, the detectors, and the skills that all plans share (walk, push, pull).

A plan gets this object. It offers what env/flat.py offers for the rules alone: level, crates, man, pull, game, play(), and say().
"""

import math
from pathlib import Path

import mujoco
import numpy as np

from env.detect import CELL_M, Crate, Held, Together
from env.level import HANDLES, make
from env.robot import CARRY, CONTROL_S, LEAN, Robot, wrap
from env.rules import Game
from env.scene import BAR, BAR_Z, WIDTH, build, downward

WATCH_S = 0.05  # how often the detectors look
STILL_S = 0.5  # how long a crate has to rest on a place
TIP = 0.435  # the fingertips in front of the middle of the base while it pushes
REACH = 0.5 + WIDTH / 2 + BAR  # from the base to the crate with the hand on the handle


class Over(Exception):
    """The trial has ended, in the middle of whatever the plan was doing."""


class World:
    def __init__(self, seed, crates, off=(), longest_s=math.inf, record=True):
        self.level, self.game, self.longest_s = make(seed, crates), Game(off, crates), longest_s
        self.pull = HANDLES if "no pulling" in self.game.off else ()
        self.m = build(self.level)
        self.ids = [self.m.body(f"crate{i}").id for i in range(crates)]
        self.touched, self.rows, self._ticks = set(), [] if record else None, 0
        self.robot = Robot(self.m, self.level.man, self._after_tick)
        self.d = self.robot.d
        self._crates = [Crate(*self.place(i)) for i in range(crates)]
        self._together = Together([self.place(i) for i in range(crates)])
        self._stored = {(i, p): Held(start_s=STILL_S, end_s=0.1) for i in range(crates) for p in range(crates)}
        self._before = [self.place(i) for i in range(crates)]

    # what a plan reads
    def place(self, i):
        """Where a crate stands, in meters."""
        x, y, _ = self.d.xpos[self.ids[i]] if hasattr(self, "d") else self.robot.d.xpos[self.ids[i]]
        return float(x), float(y)

    @property
    def crates(self):
        return tuple((round(x), round(y)) for x, y in map(self.place, range(len(self.ids))))

    @property
    def man(self):
        x, y, _ = self.robot.base()
        return round(x), round(y)

    def start(self):
        """The poses right after the reset, rounded to 1 mm."""
        poses = {f"crate{i}": self.d.xpos[body].round(3).tolist() for i, body in enumerate(self.ids)}
        return {"robot": self.robot.base().round(3).tolist(), **poses, "places": [list(p) for p in self.level.places]}

    def say(self, event, **facts):
        """A plan writes into the trace why it does nothing more."""
        self.game.tell(event, **facts)

    # what happens after every tick of 10 ms
    def _after_tick(self):
        if not hasattr(self, "_before"):
            return
        self.game.tick(CONTROL_S)
        self._ticks += 1
        if self._ticks % round(WATCH_S / CONTROL_S) == 0:
            self._watch()
        if self.game.over:
            raise Over
        if self.game.seconds >= self.longest_s:
            self.game.timed_out = True
            self.game.tell("stopped", reason=f"our own limit of {self.longest_s:.0f} s, the game has no clock")
            raise Over

    def _watch(self):
        game, robot, places = self.game, self.robot.base()[:2], [self.place(i) for i in range(len(self.ids))]
        if self.rows is not None:
            self.rows.append(np.r_[self.d.time, self.d.qpos].astype(np.float32))
        for a, b in self.d.contact.geom:
            for crate, other in ((a, b), (b, a)):
                body = self.m.geom_bodyid[other]
                if self.m.geom_bodyid[crate] in self.ids and body and body not in self.ids:
                    self.touched.add(self.m.body(body).name)
        for i, crate in enumerate(self._crates):
            for event in crate.step(*places[i], self.d.xmat[self.ids[i]][8], robot):
                game.happen(event, crate=i)
        if self._together.step(WATCH_S, places):
            game.happen("pushed two at once")
        for (i, p), held in self._stored.items():
            slow = math.dist(places[i], self._before[i]) / WATCH_S < 0.05
            change = held.step(WATCH_S, math.dist(places[i], self.level.places[p]) < CELL_M and (slow or held.on))
            if change:
                game.happen("stored" if change == "began" else "left its place", crate=i, place=p)
        self._before = places

    # skills
    def play(self, steps):
        """Plays moves of the search with the robot. Equal moves in a row are one push. Returns False when one of them went wrong."""
        i = 0
        while i < len(steps):
            kind, crate, way = steps[i]
            count = 1
            while kind != "walk" and i + count < len(steps) and steps[i + count] == steps[i]:
                count += 1
            fault = self.walk(way) if kind == "walk" else getattr(self, "_" + kind)(crate, way, count)
            if fault:
                self.say("the plan stops", reason=fault)
                return False
            i += count
        return True

    def face(self, yaw):
        turn = wrap(yaw - self.robot.goal[2])
        return abs(turn) < 0.01 or self.robot.drive(*self.man, self.robot.goal[2] + turn)

    def walk(self, way):
        """One cell. In the doorway the arm points along the way, because there is no room for it to the side."""
        x, y = self.man
        if self.level.places[0][0] in (x, x + way[0]) and abs(math.sin(self.robot.goal[2])) > 0.1:
            if not self.face(0.0 if way[0] >= 0 else math.pi):
                return "it could not turn at the doorway"
        return None if self.robot.drive(x + way[0], y + way[1], near=0.02) else "its way was blocked"

    def _push(self, i, way, count):
        """The open fingers push on the middle of the face behind the crate."""
        robot, u = self.robot, np.array(way, float)
        goal = np.array(self.crates[i]) + count * u
        yaw = math.atan2(way[1], way[0])
        if not self.face(yaw):
            return "it could not turn to push"
        at = np.array(self.place(i))
        side = at - (at @ u) * u
        if not robot.drive(*((at @ u - 0.36 - TIP) * u + side), yaw):
            return "it could not get behind the crate"
        total = (goal - at) @ u
        line = goal - (goal @ u) * u

        def steer():
            at = np.array(self.place(i))
            off = line - (at - (at @ u) * u)
            return np.r_[(goal @ u - 0.3 - TIP) * u + line + np.clip(off, -0.03, 0.03), yaw]

        robot.goal = steer()
        ok = robot.drive(*robot.goal[:2], yaw, limit=8 + 6 * total, speed=0.3, steer=steer, near=0.012)
        missed = math.dist(self.place(i), goal)
        if not ok or missed > 0.08:
            return f"the push missed by {missed:.2f} m"
        return None if robot.drive(*(goal - u), near=0.02) else "it could not back off"

    def _grab(self, i, out):
        """Shuts the fingers on a handle. `out` points from the crate to the robot. Returns what went wrong, or None."""
        robot, out = self.robot, np.array(out, float)
        if not self.face(math.atan2(-out[1], -out[0])):
            return "it could not turn to the handle"
        if not (robot.move_hand([robot.local(0.5, 0.7)], downward(robot.base()[2], 40), 1.5)
                and robot.move_hand([robot.local(0.5, BAR_Z)], downward(robot.base()[2], 60), 1.0)):
            return "the handle was out of reach"
        if not robot.drive(*(np.array(self.place(i)) + REACH * out)):
            return "it could not get to the handle"
        robot.grip = 0.0
        robot.wait(0.6)
        return None

    def _let_go(self, back_to):
        """Opens the fingers, drives back, and lowers the arm again."""
        robot = self.robot
        robot.grip = 255.0
        robot.wait(0.5)
        if not robot.drive(*back_to, near=0.02):
            return "it could not back off from the handle"
        robot.move_hand([robot.local(0.5, 0.7)], downward(robot.base()[2], 40), 1.0)
        robot.move_hand([robot.local(*CARRY)], downward(robot.base()[2], LEAN), 1.5)
        return None

    def _pull(self, i, way, count):
        """Holds the handle and drives backward."""
        u = np.array(way, float)
        goal = np.array(self.crates[i]) + count * u
        fault = self._grab(i, way)
        if fault:
            return fault
        if not self.robot.drive(*(goal + REACH * u), limit=8 + 8 * count, speed=0.25, near=0.012):
            return "the pull got stuck"
        fault, missed = self._let_go(goal + u), math.dist(self.place(i), goal)
        return fault or (None if missed < 0.08 else f"the pull missed by {missed:.2f} m")

    def save(self, name):
        """All poses, 20 times a second, for videos and for finding faults. Git ignores this folder."""
        if self.rows:
            folder = Path(__file__).resolve().parents[1] / "recordings"
            folder.mkdir(exist_ok=True)
            np.savez_compressed(folder / f"{name}.npz", rows=np.array(self.rows))

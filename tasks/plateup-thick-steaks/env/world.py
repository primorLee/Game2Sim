"""One running trial: the scene, the robot, the detectors, and the skills that all plans share.

A plan gets this object. It offers what env/paper.py offers for the rules alone: tables, hobs, on_hob, seen(), done(), over, and the skills.
"""

import json
import math
from pathlib import Path

import mujoco
import numpy as np

from env.detect import Dish, Flight, Held, Hob, lies_in, over
from env.level import GUESTS, SEAT, TABLE_LONG, TABLE_X, TOP, WORK_X, DEEP, make
from env.robot import CARRY, CONTROL_S, LEAN, Robot, downward
from env.rules import Game
from env.scene import BUTTON_X, DISH_R, FLOOR, GRIDDLE, HANDLE, RIM, STEAK, TRAVEL, build

WATCH_S = 0.05  # how often the recording is written
COLOR = {"raw": (0.75, 0.15, 0.15), "rare": (0.62, 0.28, 0.2), "medium": (0.5, 0.3, 0.17), "well done": (0.33, 0.2, 0.1), "burnt": (0.06, 0.05, 0.05)}
AWAY, HIGH = 0.62, TOP + 0.16  # from the middle of the base to the hand at work, and the height at which the hand moves over things
SEAT_X = -1.02  # where the hand lets go of the handle over a table. The dish is in front of it
STEAK_Z, HANDLE_Z = 0.02, 0.042  # height of the fingers over what the steak or the dish stands on
DROP = 0.005  # the hand opens this much above the place
TRIES = 3
PILE = 0.15  # a steak up to this high over the floor of a dish belongs to it, so a pile of steaks is seen as one
DOING = ("nothing", "take_order", "cook", "plate", "serve", "drive", "hand", "grip")
RECORDINGS = Path(__file__).resolve().parents[1] / "recordings"


def paint(model, stages):
    """The color of a steak shows how far it is cooked. `stages` holds the place of each steak in COLOR."""
    for i, stage in enumerate(stages):
        model.geom_rgba[model.geom(f"steak{i}").id][:3] = list(COLOR.values())[stage]
        seen = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"look_steak{i}")
        if seen >= 0:  # the plain kitchen has only the box
            model.geom_matid[seen] = model.material(f"steak {list(COLOR)[stage]}").id


class Over(Exception):
    """The trial has ended, in the middle of whatever the plan was doing."""


class Stuck(Exception):
    """A skill failed for good. The plan stops, and the clock runs on."""


class World:
    def __init__(self, seed, off=(), longest_s=math.inf, record=True):
        self.level, self.longest_s = make(seed), longest_s
        self.game = Game(self.level.orders, off)
        self.tables, self.hobs = len(self.level.tables), len(self.level.hobs)
        self.seen, self.done = self.game.seen, self.game.done
        self.m = build(self.level)
        self.robot = Robot(self.m, (0.0, 0.0), self._after_tick)
        self.d = self.robot.d
        self.things = [f"steak{i}" for i in range(len(self.level.steaks))] + [f"dish{i}" for i in range(len(self.level.dishes))]
        self._body = {name: self.m.body(name).id for name in self.things}
        self._speed = {name: self.m.joint(int(self.m.body(name).jntadr[0])).dofadr[0] for name in self.things}
        self._name = {body: name for name, body in self._body.items()}
        self._mine = set(np.flatnonzero(self.m.body_rootid == self.m.body_rootid[self.m.body("base_link").id]).tolist())
        self._buttons = {self.m.body(f"button{i}").id: i for i in range(self.tables)}
        self._hot = {self.m.geom(f"hob{i}").id: i for i in range(self.hobs)}
        self._hob, self._dish = [Hob() for _ in range(self.hobs)], [Dish() for _ in self.level.dishes]
        self._flight = {name: Flight() for name in self.things}
        self._pressed = [Held(start_s=0.1, end_s=0.2) for _ in range(self.tables)]
        self.on_hob = []
        self.rows, self._ticks, self.doing = [] if record else None, 0, "nothing"
        self._finger = self.m.joint("right_driver_joint").dofadr[0]
        self._clean = sorted(range(len(self.level.dishes)), key=lambda i: abs(self.level.dishes[i][1] - sum(self.level.hobs) / self.hobs))
        self.plated, self._seats = {}, [0] * self.tables  # plated: steak and its dish
        paint(self.m, self._stages())

    @property
    def over(self):
        return self.game.over

    def place(self, name):
        return self.d.xpos[self._body[name]].copy()

    def start(self):
        """The poses right after the reset, rounded to 1 mm, and the orders, which nobody knows before they are taken."""
        return {"robot": self.robot.base().round(3).tolist(), **{name: self.place(name).round(3).tolist() for name in self.things},
                "tables": list(self.level.tables), "orders": [list(order) for order in self.level.orders]}

    def say(self, event, **facts):
        self.game.tell(event, **facts)

    # what happens after every tick of 10 ms
    def _after_tick(self):
        self.game.tick(CONTROL_S)
        self._watch()
        self._ticks += 1
        if self.rows is not None and self._ticks % round(WATCH_S / CONTROL_S) == 0:
            self.rows.append((np.r_[self.d.time, self.d.qpos].astype(np.float32), self._stages(), self.game.score, DOING.index(self.doing)))
        if self.game.over:
            raise Over
        if self.game.seconds >= self.longest_s:
            self.game.timed_out = True
            self.say("stopped", reason=f"our own limit of {self.longest_s:.0f} s, which the game does not have")
            raise Over

    def _touching(self):
        """What the robot touches, what else each thing touches, and which steaks lie on which hob."""
        robot, support, hot, pressed = set(), set(), [set() for _ in range(self.hobs)], set()
        geoms = self.d.contact.geom
        for (a, b), (p, q) in zip(geoms.tolist(), self.m.geom_bodyid[geoms].tolist()):
            for geom, body, other in ((b, p, q), (a, q, p)):
                if body in self._name:
                    name = self._name[body]
                    if other in self._mine:
                        robot.add(name)
                    elif not (name.startswith("dish") and self._name.get(other, "").startswith("steak")):
                        support.add(name)
                    if geom in self._hot and name.startswith("steak"):
                        hot[self._hot[geom]].add(int(name[5:]))
                elif body in self._buttons and other in self._mine:
                    pressed.add(self._buttons[body])
        return robot, support, hot, pressed

    def _watch(self):
        game, d, level = self.game, self.d, self.level
        robot, support, hot, pressed = self._touching()
        for i, held in enumerate(self._pressed):
            held.step(CONTROL_S, i in pressed and d.joint(f"button{i}").qpos[0] > 0.7 * TRAVEL)
            if held.on and game.phase[i] == "order":
                game.happen("order taken", table=i)
        for name, flight in self._flight.items():
            if flight.step(CONTROL_S, name in robot, name in support):
                game.happen("thrown", thing=name)
        at = {name: d.xpos[body] for name, body in self._body.items()}
        for i, hob in enumerate(self._hob):
            lying = {s for s in hot[i] if over(at[f"steak{s}"][:2], (WORK_X, level.hobs[i]), GRIDDLE[:2]) and not self._flight[f"steak{s}"].off}
            for event, steak in hob.step(CONTROL_S, lying):
                game.happen(event, steak=steak, hob=i)
                (self.on_hob.append if event == "on hob" else self.on_hob.remove)(steak)
        for i, dish in enumerate(self._dish):
            name, up = f"dish{i}", d.xmat[self._body[f"dish{i}"]][[2, 5, 8]]
            stands = name in support and abs(at[name][2] - TOP) < 0.01 and up[2] > 0.99
            table = next((t for t, y in enumerate(level.tables) if stands and over(at[name][:2], (TABLE_X, y), (DEEP / 2, TABLE_LONG / 2))), None)
            steaks = [s for s in range(len(level.steaks)) if lies_in(at[f"steak{s}"], at[name], up, DISH_R, PILE)]
            if len(steaks) == 1 and not lies_in(at[f"steak{steaks[0]}"], at[name], up, DISH_R, RIM + STEAK[2]):
                steaks = []  # it lies on the rim
            if self._flight[name].lifted:  # whoever lifts a dish lifts what lies in it
                for s in steaks:
                    self._flight[f"steak{s}"].off = False
            speed = d.qvel[self._speed[name]:self._speed[name] + 3]
            thrown = self._flight[name].off or any(self._flight[f"steak{s}"].off for s in steaks)
            held = name in robot or any(f"steak{s}" in robot for s in steaks)
            served = dish.step(CONTROL_S, table, math.hypot(*speed) < 0.05, held, steaks, thrown)
            if served:
                game.happen("served", table=served[0], steak=served[1])
        paint(self.m, self._stages())

    def _stages(self):
        return [list(COLOR).index(self.done(i)) for i in range(len(self.level.steaks))]

    # skills
    def wait(self, seconds):
        self.robot.wait(seconds)

    def take_order(self, table):
        """Presses the button of a table with the closed fingers."""
        with self._busy("take_order"):
            at, robot = (BUTTON_X, self.level.tables[table]), self.robot
            for _ in range(TRIES):
                self._tuck()
                self._stand(*at, math.pi)
                robot.grip = 255.0
                self._hand(at, TOP + 0.01, 1.8)
                robot.wait(0.3)
                self._up()
                robot.grip = 0.0
                if self.seen(table)["phase"] not in ("thinking", "order"):
                    return self._tuck()
            raise Stuck(f"the button of table {table} did not go in")

    def cook(self, steak):
        """Takes a steak from the counter, or from its dish, and lays it on a free hob."""
        with self._busy("cook"):
            used = {hob.steak for hob in self._hob} - {None}
            free = next(i for i, hob in enumerate(self._hob) if hob.steak not in used)
            self._carry(steak, (WORK_X, self.level.hobs[free]), TOP + 2 * GRIDDLE[2])
            if steak not in self.on_hob:
                raise Stuck(f"steak {steak} does not lie on the hob")
            if steak in self.plated:
                dish = self.plated.pop(steak)
                self._clean.insert(0 if self.place(f"dish{dish}")[0] > 0 else len(self._clean), dish)  # one on a table is taken last

    def plate(self, steak):
        """Lays a steak into a clean dish."""
        with self._busy("plate"):
            dish = self._clean[0]
            self._carry(steak, self.place(f"dish{dish}")[:2], TOP + FLOOR)
            if math.dist(self.place(f"steak{steak}")[:2], self.place(f"dish{dish}")[:2]) > 0.05:
                raise Stuck(f"steak {steak} does not lie in the dish")
            self.plated[steak] = self._clean.pop(0)

    def serve(self, steak, table):
        """Takes the dish of a steak by its handle and puts it down in front of a guest."""
        with self._busy("serve"):
            name, robot = f"dish{self.plated[steak]}", self.robot
            for _ in range(TRIES):
                turned = self.d.xmat[self._body[name]].reshape(3, 3)
                self._grab((self.place(name) + turned @ (-HANDLE, 0, 0))[:2], TOP + HANDLE_Z)
                if self.place(name)[2] > TOP + 0.08:
                    break
            else:
                raise Stuck(f"{name} could not be lifted")
            self._tuck()
            seat = self._seats[table] % GUESTS
            self._seats[table] += 1
            at = (SEAT_X, self.level.tables[table] + (2 * seat - 1) * SEAT)
            self._stand(*at, math.pi)
            self._hand(at, TOP + HANDLE_Z + DROP)
            self._release()
            self._tuck()

    def _carry(self, steak, to, height):
        name = f"steak{steak}"
        for _ in range(TRIES):
            at = self.place(name)
            self._grab(at[:2], at[2] - STEAK[2] + STEAK_Z)
            if self.place(name)[2] > at[2] + 0.06:
                break
        else:
            raise Stuck(f"{name} could not be lifted")
        self._face(to)
        self._hand(to, height + STEAK_Z + DROP, 1.2)
        self._release()

    def _grab(self, at, z):
        """Lowers the open hand to a point on the counter, or on a table, shuts it, and lifts."""
        self.robot.grip = 0.0
        self._face(at)
        self._hand(at, z)
        self.robot.grip = 255.0
        self.robot.wait(0.3)
        for _ in range(100):  # until the fingers have stopped, which takes longer on a thin handle than on a steak
            if abs(self.d.qvel[self._finger]) < 0.02:
                break
            self.robot.tick()
        self.robot.wait(0.2)
        self._up()

    def _release(self):
        self.robot.grip = 0.0
        self.robot.wait(0.5)
        self._up()

    def _stand(self, x, y, yaw):
        """Drives until the point is straight in front of the base, at the distance at which the hand works."""
        if not self.robot.drive(x - math.cos(yaw) * AWAY, y - math.sin(yaw) * AWAY, yaw):
            raise Stuck("the way was blocked")

    def _face(self, at):
        """Stands in front of a point on the counter or on a table. To turn from one to the other, the hand has to be drawn in."""
        yaw = 0.0 if at[0] > 0 else math.pi
        if math.cos(yaw - self.robot.goal[2]) < 0 and math.dist(self.d.site_xpos[self.robot.site], self.robot.local(*CARRY)) > 0.05:
            self._tuck()
        self._stand(*at, yaw)

    def _hand(self, at, z, seconds=1.8):
        """From above down to a height."""
        self._lead([np.array([*at, HIGH]), np.array([*at, z])], seconds)

    def _up(self):
        x, y, _ = self.d.site_xpos[self.robot.site]
        self._lead([np.array([x, y, HIGH])], 0.9)

    def _tuck(self):
        """Draws the hand in for the way between the counter and the tables."""
        self._lead([self.robot.local(*CARRY)], 0.9)

    def draw_in(self):
        """Brings the hand back from wherever it is: first up, if it can, then in."""
        try:
            self._up()
        except Stuck:
            pass  # too far out to go straight up
        self._tuck()

    def _lead(self, points, seconds):
        if not self.robot.move_hand(points, downward(self.robot.goal[2], LEAN), seconds):
            raise Stuck("a point was out of reach")

    def _busy(self, doing):
        return Busy(self, doing)

    def save(self, name):
        """The whole trial, 20 times a second, for videos and for finding faults. Git ignores this folder."""
        if self.rows:
            RECORDINGS.mkdir(exist_ok=True)
            rows, stages, score, doing = (np.array(part) for part in zip(*self.rows))
            np.savez_compressed(RECORDINGS / f"{name}.npz", rows=rows, stages=stages.astype(np.uint8), score=score, doing=doing.astype(np.uint8), actions=DOING,
                                events=json.dumps(self.game.events))


class Busy:
    """Marks in the recording which skill runs."""

    def __init__(self, world, doing):
        self.world, self.doing = world, doing

    def __enter__(self):
        self.world.doing = self.doing

    def __exit__(self, *_):
        self.world.doing = "nothing"

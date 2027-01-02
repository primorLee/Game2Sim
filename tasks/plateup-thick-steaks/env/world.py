"""One running trial: the scene, the robot, the detectors, and the skills that all plans share.

A plan gets this object. It offers what env/paper.py offers for the rules alone: tables, hobs, on_hob, seen(), done(), over, and the skills.
"""

import json
import math
from pathlib import Path

import mujoco
import numpy as np

from env.arm import CARRY, FINGERS, GRASP, LEAN
from env.detect import Dish, Flight, Held, Hob, Scrub, lies_in, over
from env.level import GUESTS, SEAT, TABLE_LONG, TABLE_X, TOP, WORK_X, DEEP, make
from env.robot import CONTROL_S, Robot, downward
from env.rules import Game
from env.scene import BRUSH_GRIP, BUTTON_X, DISH_R, FLOOR, GRIDDLE, HANDLE, RIM, SINK_LONG, SINK_X, SPOTS, STEAK, TRAVEL, build

WATCH_S = 0.05  # how often the recording is written
COLOR = {"raw": (0.75, 0.15, 0.15), "rare": (0.62, 0.28, 0.2), "medium": (0.5, 0.3, 0.17), "well done": (0.33, 0.2, 0.1), "burnt": (0.06, 0.05, 0.05)}
AWAY, HIGH = 0.62, TOP + 0.16  # from the middle of the base to the hand at work, and the height at which the hand moves over things
SEAT_X = -1.02  # where the hand lets go of the handle over a table. The dish is in front of it
STEAK_Z, HANDLE_Z = 0.02, 0.056  # height of the fingers over what the steak or the dish stands on. Lower on the handle the palm pushes the dish away
DROP = 0.005  # the hand opens this much above the place
TRIES = 3
PILE = 0.15  # a steak up to this high over the floor of a dish belongs to it, so a pile of steaks is seen as one
DOING = ("nothing", "take_order", "cook", "plate", "serve", "drive", "hand", "grip", "take_back", "wash")
SCRUB_R, SCRUB_S, PRESS = 0.03, 1.9, 0.008  # the brush goes round a dish in circles: their radius, the time of one, and how deep the bristles bend
RECORDINGS = Path(__file__).resolve().parents[1] / "recordings"


def paint(model, stages, dirt=()):
    """The color of a steak shows how far it is cooked. `stages` holds the place of each steak in COLOR, and
    `dirt` how much of the dirt is left on each dish, from 1 to 0: its spots vanish one by one."""
    for i, stage in enumerate(stages):
        model.geom_rgba[model.geom(f"steak{i}").id][:3] = list(COLOR.values())[stage]
        seen = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"look_steak{i}")
        if seen >= 0:  # the plain kitchen has only the box
            model.geom_matid[seen] = model.material(f"steak {list(COLOR)[stage]}").id
    for i, left in enumerate(dirt):
        for k in range(len(SPOTS)):
            spot = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"dirt{i}_{k}")
            if spot >= 0:
                model.geom_rgba[spot][3] = 1.0 if left * len(SPOTS) > k else 0.0
            seen = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, f"look_dirt{i}_{k}")
            if seen >= 0:
                model.geom_matid[seen] = model.material("gravy" if left * len(SPOTS) > k else "glaze").id


class Over(Exception):
    """The trial has ended, in the middle of whatever the plan was doing."""


class Stuck(Exception):
    """A skill failed for good. The plan stops, and the clock runs on."""


class World:
    def __init__(self, seed, off=(), longest_s=math.inf, record=True):
        self.level, self.longest_s = make(seed), longest_s
        self.game = Game(self.level.orders, off, self.level.dirty)
        self.tables, self.hobs = len(self.level.tables), len(self.level.hobs)
        self.seen, self.done = self.game.seen, self.game.done
        self.m = build(self.level)
        self.robot = Robot(self.m, (0.0, 0.0), self._after_tick)
        self.d = self.robot.d
        self.things = [f"steak{i}" for i in range(len(self.level.steaks))] + [f"dish{i}" for i in range(len(self.level.dishes))] + ["brush"]
        self._body = {name: self.m.body(name).id for name in self.things}
        self._speed = {name: self.m.joint(int(self.m.body(name).jntadr[0])).dofadr[0] for name in self.things}
        self._name = {body: name for name, body in self._body.items()}
        self._name[self.m.body("bristles").id] = "brush"
        self._scrub, self._floor = Scrub(), {self.m.geom(f"dish{i}").id: i for i in range(len(self.level.dishes))}
        self._bristles = self.m.geom("bristles").id
        self._mine = set(np.flatnonzero(self.m.body_rootid == self.m.body_rootid[self.m.body("base_link").id]).tolist())
        self._buttons = {self.m.body(f"button{i}").id: i for i in range(self.tables)}
        self._hot = {self.m.geom(f"hob{i}").id: i for i in range(self.hobs)}
        self._hob, self._dish = [Hob() for _ in range(self.hobs)], [Dish() for _ in self.level.dishes]
        self._flight = {name: Flight() for name in self.things}
        self._pressed = [Held(start_s=0.1, end_s=0.2) for _ in range(self.tables)]
        self.on_hob = []
        self.rows, self._ticks, self.doing = [] if record else None, 0, "nothing"
        self._finger = [self.m.joint(name).dofadr[0] for name in FINGERS]
        self._dishes = sorted(range(len(self.level.dishes)), key=lambda i: abs(self.level.dishes[i][1] - sum(self.level.hobs) / self.hobs))
        self._seats = [0] * self.tables
        paint(self.m, self._stages(), self._dirt())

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
            self.rows.append((np.r_[self.d.time, self.d.qpos].astype(np.float32), self.d.ctrl.astype(np.float32), *self._contacts, self._stages(), self._dirt(), self.game.score, DOING.index(self.doing)))
        if self.game.over:
            raise Over
        if self.game.seconds >= self.longest_s:
            self.game.timed_out = True
            self.say("stopped", reason=f"our own limit of {self.longest_s:.0f} s, which the game does not have")
            raise Over

    def _touching(self):
        """What the robot touches, what is held up by anything else, which steaks lie on which hob, and which buttons the robot touches."""
        robot, support, hot, pressed, leaning, self._on_brush = set(), set(), [set() for _ in range(self.hobs)], set(), set(), []
        geoms = self.d.contact.geom
        for i, ((a, b), (p, q)) in enumerate(zip(geoms.tolist(), self.m.geom_bodyid[geoms].tolist())):
            for geom, body, other, sign in ((b, p, q, -1), (a, q, p, 1)):
                if body in self._name:
                    name = self._name[body]
                    if other in self._mine:
                        robot.add(name)
                        if name == "brush":
                            self._on_brush.append((self.m.body(other).name, sign * self.d.contact.frame[i, :3]))
                    elif other in self._name:
                        leaning.add((name, self._name[other]))
                    else:
                        support.add(name)
                    if geom in self._hot and name.startswith("steak"):
                        hot[self._hot[geom]].add(int(name[5:]))
                elif body in self._buttons and other in self._mine:
                    pressed.add(self._buttons[body])
        # things that fly together do not hold each other up, and a steak does not hold up the dish in which it lies
        leaning = {(a, b) for a, b in leaning if not (a.startswith("dish") and b.startswith("steak") and int(b[5:]) in self._lying_in(int(a[4:])))}
        while held := {a for a, b in leaning if b in robot | support} - support:
            support |= held
        return robot, support, hot, pressed

    def _watch(self):
        game, d, level = self.game, self.d, self.level
        robot, support, hot, pressed = self._touching()
        self._contacts = [name in robot for name in self.things] + [i in pressed for i in range(self.tables)], [name in support for name in self.things]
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
            steaks = self._lying_in(i)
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
                game.happen("served", table=served[0], steak=served[1], dish=i)
        self._watch_brush(self._brush_held())
        paint(self.m, self._stages(), self._dirt())

    def _stages(self):
        return [list(COLOR).index(self.done(i)) for i in range(len(self.level.steaks))]

    def _dirt(self):
        """How much of the dirt is left on each dish, from 1 to 0."""
        game = self.game
        return [1.0 - game.scrubbed.get(i, 0.0) / game.number["washing"] if i in game.dirty else 0.0 for i in range(len(self.level.dishes))]

    def _brush_held(self):
        """Whether the two fingers press on the brush from opposite sides. A fist that pushes it does not hold it."""
        return any(one.startswith("left") and other.startswith("right") and way @ back < -0.5 for one, way in self._on_brush for other, back in self._on_brush)

    def _watch_brush(self, held):
        under, geoms = None, self.d.contact.geom
        if held:
            for a, b in geoms[(geoms == self._bristles).any(axis=1)].tolist():
                under = self._floor.get(a, self._floor.get(b, under))
        off = (0.0, 0.0)
        if under is not None:
            at, up = self.place(f"dish{under}"), self.d.xmat[self._body[f"dish{under}"]][[2, 5, 8]]
            if up[2] > 0.99 and self.in_sink(under) and not self._lying_in(under):
                off = (self.place("brush") - at)[:2]
            else:
                under = None
        for event, dish in self._scrub.step(CONTROL_S, under, off):
            self.game.happen(event, dish=dish)

    @property
    def dirty(self):
        """The dishes that are still dirty. A player sees them."""
        return sorted(self.game.dirty)

    def in_sink(self, dish):
        return over(self.place(f"dish{dish}")[:2], (sum(SINK_X) / 2, self.level.brush[1]), ((SINK_X[1] - SINK_X[0]) / 2, SINK_LONG))

    def empty(self, dish):
        return not self._lying_in(dish)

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
        """Takes a steak from the counter, or from its dish, and lays it on a free hob. A dish on a table comes back to the counter first."""
        dish = self.plated.get(steak)
        if dish is not None and self.place(f"dish{dish}")[0] < 0:
            self.take_back(steak)
        with self._busy("cook"):
            used = {hob.steak for hob in self._hob} - {None}
            free = next((i for i, hob in enumerate(self._hob) if hob.steak not in used), None)
            if free is None:
                raise Stuck("no hob is free")
            self._carry(steak, (WORK_X, self.level.hobs[free]), TOP + 2 * GRIDDLE[2])
            if steak not in self.on_hob:
                raise Stuck(f"steak {steak} does not lie on the hob")
            if dish is not None:
                self._dishes.remove(dish)
                self._dishes.insert(0, dish)

    def plate(self, steak):
        """Lays a steak into a clean dish."""
        with self._busy("plate"):
            dish = self.clean_dish()
            if dish is None:
                raise Stuck("no clean dish is on the counter")
            self._carry(steak, self.place(f"dish{dish}")[:2], TOP + FLOOR)
            if not self._in_middle(steak, dish):
                raise Stuck(f"steak {steak} does not lie in the dish")

    def wash(self, dish):
        """Takes the brush, scrubs a dish in the sink in circles until it is clean, and puts the brush back."""
        with self._busy("wash"):
            home = self.level.brush
            for _ in range(TRIES):
                self._grab(self.place("brush")[:2], TOP + BRUSH_GRIP)
                if self.place("brush")[2] > TOP + 0.05:
                    break
                self._set_down(TOP + BRUSH_GRIP)
            else:
                raise Stuck("the brush could not be lifted")
            at = self.place(f"dish{dish}")[:2]
            height = TOP + FLOOR + BRUSH_GRIP - PRESS
            fault = None
            try:
                self._face(at)
                self._hand((at[0] + SCRUB_R, at[1]), height)
                self._circles(at, height, dish)
            except Stuck as stuck:  # the brush goes back all the same
                fault = stuck
            self._up()
            self._face(home)
            self._hand(home, TOP + BRUSH_GRIP + DROP)
            self._release()
            if fault:
                raise fault
            if dish in self.dirty:
                raise Stuck(f"dish {dish} is still dirty")

    def _circles(self, at, height, dish, points=24):
        robot, stops = self.robot, [self.robot.target.copy()]
        for k in range(2 * points):  # the second round ends where it began
            a = 2 * math.pi * (k + 1) / points
            stops.append(robot.reach(np.array([at[0] + SCRUB_R * math.cos(a), at[1] + SCRUB_R * math.sin(a), height]), downward(robot.goal[2], LEAN), stops[-1]))
            if stops[-1] is None:
                raise Stuck("a point was out of reach")
        ticks, k, end = round(SCRUB_S / points / CONTROL_S), 0, self.game.seconds + 3 * self.game.number["washing"]
        while dish in self.dirty and self.game.seconds < end:
            a, b = stops[k], stops[k + 1]
            for i in range(1, ticks + 1):
                robot.target = a + (b - a) * i / ticks
                robot.tick()
            k = k + 1 if k + 1 < 2 * points else points

    def serve(self, steak, table):
        """Takes the dish of a steak by its handle and puts it down in front of a guest."""
        with self._busy("serve"):
            dish = self._dish_of(steak)
            seat = self.free_seat(table, dish)
            if seat is None:
                raise Stuck(f"no place is free at table {table}")
            self._lift(dish)
            self._seats[table] += 1
            at = (SEAT_X - GRASP, self._seat_y(table, seat))
            self._stand(*at, math.pi)
            self._hand(at, TOP + HANDLE_Z + DROP)
            self._release()
            self._tuck()

    def take_back(self, steak):
        """Carries the dish of a steak to the place on the counter where the dish stood at the start."""
        with self._busy("take_back"):
            dish = self._dish_of(steak)
            x, y = self.level.dishes[dish]
            self._lift(dish)
            at = (x - HANDLE + GRASP, y)
            self._stand(*at, 0.0)
            self._hand(at, TOP + HANDLE_Z + DROP)
            self._release()

    @property
    def plated(self):
        """Each steak that plate() has no more to do with, and its dish. One that leans on the rim or lies on another steak does not count."""
        return {s: i for i in range(len(self._dish)) for s in self._lying_in(i, RIM + STEAK[2]) if self._in_middle(s, i)}

    def _in_middle(self, steak, dish):
        return math.dist(self.place(f"steak{steak}")[:2], self.place(f"dish{dish}")[:2]) <= 0.05

    def _dish_of(self, steak):
        if steak not in self.plated:
            raise Stuck(f"steak {steak} is in no dish")
        return self.plated[steak]

    def _lying_in(self, dish, high=PILE):
        name = f"dish{dish}"
        at, up = self.place(name), self.d.xmat[self._body[name]][[2, 5, 8]]
        return [s for s in range(len(self.level.steaks)) if lies_in(self.place(f"steak{s}"), at, up, DISH_R, high)]

    def clean_dish(self):
        """The dish that plate() takes: an empty one on the counter, the last one that became empty first."""
        return next((i for i in self._dishes if self.place(f"dish{i}")[0] > 0 and abs(self.place(f"dish{i}")[2] - TOP) < 0.01 and i not in self.game.dirty | self.game.used and not self._lying_in(i)), None)

    def free_seat(self, table, dish):
        """The next guest of a table without another dish in front, or None."""
        others = [self.place(f"dish{i}") for i in range(len(self._dish)) if i != dish]
        for turn in range(GUESTS):
            seat = (self._seats[table] + turn) % GUESTS
            if not any(at[0] < 0 and at[2] > TOP - 0.05 and abs(at[1] - self._seat_y(table, seat)) < 2 * DISH_R for at in others):
                return seat
        return None

    def _seat_y(self, table, seat):
        return self.level.tables[table] + (2 * seat - 1) * SEAT

    def _lift(self, dish):
        """Takes a dish by its handle and draws it in."""
        name = f"dish{dish}"
        for _ in range(TRIES):
            turned = self.d.xmat[self._body[name]].reshape(3, 3)
            self._grab((self.place(name) + turned @ (GRASP - HANDLE, 0, 0))[:2], TOP + HANDLE_Z)
            if self.place(name)[2] > TOP + 0.08:
                return self._tuck()
            self._set_down(TOP + HANDLE_Z)
        raise Stuck(f"{name} could not be lifted")

    def _carry(self, steak, to, height):
        name = f"steak{steak}"
        for _ in range(TRIES):
            at = self.place(name)
            self._grab(at[:2], at[2] - STEAK[2] + STEAK_Z)
            if self.place(name)[2] > at[2] + 0.06:
                break
            self._set_down(at[2] - STEAK[2] + STEAK_Z)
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
            if not self.robot.gripping and abs(self.d.qvel[self._finger]).max() < 0.02:
                break
            self.robot.tick()
        self.robot.wait(0.2)
        self._up()

    def _set_down(self, z):
        """After a failed lift: the hand may still hold the thing, and would drop it if it opened up here."""
        self._hand(self.d.site_xpos[self.robot.site][:2].copy(), z + DROP)
        self._release()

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
        """Brings the hand back from wherever it is: it sets down what it still holds, goes up, if it can, and then in."""
        if self.robot.grip:
            self._lower()
            self.robot.grip = 0.0
            self.robot.wait(0.5)
        try:
            self._up()
        except Stuck:
            pass  # too far out to go straight up
        self._tuck()

    def _lower(self):
        """Lowers what the hand holds until something holds it up. Without a counter or a table below, it stays where it is."""
        robot, x, y = self.robot, *self.d.site_xpos[self.robot.site][:2]
        if not self._touching()[0] or not self._above_a_top(x, y):
            return
        z = self.d.site_xpos[robot.site][2]
        while z > TOP + STEAK_Z:
            touched, support, _, _ = self._touching()
            if touched <= support:
                return
            z -= 0.002
            there = robot.reach(np.array([x, y, z]), downward(robot.goal[2], LEAN), robot.target)
            if there is None:
                return
            robot.target = there
            robot.wait(0.02)

    def _above_a_top(self, x, y):
        counter = over((x, y), (WORK_X, 0.0), (DEEP / 2, math.inf))
        return counter or any(over((x, y), (TABLE_X, at), (DEEP / 2, TABLE_LONG / 2)) for at in self.level.tables)

    def _lead(self, points, seconds):
        if not self.robot.move_hand(points, downward(self.robot.goal[2], LEAN), seconds):
            raise Stuck("a point was out of reach")

    def _busy(self, doing):
        return Busy(self, doing)

    def save(self, name):
        """The whole trial, 20 times a second, for videos and for finding faults. Git ignores this folder.

        rows: the time and all joints, those of steaks and dishes are their poses. names: what stands in which column. control: what the motors
        get. touching: what the robot touches, in the order of `things`. resting: which steaks and dishes, in the same order, are held up by
        anything but the robot itself, such as a steak by its dish. stages: how far each steak is cooked, a number of `cooked`. dirt: how much is left on each dish. score: that of
        the game. doing: a number of `actions`. events: the trace, as JSON."""
        if self.rows:
            RECORDINGS.mkdir(exist_ok=True)
            rows, control, touching, resting, stages, dirt, score, doing = (np.array(part) for part in zip(*self.rows))
            names = ["time"] + [f"{self.m.joint(j).name or self.m.body(self.m.jnt_bodyid[j]).name}.{k}" for j in range(self.m.njnt)
                                for k in range({0: 7, 1: 4}.get(int(self.m.jnt_type[j]), 1))]
            np.savez_compressed(RECORDINGS / f"{name}.npz", rows=rows, names=names, control=control, motors=[self.m.actuator(i).name for i in range(self.m.nu)],
                                touching=touching, resting=resting, things=self.things + [f"button{i}" for i in range(self.tables)],
                                stages=stages.astype(np.uint8), cooked=list(COLOR), dirt=dirt.astype(np.float32), score=score, doing=doing.astype(np.uint8), actions=DOING,
                                events=json.dumps(self.game.events))


class Busy:
    """Marks in the recording which skill runs."""

    def __init__(self, world, doing):
        self.world, self.doing = world, doing

    def __enter__(self):
        self.world.doing = self.doing

    def __exit__(self, *_):
        self.world.doing = "nothing"

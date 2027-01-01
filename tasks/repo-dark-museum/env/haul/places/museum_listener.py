"""The Listener: a tall figure in an old gown that glides through the dark halls of the museum on its round pedestal. It has
no eyes and no head. A big horn stands in their place, and it goes to whatever has made a noise. What is seen of it is
made in haul.places.museum_figure.

It is blind: who stands still, or creeps, goes unnoticed, as long as it does not run into them. Its looks,
its ways and all of its numbers are our own.
"""

from __future__ import annotations

import math

import numpy as np

from haul.foes import Foe
from haul.perils import DRIVES, Sign, turned_to
from haul.places.museum_figure import LONG, along_horn, faces, figure
from haul.robot import RADIUS
from haul.scene import LAMPS
from haul.shapes import Model
from haul.turns import turn_z


class Listener(Foe):
    """It walks its round, to and fro. When it hears something it turns to it, goes there, stands and
    listens for a while. Whatever robot it touches it strikes, after it has raised its arms. Then it goes back to
    its round, and for some seconds it hears and strikes nothing: time for the robot to think."""

    mass, radius, high = 60.0, 0.25, 1.62
    strength = 420.0
    walks, runs = 0.40, 0.65  # m/s
    REACTS, LISTENS, RAISES, RESTS, DULL = 0.8, 5.0, 1.0, 3.0, 17.0  # seconds, the last one after it has rested from a blow
    TOUCH, REACH = 0.12, 0.28  # metres between it and the robot, with its arm: closer than that it raises its arms, and hits
    BLOW = 30.0  # health
    HELD_UP = 2.0  # seconds without getting any closer, after which it takes itself to be there
    MOODS = "roams", "hears", "comes", "listens", "strikes", "rests"
    DEAF_TO = "delivered", "crushed"  # it knows the presses
    # Its round: x, y and for how many seconds it stops there
    BEAT = (-6.2, 6.0, 5.0), (-3.0, 6.0, 0.0), (0.0, 5.4, 0.0), (4.3, 5.4, 4.0), (0.0, 5.4, 0.0), (-3.0, 6.0, 0.0)
    NEAR, GONE, STILL_S = 2.6, 3.6, 1.0  # it passes a robot that has stood still for so long
    SIGNS = {
        "roams": ("WALKS ITS ROUND", "calm"),
        "hears": ("HEARS SOMETHING", "wary"),
        "comes": ("COMES CLOSER", "coming"),
        "listens": ("STANDS AND LISTENS", "wary"),
        "strikes": ("STRIKES", "strikes"),
        "rests": ("RESTS AFTER THE BLOW", "calm"),
    }

    def __init__(self, begins: float = 0.0):
        """`begins` is the share of its round, by its length, that lies behind it when the game starts."""
        at, look, self._first_goal = self._on_round(begins)
        super().__init__("listener", at, look)
        (x, y, _), self._look = self._first
        self._at, self.mood, self._time, self.dull = np.array([x, y]), "roams", 0.0, -math.inf

    def _on_round(self, share: float) -> tuple[tuple[float, float], float, int]:
        """Where it is then, which way it looks, and the place of its round that it goes to next."""
        places = [np.array(p[:2]) for p in self.BEAT]
        ways = [other - place for place, other in zip(places, [*places[1:], places[0]])]
        long = [float(np.linalg.norm(way)) for way in ways]
        gone, k = share * sum(long), 0
        while k < len(ways) - 1 and gone >= long[k]:
            gone, k = gone - long[k], k + 1
        x, y = places[k] + ways[k] * min(gone / long[k], 1.0)
        return (float(x), float(y)), math.atan2(float(ways[k][1]), float(ways[k][0])), (k + 1) % len(places)

    def looks(self) -> Model:
        return list(figure())

    # ---------------------------------------------------------------- how it looks

    def draw(self, world):
        for name, model in faces().items():
            world.attach(self.name, name, model, shown=name == "calm")
        at = self._lamp_at(*self._at, self._look)
        world.add_lamp("listener_calm", at, 0.03, (1.0, 0.66, 0.30), 9 / 0.0009)
        world.add_lamp("listener_hot", at, 0.03, (1.0, 0.10, 0.04), 150 / 0.0009, shown=False)

    @staticmethod
    def _lamp_at(x, y, look):
        """In the mouth of its horn."""
        return tuple(turn_z(look) @ (along_horn(0.74 * LONG) + (0, 0, 0.02)) + (x, y, 0.0))

    def now(self):
        return {"mood": self.MOODS.index(self.mood), "x": round(float(self._at[0]), 3), "y": round(float(self._at[1]), 3), "look": round(float(self._look), 3), "deaf": bool(self._time < self.dull)}

    def sign(self, now):
        if not now:
            return None
        mood = self.MOODS[int(now["mood"])]
        words, tone = self.SIGNS[mood]
        if mood == "roams" and now["deaf"]:
            words = "HEARS NOTHING NOW"
        return Sign(words, tone, (float(now["x"]), float(now["y"])))

    def dress(self, world, now):
        mood = self.MOODS[int(now["mood"])]
        face = "raised" if mood == "strikes" else "hears" if mood in ("hears", "comes", "listens") else "calm"
        for other in ("calm", "hears", "raised"):
            world.show_part(self.name, other, other == face)
        world.show_lamp("listener_calm", face == "calm")
        world.show_lamp("listener_hot", face != "calm")
        world._draw.place(f"{LAMPS}/listener_{'calm' if face == 'calm' else 'hot'}", self._lamp_at(now["x"], now["y"], now["look"]))

    # ---------------------------------------------------------------- what it does

    def begin(self, env):
        super().begin(env)
        self.mood, self._since, self._time = "roams", 0.0, 0.0
        self._next, self._stopped = self._first_goal, None  # the place of its round that it goes to, and since when it stands there
        self.goal = self.place(env)  # where it has heard something
        self._least, self._least_at = math.inf, 0.0
        self._still, self._passes, self.dull = 0.0, False, -math.inf  # until when it hears nothing
        self._at, self._look = self.place(env), self.facing(env)

    def gap(self, env) -> float:
        """How far it is from the robot, or from its arm and what that holds."""
        here, base, hand = self.place(env), env.robot[:2], env.world.sim.robot.grip().at[:2]
        wide = 0.06 if env.held is None else max(env.house.valuables[env.held].kind.radius, 0.06)
        way = hand - base
        share = min(max(float((here - base) @ way) / max(float(way @ way), 1e-9), 0.0), 1.0)
        return min(self.far(env) - RADIUS, float(np.linalg.norm(base + share * way - here)) - wide) - self.radius

    def hears(self, env):
        if env.game.time < self.dull:
            return None
        noises, env.noises = env.noises, [n for n in env.noises if n.what not in self.DEAF_TO]
        found = super().hears(env)
        env.noises = noises
        return found

    def _turn_to(self, env, mood: str, tells: bool = True) -> None:
        if tells and mood in ("hears", "strikes"):
            env.game.tell(mood, self.name)
        self.mood, self._since = mood, env.game.time
        self._way, self._stopped = None, None
        self._least, self._least_at = math.inf, env.game.time

    def walk_to(self, env, goal, speed, look=None):
        """Around the cart, too. It is there as well when something keeps it from coming closer."""
        here, goal, time = self.place(env), np.asarray(goal, dtype=float)[:2], env.game.time
        if self._goal is None or np.linalg.norm(goal - self._goal) > 0.4:
            self._way, self._least, self._least_at = None, math.inf, time
        if self._way is None or time >= self._plan_at:
            self._goal, self._plan_at = goal.copy(), time + (5.0 if self.mood == "roams" else 2.0)
            way = env.ways.route(here, goal, [env.cart_box()])
            self._way = np.array([goal]) if way is None else way[1:]
        left = float(np.linalg.norm(np.diff(np.vstack([here, self._way]), axis=0), axis=1).sum())
        if left < self._least - 0.05:
            self._least, self._least_at = left, time
        return super().walk_to(env, goal, speed, look) or time - self._least_at > self.HELD_UP

    def _sways(self, since: float) -> float:
        """How far it turns to and fro while it stands and listens, in radians."""
        return 0.9 * math.sin(math.tau * since / 5.0)

    def act(self, env, seconds):
        self._time = time = env.game.time
        here, noise = self.place(env), self.hears(env)
        self._at, self._look = here, self.facing(env)
        if noise is not None and self.mood not in ("strikes", "rests"):
            self.goal = np.array(noise.at[:2], dtype=float)
            if self.mood in ("roams", "listens"):
                self._turn_to(env, "hears", noise.what != "alarm")  # which has been told already
        since = time - self._since
        if self.mood in ("roams", "comes", "listens") and self.gap(env) < self.TOUCH and time >= self.dull:
            self._turn_to(env, "strikes")
        elif self.mood == "roams":
            self._roam(env)
        elif self.mood == "hears":
            self.drive(env, look=turned_to(here, self.goal))
            if since > self.REACTS:
                self._turn_to(env, "comes")
        elif self.mood == "comes":
            if self.walk_to(env, self.goal, self.runs):
                self._turn_to(env, "listens")
                self._ahead = self._look
        elif self.mood == "listens":
            self.drive(env, look=self._ahead + self._sways(since))
            if since > self.LISTENS:
                self._turn_to(env, "roams")
        elif self.mood == "strikes":
            self.drive(env, look=turned_to(here, env.robot[:2]))
            if since > self.RAISES:
                if self.gap(env) < self.REACH:
                    self.hits(env, self.BLOW)
                self.dull = time + self.RESTS + self.DULL
                self._turn_to(env, "rests")
        else:
            self.drive(env)
            if since > self.RESTS:
                self._turn_to(env, "roams")

    def _roam(self, env) -> None:
        x, y, stop = self.BEAT[self._next]
        time = env.game.time
        if self._stopped is None:
            if self.gap(env) < 0.05 and abs(math.remainder(turned_to(self._at, env.robot[:2]) - self._look, math.tau)) < 1.2:
                self.drive(env)  # it does not push the robot along
                there = time - self._least_at > self.HELD_UP
            else:
                there = self.walk_to(env, (x, y), self.walks)
            if not there:
                return
            self._stopped, self._ahead = time, self._look
        if time - self._stopped < stop:
            self.drive(env, look=self._ahead + self._sways(time - self._stopped))
        else:
            self._next, self._stopped = (self._next + 1) % len(self.BEAT), None
            self._least, self._least_at = math.inf, time

    def judge(self, env, seconds):
        """Tell when it goes past a robot that stands still, and does not notice it."""
        far = self.far(env)
        moving = float(np.linalg.norm(env.world.sim.robot.speeds()[:2])) > DRIVES
        self._still = 0.0 if moving else self._still + seconds
        if far > self.GONE:
            self._passes = False
        elif far < self.NEAR and not self._passes and self.mood == "roams" and self._still > self.STILL_S:
            self._passes = True
            env.game.tell("unheard", self.name)
        return []

    # ---------------------------------------------------------------- for a script that knows everything

    def where_in(self, seconds) -> np.ndarray:
        """Where it will be so many seconds from now if it hears nothing until then: a row for each."""
        times, places = [0.0], [self._at]

        def goes(goal, speed: float, stays: float = 0.0) -> None:
            goal = np.asarray(goal, dtype=float)[:2]
            times.append(times[-1] + float(np.linalg.norm(goal - places[-1])) / speed + 1e-3)
            places.append(goal)
            if stays:
                times.append(times[-1] + stays)
                places.append(goal)

        def stays(so_long: float) -> None:
            times.append(times[-1] + max(so_long, 0.0) + 1e-3)
            places.append(places[-1])

        since, number = self._time - self._since, self._next
        if self.mood == "roams":
            if self._stopped is not None:
                stays(self.BEAT[number][2] - (self._time - self._stopped))
                number = (number + 1) % len(self.BEAT)
        else:
            if self.mood in ("hears", "comes"):
                stays(self.REACTS - since if self.mood == "hears" else 0.0)
                goes(self.goal, self.runs, self.LISTENS)
            else:
                stays({"listens": self.LISTENS, "strikes": self.RAISES + self.RESTS, "rests": self.RESTS}[self.mood] - since)
        latest = float(np.max(seconds))
        while times[-1] < latest:
            x, y, stop = self.BEAT[number]
            goes((x, y), self.walks, stop)
            number = (number + 1) % len(self.BEAT)
        places = np.array(places)
        return np.column_stack([np.interp(seconds, times, places[:, k]) for k in (0, 1)])

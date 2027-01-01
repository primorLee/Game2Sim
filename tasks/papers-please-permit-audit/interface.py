"""The way in for a model: pictures and the numbers of the screen come out, and tools go in.

    from interface import Session
    play = Session(seed=1000)
    seen = play.look()                     # clock, credits, citations, last result of the robot, and two pictures
    place = play.point("desk", 640, 300)   # the place on the desk that a pixel shows, in m
    play.start("pick_up", x=place[0], y=place[1], z=place[2])
    play.wait(20)                          # until the robot is done, or for 20 s

The level stands still while the model thinks. Nothing here tells what is printed on a paper, whether the fingers hold something, or whether
a stamp came down in the right place. The model has to look at the pictures for that. The file lies outside env/, because no trial needs it.
"""

import math

import mujoco
import numpy as np

from env import layout as lay
from env.papers import COUNTRIES
from env.robot import CONTROL_S, REST
from env.rules import Game
from env.world import World

WIDE, HIGH = 1280, 720
CAMERAS = {"desk": "desk", "wrist": "robot/wrist"}
NEEDS = {"look_at": ("x", "y"), "pick_up": ("x", "y", "z"), "put_down": ("x", "y", "z"), "stamp": ("color", "y")}  # what a tool cannot do without
REACH = ((0.30, 0.62), (-0.12, 0.36))  # m, the part of the desk in which pick_up, put_down, and look_at work, along x and along y
TOOLS = {
    "look_at": "x, y. Holds the camera at the wrist above this place",
    "pick_up": "x, y, z, heading. Closes the fingers on the two long edges of a passport whose middle lies here, and lifts it by 10 cm. z is the height of its upper side, and heading its turn in rad, 0 if left out",
    "put_down": "x, y, z, heading. Sets down what the fingers hold. z is the height of the surface below it",
    "stamp": "color, y. Pulls the stamp of this color, red or green, over this y, presses it down, and pushes it back. The stamps always come down at x = %.2f" % lay.DOC_X,
    "push_drawer": "Pushes the drawer out to the traveller, and then rests",
    "rest": "Moves the arm aside, so that it does not stand between the camera above and the papers",
}
CITIES = "; ".join(f"{country}: {', '.join(cities)}" for country, cities in COUNTRIES.items())
BRIEFING = f"""You check papers at a border. {lay.TRAVELLERS} travellers come one after the other. Each one pushes in a drawer with a passport that lies on top of an entry permit.
- Put a green stamp on the visa page of a passport if the traveller may enter, and a red one if not. Then push the drawer out.
- A traveller may enter if the passport has not expired, if its city belongs to its country, and if the permit has not expired and shows the name and the number of the passport.
- The calendar on the desk shows the date of the day. Papers are still good on the day on which they expire.
- Every wrong stamp is a citation. You win if all travellers have left and there is no citation.
- A red stamp overrules a green one. Papers without a stamp come back, and so do papers of which one is missing in the drawer.
- Passports are issued in these cities. {CITIES}."""


class Session:
    def __init__(self, seed=None, rules_off=(), level=None):
        """Starts a level of its own, or takes the running level that run() hands to a policy."""
        if level is None:
            plan = lay.layout_of(seed)
            level = World(plan, Game(plan["today"], plan["travellers"], rules_off))
        self.level, self.game, self.task, self.said, self._view = level, level.game, None, "ready", None
        self.briefing = BRIEFING

    def look(self, pictures=True):
        out = {"seconds": round(self.game.seconds, 1), "credits": self.game.score, "citations": self.game.citations, "travellers_left": self.game.turn, "over": self.game.over,
               "completed": self.game.completed, "robot": {"hand": [round(float(v), 3) for v in self.level.robot.place], "busy": self.task is not None, "last": self.said}}
        if pictures:
            out["pictures"] = {name: self.picture(name) for name in CAMERAS}
        return out

    def picture(self, camera):
        """An array of 720 x 1280 x 3 bytes. Needs Python 3.12 and the surfaces from look/get_assets.py. A process can draw for one Session only, see look/view.py."""
        if self._view is None:
            from look.view import View

            self._view = View(self.level.plan, WIDE, HIGH)
        return self._view.picture(self.level.data.qpos, CAMERAS[camera], min(self.game.turn, lay.TRAVELLERS - 1), self.level.ink)

    def point(self, camera, u, v):
        """The place that the pixel (u, v) shows, from the upper left corner, as x, y, z in m. None if nothing is there. It looks at the simple shapes of the simulation."""
        camera = self.level.model.camera(CAMERAS[camera]).id
        slope = math.tan(math.radians(self.level.model.cam_fovy[camera]) / 2)
        ray = np.array([(2 * (u + 0.5) / WIDE - 1) * slope * WIDE / HIGH, (1 - 2 * (v + 0.5) / HIGH) * slope, -1.0])
        ray = self.level.data.cam_xmat[camera].reshape(3, 3) @ (ray / np.linalg.norm(ray))
        begin, hit = self.level.data.cam_xpos[camera], np.zeros(1, np.int32)
        far = mujoco.mj_ray(self.level.model, self.level.data, begin, ray, np.array([1, 1, 1, 1, 0, 1], np.uint8), 1, -1, hit)
        return None if far < 0 else [round(float(p), 4) for p in begin + far * ray]

    def start(self, tool, **words):
        """Starts a tool and returns at once. The robot does one thing at a time."""
        if tool not in TOOLS:
            raise ValueError(f"the tools are {', '.join(TOOLS)}")
        if self.task is not None:
            return "refused: the robot is still busy"
        missing = [name for name in NEEDS.get(tool, ()) if name not in words]
        if missing:
            return f"refused: {tool} needs {' and '.join(missing)}"
        try:
            numbers = {name: float(words[name]) for name in ("x", "y", "z", "heading") if name in words}
        except (TypeError, ValueError):
            return "refused: x, y, z, and heading are numbers"
        robot = self.level.robot
        if tool in ("look_at", "pick_up", "put_down"):
            x, y, z, heading = numbers["x"], numbers["y"], numbers.get("z", 0.0), numbers.get("heading", 0.0)
            if not (REACH[0][0] <= x <= REACH[0][1] and REACH[1][0] <= y <= REACH[1][1] and 0 <= z <= 0.05 and abs(heading) <= 0.8):
                return "refused: the hand does not go there"
            move = {"look_at": lambda: robot.look_at(x, y), "pick_up": lambda: self._pick_up(x, y, z, heading), "put_down": lambda: robot.put_passport(x, y, z, heading)}[tool]()
        elif tool == "stamp":
            if words["color"] not in lay.STAMPS:
                return "refused: the colors are red and green"
            if not -0.06 <= numbers["y"] <= 0.0:
                return "refused: the stamps work between y = -0.06 and y = 0"
            move = robot.stamp_at(words["color"], numbers["y"])
        else:
            move = robot.hand_back() if tool == "push_drawer" else self._rest()
        self.task, self.said = (tool, move), f"{tool}: started"
        return "started"

    def _pick_up(self, x, y, top, heading):
        robot = self.level.robot
        yield from robot.take(x, y, top, heading)
        robot.doing = "lifting"
        yield from robot.move(x, y, top + 0.10)

    def _rest(self):
        robot = self.level.robot
        robot.doing = "waiting"
        yield from robot.over(*REST[:2], 0.0)
        yield from robot.move(*REST)

    def wait(self, seconds):
        """Lets the level run until the robot is done with its tool, and for `seconds` at most. Returns look() without pictures."""
        for _ in range(round(min(seconds, 60) / CONTROL_S)):
            if self.game.over:
                break
            done = False
            if self.task is not None:
                try:
                    next(self.task[1])
                except StopIteration:
                    self.said, self.task, done = f"{self.task[0]}: the movement is complete", None, True
            self.level.step()
            if done:
                break
        return self.look(pictures=False)

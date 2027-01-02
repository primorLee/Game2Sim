"""The way in for a model: pictures come out, and tools go in.

    from interface import Session
    play = Session(seed=1000)
    seen = play.look()                     # whether the robot is busy, its last result, and two pictures
    place = play.point("wrist", 590, 360)  # the place that a pixel shows, in m
    play.start("press", x=place[0], y=place[1], z=place[2])
    play.wait(20)                          # until the robot is done, or for 20 s

The level stands still while the model thinks. Nothing here tells what the bomb shows. The model has to read the countdown, the wires, the button, the digits, and the labels
on the sides in the pictures, like a player, and it has to remember what it pressed. The file lies outside env/, because no trial needs it.
"""

import math

import mujoco
import numpy as np

from env import layout as lay
from env.manual import MEMORY, STRIP
from env.robot import CONTROL_S
from env.rules import NUMBERS, Game
from env.world import World

WIDE, HIGH = 1280, 720
CAMERAS = {"wrist": "robot/wrist", "bench": "bench"}
SIDES = (*lay.SIDES, "front")

TOOLS = {
    "look": "Moves the hand back to where the camera beside it sees the front of the bomb",
    "turn_to": "side. Pushes the posts of the turntable until this side of the bomb faces the robot: right, top, or front",
    "look_side": "Moves the hand to where the camera beside it sees the side that turn_to has brought around",
    "take_cutters": "Takes the cutters out of their stand",
    "cut": "x, y, z. Closes the cutters around what is at this place on the front of the bomb. A wire that was not hit well stays whole",
    "put_cutters": "Puts the cutters back into their stand",
    "press": "x, y, z. Pushes down what is at this place on the front of the bomb, with closed fingers, and lets go at once",
    "hold": "x, y, z. The same, but the fingers stay down until release",
    "release": "Lets go of what hold pushes down. It comes up about 0.2 s later, so do not start this at the end of a second of the countdown",
}
WORDS = {"position": "press the key at position {}", "label": "press the key with the label {}", "position of": "press the key at the position that you pressed in stage {}", "label of": "press the key with the label that you pressed in stage {}"}


def briefing():
    """The goal and the rules in words, with the three pages of the manual that this bomb needs. The sentences are ours."""
    lines = [
        f"Defuse the bomb. It has three modules, which are solved in any order, and {NUMBERS['countdown'][1] // 60:.0f} minutes on its countdown. Every mistake is a strike and makes the countdown run faster. The third strike, or 0:00, and the bomb explodes.",
        "A green lamp shows each module that is solved. The serial number, the batteries, and the indicators are on the right side and on the top side of the bomb. They cannot be seen from the front, so turn the bomb.",
        "WIRES. 3 to 6 wires run across the module. Cut exactly one of them. Count from the top. Take the first line that fits. 'Odd' means that the last digit of the serial number is odd.",
        "- 3 wires: no red one: the second. The last one is white: the last. More than one blue one: the last blue one. Otherwise: the last.",
        "- 4 wires: more than one red one, and odd: the last red one. The last one is yellow, and none is red: the first. Exactly one blue one: the first. More than one yellow one: the last. Otherwise: the second.",
        "- 5 wires: the last one is black, and odd: the fourth. Exactly one red one and more than one yellow one: the first. No black one: the second. Otherwise: the first.",
        "- 6 wires: no yellow one, and odd: the third. Exactly one yellow one and more than one white one: the fourth. No red one: the last. Otherwise: the fourth.",
        "BUTTON. Take the first line that fits. Blue and ABORT: hold. More than one battery and DETONATE: press and let go at once. White and a lit indicator CAR: hold. More than two batteries and a lit indicator FRK: press and let go at once. Yellow: hold. Red and HOLD: press and let go at once. Otherwise: hold.",
        "- To hold means: keep it down until the strip beside it lights up, and let go while the countdown shows a certain digit at any place: " + ", ".join(f"{color} strip: {digit}" for color, digit in STRIP.items()) + ".",
        "MEMORY. Five stages. The display shows a number, and the four keys below carry the labels 1 to 4. Positions count from left to right. Press one key in each stage. A wrong key is a strike, and Memory begins again at stage 1 with new numbers.",
    ]
    for stage, row in MEMORY.items():
        lines.append(f"- Stage {stage}. " + " ".join(f"Display {shown}: {WORDS[how].format(number)}." for shown, (how, number) in row.items()))
    return "\n".join(lines)


class Session:
    def __init__(self, seed=None, rules_off=(), level=None):
        """Starts a level of its own, or takes the running level that run() hands to a policy."""
        if level is None:
            plan = lay.layout_of(seed)
            level = World(plan, Game(plan["bomb"], rules_off))
        self.level, self.game, self.said, self._view, self._free = level, level.game, "ready", None, False
        self.task = ("arrive", level.robot.arrive()) if level.robot.away else None  # a robot on wheels first drives to the table
        self.held = None  # the place that the tool hold keeps pressed
        self.briefing = briefing()

    def look(self, pictures=True):
        out = {"over": self.game.over, "completed": self.game.completed, "robot": {"busy": self.task is not None, "holds_something_down": self.held is not None, "last": self.said}}
        if pictures:
            out["pictures"] = {name: self.picture(name) for name in CAMERAS}
        return out

    def picture(self, camera):
        """An array of 720 x 1280 x 3 bytes. Needs Python 3.12 and the files from look/get_assets.py. look/view.py says how it is drawn."""
        if self._view is None:
            from look.view import View

            self._view = View(self.level.plan, WIDE, HIGH)
        return self._view.picture(self.level.data.qpos, self.level.shown(), CAMERAS[camera])

    def point(self, camera, u, v):
        """The place that the pixel (u, v) shows, from the upper left corner, as x, y, z in m. None if nothing is there. It looks at the simple shapes of the simulation, and a
        wire counts as 6 mm thick, so that a pixel beside it still finds it. What the picture shows can differ from them by some mm."""
        model, data = self.level.model, self.level.data
        camera = model.camera(CAMERAS[camera]).id
        slope = math.tan(math.radians(model.cam_fovy[camera]) / 2)
        ray = np.array([(2 * (u + 0.5) / WIDE - 1) * slope * WIDE / HIGH, (1 - 2 * (v + 0.5) / HIGH) * slope, -1.0])
        ray = data.cam_xmat[camera].reshape(3, 3) @ (ray / np.linalg.norm(ray))
        begin, hit = data.cam_xpos[camera], np.zeros(1, np.int32)
        hand = model.cam_bodyid[camera] or -1  # a ray leaves out the body of its camera. The other camera hangs on the world
        far = mujoco.mj_ray(model, data, begin, ray, None, 1, hand, hit)
        found = None if far < 0 else begin + far * ray
        near = 0.003
        for first, many in zip(model.flex_vertadr, model.flex_vertnum):
            line = data.flexvert_xpos[first:first + many]
            for a, b in zip(line, line[1:]):
                for p in np.linspace(a, b, 16):
                    along = float((p - begin) @ ray)
                    beside = float(np.linalg.norm(begin + along * ray - p))
                    if 0 < along and (far < 0 or along < far + 0.003) and beside < near:  # the place on the wire that the pixel shows, and not the first one within reach of it
                        near, found = beside, p
        return None if found is None else [round(float(p), 4) for p in found]

    def start(self, tool, **words):
        """Starts a tool and returns at once. The robot does one thing at a time."""
        if tool not in TOOLS:
            raise ValueError(f"the tools are {', '.join(TOOLS)}")
        if tool == "release":
            if self.held is None:
                return "refused: nothing is held down"
            self._free = True
            return "started"
        if self.task is not None:
            return "refused: the robot is still busy"
        robot, plan, yaw = self.level.robot, self.level.plan, self.level.yaw()
        if tool in ("cut", "press", "hold"):
            u, v, n = lay.on_bomb(plan, *(float(words[k]) for k in "xyz"), yaw)
            if abs(u) > lay.HALF_U - 0.008 or abs(v) > lay.HALF_V - 0.008 or not -0.004 < n < 0.04:
                return "refused: this is not a place on the front of the bomb"
            if abs(math.remainder(yaw, 2 * math.pi)) > 0.5:
                return "refused: the front of the bomb does not face the robot"
            if tool == "cut":
                move = robot.cut_at(u, v)
            elif tool == "press":
                move = robot.press_at(u, v, n)
            else:
                self.held, self._free = (u, v, n), False
                move = robot.hold_button(lambda: self._free, self.held)
        elif tool == "turn_to":
            if words.get("side") not in SIDES:
                return f"refused: the sides are {', '.join(SIDES)}"
            quarters, now = lay.SIDES.get(words["side"], 0.0), -(yaw - plan["table"][2]) / (math.pi / 2)
            move = robot.turn_bomb(quarters + 4 * max(0, math.ceil((now - 0.1 - quarters) / 4)))
        else:
            move = getattr(robot, tool)()
        self.task, self.said = (tool, move), f"{tool}: started"
        return "started"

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
                    self.said, self.task, self.held, done = f"{self.task[0]}: the movement is complete", None, None, True
            self.level.step()
            if done:
                break
        return self.look(pictures=False)


def pixel(session, place, camera="wrist"):
    """Where a camera sees a place, in pixels from the upper left corner."""
    model, data = session.level.model, session.level.data
    camera = model.camera(CAMERAS[camera]).id
    x, y, z = data.cam_xmat[camera].reshape(3, 3).T @ (np.array(place) - data.cam_xpos[camera])
    slope = math.tan(math.radians(model.cam_fovy[camera]) / 2)
    return round((x / -z / slope * HIGH / WIDE + 1) * WIDE / 2 - 0.5), round((1 - y / -z / slope) * HIGH / 2 - 0.5)

"""The way in for a model: a camera picture, the numbers on the screen of the game, and a few tools.

Each tool takes time in the simulation, and the clock of the round runs while it acts. A tool says what the robot
feels itself, the gap of its fingers, and never whether a grip holds. The screen shows what the screen of the game
shows: the board, the queue, the hold, the score.

    look(camera)            the picture of a camera (robot_head or player, 720 x 1280 RGB) and the screen
    press_start()           drives to the start button and pushes it. Nothing counts before that
    pick(place)             drives to rack:1 .. rack:5 (the five places of the rack, where the queue was laid out) or to hold,
                            reaches for the knob of a piece there, grips, and lifts. It moves the same way if nothing lies there.
                            It aims with the true pose of a piece within 8 cm of the place, in place of a grasp detector on the
                            camera picture. That is privileged information for the controller: say so next to any result
    place(column, turns)    drives to the well, turns what the hand holds by 0 to 3 quarter turns to the left, and lays it where
                            it comes to rest when it drops with its left edge in that column (0 to 9 from the left)
    place_on_hold()         lays what the hand holds on the hold plate
    release()               opens the hand, wherever it is
    wait(seconds)           stands still, at most 30 s

agent/play.py connects any function that gets an observation and returns a tool call.
"""

import inspect
import math

import numpy as np

from env import layout as L
from env.rules import COLS, drop, turned

CAMERAS = ["robot_head", "player"]
PLACES = [f"rack:{k}" for k in range(1, 6)] + ["hold"]

TOOLS = [
    {"name": "look", "description": "Picture of a camera, robot_head (on the robot) or player (fixed, over the table), and the screen of the game: the board "
                                    "(rows from the top, . for empty, # for the stack), the queue with the front first, the hold, the score, the goal, and the clock.",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": CAMERAS}}}},
    {"name": "press_start", "description": "Drive to the start button and push it. Nothing counts before that.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "pick", "description": "Drive to a place, rack:1 to rack:5 or hold, grip the knob of the piece there, and lift. Says what the fingers feel: whether the hand is closed and the gap between the fingers in mm.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": PLACES}}, "required": ["place"]}},
    {"name": "place", "description": "Lay what the hand holds into the well, turned by 0 to 3 quarter turns to the left from how it was dealt, with its left edge in that column, where it would come to rest if it dropped.",
     "input_schema": {"type": "object", "properties": {"column": {"type": "integer", "minimum": 0, "maximum": COLS - 1}, "turns": {"type": "integer", "minimum": 0, "maximum": 3}}, "required": ["column", "turns"]}},
    {"name": "place_on_hold", "description": "Lay what the hand holds on the hold plate.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "release", "description": "Open the hand, wherever it is.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "wait", "description": "Stand still for some seconds, at most 30.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You control a wheeled robot with one arm at a table that plays Tetris with the modern rules. The well has ten columns and already holds a stack. "
    "Five pieces lie on the rack in the order in which they are dealt: {queue}. Push the start button, then play them in this order. The piece to play may go "
    "to the hold plate instead, once until the next piece locks, and a piece in hold may be played as soon as another piece has locked. One line gives 100 points, two at once 300, three 500, four 800. "
    "Reach {goal} points within {round_s:.0f} s. A piece played out of turn ends the round."
)


class Tools:
    def __init__(self, task, camera=(720, 1280)):
        self.task, self.sk, self.sim = task, task.skills, task.sim
        self.camera = camera
        self.from_place = None            # where the last pick went: the robot remembers which piece the screen showed there
        self._renderer = None

    def instruction(self):
        g = self.task.game
        return INSTRUCTION.format(queue=", ".join(self.task.layout["queue"]), goal=g.number["goal"], round_s=g.number["round_s"])

    def _fingers(self):
        """What the robot feels itself: whether the last command closed the hand, and how far the fingers stand apart."""
        from env.sim import GRIP_CLOSED

        return {"hand_closed": self.sim.grip == GRIP_CLOSED, "finger_gap_mm": round(1000 * self.sim.gripper_width(), 1)}

    # --- tools ---
    def look(self, camera="robot_head"):
        import mujoco

        if camera not in CAMERAS:
            return {"error": f"no camera {camera}, only {', '.join(CAMERAS)}"}
        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.sim.model, *self.camera)
        self._renderer.update_scene(self.sim.data, camera=camera)
        return {"image": self._renderer.render(), "camera": camera, **self.task.hud()}

    def press_start(self):
        self.sk.go(L.stand_at("machine", *L.START_BUTTON))
        self.sk.press(*L.START_BUTTON)
        return {"done": True}

    def pick(self, place):
        if place not in PLACES:
            return {"error": f"no place {place}, only {', '.join(PLACES)}"}
        x, y = L.HOLD[:2] if place == "hold" else (L.RACK_X, L.RACK_SLOTS[int(place[-1]) - 1])
        self.sk.go(L.stand_at("machine" if place == "hold" else "rack", x, y))
        name = self.task.game.hold if place == "hold" else self.task.layout["queue"][int(place[-1]) - 1]
        near = name and math.dist(self.sim.piece_pos(name)[:2], (x, y)) <= 0.08 and self.sim.piece_up(name) > 0.9
        if near:
            self.sk.pick(name)
        else:                             # the same motion at the middle of the place
            self.sk.grasp_at(x, y, (L.WELL_Z if place == "hold" else L.COUNTER_Z), self.sk.straight())
        self.sk.tuck()
        self.from_place = name
        return {"done": True, **self._fingers()}

    def place(self, column, turns):
        """Where the piece goes follows from the board on the screen. It moves the same way if the hand holds nothing."""
        name = self.from_place
        if name is None:
            return {"done": False, "said": "nothing was picked yet"}
        column, turns = int(column), int(turns) % 4
        if not 0 <= column <= COLS - 1 - max(c for c, _ in turned(name, turns)):
            return {"done": False, "said": "the piece would stick out of the well"}
        cells = drop(self.task.game.board, name, turns, column)
        if cells is None:
            return {"done": False, "said": "the piece does not fit there"}
        x, y = L.middle(cells)
        self.sk.go(L.stand_at("machine", x, y))
        self.sk.place(x, y, turns)
        return {"done": True, **self._fingers()}

    def place_on_hold(self):
        self.sk.go(L.stand_at("machine", *L.HOLD[:2]))
        self.sk.place(L.HOLD[0], L.HOLD[1])
        return {"done": True, **self._fingers()}

    def release(self):
        self.sk.open()
        self.sk.tuck()
        return {"done": True}

    def wait(self, seconds):
        self.sk.wait(float(np.clip(seconds, 0, 30)))
        return {"done": True}

    def call(self, name, arguments):
        if name not in {t["name"] for t in TOOLS}:
            return {"error": f"no tool {name}"}
        tool = getattr(self, name)
        try:
            inspect.signature(tool).bind(**(arguments or {}))
        except TypeError as wrong:        # wrong or missing arguments, as a model may send
            return {"error": str(wrong)}
        return tool(**(arguments or {}))

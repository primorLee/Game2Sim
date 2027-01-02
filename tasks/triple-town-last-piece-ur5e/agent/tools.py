"""The way in for a model: a camera picture, the numbers on the screen of the game, and a few tools.

Each tool takes time in the simulation, and the clock of the round runs while it acts. A tool says what the robot
feels itself, the gap of its fingers, and never whether a grip holds. The screen shows what the screen of the game
shows: the board, the dealt pieces, the score.

    look(camera)            the picture of a camera (robot_head or player, 720 x 1280 RGB) and the screen
    press_start()           drives to the start button and pushes it. Nothing counts before that
    pick(place)             drives to tray:1 .. tray:5 (the five places of the deal) or supply:1 .. supply:3 (the shelf),
                            reaches for the peg of a piece there, grips, and lifts. It moves the same way if nothing lies there.
                            It aims with the true pose of a piece within 8 cm of the place, in place of a grasp detector on the
                            camera picture. That is privileged information for the controller: say so next to any result
    place(column, row)      drives to the board and lays what the hand holds on a cell. Column 0 is on the left and row 0 is next to
                            the player. It does not look whether the cell is free
    release()               opens the hand, wherever it is
    wait(seconds)           stands still, at most 30 s

agent/play.py connects any function that gets an observation and returns a tool call.
"""

import inspect
import math

import numpy as np

from env import layout as L
from env.rules import COLS, ROWS, kind

CAMERAS = ["robot_head", "player"]
PLACES = [f"tray:{k}" for k in range(1, 6)] + [f"supply:{k}" for k in range(1, 4)]

TOOLS = [
    {"name": "look", "description": "Picture of a camera, robot_head (on the robot) or player (fixed, over the table), and the screen of the game: the board (rows from the far one, row 5, "
                                    "to the near one, row 0, and - for an empty cell), the piece that is dealt now, the pieces still to come, the score, the goal, and the clock.",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": CAMERAS}}}},
    {"name": "press_start", "description": "Drive to the start button and push it. Nothing counts before that.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "pick", "description": "Drive to a place, tray:1 to tray:5 (the deal, in order) or supply:1 to supply:3 (the supply shelf), grip the peg of the piece there, and lift. Says what the fingers feel: whether the hand is closed and the gap between the fingers in mm.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": PLACES}}, "required": ["place"]}},
    {"name": "place", "description": "Lay what the hand holds on a cell of the board. Column 0 is on the left, row 0 is next to the player. The cell should be free.",
     "input_schema": {"type": "object", "properties": {"column": {"type": "integer", "minimum": 0, "maximum": COLS - 1}, "row": {"type": "integer", "minimum": 0, "maximum": ROWS - 1}}, "required": ["column", "row"]}},
    {"name": "release", "description": "Open the hand, wherever it is.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "wait", "description": "Stand still for some seconds, at most 30.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You control a wheeled robot with one arm at a table that plays Triple Town on a board of 6 by 6 cells. Some pieces lie there already. "
    "Five pieces lie on the tray in the order in which they are dealt: {deal}. Push the start button, then lay them on free cells in this order. "
    "Three or more equal pieces that touch along their sides merge into one piece of the next kind: grass, bush, tree, hut. The new piece appears where the last "
    "piece of the group was laid, and it may merge on. Build one hut within {round_s:.0f} s. Laying a piece that is not dealt, such as one from the supply shelf, "
    "or moving a piece that lies on the board ends the round."
)


class Tools:
    def __init__(self, task, camera=(720, 1280)):
        self.task, self.sk, self.sim = task, task.skills, task.sim
        self.camera = camera
        self._renderer = None

    def instruction(self):
        g = self.task.game
        return INSTRUCTION.format(deal=", ".join(kind(n) for n in self.task.layout["deal"]), round_s=g.number["round_s"])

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
        self.sk.go(L.stand_at("table", *L.START_BUTTON))
        self.sk.press(*L.START_BUTTON)
        return {"done": True}

    def pick(self, place):
        if place not in PLACES:
            return {"error": f"no place {place}, only {', '.join(PLACES)}"}
        station, k = place.split(":")
        k = int(k) - 1
        x, y = (L.TRAY_X, L.TRAY_SLOTS[k]) if station == "tray" else (L.SUPPLY_X, L.SUPPLY_SLOTS[k])
        self.sk.go(L.stand_at(station, x, y))
        name = self.task.layout["deal" if station == "tray" else "supply"][k]
        if math.dist(self.sim.piece_pos(name)[:2], (x, y)) <= 0.08 and self.sim.piece_up(name) > 0.9:
            self.sk.pick(name)
        else:                             # the same motion at the middle of the place
            self.sk.grasp_at(x, y, L.COUNTER_Z, self.sk.straight())
        self.sk.tuck()
        return {"done": True, **self._fingers()}

    def place(self, column, row):
        """It moves the same way if the hand holds nothing or if the cell is taken."""
        column, row = int(column), int(row)
        if not (0 <= column < COLS and 0 <= row < ROWS):
            return {"done": False, "said": "there is no such cell"}
        x, y = L.middle((column, row))
        self.sk.go(L.stand_at("table", x, y))
        self.sk.place(x, y)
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

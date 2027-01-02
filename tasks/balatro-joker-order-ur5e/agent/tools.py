"""The way in for a model: a camera picture, the numbers on the screen of the game, and a few tools.

Each tool takes time in the simulation, and the clock of the round runs while it acts. A tool says what the robot
feels itself, the gap of its fingers, and never whether a grip holds. The screen shows what the screen of the game
shows: the cards, the Jokers and what each one does, the blind, and after the hand is played its chips and mult.

    look(camera)            the picture of a camera (robot_head, player, or side, 720 x 1280 RGB) and the screen
    pick(place)             drives to hand:1 .. hand:8, tray:1 .. tray:3 (the Jokers), or discard:1 on the side table, counted
                            from the left of someone who faces that table (the order of the lists on the screen), or to play:1 .. play:5
                            or joker:1 .. joker:5 on the card table, reaches for the card there, grips, and lifts. It moves the same way
                            if nothing lies there. It aims with the true pose of a card within 4 cm of the place, in place of a grasp
                            detector on the camera picture. That is privileged information for the controller: say so next to any result
    place(place)            drives to play:1 .. play:5 or joker:1 .. joker:5 (from the left) and lays what the hand holds there
    press_play()            drives to the play button and pushes it. The hand is played and cannot be taken back
    release()               opens the hand, wherever it is
    wait(seconds)           stands still, at most 30 s

agent/play.py connects any function that gets an observation and returns a tool call.
"""

import inspect
import math

import numpy as np

from env import layout as L

CAMERAS = ["robot_head", "player", "side"]
SLOTS = {f"{'play' if row == 'play' else 'joker'}:{k + 1}": xy for (row, k), xy in L.SLOTS.items()}
SIDE = {**{f"hand:{k + 1}": (L.SIDE_X, y) for k, y in enumerate(L.HAND_Y)}, **{f"tray:{k + 1}": (L.SIDE_X, y) for k, y in enumerate(L.TRAY_Y)},
        "discard:1": (L.SIDE_X, L.DISCARD_Y)}

TOOLS = [
    {"name": "look", "description": "Picture of a camera, robot_head (on the robot), player (fixed, over the card table), or side (fixed, over the side table with the cards), and the screen of the game.",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": CAMERAS}}}},
    {"name": "pick", "description": "Drive to a place, grip the card or Joker there, and lift. hand, tray, and discard are in the order of the lists on the screen. Says what the fingers feel: whether the hand is closed and the gap between the fingers in mm.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": [*SIDE, *SLOTS]}}, "required": ["place"]}},
    {"name": "place", "description": "Lay what the hand holds on a place for playing a card or into a Joker slot, numbered from the left.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": list(SLOTS)}}, "required": ["place"]}},
    {"name": "press_play", "description": "Drive to the play button and push it. This plays the cards that lie on the places for playing, with the Jokers in their slots.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "release", "description": "Open the hand, wherever it is.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "wait", "description": "Stand still for some seconds, at most 30.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You control a wheeled robot with one arm in a card room. It plays the last hand of a blind of the card game Balatro. Your hand of eight cards, three "
    "Jokers, and one discarded card lie on the side table. Put Jokers into the Joker slots and one to five cards on the places for playing, then push the play "
    "button. The played cards form a poker hand with its own chips and mult, the cards that score add their chips, and the Jokers act. The score is chips times mult. "
    "You have one hand, and it has to reach {goal} chips within {round_s:.0f} s. The discarded card is out of the game: laying it down ends the round."
)


class Tools:
    def __init__(self, task, camera=(720, 1280)):
        self.task, self.sk, self.sim = task, task.skills, task.sim
        self.camera = camera
        self._renderer = None

    def instruction(self):
        g = self.task.game
        return INSTRUCTION.format(goal=g.number["goal"], round_s=g.number["round_s"])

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
            self._shown = mujoco.MjvOption()
            self._shown.geomgroup[:] = [1, 1, 1, 0, 0, 0]
        self._renderer.update_scene(self.sim.data, camera=camera, scene_option=self._shown)
        return {"image": self._renderer.render(), "camera": camera, **self.task.hud()}

    def pick(self, place):
        if place not in SIDE and place not in SLOTS:
            return {"error": f"no place {place}"}
        station, (x, y) = ("side", SIDE[place]) if place in SIDE else ("table", SLOTS[place])
        self.sk.go(L.stand_at(station, x, y))
        near = [n for n in self.task.items if math.dist(self.sim.item_pos(n)[:2], (x, y)) <= 0.04 and self.sim.item_up(n) > 0.9]
        if near:
            self.sk.pick(near[0])
        else:                             # the same motion at the middle of the place
            self.sk.grasp_at(x, y, self.sk.straight())
        self.sk.tuck()
        return {"done": True, **self._fingers()}

    def place(self, place):
        """It moves the same way if the hand holds nothing."""
        if place not in SLOTS:
            return {"error": f"no place {place}, only {', '.join(SLOTS)}"}
        x, y = SLOTS[place]
        self.sk.go(L.stand_at("table", x, y))
        self.sk.place(x, y)
        return {"done": True, **self._fingers()}

    def press_play(self):
        self.sk.go(L.stand_at("table", *L.PLAY_BUTTON))
        self.sk.press(*L.PLAY_BUTTON)
        return {"done": True}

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

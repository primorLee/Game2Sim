"""The way in for a model: a camera picture, the numbers on the screen of the game, and a few tools.

A robot-use agent plays the round through these tools, as a player plays with the hands in the game. Each tool
takes time in the simulation, and the waiting clock of the customer runs while it acts. A tool says what a
person would notice, and never whether a grip holds or where a food lies. The agent has to look for itself.

    look(camera)                   the picture of a camera (robot_head or player, 720 x 1280 RGB) and the numbers of the
                                   screen: the ticket, the waiting clock, the patience, the score, and whether the stove
                                   is on. How done the patty is, what lies on the tray, and what the hand holds, the
                                   model has to see in the picture: the patty is pink, brown, or black.
                                   Tools(task, privileged=True) adds "seen", the foods in the picture with their pixels,
                                   from a segmentation render. That is a separate, privileged track: report it as such
    go(place)                      drives to a place in front of a counter: start, pantry:0 .. pantry:5 (the six
                                   places of the pantry counter, from south to north), stove,
                                   pass:spot0 .. pass:spot3 (the four places of the tray), pass:bell
    pick(food)                     reaches, grips, and lifts in front of the hand, and says what the fingers feel (their
                                   gap). It always moves and takes time, whether the food lies there or not
    place_on_griddle()             lays what the hand holds on the griddle and opens, when the robot stands at the stove
    place_on_tray()                the same on the place of the tray in front of the robot
    press(button)                  pushes the stove switch or the service bell, when the robot stands at it
    release()                      opens the hand, wherever it is
    wait(seconds)                  stands still, at most 30 s

agent/play.py connects any function that gets an observation and returns a tool call.
"""

import inspect
import math

import numpy as np

from env import layout as L

PLACES = ["start"] + [f"pantry:{k}" for k in range(len(L.PANTRY_SLOTS))] + ["stove"] + [f"pass:spot{k}" for k in range(len(L.TRAY_SPOTS))] + ["pass:bell"]
CAMERAS = ["robot_head", "player"]
AT = 0.03            # m: how close the base has to stand to a place for the counter in front of it to count

TOOLS = [
    {"name": "look", "description": "Picture of a camera, robot_head (on the robot) or player (fixed, over the kitchen), and the numbers on the screen: "
                                    "the ticket, the waiting clock, the patience, the score, and whether the stove is on. "
                                    "How done the patty is shows in its colour: pink raw, brown cooked, black burnt.",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": CAMERAS}}}},
    {"name": "go", "description": "Drive to a place in front of a counter. pantry:0 to pantry:5 are the six places of the pantry counter, from south to north; "
                                  "stove stands at the griddle and its switch; pass:spot0 to pass:spot3 at the four places of the tray; pass:bell at the bell.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": PLACES}}, "required": ["place"]}},
    {"name": "pick", "description": "Reach in front of the hand for that food, grip, and lift. It always moves and takes time. Says what the fingers feel: whether the hand is closed and the gap between the fingers in mm.",
     "input_schema": {"type": "object", "properties": {"food": {"type": "string", "enum": list(L.NAMES)}}, "required": ["food"]}},
    {"name": "place_on_griddle", "description": "Lay what the hand holds on the griddle and open the hand. The robot has to stand at the stove.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "place_on_tray", "description": "Lay what the hand holds on the place of the tray in front of the robot and open the hand. The robot has to stand at pass:spot0 to pass:spot3.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "press", "description": "Push a button: stove switches the griddle on or off (robot at the stove), bell serves the tray (robot at pass:bell).",
     "input_schema": {"type": "object", "properties": {"button": {"type": "string", "enum": ["stove", "bell"]}}, "required": ["button"]}},
    {"name": "release", "description": "Open the hand, wherever it is.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "wait", "description": "Stand still for some seconds, at most 30.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You control a wheeled robot with one arm in a kitchen, with the rules of the Gourmet Chef job of Job Simulator. "
    "The ticket of the customer names {order}. The food lies on the pantry counter along the west wall. "
    "Switch the stove on with its button, lay the patty on the griddle until it is cooked, but not so long that it burns, "
    "then put every item of the ticket, and nothing else, on the tray of the pass and ring the bell. "
    "The customer waits {patience:.0f} s. A raw or burnt patty, or a wrong tray, is sent back."
)


def places(lay=None):
    """The pose of the base at each place. The pantry places are the six fixed places of the counter, not where a food lies."""
    stands = L.all_stands(lay or L.plan(0))
    out = {"start": stands["start"]}
    for k, y in enumerate(L.PANTRY_SLOTS):
        out[f"pantry:{k}"] = L.stand_at("pantry", L.PANTRY_X, y)
    out["stove"] = stands["stove:griddle"]
    for k in range(len(L.TRAY_SPOTS)):
        out[f"pass:spot{k}"] = stands[f"pass:spot{k}"]
    out["pass:bell"] = stands["pass:bell"]
    return out


class Tools:
    SCREEN = ("ticket", "waiting_s", "patience_s", "score", "stove")   # what the screen of the game may show

    def __init__(self, task, camera=(720, 1280), privileged=False):
        self.task, self.sk, self.sim = task, task.skills, task.sim
        self.privileged = privileged
        self.camera = camera
        self.places = places(task.layout)
        self._renderer = None
        m = self.sim.model
        import mujoco

        self._geoms = {mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, f"food_{n}"): n for n in self.sim.food}

    def instruction(self):
        g = self.task.game
        return INSTRUCTION.format(order=", ".join(g.order), patience=g.number["patience_s"])

    def _at(self, *names):
        """The place among `names` where the base stands now, or None."""
        x, y, yaw = self.sim.base_pose()
        for n in names:
            px, py, pyaw = self.places[n]
            if math.hypot(x - px, y - py) <= AT and abs((yaw - pyaw + math.pi) % (2 * math.pi) - math.pi) <= 0.05:
                return n
        return None

    def _held(self):
        """For the controller only, to know how high to put the hand down. Never told to the model."""
        held = self.task.hud()["holding"]
        return held[0] if held else None

    def _fingers(self):
        """What the robot feels itself, as proprioception: whether the last command closed the hand, and how far the fingers stand apart."""
        from env.sim import GRIP_CLOSED

        return {"hand_closed": self.sim.grip == GRIP_CLOSED, "finger_gap_mm": round(1000 * self.sim.gripper_width(), 1)}

    # --- tools ---
    def look(self, camera="robot_head"):
        import mujoco

        if camera not in CAMERAS:
            return {"error": f"no camera {camera}, only {', '.join(CAMERAS)}"}
        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.sim.model, *self.camera)
        hud = self.task.hud()
        patty = mujoco.mj_name2id(self.sim.model, mujoco.mjtObj.mjOBJ_GEOM, "food_patty")
        self.sim.model.geom_rgba[patty, :3] = L.PATTY_COLORS[hud["patty"]]     # drawn only, as in the game the patty browns
        r = self._renderer
        r.update_scene(self.sim.data, camera=camera)
        image = r.render()
        screen = {k: hud[k] for k in self.SCREEN}
        if not self.privileged:
            return {"image": image, "camera": camera, **screen}
        # the privileged track: which foods the picture shows, from the simulator's segmentation
        r.enable_segmentation_rendering()
        r.update_scene(self.sim.data, camera=camera)
        seg = r.render()
        r.disable_segmentation_rendering()
        seen = {}
        for g, n in self._geoms.items():
            rows, cols = np.nonzero((seg[:, :, 0] == g) & (seg[:, :, 1] == int(mujoco.mjtObj.mjOBJ_GEOM)))
            if len(rows):
                seen[n] = {"pixel": [int(rows.mean()), int(cols.mean())], "pixels": int(len(rows))}
        return {"image": image, "camera": camera, "seen": seen, **screen}

    def go(self, place):
        if place not in self.places:
            return {"error": f"no place {place}"}
        self.sk.tuck(0.5)
        self.sk.go(self.places[place])
        return {"done": self._at(place) is not None}

    def pick(self, food):
        """Reaches for the food where the hand works, grips, and lifts. It always moves and takes time, whether the
        food is there or not, so it cannot be used to find food without looking. Returns what the fingers feel."""
        sim = self.sim
        if food not in sim.food:
            return {"error": f"no food {food}"}
        x, y, yaw = sim.base_pose()
        hand = (x + L.REACH * math.cos(yaw), y + L.REACH * math.sin(yaw))     # where the arm works, in front of the base
        c = sim.food_pos(food)
        if math.hypot(c[0] - hand[0], c[1] - hand[1]) <= 0.08 and sim.food_up(food) > 0.9 and c[2] > L.COUNTER_Z:
            self.sk.pick(food)                  # the hand goes to the food that the camera shows there
        else:                                   # a grasp at the place in front of the hand, at the height of that food
            top = L.COUNTER_Z + 2 * L.half_height(food)
            yaw_hand = yaw + math.pi / 2
            self.sk.open(0.3)
            self.sk.move_hand([hand[0], hand[1], top + 0.14], yaw_hand, speed=0.35, settle=0.5)
            self.sk.move_hand([hand[0], hand[1], top - min(0.016, L.half_height(food))], yaw_hand, speed=0.10)
            self.sk.close()
            self.sk.move_hand([hand[0], hand[1], L.COUNTER_Z + 0.16], yaw_hand, speed=0.12, action="lifting")
        self.sk.tuck()
        felt = self._fingers()
        return {"done": True, "closed_on_something": felt["finger_gap_mm"] > 10, **felt}

    def _place(self, x, y, surface_z):
        food = self._held() or "bun"           # the height of the hand for what it holds; with nothing, as for a bun
        self.sk.place(food, x, y, surface_z)
        return {"done": True, **self._fingers()}

    def place_on_griddle(self):
        """Lays what the hand holds on the griddle and opens the hand. It moves the same way if the hand holds nothing."""
        if not self._at("stove"):
            return {"done": False, "said": "no griddle in front of the robot"}
        return self._place(L.GRIDDLE[0], L.GRIDDLE[1], L.COUNTER_Z + L.GRIDDLE_T)

    def place_on_tray(self):
        """Lays what the hand holds on the place of the tray in front of the robot. It moves the same way if the hand holds nothing."""
        spot = self._at(*[f"pass:spot{k}" for k in range(len(L.TRAY_SPOTS))])
        if not spot:
            return {"done": False, "said": "no place of the tray in front of the robot"}
        return self._place(L.TRAY[0], L.TRAY_SPOTS[int(spot[-1])], L.COUNTER_Z + L.TRAY[4])

    def press(self, button):
        where = {"stove": ("stove", L.STOVE_BUTTON), "bell": ("pass:bell", L.BELL)}
        if button not in where:
            return {"error": f"no button {button}"}
        place, xy = where[button]
        if not self._at(place):
            return {"done": False, "said": f"no {button} button in front of the robot"}
        self.sk.press(*xy)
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

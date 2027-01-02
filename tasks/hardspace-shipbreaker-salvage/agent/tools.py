"""The way in for a model: a camera picture, the numbers on the screen of the game, and a few tools.

A robot-use agent plays the shift through these tools, as a player plays with the hands in the game. Each tool
takes time in the simulation, and the shift clock runs while it acts. A tool says what a person would notice, and
never whether a grip holds or where a part lies. The agent has to look for itself.

    look(camera)        the picture of a camera (robot_head or player, 720 x 1280 RGB) and the numbers of the screen:
                        the shift clock, the credits, the section's value, the quota, the score, and the scanner's
                        label of each part (its material and value, and the receptacle it has gone into, if any).
                        Tools(task, privileged=True) adds "seen", the parts in the picture with their pixels,
                        from a segmentation render. That is a separate, privileged track: report it as such
    go(place)           drives to a place: start, table:0 .. table:5 (the six places of the work table, from south
                        to north), furnace:0 .. furnace:5, processor:0 .. processor:5, barge:0 .. barge:5 (the six
                        places of each intake well)
    pick(part)          reaches, grips, and lifts in front of the hand, and says what the fingers feel (their gap).
                        It always moves and takes time, whether the part lies there or not
    place_in_well()     lowers what the hand holds into the intake well in front of the robot and opens the hand
    release()           opens the hand, wherever it is
    wait(seconds)       stands still, at most 30 s

agent/play.py connects any function that gets an observation and returns a tool call.
"""

import inspect
import math

import numpy as np

from env import layout as L

PLACES = (["start"] + [f"table:{k}" for k in range(len(L.TABLE_SLOTS))]
          + [f"{r}:{k}" for r in L.RECEPTACLES for k in range(len(L.WELL_SPOTS))])
CAMERAS = ["robot_head", "player"]
AT = 0.03            # m: how close the base has to stand to a place for what is in front of it to count

TOOLS = [
    {"name": "look", "description": "Picture of a camera, robot_head (on the robot) or player (fixed, over the bay), and the numbers on the screen: "
                                    "the shift clock, the credits, the section's value, the quota, the score, and the scanner's label of each part "
                                    "(its material and value, and the receptacle it went into).",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": CAMERAS}}}},
    {"name": "go", "description": "Drive to a place. table:0 to table:5 are the six places of the work table, from south to north; "
                                  "furnace:0-5, processor:0-5, barge:0-5 stand at the six places of the intake well of each receptacle.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": PLACES}}, "required": ["place"]}},
    {"name": "pick", "description": "Reach in front of the hand for that part, grip, and lift. It always moves and takes time. Says what the fingers feel: whether the hand is closed and the gap between the fingers in mm.",
     "input_schema": {"type": "object", "properties": {"part": {"type": "string", "enum": list(L.NAMES)}}, "required": ["part"]}},
    {"name": "place_in_well", "description": "Lower what the hand holds into the intake well in front of the robot and open the hand. The robot has to stand at a place of a receptacle.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "release", "description": "Open the hand, wherever it is.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "wait", "description": "Stand still for some seconds, at most 30.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You control a wheeled robot with one arm in a salvage bay, with the rules of Hardspace: Shipbreaker. "
    "The loose parts of a ship section lie on the work table along the west wall. Put each part into the receptacle "
    "it belongs in: the Furnace (north wall), the Processor (east wall), or the Barge (south wall). A part in the wrong "
    "receptacle earns nothing. Volatile parts explode in fire. The contract needs {quota:.0%} of the section's value of "
    "{value} credits, and the shift lasts {shift:.0f} s."
)


def places(lay=None):
    """The pose of the base at each place. The table places are the six fixed places of the table, not where a part lies."""
    stands = L.all_stands(lay or L.plan(0))
    out = {"start": stands["start"]}
    for k, y in enumerate(L.TABLE_SLOTS):
        out[f"table:{k}"] = L.stand_at("table", L.TABLE_X, y)
    for r in L.RECEPTACLES:
        for k in range(len(L.WELL_SPOTS)):
            out[f"{r}:{k}"] = stands[f"{r}:spot{k}"]
    return out


class Tools:
    SCREEN = ("shift_s", "shift_length_s", "score", "credits", "section_value", "quota", "salvaged_share", "scanner")   # what the screen shows

    def __init__(self, task, camera=(720, 1280), privileged=False):
        self.task, self.sk, self.sim = task, task.skills, task.sim
        self.privileged = privileged
        self.camera = camera
        self.places = places(task.layout)
        self._renderer = None
        m = self.sim.model
        import mujoco

        self._geoms = {mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, f"part_{n}"): n for n in self.sim.part}

    def instruction(self):
        g = self.task.game
        return INSTRUCTION.format(quota=g.number["quota"], value=g.total_value, shift=g.number["shift_s"])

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
        r = self._renderer
        r.update_scene(self.sim.data, camera=camera)
        image = r.render()
        screen = {k: hud[k] for k in self.SCREEN}
        if not self.privileged:
            return {"image": image, "camera": camera, **screen}
        # the privileged track: which parts the picture shows, from the simulator's segmentation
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

    def pick(self, part):
        """Reaches for the part where the hand works, grips, and lifts. It always moves and takes time, whether the
        part is there or not, so it cannot be used to find parts without looking. Returns what the fingers feel."""
        sim = self.sim
        if part not in sim.part:
            return {"error": f"no part {part}"}
        x, y, yaw = sim.base_pose()
        hand = (x + L.REACH * math.cos(yaw), y + L.REACH * math.sin(yaw))     # where the arm works, in front of the base
        c = sim.part_pos(part)
        if math.hypot(c[0] - hand[0], c[1] - hand[1]) <= 0.08 and sim.part_up(part) > 0.9 and c[2] > L.COUNTER_Z:
            self.sk.pick(part)                  # the hand goes to the part that the camera shows there
        else:                                   # a grasp at the place in front of the hand, at the height of that part
            top = L.COUNTER_Z + 2 * L.half_height(part)
            yaw_hand = yaw + math.pi / 2
            self.sk.open(0.3)
            self.sk.move_hand([hand[0], hand[1], top + 0.14], yaw_hand, speed=0.35, settle=0.5)
            self.sk.move_hand([hand[0], hand[1], top - min(0.016, L.half_height(part))], yaw_hand, speed=0.10)
            self.sk.close()
            self.sk.move_hand([hand[0], hand[1], L.COUNTER_Z + 0.16], yaw_hand, speed=0.12, action="lifting")
        self.sk.tuck()
        felt = self._fingers()
        return {"done": True, "closed_on_something": felt["finger_gap_mm"] > 10, **felt}

    def place_in_well(self):
        """Lowers what the hand holds into the well in front of the robot. It moves the same way if the hand holds nothing."""
        spot = self._at(*[p for p in self.places if p.split(":")[0] in L.RECEPTACLES])
        if not spot:
            return {"done": False, "said": "no intake well in front of the robot"}
        rec, k = spot.split(":")
        part = self._held() or "hull_plate"    # the height of the hand for what it holds; with nothing, as for a plate
        x, y = L.well_spot(rec, int(k))
        self.sk.place(part, x, y, L.WELL_FLOOR, clear=0.16)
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

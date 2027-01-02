"""The way in for a model: a camera picture, the numbers on the screen of the game, and a few tools.

A robot-use agent plays the level through these tools, as a player plays with the mouse in the game. Each tool
takes time in the simulation, and the attackers keep walking while it acts. A tool says what a person would
notice, and never whether a grip holds.

    look(camera)        the picture of a camera (robot_head, player, or overview, 720 x 1280 RGB) and the numbers of
                        the screen: the time, the sun in the bank and on the collector, the cost of a plant, the
                        score, and for each lane how many cells its attacker still has to walk, whether it is planted,
                        and whether its attacker is defeated
    go(place)           drives to a place: sun (the sun collector on the bench), bench:pot0 .. bench:pot4 (in front of
                        the five places of the pots on the bench, south to north), lane1 .. lane5 (in front of the
                        planter at the house end of each lane)
    press_sun()         pushes the button of the sun collector, when the robot stands at sun. The sun on it goes
                        into the bank
    pick(pot)           reaches for that pot, grips its carrier bar, lifts it, and brings it in to carry. Says what
                        the fingers feel
    plant(lane)         sets what the hand holds into the cell of that lane and opens the hand, when the robot
                        stands at that lane
    release()           opens the hand, wherever it is
    wait(seconds)       stands still, at most 30 s

Limit: pick() aims at the true pose of the pot, which the simulator knows. A model does not find the pot in the
picture itself. The README says so next to any result. Tools(task, privileged=True) also returns the true state
of the pots in look(); that is a separate, privileged track.

agent/play.py connects any function that gets an observation and returns a tool call.
"""

import inspect
import math

from env import layout as L

POTS = [f"pot{k}" for k in range(L.LANES)]
PLACES = ["sun"] + [f"bench:{p}" for p in POTS] + [f"lane{k}" for k in range(1, L.LANES + 1)]
CAMERAS = ["robot_head", "player", "overview"]
AT = 0.03            # m: how close the base has to stand to a place for what is in front of it to count

TOOLS = [
    {"name": "look", "description": "Picture of a camera, robot_head (on the robot), player (fixed, over the lawn), or overview, and the numbers on the screen: "
                                    "time, sun in the bank and on the collector, cost of a plant, score, and for each lane the cells its attacker still has to walk to the house.",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": CAMERAS}}}},
    {"name": "go", "description": "Drive to a place: sun is the sun collector on the potting bench; bench:pot0 to bench:pot4 are the five places of the pots on the bench, "
                                  "south to north; lane1 to lane5 stand in front of the planter at the house end of each lane.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": PLACES}}, "required": ["place"]}},
    {"name": "press_sun", "description": "Push the button of the sun collector. The sun that has fallen on it goes into the bank. The robot has to stand at sun.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "pick", "description": "Reach for that pot, grip its carrier bar, lift it, and bring it in to carry. Says what the fingers feel.",
     "input_schema": {"type": "object", "properties": {"pot": {"type": "string", "enum": POTS}}, "required": ["pot"]}},
    {"name": "plant", "description": "Set what the hand holds into the cell of that lane and open the hand. The robot has to stand at that lane. "
                                     "A plant counts only if the bank holds its cost.",
     "input_schema": {"type": "object", "properties": {"lane": {"type": "integer", "minimum": 1, "maximum": L.LANES}}, "required": ["lane"]}},
    {"name": "release", "description": "Open the hand, wherever it is.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "wait", "description": "Stand still for some seconds, at most 30.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You control a wheeled robot with one arm on a backyard lawn of five lanes. One attacker walks down each lane toward "
    "the house. A shooter plant in the cell at the house end of a lane stops the attacker of that lane after {defeat:.1f} s "
    "of fire. A plant costs {cost} sun: press the sun collector to bank the sun that has fallen on it, pick a potted plant "
    "from the potting bench, and plant it in a lane. The level is lost as soon as one attacker reaches the house, and won "
    "when all five are defeated."
)


def places(lay=None):
    """The pose of the base at each place."""
    stands = L.all_stands(lay or L.plan(0))
    out = {"sun": stands["sun"]}
    for k, y in enumerate(L.POT_SLOTS):
        out[f"bench:pot{k}"] = L.stand_bench(y)
    for lane in range(1, L.LANES + 1):
        out[f"lane{lane}"] = stands[f"lane{lane}"]
    return out


class Tools:
    def __init__(self, task, camera=(720, 1280), privileged=False):
        self.task, self.sk, self.sim = task, task.skills, task.sim
        self.privileged = privileged
        self.camera = camera
        self.places = places(task.layout)
        self._renderer = None

    def instruction(self):
        g = self.task.game
        n = g.number
        return INSTRUCTION.format(defeat=n["hits_to_defeat"] * n["pea_every_s"], cost=n["plant_cost"])

    def _at(self, *names):
        """The place among `names` where the base stands now, or None."""
        x, y, yaw = self.sim.base_pose()
        for n in names:
            px, py, pyaw = self.places[n]
            if math.hypot(x - px, y - py) <= AT and abs((yaw - pyaw + math.pi) % (2 * math.pi) - math.pi) <= 0.05:
                return n
        return None

    def _fingers(self):
        """What the robot feels itself, as proprioception: whether the last command closed the hand, and how far the fingers stand apart."""
        from env.sim import GRIP_CLOSED

        return {"hand_closed": bool(self.sim.grip == GRIP_CLOSED), "finger_gap_mm": round(1000 * float(self.sim.gripper_width()), 1)}

    # --- tools ---
    def look(self, camera="robot_head"):
        import mujoco

        if camera not in CAMERAS:
            return {"error": f"no camera {camera}, only {', '.join(CAMERAS)}"}
        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.sim.model, *self.camera)
        r = self._renderer
        r.update_scene(self.sim.data, camera=camera)
        image = r.render()
        hud = self.task.hud()
        screen = {k: v for k, v in hud.items() if k != "holding"}
        if not self.privileged:
            return {"image": image, "camera": camera, **screen}
        pots = {n: {"pos": [round(float(v), 3) for v in self.sim.pot_pos(n)], "upright": round(float(self.sim.pot_up(n)), 3)} for n in self.sim.pots}
        return {"image": image, "camera": camera, "pots": pots, **screen}

    def go(self, place):
        if place not in self.places:
            return {"error": f"no place {place}"}
        self.sk.go(self.places[place])
        return {"done": self._at(place) is not None}

    def press_sun(self):
        if not self._at("sun"):
            return {"done": False, "said": "no sun collector in front of the robot"}
        self.sk.press(*L.SUN)
        return {"done": True}

    def pick(self, pot):
        """Grips the pot and lifts it. It aims with the true pose of the pot (the limit in the docstring above)."""
        if pot not in self.sim.pots:
            return {"error": f"no pot {pot}"}
        x, y, yaw = self.sim.base_pose()
        c = self.sim.pot_pos(pot)
        if math.hypot(c[0] - x, c[1] - y) > 1.2:
            return {"done": False, "said": f"{pot} is out of reach"}
        self.sk.pick(pot)
        self.sk.carry()
        felt = self._fingers()
        return {"done": True, "closed_on_something": bool(felt["finger_gap_mm"] > 10), **felt}

    def plant(self, lane):
        try:
            lane = int(lane)
        except (TypeError, ValueError):
            return {"error": f"no lane {lane}"}
        if not 1 <= lane <= L.LANES:
            return {"error": f"no lane {lane}"}
        if not self._at(f"lane{lane}"):
            return {"done": False, "said": f"the robot does not stand at lane {lane}"}
        cx, cy = L.CELL[lane - 1]
        self.sk.place(None, cx, cy, L.WORK_Z)
        return {"done": True, **self._fingers()}

    def release(self):
        self.sk.open()
        self.sk.tuck()
        return {"done": True}

    def wait(self, seconds):
        self.sk.wait(min(30.0, max(0.0, float(seconds))))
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

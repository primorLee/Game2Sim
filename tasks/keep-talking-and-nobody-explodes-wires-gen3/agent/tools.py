"""The way in for a model: a camera picture, the numbers that the bomb shows, and a few tools.

A robot-use agent plays the round through these tools, as a player plays with the hands in the game. Each tool
takes time in the simulation, and the countdown of the bomb runs while it acts. A tool says what a person would
notice, and never whether a wire was the right one. The agent has to read the wires and the serial plate itself.

    look(camera)          stands still for 1.5 s and returns the picture of a camera (robot_head or player, 720 x 1280
                          RGB) and what the bomb shows: the time left, the strikes, the disarmed modules, the wires
                          already cut, and the serial number once the robot has looked at the plate from the place
                          `serial`. The colours of the wires the model has to see in the picture
    go(place)             drives round the bench to a place: start, serial (the rear side, in front of the serial
                          plate), module1 .. module5 (in front of that module)
    pull(module, wire)    grips the plug tab of that wire and pulls it out of its sockets. wire counts from 1, from the
                          top of the module (its edge towards the middle of the bomb), among the wires that are there.
                          The robot has to stand at that module. Says what the fingers felt
    wait(seconds)         stands still, at most 30 s

`pull` aims with the true position of the named wire, in place of a detector on the picture. This is privileged
information for the controller, and a result has to say so. agent/play.py connects any function that gets an
observation and returns a tool call.
"""

import inspect
import math

import numpy as np

from env import layout as L

PLACES = ["start", "serial"] + [f"module{k + 1}" for k in range(len(L.MODULES))]
CAMERAS = ["robot_head", "player"]
AT = 0.03            # m: how close the base has to stand to a place to count as there

TOOLS = [
    {"name": "look", "description": "Stand still for 1.5 s and return the picture of a camera, robot_head (on the robot) or player "
                                    "(fixed, over the bench), and what the bomb shows: time left, strikes, disarmed modules, cut wires, "
                                    "and the serial number once the robot has looked at the plate from the place serial.",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": CAMERAS}}}},
    {"name": "go", "description": "Drive round the bench to a place: start, serial (rear side, in front of the serial plate), "
                                  "module1 to module5 (in front of that module; 1, 2, 3 at the front side, 4 and 5 at the rear side).",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": PLACES}}, "required": ["place"]}},
    {"name": "pull", "description": "Pull one wire out of its sockets, which cuts it. wire counts from 1 at the top of the module "
                                    "(its edge towards the middle of the bomb), among the wires that are there. The robot has to stand at that module.",
     "input_schema": {"type": "object", "properties": {"module": {"type": "integer", "minimum": 1, "maximum": 5},
                                                       "wire": {"type": "integer", "minimum": 1, "maximum": 6}},
                      "required": ["module", "wire"]}},
    {"name": "wait", "description": "Stand still for some seconds, at most 30.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You control a wheeled robot with one arm in a workshop. A bomb lies on the workbench, with a countdown of {countdown:.0f} s "
    "and five Wires modules. Defuse it with the rules of the Wires module of the Bomb Defusal Manual of Keep Talking and "
    "Nobody Explodes: in each module, cut (pull out) exactly the one wire that the rules name. Some rules depend on whether "
    "the last digit of the serial number is odd. The serial plate is on the rear edge of the casing. A wrong wire is a "
    "strike, and the bomb explodes at the third strike or at 0:00."
)


class Tools:
    SCREEN = ("time_left_s", "strikes", "strike_limit", "modules_disarmed", "cut", "serial")   # what the bomb shows

    def __init__(self, task, camera=(720, 1280)):
        self.task, self.sk, self.sim = task, task.skills, task.sim
        self.camera = camera
        self.places = L.all_stands()
        self._renderer = None

    def instruction(self):
        return INSTRUCTION.format(countdown=self.task.game.number["countdown_s"])

    def _at(self, *names):
        """The place among `names` where the base stands now, or None."""
        x, y, yaw = self.sim.base_pose()
        for n in names:
            px, py, pyaw = self.places[n]
            if math.hypot(x - px, y - py) <= AT and abs((yaw - pyaw + math.pi) % (2 * math.pi) - math.pi) <= 0.05:
                return n
        return None

    def screen(self):
        hud = self.task.hud()
        return {k: hud[k] for k in self.SCREEN}

    # --- tools ---
    def look(self, camera="robot_head"):
        import mujoco

        if camera not in CAMERAS:
            return {"error": f"no camera {camera}, only {', '.join(CAMERAS)}"}
        self.sk.look()
        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.sim.model, *self.camera)
        self._renderer.update_scene(self.sim.data, camera=camera)
        return {"image": self._renderer.render(), "camera": camera, **self.screen()}

    def go(self, place):
        if place not in self.places:
            return {"error": f"no place {place}"}
        self.sk.go(self.places[place])
        return {"done": self._at(place) is not None}

    def pull(self, module, wire):
        k = int(module) - 1
        if not 0 <= k < len(L.MODULES):
            return {"error": f"no module {module}"}
        if not self._at(f"module{k + 1}"):
            return {"done": False, "said": f"the robot does not stand at module {k + 1}"}
        positions = self.task.layout["modules"][k]["positions"]
        w = int(wire) - 1
        if not 0 <= w < len(positions):
            return {"done": False, "said": f"module {k + 1} has no wire {wire}"}
        closed = self.sk.pull(k, positions[w])
        return {"done": True, "closed_on_something": bool(closed), "finger_gap_mm": round(1000 * float(self.sim.gripper_width()), 1)}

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

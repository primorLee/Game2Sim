"""Tools for a model that plays the task, in the format of tool use of model APIs (a name, a description, a JSON schema).

What a tool answers is what a player would know: the picture of a camera, the screen of the game (the round clock,
the score, what is lit, the links, the gate, the sigil), and what the fingers feel (their gap). Never whether a spot
sees a receiver, or where the good spots are. The agent has to look and reason for itself.

    look(camera)                   a picture of "robot_head" (the camera on the mast of the base) or "overview" (the whole
                                   courtyard from above), and the screen
    go(x, y)                       drives the base so that its hand reaches the floor point (x, y), facing east, by the
                                   long way round the dividing wall. North of the wall only, or at the start places
    go_to(place)                   drives to a named place: "start", "connector:0", "connector:1" (where the two
                                   connectors stood at the start), "sigil" (in front of the gate)
    pick(item)                     reaches for the handle of a connector or for the sigil in front of the base, grips, and
                                   lifts. Says what the fingers feel
    place(x, y)                    sets the held connector down on the floor at (x, y) and lets go
    press_link(connector)          pushes the link button on the head of a standing connector, which links it
    wait(seconds)                  at most 30 s

`pick` and `press_link` aim with the true pose of the item, in place of a detector on the picture. This is privileged
information for the controller, and a result has to say so. The round clock runs while the tools act, not while the
agent thinks.
"""

import math
import os

import numpy as np

from env import layout as L

os.environ.setdefault("MUJOCO_GL", "egl")

TOOLS = [
    {"name": "look", "description": "A picture of a camera and the screen of the game: round clock, score, lit lenses, links, gate, sigil.",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": ["robot_head", "overview"]}}, "required": []}},
    {"name": "go", "description": "Drive so that the hand reaches the floor point (x, y) in metres, facing east (x points east, y north). "
                                  "The robot keeps room for a connector that it carries.",
     "input_schema": {"type": "object", "properties": {"x": {"type": "number"}, "y": {"type": "number"}}, "required": ["x", "y"]}},
    {"name": "go_to", "description": "Drive to a named place: start, connector:0, connector:1 (where the connectors stood at the start), sigil.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": ["start", "connector:0", "connector:1", "sigil"]}},
                      "required": ["place"]}},
    {"name": "pick", "description": "Reach for the handle of a connector, or the sigil, in front of the base, grip, and lift. Says the gap of the fingers in mm.",
     "input_schema": {"type": "object", "properties": {"item": {"type": "string", "enum": ["c0", "c1", "sigil"]}}, "required": ["item"]}},
    {"name": "place", "description": "Set the held connector down on the floor at (x, y) in metres, in front of the base, and let go.",
     "input_schema": {"type": "object", "properties": {"x": {"type": "number"}, "y": {"type": "number"}}, "required": ["x", "y"]}},
    {"name": "press_link", "description": "Push the link button on the head of a standing connector. It links to what it sees, as the rules say.",
     "input_schema": {"type": "object", "properties": {"connector": {"type": "string", "enum": ["c0", "c1"]}}, "required": ["connector"]}},
    {"name": "wait", "description": "Wait, at most 30 s.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You control a wheeled robot with one arm in a walled stone courtyard. A red emitter on the west side of the north half "
    "sends a beam. Two red receivers stand on the east side, behind a ruined block of stone. Two connectors (light relays on "
    "tripods) stand in the south half. A connector that stands on the floor and has its link button pressed takes the beam "
    "from a lit emitter or connector that it sees, and passes it to every receiver it sees. Stone stops beams. When both "
    "receivers are lit, the gate in the north wall opens, and the sigil behind it can be taken. A purple barrier in the "
    "doorway of the dividing wall makes the robot drop what it carries. Take the sigil before the round clock ends.")


class Tools:
    def __init__(self, task, camera=(720, 1280)):
        self.task, self.sim, self.sk = task, task.sim, task.skills
        self.camera = camera
        self._renderer = None

    def instruction(self):
        return INSTRUCTION

    def screen(self):
        return self.task.hud()

    def look(self, camera="robot_head"):
        import mujoco

        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.sim.model, *self.camera)
        opt = mujoco.MjvOption()
        opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
        self._renderer.update_scene(self.sim.data, camera=camera, scene_option=opt)
        return {"image": self._renderer.render().copy(), **self.screen()}

    def _fingers(self):
        return {"finger_gap_mm": round(1000 * float(self.sim.gripper_width()), 1), **self.screen()}

    def call(self, name, args):
        try:
            return getattr(self, "_" + name)(**args)
        except (TypeError, ValueError, KeyError) as e:
            return {"error": str(e), **self.screen()}

    def _look(self, camera="robot_head"):
        return self.look(camera)

    def _carrying(self):
        return bool(self.task.game.holding)

    def _go(self, x, y):
        pose = L.stand_for(float(x), float(y), 0.0)
        way = L.route(self.task.layout, tuple(self.sim.base_goal), pose, carrying=self._carrying(),
                      avoid=[tuple(self.sim.item_pos(n)[:2]) for n in self.task.names if n not in self.task.game.holding
                             and math.hypot(*(self.sim.item_pos(n)[:2] - np.array([x, y]))) > 0.3])
        if way is None:
            return {"error": "no way there for the base", **self.screen()}
        self.sk.drive(way)
        return {"done": True, **self.screen()}

    def _go_to(self, place):
        st = L.stands(self.task.layout)
        key = {"start": "start", "connector:0": "pick:0", "connector:1": "pick:1", "sigil": "sigil"}[place]
        self.sk.go(st[key], carrying=self._carrying(), avoid=[n for n in self.task.names if n not in self.task.game.holding
                                                              and not (place == f"connector:{n[1:]}")])
        return {"done": True, **self.screen()}

    def _pick(self, item):
        if item not in self.sim.items:
            raise ValueError(f"no item {item}")
        self.sk.pick(item, lift=0.08 if item == "sigil" else 0.10)
        return self._fingers()

    def _place(self, x, y):
        self.sk.place(float(x), float(y))
        self.sk.tuck()
        return self._fingers()

    def _press_link(self, connector):
        if connector not in self.task.names:
            raise ValueError(f"no connector {connector}")
        self.sk.press_link(connector)
        return {"done": True, **self.screen()}

    def _wait(self, seconds):
        self.sk.wait(max(0.0, min(30.0, float(seconds))))
        return {"done": True, **self.screen()}

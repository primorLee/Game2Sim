"""The way in for a model: pictures and the numbers of the screen come out, and tools go in.

    from env.interface import Session
    play = Session(seed=300)
    play.look()                          # clock, gems, pose and last result of each robot, and four kinds of cameras
    play.point("level", 412, 305)        # the place in the room that a pixel shows, in m
    play.start("red", "go_to_work", x=-3.6, y=0.9)
    play.start("blue", "drive", x=-0.8, y=0.1, heading=0.0)
    play.wait(20)                        # until a robot is done, or for 20 s

The level stands still while the model thinks. Nothing here tells whether the fingers hold something, whether a button is
down, or how wide the gate stands open. The model has to look at the pictures for that, like a player.
"""

import math

import mujoco
import numpy as np

from env import layout as lay
from env.robot import CONTROL_S
from env.rules import Game
from env.world import World

WIDE, HIGH = 1280, 720
CAMERAS = ["level", "gate"] + [f"{colour}/{name}" for colour in lay.COLOURS for name in ("front", "wrist")]

TOOLS = {
    "drive": "x, y, heading. Drives inside one room around what stands there. Not through the gate",
    "drive_straight": "x, y, heading. Drives in a straight line and avoids nothing. For the gate",
    "go_to_work": "x, y. Drives to where the hand reaches this place, and faces it along a wall of the room",
    "grasp": "Closes the fingers around what stands 0.58 m in front of the middle of the robot on a pedestal, and lifts it",
    "stow": "Puts what the fingers hold into the bin of this robot",
    "press": "Pushes down the button 0.58 m in front of the middle of the robot, and stays on it",
    "let_go": "Takes the hand off the button",
}
BRIEFING = """Two robots, red and blue, start in the room on the left. Collect all gems and get both robots out.
- A robot collects gems of its own color only, in its own bin. There is one in each room for each robot.
- The gate between the rooms opens while somebody holds one of the two yellow buttons, and starts to close when nobody does.
  There is one button in each room.
- The exit is the square of a robot's color in the room on the right. It takes a robot that has both gems and stands still
  on it, and the robot does not come back.
- You lose the level if a robot keeps the closing gate from closing, lifts a gem of the other color, or throws a gem."""


class Session:
    def __init__(self, seed=None, rules_off=(), level=None):
        """Starts a level of its own, or takes the running level that run() hands to a policy."""
        self.level = level or World(lay.layout_of(seed), Game(rules_off))
        self.game = self.level.game
        self.tasks = dict.fromkeys(lay.COLOURS)
        self.said = dict.fromkeys(lay.COLOURS, "ready")
        self._view = None

    def look(self, pictures=True):
        out = {"seconds": round(self.game.seconds, 1), "gems": {c: len(self.game.gems[c]) for c in lay.COLOURS}, "over": self.game.over, "completed": self.game.completed,
               "robots": {c: {"pose": [round(v, 2) for v in self.level.base_of(c)], "busy": self.tasks[c] is not None, "last": self.said[c]} for c in lay.COLOURS}}
        if pictures:
            out["pictures"] = {name: self.picture(name) for name in CAMERAS}
        return out

    def picture(self, camera):
        """An array of 720 x 1280 x 3 bytes. Needs the surfaces from look/get_textures.py. look/view.py says how it is drawn."""
        if self._view is None:
            from look.view import View

            self._view = View(self.level.plan, WIDE, HIGH)
        return self._view.picture(self.level.data.qpos, camera)

    def point(self, camera, u, v):
        """The place that the pixel (u, v) shows, from the upper left corner, as x, y, z in m. None if nothing is there.

        It looks at the simple shapes of the simulation. What the picture shows can differ from them by some cm, and the ruins outside the walls count as ground."""
        camera = self.level.model.camera(camera).id
        slope = math.tan(math.radians(self.level.model.cam_fovy[camera]) / 2)
        ray = np.array([(2 * (u + 0.5) / WIDE - 1) * slope * WIDE / HIGH, (1 - 2 * (v + 0.5) / HIGH) * slope, -1.0])
        ray = self.level.data.cam_xmat[camera].reshape(3, 3) @ (ray / np.linalg.norm(ray))
        begin, hit = self.level.data.cam_xpos[camera], np.zeros(1, np.int32)
        far = mujoco.mj_ray(self.level.model, self.level.data, begin, ray, np.array([1, 1, 1, 0, 0, 0], np.uint8), 1, self.level.model.cam_bodyid[camera], hit)
        return None if far < 0 else [round(float(p), 3) for p in begin + far * ray]

    def start(self, robot, tool, **words):
        """Starts a tool and returns at once. A robot does one thing at a time."""
        if tool not in TOOLS or robot not in self.tasks:
            raise ValueError(f"the robots are {', '.join(self.tasks)}, and the tools are {', '.join(TOOLS)}")
        if self.tasks[robot] is not None:
            return "refused: this robot is still busy"
        body = self.level.robots[robot]
        if tool in ("drive", "drive_straight"):
            move = (body.drive if tool == "drive" else body.straight)((words["x"], words["y"]), words["heading"])
        elif tool == "go_to_work":
            here = self.level.base_of(robot)
            stands = [lay.stand_for((words["x"], words["y"], k * math.pi / 2)) for k in range(4)]
            stands = [s for s in stands if lay.free(self.level.plan, s[0], s[1], clear=lay.ROBOT_R) and s[0] * here[0] > 0]
            if not stands:
                return "refused: there is no free place to stand for this"
            x, y, heading = min(stands, key=lambda s: math.dist(s[:2], here[:2]))
            move = body.drive((x, y), heading)
        else:
            move = getattr(body, tool)()
        body.doing = "driving" if "drive" in tool or tool == "go_to_work" else body.doing
        self.tasks[robot] = (tool, move)
        self.said[robot] = f"{tool}: started"
        return "started"

    def wait(self, seconds):
        """Lets the level run until a robot is done with its tool, and for `seconds` at most. Returns look() without pictures."""
        for _ in range(round(min(seconds, 60) / CONTROL_S)):
            done = False
            for robot, task in self.tasks.items():
                if task is not None:
                    try:
                        next(task[1])
                    except StopIteration as end:
                        self.tasks[robot], done = None, True
                        self.said[robot] = f"{task[0]}: " + ("the movement is complete" if end.value else "gave up, it did not get there")
            self.level.step()
            if done or self.game.over:
                break
        return self.look(pictures=False)

"""The way in for a model: pictures and the numbers that the game shows come out, and tools go in.

    from interface import Session
    play = Session(seed=1000)
    seen = play.look()                    # the time, whether the robot is busy, its last result, and two pictures
    place = play.point("above", 300, 410) # the place that a pixel shows, in m
    play.start("lay", x=place[0], y=place[1], column=2, row=1, quarter_turns=1)
    play.wait(30)                         # until the robot is done, or for 30 s

The table stands still while the model thinks. Nothing here tells the kind of a piece, the number of a car, or the length of a way. The model has to
read them in the pictures, like a player. The file lies outside env/, because no trial needs it.
"""

import math

import mujoco
import numpy as np

from env import layout as lay
from env.robot import CONTROL_S, RobotFailed
from env.rules import NUMBERS, Game
from env.track import COLUMNS
from env.world import World

WIDE, HIGH = 1280, 720
CAMERAS = {"above": "above", "hand": "robot/wrist"}
NEAR = 0.045  # m, a place belongs to a piece whose middle is this near

TOOLS = {
    "lay": "x, y, column, row, quarter_turns. Takes the piece of track at this place by its house, turns it counterclockwise by so many quarter turns as seen from above (0 to 3), and lays it into a cell. It may lie in the tray or in another cell",
    "put_back": "x, y. Takes the piece of track at this place and puts it into an empty place of the tray",
    "rest": "Lifts the hand and moves it away from the board, so that the camera above sees more",
    "pull_lever": "Starts all cars at once. This works only once, and nothing may be touched afterwards",
}


def briefing(plan):
    low, high = plan["rows"]
    return "\n".join([
        f"A model railway has {NUMBERS['cars'][1]} cars with numbers, and an engine that waits in the station. Lay track so that every car reaches the engine, in the order of the numbers: car 1 first, then car 2, then car 3.",
        "All cars start at the same moment when the lever is pulled, and run equally fast. So the order depends on how long the way of each car is. A straight piece is 80 mm long, and a curve 63 mm.",
        "A car stands on a fixed straight piece and leaves it on the side away from the red buffer.",
        f"The board has {COLUMNS} columns and {high - low} rows of cells. Column 0 is the farthest from the station, and row 0 the nearest to the robot. Ponds and the cells of the cars are taken"
        + (". So are the cells where dark track lies from the start. That track stays, and does not count." if plan["fixed"] else "."),
        f"The tray holds straight pieces, curves, and switches. In a switch, a curve joins a straight piece, and cars may come from both. No more than {plan['most']} pieces may lie on the board, each of them in a cell.",
        "The round is lost when a car arrives out of order, when two cars run into each other, when a car leaves the track or stops, or when the robot touches or pushes a car, or a piece of track while the cars run.",
        f"You have {NUMBERS['longest_round'][1]:.0f} s. Time stands still while you think.",
    ])


class Session:
    def __init__(self, seed=None, rules_off=(), level=None):
        """Starts a level of its own, or takes the running level that run() hands to a policy."""
        if level is None:
            plan = lay.layout_of(seed)
            level = World(plan, Game(rules_off, plan["most"]))
        self.level = level
        self.game, self.task, self.said, self._view = self.level.game, None, "ready", None
        self.briefing = briefing(self.level.plan)

    def look(self, pictures=True):
        out = {"seconds_left": math.ceil(self.game.number["longest_round"] - self.game.seconds), "over": self.game.over, "completed": self.game.completed,
               "ended_by": self.game.events[-1]["event"] if self.game.over else None, "robot": {"busy": self.task is not None, "last": self.said}}
        if pictures:
            out["pictures"] = {name: self.picture(name) for name in CAMERAS}
        return out

    def picture(self, camera):
        """An array of 720 x 1280 x 3 bytes. Needs Python 3.12 and the files from look/get_assets.py. look/view.py says how it is drawn."""
        if self._view is None:
            from look.view import View

            self._view = View(self.level.plan, WIDE, HIGH)
        return self._view.picture(self.level.data.qpos, CAMERAS[camera])

    def point(self, camera, u, v):
        """The place that the pixel (u, v) shows, from the upper left corner, as x, y, z in m. None if nothing is there. It looks at the simple
        shapes of the simulation. What the picture shows can differ from them by some mm."""
        camera = self.level.model.camera(CAMERAS[camera]).id
        slope = math.tan(math.radians(self.level.model.cam_fovy[camera]) / 2)
        ray = np.array([(2 * (u + 0.5) / WIDE - 1) * slope * WIDE / HIGH, (1 - 2 * (v + 0.5) / HIGH) * slope, -1.0])
        ray = self.level.data.cam_xmat[camera].reshape(3, 3) @ (ray / np.linalg.norm(ray))
        begin, hit = self.level.data.cam_xpos[camera], np.zeros(1, np.int32)
        far = mujoco.mj_ray(self.level.model, self.level.data, begin, ray, None, 1, int(self.level.model.cam_bodyid[camera]) or -1, hit)  # not the hand that carries the camera. The one above hangs in the world, and the world is what it sees
        return None if far < 0 else [round(float(p), 4) for p in begin + far * ray]

    def _piece_at(self, words):
        place = float(words["x"]), float(words["y"])
        near = min(self.level.pieces, key=lambda k: math.dist(self.level.pose_of(f"piece {k}")[:2], place))
        return near if math.dist(self.level.pose_of(f"piece {near}")[:2], place) < NEAR else None

    def start(self, tool, **words):
        """Starts a tool and returns at once. The robot does one thing at a time."""
        if tool not in TOOLS:
            raise ValueError(f"the tools are {', '.join(TOOLS)}")
        if self.task is not None:
            return "refused: the robot is still busy"
        robot, needs = self.level.robot, {"lay": ("x", "y", "column", "row", "quarter_turns"), "put_back": ("x", "y")}.get(tool, ())
        try:
            fine = all(math.isfinite(float(words[word])) and (word in ("x", "y") or float(words[word]) == int(words[word])) for word in needs)
        except (KeyError, TypeError, ValueError):
            fine = False
        if not fine:
            return f"refused: {tool} needs {', '.join(needs)} as numbers, and whole ones for cells and turns"
        if tool in ("lay", "put_back"):
            number = self._piece_at(words)
            if number is None:
                return "refused: no piece of track lies there"
            angle = self.level.pose_of(f"piece {number}")[3]
            square = round(angle / (math.pi / 2)) * math.pi / 2
            if tool == "lay":
                column, row = int(words["column"]), int(words["row"])
                low, high = self.level.plan["rows"]
                row += low  # row 0 is the one nearest to the robot, on every board
                if not (0 <= column < COLUMNS and low <= row < high):
                    return f"refused: there are columns 0 to {COLUMNS - 1} and rows 0 to {high - low - 1}"
                goal, to = square + int(words["quarter_turns"]) % 4 * math.pi / 2, lay.cell_at(column, row)
                taken = {tuple(start[:2]) for start in self.level.plan["starts"]} | {tuple(rock) for rock in self.level.plan["rocks"]} | {tuple(track[:2]) for track in self.level.plan["fixed"]}
                if (column, row) in taken or any(k != number and math.dist(self.level.pose_of(f"piece {k}")[:2], to) < 0.06 for k in self.level.pieces):
                    return "refused: this cell is taken"
            else:
                lie = [self.level.pose_of(f"piece {k}")[:2] for k in self.level.pieces]
                free = [slot for slot in lay.TRAY if all(math.dist(slot, place) > 0.06 for place in lie)]
                if not free:
                    return "refused: the tray is full"
                goal, to = square, free[0]
            same = self.level.plan["tray"][number][0] == "straight" and tool == "lay"  # a straight piece is the same after half a turn
            move = robot.carry(number, *to, [goal, goal + math.pi] if same else [goal])
            try:
                next(move)  # finds out at once if the wrist can turn that far
            except ValueError as fault:
                return f"refused: {fault}. Lay the piece with a part of the turn first, and then once more"
        else:
            move = getattr(robot, tool)()
        self.task, self.said = (tool, move), f"{tool}: started"
        return "started"

    def wait(self, seconds):
        """Lets the table run until the robot is done with its tool, and for `seconds` at most. Returns look() without pictures."""
        for _ in range(round(min(seconds, 60) / CONTROL_S)):
            if self.game.over:
                break
            done = False
            if self.task is not None:
                try:
                    next(self.task[1])
                except StopIteration:
                    self.said, self.task, done = f"{self.task[0]}: the movement is complete", None, True
                except RobotFailed as fault:
                    self.said, self.task, done = f"{self.task[0]}: failed, {fault}", None, True
                    self.game.end("robot_failed", reason=str(fault))
            self.level.step()
            if done:
                break
        return self.look(pictures=False)

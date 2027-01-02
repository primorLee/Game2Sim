"""What a model gets: three pictures, the numbers on the screen of the game, and tools that take time and can fail.

A tool never uses a true position. It gets a point in a picture, measures how far away that point is, as a depth
camera does, and moves there. It does not say whether a panel was taken or a blow repaired anything. The model has to look.
"""

import math

import numpy as np

from env import robot
from env.layout import AHEAD, BACK, CLEAT, CLEAT_OFF, DOCK, HOLD, HOME_Y, LANE, LEDGE, LEDGE_DEEP, OFF_WALL, PANEL, PANEL_HIGH, SET_Y, SHELF, SHELF_FAR, WALL_Y, YARD
from env.robot import ACCEL, DECK, SLOTS, SPEED, STAND_HIGH
from env.world import EAST, PLAY, SOUTH, Over

WIDTH, HEIGHT = 1280, 720
CAMERAS = ("yard", "head", "hand")
POINT = {"picture": {"type": "string", "enum": list(CAMERAS), "description": "The picture in which you point"},
         "x": {"type": "number", "description": f"Pixels from the left edge, 0 to {WIDTH}"},
         "y": {"type": "number", "description": f"Pixels from the top edge, 0 to {HEIGHT}"}}


def tool(name, text, properties, required=None):
    return {"name": name, "description": text, "input_schema": {
        "type": "object", "properties": properties, "required": list(properties) if required is None else required, "additionalProperties": False}}


TOOLS = [
    tool("look", "Take new pictures. The evening goes on for half a second.", {}),
    tool("load_wood", "With a free gripper: drive to the wooden panel you point at on the chest, lift it, and put it into a free place on the robot.", POINT),
    tool("set_panel", "With a free gripper and a panel on the robot: drive to the hole in the wall you point at, best at the ledge under it, take a panel from the robot, and set it onto that ledge in front of the hole.", POINT),
    tool("take_hammer", "Take the hammer from its holder on the robot into the gripper. The gripper has to be empty.", {}),
    tool("put_hammer_back", "Put the hammer back into its holder, so that the gripper is free.", {}),
    tool("strike", "With the hammer in the gripper: drive to the hole in the wall you point at, best at the ledge under it, and strike once what is there: the panel on the ledge, or the bare ledge.", POINT),
    tool("strike_again", "Strike once more at the block at which the robot stands after `strike` or `set_panel`.", {}),
    tool("open_gripper", "Open the gripper where it is. What it holds falls down.", {}),
    tool("drive", "Drive straight ahead, or back with a negative distance, without looking for a way.", {"meters": {"type": "number", "minimum": -2, "maximum": 2}}),
    tool("turn", "Turn on the spot, to the left with a positive angle.", {"degrees": {"type": "number", "minimum": -180, "maximum": 180}}),
    tool("wait", "Let time pass.", {"seconds": {"type": "number", "minimum": 0, "maximum": 30}}),
]


def clock(t, end):
    minutes = int(18 * 60 + 240 * min(t / end, 1)) if end else 18 * 60
    return f"{minutes // 60}:{minutes % 60:02d}"


def instructions(world):
    """All numbers come from the rules, so that they stay right after a change."""
    n, g = world.game.number, world.game
    return (f"You are a robot in the yard of a house, on the evening of day 7. At 22:00 the horde of the Blood Moon comes. That is {n['moon_seconds']:g} seconds from now, and then the level ends. "
            f"{len(g.missing)} blocks of the wooden wall in the north are damaged: each has a hole in it, and under the hole a ledge with a steel plate. "
            "To repair a block, set a wooden panel onto its ledge, and drive the panel flat against the wall with the hammer, under the two clips above it, so that it closes the hole. "
            f"A blow of the hammer on a panel on its ledge repairs up to {n['repair_points']:g} points of the block, which has {n['block_points']:g} when it is whole. Some blocks need two blows. "
            "A blow on a ledge without a panel repairs nothing, and a block counts as whole only when its panel is driven home. "
            f"The wood stands as {len(world.wood)} panels on a chest in the yard, and the robot has {len(SLOTS)} places for panels. Every drive costs time. "
            "Your gripper holds one thing at a time, so put the hammer back before you load wood or set a panel. "
            "You win when all blocks are whole before 22:00. "
            "The picture `yard` shows the whole yard from the roof of the house, `head` is the camera on your mast, which looks ahead, and `hand` is the camera at your gripper. "
            "A tool does not tell you whether it worked, so look at the next pictures and at the numbers. The evening stands still while you think.")


class Session:
    def __init__(self, world, pictures=True):
        self.world, self.pictures, self.stage, self.calls = world, pictures, None, 0
        self.hammer = False  # whether the robot took the hammer last, as far as it knows from its own moves
        self.at_block = None  # the middle of the hole at which it stands, ready to strike

    # --- what the model gets ------------------------------------------------
    def answer(self, text=""):
        """Nothing in here tells which block is whole, or whether the grip holds. The wood is what the backpack shows in the game."""
        w, g, end = self.world, self.world.game, self.world.game.number["moon_seconds"]
        x, y = w.d.body("base").xpos[:2]
        data = {"clock": clock(g.seconds, end), "seconds_left": round(max(0.0, end - g.seconds), 1), "points_repaired": g.score, "wood_on_robot": len(g.wood),
                "robot": {"x_m": round(float(x), 2), "y_m": round(float(y), 2), "heading_deg": round(math.degrees(w.d.qpos[w.q["yaw"]]) % 360, 1)},
                "over": g.over}
        return {"text": text, "data": data, "pictures": self.look() if self.pictures else {}}

    def look(self):
        """PNG files, as bytes."""
        import io

        from PIL import Image

        from env.real import Stage
        if self.stage is None:
            self.stage = Stage(self.world)
        out = {}
        for name in CAMERAS:
            file = io.BytesIO()
            Image.fromarray(self.stage.picture(name, WIDTH, HEIGHT)).save(file, "PNG")
            out[name] = file.getvalue()
        return out

    # --- from a picture to the world ----------------------------------------
    def ray(self, picture, x, y):
        cam = self.world.d.camera(picture)
        scale = 2 * math.tan(math.radians(self.world.m.camera(picture).fovy[0]) / 2) / HEIGHT
        v = np.array([(x - WIDTH / 2) * scale, (HEIGHT / 2 - y) * scale, -1.0])
        return cam.xpos.copy(), cam.xmat.reshape(3, 3) @ (v / np.linalg.norm(v))

    def hit(self, eye, v):
        """The first solid thing on a ray, and whether it is part of the robot or lies on it."""
        import mujoco
        w, found = self.world, np.zeros(1, dtype=np.int32)
        far = mujoco.mj_ray(w.m, w.d, eye, v, np.array([1, 1, 0, 1, 1, 1], dtype=np.uint8), 1, -1, found)
        if far < 0:
            return None, False
        body = w.body_of[int(found[0])]
        return eye + far * v, body in w.mine or body == w.hammer

    def point(self, picture, x, y):
        if picture not in CAMERAS:
            raise ValueError(f"there is no picture {picture!r}, only {', '.join(CAMERAS)}")
        if not (0 <= x <= WIDTH and 0 <= y <= HEIGHT):
            raise ValueError("this point is outside the picture")
        p, own = self.hit(*self.ray(picture, x, y))
        if own:
            raise ValueError("you point at the robot itself or at its hammer")
        west, east, south, north = YARD
        if p is None or not (west < p[0] < east and south < p[1] < north + .01):
            raise ValueError("this point is outside the yard")
        return p

    def seen(self, picture, places, fits):
        """Measures in the same picture what lies at these places, and returns the ones that fit."""
        eye, out = self.world.d.camera(picture).xpos.copy(), []
        for place in places:
            v = np.array(place) - eye
            q, own = self.hit(eye, v / np.linalg.norm(v))
            if q is not None and not own and fits(q):
                out.append(q)
        return np.array(out)

    def bundle(self, picture, p):
        """The middle of the cleat of the panel at a point on the chest, or nothing. Measured at the top edges of the planks, which stand side by side and run from north to south."""
        top = SHELF + 2 * PANEL[2]
        found = self.seen(picture, [(p[0] + dx, p[1] + dy, top) for dx in np.arange(-.07, .0701, .004) for dy in np.arange(-.44, .4401, .02)], lambda q: abs(q[2] - top) < .004)
        if len(found) < 8:
            return None
        middle = (found[:, 1].min() + found[:, 1].max()) / 2
        if abs(found[:, 1].max() - found[:, 1].min() - 2 * PANEL[0]) > .05:
            return None
        xs = np.sort(found[np.abs(found[:, 1] - middle) > .05][:, 0])  # away from the cleats only the planks are left
        groups = np.split(xs, np.where(np.diff(xs) > .02)[0] + 1)
        centers = [(g[0] + g[-1]) / 2 for g in groups if g[-1] - g[0] < .03 and len(g) > 3]
        if not centers:
            return None
        planks = min(centers, key=lambda x: min(abs(x - p[0]), abs(x - CLEAT_OFF - p[0])))
        return float(planks - CLEAT_OFF), float(middle)

    def ledge(self, picture, p):
        """The middle of the ledge nearest to a point at the wall, measured along its front edge, or nothing."""
        wide, y = 2 * (PANEL[0] + PLAY + .006), WALL_Y - LEDGE_DEEP + .004
        found = self.seen(picture, [(p[0] + dx, y, LEDGE) for dx in np.arange(-.75, .7501, .005)], lambda q: abs(q[1] - y) < .006 and -.006 < q[2] - LEDGE < .030)
        if not len(found):
            return None
        xs = np.sort(found[:, 0])
        groups = np.split(xs, np.where(np.diff(xs) > .03)[0] + 1)
        group = min(groups, key=lambda g: abs((g[0] + g[-1]) / 2 - p[0]))
        if abs(group[-1] - group[0] - wide) > .03:
            return None
        return float(group[0] + group[-1]) / 2

    def face(self, middle):
        """Looks at the wall over a ledge with a depth measurement, level and as high as the hammer strikes. Returns where the front of the panel's cleat is, or nothing if the ledge is bare."""
        q, _ = self.hit(np.array([middle, WALL_Y - .30, PANEL_HIGH]), np.array([0, 1.0, 0]))
        return float(q[1]) if q is not None and q[1] < WALL_Y - .03 else None

    def places(self):
        """Looks down on each place for wood with a depth measurement, and says which ones hold a panel."""
        w = self.world
        base, turn = w.d.xpos[w.base], w.d.xmat[w.base].reshape(3, 3)
        out = []
        for x, y in SLOTS:
            q, _ = self.hit(base + turn @ np.array([x + .07, y + CLEAT_OFF, DECK + .40]), np.array([0, 0, -1.0]))
            out.append(q is not None and q[2] > DECK + .15)
        return out

    # --- the tools ------------------------------------------------------------
    def call(self, name, arguments=None):
        """Plays one tool, and returns what the model sees next. A wrong argument costs no time."""
        given = {one["name"]: one["input_schema"] for one in TOOLS}
        arguments = dict(arguments or {})
        if self.world.game.over:
            return self.answer("The evening is over.")
        if name not in given:
            return self.answer(f"There is no tool {name!r}.")
        wanted = given[name]["properties"]
        if set(arguments) != set(wanted):
            return self.answer(f"{name} needs {', '.join(wanted) or 'no arguments'}.")
        for key, rule in wanted.items():
            value = arguments[key]
            if rule["type"] == "number":
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                    return self.answer(f"{key} has to be a number.")
                if not rule.get("minimum", -math.inf) <= value <= rule.get("maximum", math.inf):
                    return self.answer(f"{key} has to be from {rule['minimum']} to {rule['maximum']}.")
        self.calls += 1
        try:
            return self.answer(getattr(self, "do_" + name)(**arguments) or "Done.")
        except ValueError as wrong:
            return self.answer(f"Nothing happened: {wrong}.")
        except Over:
            return self.answer("The wall is whole. You win." if self.world.game.completed else "The evening is over.")

    def do_look(self):
        self.world.wait(0.5)

    def do_wait(self, seconds):
        self.world.wait(seconds)

    def needs(self, hammer):
        """A tool for the hammer does not start without it, and one for the free gripper not with it."""
        if hammer and not self.hammer:
            raise ValueError("the gripper does not hold the hammer, so take it first")
        if self.hammer and not hammer:
            raise ValueError("the gripper holds the hammer, so put it back first")

    def do_load_wood(self, picture, x, y):
        self.needs(hammer=False)
        w, found = self.world, self.bundle(picture, self.point(picture, x, y))
        if found is None:
            return "The camera finds no panel on the chest there."
        place = next((k for k, full in enumerate(self.places()) if not full), None)
        if place is None:
            return "All places for wood on the robot are taken."
        self.at_block = None
        w.grip(False)
        stand = (found[0], found[1] + SHELF_FAR)
        if getattr(w, "docked", None) and abs(w.at()[1] - stand[1]) < .03 and abs(w.ref["yaw"] - SOUTH) < .01:
            w.glide({"x": stand[0] - w.origin[0]}, SPEED, ACCEL)  # along the chest to the next panel
            w.docked = (stand[0], stand[1] + DOCK)
        else:
            w.dock(stand, (stand[0], stand[1] + DOCK), SOUTH)
        w.pick(SHELF_FAR, 0.0, SHELF + PANEL[2] + HOLD, robot.along(SLOTS[place][1]))
        w.place(*SLOTS[place], STAND_HIGH)
        w.home()

    def block(self, picture, x, y):
        p = self.point(picture, x, y)
        if p[1] < WALL_Y - 1.0:
            raise ValueError("this point is not at the wall")
        return self.ledge(picture, p)

    def do_set_panel(self, picture, x, y):
        self.needs(hammer=False)
        w, middle = self.world, self.block(picture, x, y)
        if middle is None:
            return "The camera finds no ledge at the wall there."
        stand = (middle - BACK, WALL_Y - OFF_WALL)
        w.undock()  # out in the yard the hand has room over the places on the left
        w.drive(stand[0], stand[1] - LANE, EAST)
        place = max((k for k, full in enumerate(self.places()) if full), default=None)  # the outer ones first
        if place is None:
            return "There is no panel on the robot."
        w.grip(False)
        w.pick(*SLOTS[place], STAND_HIGH, robot.along(SLOTS[place][1]))
        w.home()
        w.glide({"x": stand[0] + AHEAD - w.origin[0], "y": stand[1] - w.origin[1]}, SPEED, ACCEL)
        w.docked = (stand[0], stand[1] - LANE)
        w.place(BACK - AHEAD, OFF_WALL - (WALL_Y - SET_Y) - CLEAT_OFF, PANEL_HIGH + HOLD)
        w.home()
        w.glide({"x": stand[0] - w.origin[0]}, SPEED, ACCEL)
        self.at_block = middle

    def do_take_hammer(self):
        self.needs(hammer=False)
        self.hammer = True
        self.world.grip(False)
        self.world.take_hammer()

    def do_put_hammer_back(self):
        self.needs(hammer=True)
        self.hammer = False
        self.world.stow_hammer()

    def blow(self):
        """Strikes what the depth measurement finds on the ledge. A panel that is not home yet is driven as far as the wall."""
        w, face, home = self.world, self.face(self.at_block), HOME_Y - CLEAT_OFF - CLEAT[1]
        bare = WALL_Y - LEDGE_DEEP
        high = PANEL_HIGH if face is not None else LEDGE - .035
        face, last = (face, max(face, home)) if face is not None else (bare, bare)
        first, last = robot.meet(OFF_WALL - (WALL_Y - face)), robot.meet(OFF_WALL - (WALL_Y - last))
        w.ready(first, high)
        w.wait(0.2)
        w.blow(first, last, last == first and high < PANEL_HIGH)
        w.wait(0.3)

    def do_strike(self, picture, x, y):
        self.needs(hammer=True)
        w, middle = self.world, self.block(picture, x, y)
        if middle is None:
            return "The camera finds no ledge at the wall there."
        stand = (middle - BACK, WALL_Y - OFF_WALL)
        before = (stand[0], stand[1] - LANE)
        if getattr(w, "docked", None) and abs(w.at()[1] - stand[1]) < .01 and abs(w.ref["yaw"] - EAST) < .01:
            w.glide({"x": stand[0] - w.origin[0]}, SPEED, ACCEL)  # along the wall to the next block
            w.docked = before
        else:
            w.dock(stand, before, EAST)
        self.at_block = middle
        self.blow()

    def do_strike_again(self):
        self.needs(hammer=True)
        if self.at_block is None:
            raise ValueError("the robot does not stand at a block, so point at one with strike first")
        self.blow()

    def do_open_gripper(self):
        self.hammer = False
        self.world.grip(False)

    def do_drive(self, meters):
        w, yaw = self.world, self.world.ref["yaw"]
        self.at_block, w.docked = None, None
        w.glide({"x": w.ref["x"] + meters * math.cos(yaw), "y": w.ref["y"] + meters * math.sin(yaw)}, SPEED, ACCEL)
        w.wait(0.3)

    def do_turn(self, degrees):
        self.at_block, self.world.docked = None, None
        self.world.turn(self.world.ref["yaw"] + math.radians(degrees))
        self.world.wait(0.3)

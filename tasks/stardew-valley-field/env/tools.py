"""What a model gets: three pictures, the numbers on the screen of the game, and tools that take time and can fail.

A tool never uses a true position. It gets a point in a picture, measures how far away that point is, as a depth
camera does, and moves there. It does not say whether the grip holds. The model has to look.
"""

import math

import numpy as np

from env.layout import ACCEL, BIN, BIN_BACK, FENCE, LANES, SPEED, STAND
from env.look import clock
from env.world import SET, SOIL, STEM, DayOver

WIDTH, HEIGHT = 1280, 720
CAMERAS = ("farm", "head", "hand")
POINT = {"picture": {"type": "string", "enum": list(CAMERAS), "description": "The picture in which you point"},
         "x": {"type": "number", "description": f"Pixels from the left edge, 0 to {WIDTH}"},
         "y": {"type": "number", "description": f"Pixels from the top edge, 0 to {HEIGHT}"}}


def tool(name, text, properties, required=None):
    return {"name": name, "description": text, "input_schema": {
        "type": "object", "properties": properties, "required": list(properties) if required is None else required, "additionalProperties": False}}


TOOLS = [
    tool("look", "Take new pictures. The day goes on for half a second.", {}),
    tool("walk", "Drive along the lanes between the plots to a point on the ground.", POINT),
    tool("take_can", "Take the watering can from its holder on the robot into the gripper. The gripper has to be empty.", {}),
    tool("put_can_back", "Put the watering can back on its holder, so that the gripper is free.", {}),
    tool("press_pump", "With the can in the gripper: drive to the pump you point at, best at its red button, set the can down under the spout, push the button, and take the can again. This fills the can.", POINT),
    tool("water", "With the can in the gripper: drive to the plot you point at, and tilt the can over it once. This uses one of the 3 charges of the can.", POINT),
    tool("pick", "With a free gripper: drive to the plant you point at, best at the middle of its stem, close the gripper around its stem, and lift.", POINT),
    tool("drop", "Drive to the shipping bin you point at, lift what you hold over its wall, lower it at that point, and open the gripper. Point at the floor inside the bin, not at its walls.", POINT),
    tool("open_gripper", "Open the gripper where it is. What it holds falls down.", {}),
    tool("drive", "Drive straight ahead, or back with a negative distance, without looking for a way.", {"meters": {"type": "number", "minimum": -2, "maximum": 2}}),
    tool("turn", "Turn on the spot, to the left with a positive angle.", {"degrees": {"type": "number", "minimum": -180, "maximum": 180}}),
    tool("wait", "Let time pass.", {"seconds": {"type": "number", "minimum": 0, "maximum": 30}}),
]


def instructions(world):
    """All numbers come from the rules, so that they stay right after a change."""
    n, g = world.game.number, world.game
    return (f"You are a farm robot. Water the {len(g.dry)} plots with small young plants, and harvest the {len(g.ripe)} ripe parsnips, which are taller and have a pale root. "
            f"Put each parsnip into the wooden shipping bin with the open lid. It pays {n['parsnip_price']:g} g. Ripe plots need no water. "
            f"Your watering can holds water for {n['can_charges']:g} plots and is empty in the morning. An empty can waters nothing. It stands in a holder on the robot. Your gripper holds one thing at a time, so take the can before you water, and put it back before you pick. "
            "The pump with the red button stands at the pond. A watered plot turns dark. "
            f"The day runs from 6 am to 2 am, which is {n['day_seconds']:g} seconds here, and then the level ends. Every drive costs time. "
            "You win when all plots are wet and all parsnips are in the bin before the day ends. "
            "The picture `farm` shows the whole farm, `head` is the camera on your mast, which looks ahead, and `hand` is the camera at your gripper. "
            "A tool does not tell you whether it worked, so look at the next pictures. The day stands still while you think.")


class Session:
    def __init__(self, world, pictures=True):
        self.world, self.pictures, self.stage, self.calls = world, pictures, None, 0
        self.can = False  # whether the robot took the can last, as far as it knows from its own moves

    # --- what the model gets ------------------------------------------------
    def answer(self, text=""):
        """Nothing in here tells which plot is done, or whether the grip holds."""
        w, g, day = self.world, self.world.game, self.world.game.number["day_seconds"]
        x, y = w.d.body("base").xpos[:2]
        data = {"clock": clock(g.seconds / day), "seconds_left": round(max(0.0, day - g.seconds), 1), "gold": g.score, "water": g.can,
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
        """The first solid thing on a ray, and whether it is part of the robot."""
        import mujoco
        w, found = self.world, np.zeros(1, dtype=np.int32)
        far = mujoco.mj_ray(w.m, w.d, eye, v, np.array([1, 1, 0, 1, 1, 1], dtype=np.uint8), 1, -1, found)
        return (None, False) if far < 0 else (eye + far * v, w.body_of[int(found[0])] in w.robot | {w.can})

    def point(self, picture, x, y):
        if picture not in CAMERAS:
            raise ValueError(f"there is no picture {picture!r}, only {', '.join(CAMERAS)}")
        if not (0 <= x <= WIDTH and 0 <= y <= HEIGHT):
            raise ValueError("this point is outside the picture")
        p, own = self.hit(*self.ray(picture, x, y))
        if own:
            raise ValueError("you point at the robot itself or at its can")
        left, right, front, back = FENCE
        if p is None or not (left < p[0] < right and front < p[1] < back):
            raise ValueError("this point is outside the fence")
        return p

    def bed(self, picture, p):
        """Measures the raised earth of a plot around a point, in the same picture, and returns its middle. If the plot is not seen as a whole, or there is none, the point itself."""
        eye, earth = self.world.d.camera(picture).xpos.copy(), []
        for dx in np.arange(-.22, .221, .01):
            for dy in np.arange(-.22, .221, .01):
                v = np.array([p[0] + dx, p[1] + dy, SOIL]) - eye
                q, own = self.hit(eye, v / np.linalg.norm(v))
                if q is not None and not own and abs(q[2] - SOIL) < .005:
                    earth.append(q[:2])
        if earth:
            low, high = np.min(earth, 0), np.max(earth, 0)
            if (abs(high - low - .3) < .03).all():
                p = (low + high) / 2
        return float(p[0]), float(p[1])

    def plant(self, picture, x, y, p):
        """A plant is only a few pixels wide. If the point shows the ground, this returns the nearest thing up to 4 pixels away that stands on it, and the point itself if there is none."""
        if p[2] > SOIL + .02:
            return p
        for dx, dy in sorted(((a, b) for a in range(-4, 5) for b in range(-4, 5)), key=lambda off: math.hypot(*off)):
            q, own = self.hit(*self.ray(picture, x + dx, y + dy))
            if q is not None and not own and SOIL + .02 < q[2] < .5 and math.hypot(dx, dy) <= 4:
                return q
        return p

    def stem(self, x, y):
        """Looks down with the camera at the hand, and measures the middle and the angle of the highest thing near a point."""
        eye, top = self.world.d.camera("hand").xpos.copy(), []
        for dx in np.arange(-.08, .081, .004):
            for dy in np.arange(-.08, .081, .004):
                v = np.array([x + dx, y + dy, SET + STEM + .045]) - eye
                p, own = self.hit(eye, v / np.linalg.norm(v))
                if p is not None and not own and p[2] > SET + STEM + .02:  # higher than a young plant
                    top.append(p)
        if not top:
            return None
        top = np.array(top)
        top = top[top[:, 2] > top[:, 2].max() - .006][:, :2]
        boxes = []
        for angle in np.radians(np.arange(0, 90, 5)):  # the angle with the smallest box around the points
            c, s = math.cos(angle), math.sin(angle)
            flat = top @ np.array([[c, -s], [s, c]])
            low, high = flat.min(0), flat.max(0)
            middle = (low + high) / 2
            boxes.append((float(np.prod(high - low)), angle, c * middle[0] - s * middle[1], s * middle[0] + c * middle[1]))
        _, angle, mx, my = min(boxes)
        return mx, my, angle

    # --- the tools ------------------------------------------------------------
    def call(self, name, arguments=None):
        """Plays one tool, and returns what the model sees next. A wrong argument costs no time."""
        given = {one["name"]: one["input_schema"] for one in TOOLS}
        arguments = dict(arguments or {})
        if self.world.game.over:
            return self.answer("The day is over.")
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
        except DayOver:
            return self.answer("The field is done. You win." if self.world.game.completed else "The day is over.")

    def do_look(self):
        self.world.wait(0.5)

    def do_wait(self, seconds):
        self.world.wait(seconds)

    def do_walk(self, picture, x, y):
        p = self.point(picture, x, y)
        self.world.go(float(p[0]), float(p[1]))

    def needs(self, can):
        """A tool for the can does not start without it, and one for the free gripper not with it."""
        if can and not self.can:
            raise ValueError("the gripper does not hold the can, so take it first")
        if self.can and not can:
            raise ValueError("the gripper holds the can, so put it back first")

    def do_take_can(self):
        self.needs(can=False)
        self.can = True
        self.world.grip(False)
        self.world.take_can()

    def do_put_can_back(self):
        self.needs(can=True)
        self.can = False
        self.world.stow_can()

    def do_press_pump(self, picture, x, y):
        self.needs(can=True)
        p = self.point(picture, x, y)
        self.world.press(float(p[0]), float(p[1]))

    def do_water(self, picture, x, y):
        self.needs(can=True)
        self.world.sprinkle(*self.bed(picture, self.point(picture, x, y)))

    def do_pick(self, picture, x, y):
        self.needs(can=False)
        w, p = self.world, self.plant(picture, x, y, self.point(picture, x, y))
        w.grip(False)
        w.go(float(p[0]), float(p[1]) - STAND)
        w.face(float(p[0]), float(p[1]))
        found = self.stem(float(p[0]), float(p[1]))
        if found is None:
            return "The camera at the hand finds nothing tall enough to grip there."
        w.pluck(*found)

    def rim(self, points):
        """What the camera on the mast sees at the height of the upper edge of the bin, looking at these points."""
        eye, found, hand = self.world.d.camera("head").xpos.copy(), [], self.world.d.body("hand").xpos[:2]
        for x, y in points:
            v = np.array([x, y, BIN[2] - .02]) - eye
            p, own = self.hit(eye, v / np.linalg.norm(v))
            if p is not None and not own and abs(p[2] - BIN[2] + .01) < .03 and math.dist(p[:2], hand) > .12:  # what hangs below the gripper is not the bin
                found.append(p[:2])
        return np.array(found)

    def walls(self, x, y):
        """Measures the bin ahead: where its front wall stands, and its left and right wall. It looks along several lines, because the arm hides some of them."""
        front = self.rim([(x + a, y + b) for b in np.arange(-.3, .301, .1) for a in np.arange(-.75, .4, .01)])
        if not len(front):
            return None
        front = float(front[:, 0].min())
        sides = self.rim([(front + b, y + a) for b in np.arange(.1, .501, .1) for a in np.arange(-.85, .851, .01)])
        if not len(sides) or abs(np.ptp(sides[:, 1]) - 2 * BIN[1]) > .04:
            return None
        return front, float(sides[:, 1].min()), float(sides[:, 1].max())

    def do_drop(self, picture, x, y):
        self.needs(can=False)
        p, w = self.point(picture, x, y), self.world
        px, py = float(p[0]), float(p[1])
        stand = max(px - BIN_BACK - .1, LANES[-1])  # the base needs this room to turn
        w.go(stand, py)
        w.face(px, py)
        found = self.walls(px, py)
        if found is None:
            return "The camera on the mast finds no bin there."
        front, right, left = found
        px, inside = min(max(px, front + .17), front + 2 * BIN[0] - .17), min(max(py, right + .19), left - .19)  # the hand needs this room between the walls
        if abs(inside - py) > .01:
            py = inside
            w.go(stand, py)
        w.put(px, py, front + BIN[0])

    def do_open_gripper(self):
        self.can = False
        self.world.grip(False)

    def do_drive(self, meters):
        w, yaw = self.world, self.world.ref["yaw"]
        w.glide({"x": w.ref["x"] + meters * math.cos(yaw), "y": w.ref["y"] + meters * math.sin(yaw)}, SPEED, ACCEL)
        w.wait(0.3)

    def do_turn(self, degrees):
        self.world.turn(self.world.ref["yaw"] + math.radians(degrees))
        self.world.wait(0.3)



"""What a model gets: two pictures, the numbers on the screens of the kitchen, and tools that take time and can fail.

A tool never uses a true position. It gets a point in a picture, measures how far away that point is, as a depth
camera does, and moves there. It does not say whether the grip holds. The model has to look.
"""

import math

import numpy as np

from env.layout import CARRY, FRONT, LINE, PASS, ROOM, STAND, STOVE, TOP, fridge
from env.rules import DISHES
from env.skills import Over

WIDTH, HEIGHT = 1280, 720
CAMERAS = ("room", "front", "wrist")
POINT = {"picture": {"type": "string", "enum": list(CAMERAS), "description": "The picture in which you point"},
         "x": {"type": "number", "description": f"Pixels from the left edge, 0 to {WIDTH}"},
         "y": {"type": "number", "description": f"Pixels from the top edge, 0 to {HEIGHT}"}}
FAR = ROOM - .45  # m, the base needs this room to turn beside the side walls


def tool(name, text, properties):
    return {"name": name, "description": text, "input_schema": {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}}


TOOLS = [
    tool("look", "Take new pictures. The clock goes on for half a second.", {}),
    tool("drive_to", "Drive along the aisle until you stand in front of the point, and face it.", POINT),
    tool("take", "With a free gripper: drive to the pot you point at, close the gripper around its handle, and lift it.", POINT),
    tool("put", "With a pot in the gripper: drive to the place you point at, set the pot down there, and let go. On a stove the pot goes to the middle of its rack. Point at the top of a stove, "
         "at a free place on the wooden shelf of the serving window, or at a free place on a prep table.", POINT),
    tool("press", "With a free gripper: drive to the stove you point at, and press its steel button with the red dot. This starts the cooking, if a pot stands on the rack.", POINT),
    tool("open_fridge", "With a free gripper: drive to the fridge, grip the upright handle of its glass door, and slide the door open. It stays open.", {}),
    tool("open_gripper", "Open the gripper where it is. What it holds falls down.", {}),
    tool("wait", "Let time pass.", {"seconds": {"type": "number", "minimum": 0, "maximum": 30}}),
]


def left_to_right(values):
    """The numbers of the things, in the order in which the picture `front` shows them."""
    return sorted(range(len(values)), key=lambda k: values[k])


def instructions(world):
    """All numbers come from the rules, so that they stay right after a change."""
    n, g, lay = world.game.number, world.game, world.lay
    times = ", ".join(f"{dish} {n[dish]:g} s" for dish in DISHES)
    portions = ", ".join(f"{dish} {n[dish + '_portions']:g}" for dish in DISHES)
    menu = ", ".join(lay["dishes"][i] for i in left_to_right(lay["rack"]))
    return (f"You are the robot in the kitchen of a restaurant that opens in {n['opening_seconds']:g} seconds. {world.n} filled pots wait beside the {len(lay['stoves'])} stoves: one in the fridge, behind its glass door, and the others on the two prep tables. "
            f"From left to right in the picture `front` they hold: {menu}. "
            "Cook every dish and carry it to the serving window, the wooden shelf on the other side of the aisle. "
            "To cook, set a pot on a free stove and press the steel button with the red dot in front of the pot. A stove takes one pot. "
            f"The cooking times are: {times}. When a dish is done, it stays warm on the stove for {n['keep_warm']:g} times its cooking time, and then it goes cold. Its clock stops when the pot leaves the stove. "
            f"A warm dish in the window gives these portions: {portions}. A cold one gives only {100 * n['cold_share']:g}% of them, in whole portions. A dish that leaves the stove before it is done stays raw and gives none, and so does a pot that tipped over. "
            f"A pot in the window is handed over and cannot be cooked again. You win when all {world.n} dishes stand in the window with {g.target:g} portions. "
            "The light at the back of a stove is blue while it cooks, green while the dish is warm, and gray when it is cold. "
            "Your gripper holds one pot at a time, by the wooden grip of its handle. "
            "The picture `room` looks along the aisle, with the stoves on one side and the serving window on the other, `front` looks at the stoves from the side of the guests, through the window, and `wrist` is the camera at your gripper. "
            "In `room` and `front`, a sign over each stove tells the dish and how long it still takes, and a sign over each dish in the window tells its portions. "
            "Point at a pot or at its handle to take it. The pot in the fridge cannot be reached before its door is open. `wrist` looks along the gripper, over the pot: it shows the wooden grip when you hold one, but neither the pot nor the button. "
            "In the numbers, `stoves` goes from left to right as in `front`. `pot` says whether a pot stands on the stove, and `dish` and `seconds_on` start when its button is pressed. `x_m` is how far the robot stands to the right of the middle of the kitchen. "
            "Taking, putting, and pressing take about 5 to 14 seconds each, with the drive. In the window, leave about a pot's width between two pots, and begin near one end, so that all fit. "
            "A tool does not tell you whether it worked, so look at the next pictures and numbers. The clock stands still while you think.")


class Session:
    def __init__(self, world, pictures=True):
        self.world, self.pictures, self.stage, self.calls = world, pictures, None, 0
        self.opened = False  # whether it has slid the door of the fridge open
        self.full = False  # whether the robot closed its gripper on a pot last, as far as it knows from its own moves
        m = world.m
        self.clear = {g for g in range(m.ngeom) if m.geom(g).name.startswith("glass")}  # a camera looks through the panes

    # --- what the model gets ------------------------------------------------
    def answer(self, text=""):
        """Nothing in here tells whether the grip holds, or where a pot stands."""
        w, g = self.world, self.world.game
        stoves = []
        for s in left_to_right(w.lay["stoves"]):  # the small screen on each stove
            pot = w.cooking(s)
            there = any(f.stove == s for f in w.follow)  # a stove feels the weight of a pot
            stoves.append({"pot": there, "dish": None if pot is None else g.dishes[pot], "seconds_on": 0 if pot is None else round(g.seconds - g.start[pot], 1)})
        data = {"seconds_left": round(max(0.0, g.number["opening_seconds"] - g.seconds), 1), "portions": g.score, "stoves": stoves,
                "robot": {"x_m": round(float(w.d.body("base").xpos[0]), 2), "faces": "window" if w.ref["yaw"] < 0 else "stoves"}, "over": g.over}
        return {"text": text, "data": data, "pictures": self.look() if self.pictures else {}}

    def look(self):
        """PNG files, as bytes."""
        import io

        from PIL import Image

        from env.look import Stage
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
        w, found, gone = self.world, np.zeros(1, dtype=np.int32), 0.0
        for _ in range(12):
            far = mujoco.mj_ray(w.m, w.d, eye + gone * v, v, np.array([1, 1, 0, 1, 1, 1], dtype=np.uint8), 1, -1, found)
            if far < 0:
                return None, False
            gone += far
            shell = gone < .06 and w.body_of[int(found[0])] in w.robot  # the camera sits behind its own front glass
            if int(found[0]) not in self.clear and not shell:
                break
            gone += 1e-4
        return eye + gone * v, w.body_of[int(found[0])] in w.robot

    def toward(self, eye, p):
        """What a camera at `eye` sees in the direction of a place."""
        v = np.asarray(p, float) - eye
        return self.hit(eye, v / np.linalg.norm(v))

    def point(self, picture, x, y):
        if picture not in CAMERAS:
            raise ValueError(f"there is no picture {picture!r}, only {', '.join(CAMERAS)}")
        if not (0 <= x <= WIDTH and 0 <= y <= HEIGHT):
            raise ValueError("this point is outside the picture")
        p, own = self.hit(*self.ray(picture, x, y))
        if own:
            raise ValueError("you point at the robot itself")
        if p is None or not (abs(p[0]) < ROOM and PASS - .3 < p[1] < .5):
            raise ValueError("this point is outside the kitchen")
        return p

    def cold(self, p):
        """Whether a place is at the fridge. The robot knows where this machine stands."""
        lo, hi = fridge(self.world.lay)
        return lo < p[0] < hi and p[1] > FRONT - .12

    def stand(self, p):
        """Where the robot has to stand for a place, and whether it faces the serving window there."""
        return min(max(float(p[0]), -FAR), FAR), p[1] < LINE

    def handle(self):
        """Looks with the camera at the wrist for the grip of a handle between the fingers, and returns its middle."""
        w = self.world
        eye, toward = w.d.camera("wrist").xpos.copy(), math.copysign(1, w.ref["yaw"])
        x0, y0, found = float(w.d.body("base").xpos[0]), LINE + toward * STAND, []
        for dx in np.arange(-.10, .101, .005):
            for dz in np.arange(-.03, .031, .005):
                p, own = self.toward(eye, (x0 + dx, y0 - toward * .05, w.ref["high"] + dz))  # the near end of a handle
                if p is not None and not own and abs(p[2] - w.ref["high"]) < .035 and abs(abs(p[1] - LINE) - STAND) < .12:
                    found.append(p)
        if not found:
            return None
        found = np.array(found)
        near = np.abs(found[:, 1] - LINE).min()
        front = found[np.abs(found[:, 1] - LINE) < near + .004]  # the flat end that faces the robot
        return float(front[:, 0].min() + front[:, 0].max()) / 2, LINE + toward * (float(near) + .048)

    def stove(self, p):
        """Measures the top of the stove at a point, with the camera in front of the stoves, and returns its middle, or None if no stove is there."""
        eye, columns = self.world.d.camera("front").xpos.copy(), {}
        for k in range(-60, 61):
            x, seen = p[0] + k * .01, "hidden"
            for y in np.arange(-.19, .24, .03):
                q, own = self.toward(eye, (x, y, TOP))
                if own or q is None:
                    continue
                if abs(q[2] - TOP) < .005:
                    seen = "top"
                    break
                if q[2] < TOP - .05:
                    seen = "gap"
            columns[k] = seen
        if columns[0] == "gap":
            return None
        ends = []
        for way in (-1, 1):
            k = last = 0
            while abs(k) < 60 and columns[k] != "gap":
                last = k if columns[k] == "top" else last
                k += way
            ends.append(last * .01)
        wide = ends[1] - ends[0]
        return float(p[0]) + sum(ends) / 2 if abs(wide - 2 * STOVE[0]) < .04 else None

    # --- the tools ------------------------------------------------------------
    def call(self, name, arguments=None):
        """Plays one tool, and returns what the model sees next. A wrong argument costs no time."""
        given = {one["name"]: one["input_schema"] for one in TOOLS}
        arguments = dict(arguments or {})
        if self.world.game.over:
            return self.answer("The round is over.")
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
            return self.answer("All pots are served warm. You win." if self.world.game.completed else "The round is over.")

    def needs(self, pot):
        if pot and not self.full:
            raise ValueError("the gripper is empty, so take a pot first")
        if self.full and not pot:
            raise ValueError("the gripper is closed on a pot, so put it down first")

    def do_look(self):
        self.world.wait(0.5)

    def do_wait(self, seconds):
        self.world.wait(seconds)

    def do_drive_to(self, picture, x, y):
        p = self.point(picture, x, y)
        if self.cold(p):
            self.world.before_fridge(self.stand(p)[0])
        else:
            self.world.go(*self.stand(p))

    def do_open_fridge(self):
        self.needs(pot=False)
        if self.opened:
            raise ValueError("you have slid the door open already")
        self.world.open_fridge()
        self.opened = True

    def do_take(self, picture, x, y):
        self.needs(pot=False)
        p, w = self.point(picture, x, y), self.world
        if p[2] < TOP - .05:
            raise ValueError("this point is too low for a pot, so point at the pot or at its handle")
        at, back = self.stand(p)
        cold = self.cold(p)
        if cold:
            if p[1] < FRONT + .03:
                raise ValueError("there is glass before this point, so open the fridge, and point at the pot behind the open half")
            w.into_fridge(at)
        w.lower(at, back)
        found = self.handle()
        if found is None:
            w.reach(high=CARRY)
            if cold:
                w.out_of_fridge()
            return "The camera at the wrist finds no handle there."
        if abs(found[0] - w.x()) > .002:
            w.go(found[0], back)
        self.full = True
        w.grasp(found[1])
        if cold:
            w.out_of_fridge()

    def do_put(self, picture, x, y):
        self.needs(pot=True)
        p, w = self.point(picture, x, y), self.world
        if p[2] < TOP - .05:
            raise ValueError("this point is too low, so point at the top of a stove or a table, or at the shelf of the window")
        if self.cold(p):
            raise ValueError("the fridge is no place to put a pot back")
        at, back = self.stand(p)
        if not back:
            middle = self.stove(p)
            at = at if middle is None else middle
        w.set_down(at, back)
        self.full = False

    def do_press(self, picture, x, y):
        self.needs(pot=False)
        p = self.point(picture, x, y)
        middle = self.stove(p) if p[1] > LINE else None
        if middle is None:
            raise ValueError("there is no stove at this point, or too much of it is hidden")
        self.world.press(middle)

    def do_open_gripper(self):
        self.full = False
        self.world.grip(False)

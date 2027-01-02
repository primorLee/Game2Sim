"""The way in for a model: a camera picture, the numbers on the screen of the game, and a few tools.

A robot-use agent plays the level through these tools, as a player plays with the mouse in the game. Each tool takes
time in the simulation, and the countdown and the flooz run while it acts. A tool says what a person would notice,
and never whether a grip holds or where a tile lies. The agent has to look for itself.

    look(camera)        the picture of a camera (robot_head, player, or board, 720 x 1280 RGB) and the numbers of the
                        screen of the game: the countdown, whether the flooz flows and how fast, the DIST counter,
                        the points, and the pieces waiting in the dispenser, front first, as the game shows its queue.
                        Which pieces lie on the board and which hold flooz, the model has to see in the picture: the
                        flooz is green. Tools(task, privileged=True) adds "seen", the tiles in the picture with their
                        pixels, from a segmentation render. That is a separate, privileged track: report it as such
    go(place)           drives to a place in front of the bench: start, rack:0 .. rack:9 (the places of the
                        dispenser, 0 is its front), column:0 .. column:4 (the columns of the board, west to east), valve
    pick(row)           at the rack: grips and lifts the tile of that place. At a column: the tile in that row of the
                        board (0 is the row nearest the robot). It always moves and takes time, whether a tile lies
                        there or not, and says what the fingers feel
    place(row)          at a column: sets what the hand holds into the socket of that row, without turning it
    press()             pushes the valve button, when the robot stands at it
    release()           opens the hand, wherever it is
    wait(seconds)       stands still, at most 30 s

agent/play.py connects any function that gets an observation and returns a tool call.
"""

import inspect
import math

import numpy as np

from env import layout as L

PLACES = ["start"] + [f"rack:{k}" for k in range(L.QUEUE_MAX)] + [f"column:{c}" for c in range(L.COLS)] + ["valve"]
CAMERAS = ["robot_head", "player", "board"]
AT = 0.03            # m: how close the base has to stand to a place for it to count

TOOLS = [
    {"name": "look", "description": "Picture of a camera, robot_head (on the robot), player (fixed, over the bench) or board (straight above the board), "
                                    "and the numbers on the screen: countdown, flooz flowing and fast, DIST (pieces still to fill), points, and the queue of the dispenser, front first. "
                                    "Flooz shows green in the pipes.",
     "input_schema": {"type": "object", "properties": {"camera": {"type": "string", "enum": CAMERAS}}}},
    {"name": "go", "description": "Drive to a place in front of the bench. rack:0 to rack:9 are the places of the dispenser, 0 its front; "
                                  "column:0 to column:4 the columns of the board from west to east; valve the valve button.",
     "input_schema": {"type": "object", "properties": {"place": {"type": "string", "enum": PLACES}}, "required": ["place"]}},
    {"name": "pick", "description": "At a rack place: grip and lift its tile (row is ignored). At a column: grip and lift the tile in that row, 0 nearest the robot. "
                                    "It always moves and takes time. Says what the fingers feel.",
     "input_schema": {"type": "object", "properties": {"row": {"type": "integer", "minimum": 0, "maximum": L.ROWS - 1}}}},
    {"name": "place", "description": "At a column: set what the hand holds into the socket of that row, 0 nearest the robot, and open the hand.",
     "input_schema": {"type": "object", "properties": {"row": {"type": "integer", "minimum": 0, "maximum": L.ROWS - 1}}, "required": ["row"]}},
    {"name": "press", "description": "Push the valve button (robot at valve): the flooz starts at once, or runs fast if it flows.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "release", "description": "Open the hand, wherever it is.", "input_schema": {"type": "object", "properties": {}}},
    {"name": "wait", "description": "Stand still for some seconds, at most 30.",
     "input_schema": {"type": "object", "properties": {"seconds": {"type": "number"}}, "required": ["seconds"]}},
]

INSTRUCTION = (
    "You control a wheeled robot with one arm at a workbench, with the rules of Pipe Mania. On the board of 5 x 5 sockets "
    "the start piece sits in row {rs}, column 0, and the end piece in row {re}, column 4 (row 0 is nearest the robot). "
    "Take the pipe tiles from the dispenser in queue order, front first, and set them into the board without turning them, "
    "so that the flooz can run from the start piece through at least {least} pieces into the end piece. "
    "The flooz leaves the start piece after a countdown of {countdown:.0f} s and fills one piece every {fill:.0f} s. "
    "If it reaches an empty cell or a piece that is not open towards it, it spills and the level is lost. "
    "The start and end pieces cannot be moved, and a piece with flooz in it cannot be taken away. "
    "The valve button makes the flooz run fast."
)


def places(lay=None):
    """The pose of the base at each place."""
    lay = lay or L.plan(0)
    out = {"start": L.START, "valve": L.stand_at(L.VALVE[0])}
    for k in range(L.QUEUE_MAX):
        out[f"rack:{k}"] = L.stand_at(L.rack_xy(k)[0])
    for c in range(L.COLS):
        out[f"column:{c}"] = L.stand_at(L.cell_xy(0, c)[0])
    return out


class Tools:
    SCREEN = ("countdown_s", "flowing", "fast", "distance_left", "points", "queue")   # what the screen of the game shows

    def __init__(self, task, camera=(720, 1280), privileged=False):
        self.task, self.sk, self.sim = task, task.skills, task.sim
        self.privileged = privileged
        self.camera = camera
        self.places = places(task.layout)
        self._renderer = None
        import mujoco

        m = self.sim.model
        self._geoms = {mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n): n for n in self.sim.tiles}

    def instruction(self):
        g, lay = self.task.game, self.task.layout
        return INSTRUCTION.format(rs=lay["start_cell"][0], re=lay["end_cell"][0], least=g.number["min_pieces"],
                                  countdown=g.number["countdown_s"], fill=g.number["fill_s"])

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

        return {"hand_closed": self.sim.grip == GRIP_CLOSED, "finger_gap_mm": round(1000 * self.sim.gripper_width(), 1)}

    def _board_camera(self):
        import mujoco

        cam = mujoco.MjvCamera()
        cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        x, y = L.cell_xy(2, 2)
        cam.lookat[:] = (x, y, L.BOARD_Z)
        cam.distance, cam.elevation, cam.azimuth = 0.75, -89.0, 90.0
        return cam

    # --- tools ---
    def look(self, camera="robot_head"):
        import mujoco

        if camera not in CAMERAS:
            return {"error": f"no camera {camera}, only {', '.join(CAMERAS)}"}
        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.sim.model, *self.camera)
        self._paint()
        r = self._renderer
        cam = self._board_camera() if camera == "board" else camera
        r.update_scene(self.sim.data, camera=cam)
        image = r.render()
        hud = self.task.hud()
        screen = {k: hud[k] for k in self.SCREEN}
        if not self.privileged:
            return {"image": image, "camera": camera, **screen}
        r.enable_segmentation_rendering()
        r.update_scene(self.sim.data, camera=cam)
        seg = r.render()
        r.disable_segmentation_rendering()
        seen = {}
        for g, n in self._geoms.items():
            rows, cols = np.nonzero((seg[:, :, 0] == g) & (seg[:, :, 1] == int(mujoco.mjtObj.mjOBJ_GEOM)))
            if len(rows):
                seen[n] = {"pixel": [int(rows.mean()), int(cols.mean())], "pixels": int(len(rows))}
        return {"image": image, "camera": camera, "seen": seen, **screen}

    def _paint(self):
        """Draws the flooz green in the pieces that hold it, as the game shows it. Drawn only."""
        import mujoco

        g, m = self.task.game, self.sim.model
        full = {g.board.get(c) for c in g.filled}
        if g.flowing:
            full.add("start")
            if g.filling_cell() and g.filling_cell() != g.start_cell:
                full.add(g.board.get(g.filling_cell()))
        for n in self.sim.tiles:
            for k in range(2):
                gid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, f"{n}_flooz{k}")
                if gid >= 0:
                    m.geom_rgba[gid, 3] = 1.0 if n in full else 0.0

    def go(self, place):
        if place not in self.places:
            return {"error": f"no place {place}"}
        self.sk.tuck(0.5)
        self.sk.go(self.places[place])
        return {"done": self._at(place) is not None}

    def _target(self, row):
        """Where the hand works at the place the robot stands: a rack place or a socket of the board."""
        rack = self._at(*[f"rack:{k}" for k in range(L.QUEUE_MAX)])
        if rack:
            x, y = L.rack_xy(int(rack.split(":")[1]))
            return x, y, L.RACK_Z
        col = self._at(*[f"column:{c}" for c in range(L.COLS)])
        if col and row is not None:
            x, y = L.cell_xy(int(row), int(col.split(":")[1]))
            return x, y, L.BOARD_Z
        return None

    def pick(self, row=None):
        """Reaches for the tile where the hand works, grips, and lifts. It always moves and takes time, whether a tile
        is there or not, so it cannot be used to find tiles without looking. Returns what the fingers feel."""
        where = self._target(row)
        if where is None:
            return {"done": False, "said": "no rack place or row of the board in front of the robot"}
        x, y, z = where
        sim = self.sim
        near = [n for n in sim.tiles if math.hypot(*(sim.tile_pos(n)[:2] - np.array([x, y]))) <= 0.02 and sim.tile_up(n) > 0.9]
        if near:
            self.sk.pick(near[0])               # the hand goes to the tile that the camera shows there
        else:
            yaw = sim.base_pose()[2] + math.pi / 2
            top = z + 2 * L.TILE[2]
            self.sk.open(0.3)
            self.sk.move_hand([x, y, top + 0.10], yaw, speed=0.35, settle=0.4)
            self.sk.move_hand([x, y, top - 0.012], yaw, speed=0.10)
            self.sk.close()
            self.sk.move_hand([x, y, L.BENCH_Z + 0.12], yaw, speed=0.15, action="lifting")
        self.sk.tuck()
        felt = self._fingers()
        return {"done": True, "closed_on_something": felt["finger_gap_mm"] > 10, **felt}

    def place(self, row):
        col = self._at(*[f"column:{c}" for c in range(L.COLS)])
        if not col:
            return {"done": False, "said": "no column of the board in front of the robot"}
        x, y = L.cell_xy(int(row), int(col.split(":")[1]))
        self.sk.place(None, x, y, L.BOARD_Z)
        return {"done": True, **self._fingers()}

    def press(self):
        if not self._at("valve"):
            return {"done": False, "said": "no valve button in front of the robot"}
        self.sk.press(*L.VALVE)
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
